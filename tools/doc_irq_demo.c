/* Standalone IRQ-driven musical fixture: no NTP parser or trace input. */
#include "doc_scan.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do {if(!(x)) goto fail;} while(0)
#define W(a,v) CHECK(doc_scan_write(&d,NPU_REG,(a),(v))==0)
static doc_scan d;
static FILE *out;
static int bad;
static void put16(unsigned v){if(fputc(v&255,out)==EOF || fputc((v>>8)&255,out)==EOF) bad=1;}
static void put32(uint32_t v){put16(v&65535u);put16(v>>16);}
int main(int argc,char **argv)
{
    static const uint8_t sine[32]={128,149,170,189,206,219,230,236,238,236,230,219,206,189,170,149,128,107,86,67,50,37,26,20,18,20,26,37,50,67,86,107};
    static const uint16_t freq[4]={161,204,242,322};
    static const uint8_t route[4]={16,0,0,16};
    const unsigned frames=48000u*3u;
    unsigned i,j,ticks=0; uint8_t status; int16_t pcm[2];
    if(argc!=2) return 2;
    out=fopen(argv[1],"wb"); if(!out) return 2;
    CHECK(doc_scan_init(&d,48000)==0);
    memset(d.ram,128,256); for(i=0;i<256;i++) d.ram[256+i]=sine[i&31u];
    W(0xe1,62);W(0x1f,249);W(0xbf,8);CHECK(doc_scan_glu_write(&d,0,5)==0);
    for(i=0;i<4;i++){W(i,(uint8_t)freq[i]);W(32+i,(uint8_t)(freq[i]>>8));W(0x80+i,1);W(0x40+i,135);}
    fwrite("RIFF",1,4,out);put32(36+frames*4);fwrite("WAVEfmt ",1,8,out);put32(16);put16(1);put16(2);put32(48000);put32(192000);put16(4);put16(16);fwrite("data",1,4,out);put32(frames*4);
    for(i=0;i<frames;i++) {
        CHECK(doc_scan_render(&d,pcm,1)==0);put16((uint16_t)pcm[0]);put16((uint16_t)pcm[1]);
        while(doc_scan_irq(&d)) {
            CHECK(doc_scan_read(&d,NPU_REG,0xe0,&status)==0 && status==62);++ticks;
            for(j=0;j<4;j++) {
                if(ticks==13+24*j) {W(0xa0+j,route[j]);printf("tick %u: note %u on at PCM frame %u\n",ticks,j+1,i+1);}
                if(ticks==31+24*j) {W(0x40+j,0);printf("tick %u: note %u off at PCM frame %u\n",ticks,j+1,i+1);}
            }
        }
    }
    CHECK(!bad && !ferror(out) && ticks==149);
    if(fclose(out)) {remove(argv[1]);return 1;}
    printf("%u frames, %u native timer interrupts\n",frames,ticks);return 0;
fail:
    fclose(out);remove(argv[1]);return 1;
}
