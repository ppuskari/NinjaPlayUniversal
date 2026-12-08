/* Raw little-endian stereo PCM to stdout; diagnostics only to stderr. */
#include "ntp_render.h"
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <inttypes.h>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
static ntp_song song;
static doc_scan doc;
static ntp_seq seq;
static npu_bus bus;
int main(int argc,char **argv){
    FILE *f;long length;uint8_t *data;uint64_t frames=0,limit=0;
    int rc=1;int16_t pcm[1024*2];uint8_t bytes[1024*4];
    if(argc!=2&&argc!=3){fprintf(stderr,"usage: ntp_pcm song.ntp [seconds; 0=unlimited]\n");return 2;}
    if(argc==3){char *end;unsigned long sec;errno=0;sec=strtoul(argv[2],&end,10);
        if(errno||end==argv[2]||*end||argv[2][0]=='-'||sec>86400ul)return 2;
        limit=(uint64_t)sec*48000u;}
#ifdef _WIN32
    if(_setmode(_fileno(stdout),_O_BINARY)==-1)return 2;
#endif
    f=fopen(argv[1],"rb");if(!f)return 2;
    if(fseek(f,0,SEEK_END)||(length=ftell(f))<=0||(uintmax_t)length>SIZE_MAX||fseek(f,0,SEEK_SET)){fclose(f);return 2;}
    data=malloc((size_t)length);if(!data){fclose(f);return 2;}
    if(fread(data,1,(size_t)length,f)!=(size_t)length){fclose(f);free(data);return 2;}fclose(f);
    if(ntp_load(&song,data,(size_t)length)!=NTP_OK||doc_scan_init(&doc,48000)||doc_scan_glu_write(&doc,0,5)||
       npu_bus_init(&bus,&doc,doc_scan_read,doc_scan_write,NULL)||ntp_seq_start(&seq,&song,&bus,180,0)){
        fprintf(stderr,"Unsupported NTP or initialization error\n");goto done;}
    while(seq.playing&&(!limit||frames<limit)){
        size_t n,i,cap=1024;if(limit&&limit-frames<cap)cap=(size_t)(limit-frames);
        if(ntp_render_frames(&seq,&doc,pcm,cap,&n))goto done;
        for(i=0;i<n*2;i++){uint16_t x=(uint16_t)pcm[i];bytes[2*i]=(uint8_t)x;bytes[2*i+1]=(uint8_t)(x>>8);}
        if(fwrite(bytes,4,n,stdout)!=n)goto done;
        frames+=n;
    }
    if(fflush(stdout))goto done;
    fprintf(stderr,"%" PRIu64 " frames, %" PRIu64 " timer IRQs, %" PRIu64 " refill IRQs, %s\n",frames,seq.ticks,seq.stream_irqs,seq.playing?"time limit":"song ended");rc=0;
done:
    free(data);return rc;
}
