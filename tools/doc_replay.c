#include "es5503.h"
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#include <string.h>
#include <math.h>
/* M2A trace replay. Reads and IRQ events are observational, not executed. */
static es5503 doc;
static FILE *out;
static uint64_t frames;
static void put16(unsigned v) { fputc(v&255,out); fputc((v>>8)&255,out); }
static void put32(uint32_t v) { put16(v&65535); put16(v>>16); }
static int render_to(uint64_t target) {
    int16_t pcm[2048]; size_t i,n;
    if(target>UINT32_MAX/4-64 || target<frames) return -1;
    while(frames<target) {
        n=(size_t)(target-frames>1024?1024:target-frames);
        if(es5503_render(&doc,pcm,n)) return -1;
        for(i=0;i<n*2;i++) put16((uint16_t)pcm[i]);
        frames+=n;
    }
    return ferror(out)?-1:0;
}
int main(int argc,char **argv) {
    FILE *in; char line[256],op[8]; uint64_t seq,t,prior=0,expected=1,target; unsigned addr,val,latch,ctl;
    const double timebase=(28636360.0/28.0)*(455.0/456.0)*65536.0;
    int rc=1;
    if(argc!=3) { fprintf(stderr,"usage: doc_replay trace.csv output.wav\n"); return 2; }
    in=fopen(argv[1],"r"); if(!in) return 2;
    out=fopen(argv[2],"wb"); if(!out) {fclose(in);return 2;}
    if(es5503_init(&doc,48000)) goto done;
    fwrite("RIFF",1,4,out);put32(0);fwrite("WAVEfmt ",1,8,out);put32(16);put16(1);put16(2);put32(48000);put32(192000);put16(4);put16(16);fwrite("data",1,4,out);put32(0);
    while(fgets(line,sizeof(line),in)) {
        if(sscanf(line,"%" SCNu64 ",%" SCNu64 ",%7[^,],%u,%u,%u,%u",&seq,&t,op,&addr,&val,&latch,&ctl)!=7 || seq!=expected++ || t<prior || addr>65535 || val>255 || ctl>255 || latch>255) goto done;
        prior=t;
        if((double)t*48000/timebase>UINT32_MAX/4-64) goto done;
        target=(uint64_t)((double)t*48000/timebase);
        if(render_to(target)) {fprintf(stderr,"render failed at event %" PRIu64 "\n",seq);goto done;}
        if(!strcmp(op,"W")) { if(es5503_write(&doc,(ctl&64)?NPU_WAVE:NPU_REG,(uint16_t)((ctl&64)?addr:addr&255), (uint8_t)val)) goto done; }
        else if(!strcmp(op,"CTL")) es5503_master(&doc,(uint8_t)val);
        else if(strcmp(op,"R") && strcmp(op,"IRQ+") && strcmp(op,"IRQ-")) goto done;
    }
    if(ferror(in)||expected==1) goto done;
    if(fseek(out,4,SEEK_SET)) goto done;
    put32((uint32_t)(36+frames*4)); if(fseek(out,40,SEEK_SET)) goto done; put32((uint32_t)(frames*4));
    if(!ferror(out)) {fprintf(stderr,"Rendered %" PRIu64 " frames from %" PRIu64 " events\n",frames,expected-1);rc=0;}
done:
    fclose(in); if(fclose(out)) rc=1; if(rc) remove(argv[2]); return rc;
}
