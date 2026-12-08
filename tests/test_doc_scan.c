#include "doc_scan.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define C(x) do {if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);return EXIT_FAILURE;}}while(0)
#define W(a,v) C(doc_scan_write(&d,NPU_REG,(a),(v))==0)
#define R(a,v) C(doc_scan_read(&d,NPU_REG,(a),&x)==0 && x==(v))
static doc_scan d;
int main(void)
{
    uint8_t x; unsigned i, ticks=0; uint64_t first=0,last=0; int16_t pcm[2];
    C(doc_scan_init(&d,48000)==0);
    W(0xe1,0x3e); memset(d.ram,128,256); W(0x1f,249); W(0xbf,8);
    for(i=0;i<28636360u/32u*10u;i++) {
        doc_scan_step(&d,1);
        if(doc_scan_irq(&d)) {if(!ticks) first=d.slots;last=d.slots;ticks++;R(0xe0,62);C(!doc_scan_irq(&d));R(0xe0,190);}
    }
    C(ticks==499); C(last-first==(uint64_t)(ticks-1)*527u*34u);
    printf("timer: %u IRQs in 10s, period %llu slots (%.6f Hz)\n",ticks,(unsigned long long)((last-first)/(ticks-1)),28636360.0/(32.0*527*34));
    /* Two simultaneous pending IRQs, one per oscillator; duplicate suppressed. */
    C(doc_scan_init(&d,48000)==0);W(0xe1,2);memset(d.ram,128,256);
    W(0,255);W(32,255);W(1,255);W(33,255);W(0xa0,8);W(0xa1,8);
    doc_scan_step(&d,100);C(d.irq_count==2);R(0xe0,0);R(0xe0,2);R(0xe0,130);
    /* Control change clears pending, same value doesn't. */
    doc_scan_step(&d,100);C(d.irq_count==2);W(0xa0,8);C(d.irq_count==2);W(0xa0,9);C(d.irq_count==1);R(0xe0,2);
    /* One-shot end starts halted swap partner. Partner zero terminator returns to first. */
    C(doc_scan_init(&d,48000)==0);W(0xe1,2);memset(d.ram,200,256);memset(d.ram+256,150,256);d.ram[384]=0;
    W(0,0);W(32,128);W(1,0);W(33,128);W(0x81,1);W(0xa1,0x1f);W(0xa0,0x0a);
    doc_scan_step(&d,13);C(d.voice[0].control&1);C(!(d.voice[1].control&1));R(0xe0,0);
    doc_scan_step(&d,9);C(d.voice[1].control&1);C(!(d.voice[0].control&1));R(0xe0,2);
    /* One-shot zero terminator does not swap. */
    d.ram[0]=0;doc_scan_step(&d,4);C((d.voice[0].control&1)&&(d.voice[1].control&1));R(0xe0,0);
    /* Paired SYNC start only; GSplus-compatible behavior, not analog AM. */
    W(0xa1,5);W(0xa0,5);W(0xa0,4);C(!(d.voice[1].control&1));
    /* Latch and auto-increment across FFFF, plus low-byte-only address writes. */
    C(doc_scan_init(&d,48000)==0);C(doc_scan_glu_write(&d,0,0x68)==0);C(doc_scan_glu_write(&d,3,255)==0);C(doc_scan_glu_write(&d,2,255)==0);
    C(doc_scan_glu_write(&d,1,42)==0 && d.ram[65535]==42 && d.glu_address==0);
    C(doc_scan_glu_write(&d,1,43)==0 && d.ram[0]==43);
    C(doc_scan_glu_write(&d,3,255)==0);C(doc_scan_glu_write(&d,2,255)==0);
    C(doc_scan_glu_read(&d,1,&x)==0 && x==0);C(doc_scan_glu_read(&d,1,&x)==0 && x==42);C(doc_scan_glu_read(&d,1,&x)==0 && x==43);
    /* Read E0 acknowledges at fetch, CPU receives previous latch. */
    C(doc_scan_init(&d,48000)==0);memset(d.ram,128,256);W(0,255);W(32,255);W(0xa0,10);doc_scan_step(&d,10);C(doc_scan_irq(&d));
    C(doc_scan_glu_write(&d,2,0xe0)==0);C(doc_scan_glu_read(&d,1,&x)==0 && x==0 && !doc_scan_irq(&d));C(doc_scan_glu_read(&d,1,&x)==0 && x==0);C(doc_scan_glu_read(&d,1,&x)==0 && x==128);
    /* Integer slot rate independent of PCM block size. */
    C(doc_scan_init(&d,48000)==0);for(i=0;i<48000;i++) C(doc_scan_render(&d,pcm,1)==0);
    C(d.slots==28636360u/32u && d.frame_remainder==((uint64_t)28636360u*48000u)%(32u*48000u));
    return EXIT_SUCCESS;
}
