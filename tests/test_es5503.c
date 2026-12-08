#include "es5503.h"
#include <stdlib.h>
#include <string.h>
#define C(x) do {if(!(x)) {fprintf(stderr,"line %d: %s\n",__LINE__,#x);return EXIT_FAILURE;}} while(0)
#define W(a,v) C(es5503_write(&d,NPU_REG,(a),(v))==0)
static es5503 d;
static int16_t samples[4096];
int main(void)
{
    uint8_t value; uint64_t old; unsigned i; npu_bus b;
    C(es5503_init(&d,48000)==0); C(npu_bus_init(&b,&d,es5503_read,es5503_write,NULL)==0);
    C(es5503_render(&d,samples,8)==0); for(i=0;i<16;i++) C(samples[i]==0);
    C(npu_bus_write(&b,0,NPU_WAVE,65535,99)==0); C(npu_bus_read(&b,0,NPU_WAVE,65535,&value)==0 && value==99);
    W(0xe1,0x3e); W(0,161); W(0x40,135); W(0x80,1); W(0xc0,0);
    C(d.enabled==32 && d.voice[0].step>0); old=d.voice[0].step;
    W(0xe1,0); C(d.voice[0].step>old); W(0xe1,0x3e); C(d.voice[0].step==old);
    memset(d.ram+256,200,256); W(0xa0,0x10); es5503_master(&d,5);
    C(es5503_render(&d,samples,2048)==0); for(i=0;i<2048;i++) C(samples[2*i]==0 && samples[2*i+1]==3037);
    W(0x40,0); C(es5503_render(&d,samples,32)==0); for(i=0;i<64;i++) C(samples[i]==0);
    W(0xa0,3); W(0x40,135); W(0xa0,2); C(es5503_render(&d,samples,2048)==0); C(d.voice[0].control&1);
    W(0xa0,3); d.ram[256]=0; W(0xa0,2); C(es5503_render(&d,samples,1)==0 && samples[0]==0 && samples[1]==0 && (d.voice[0].control&1));
    W(0xa0,6); C(es5503_render(&d,samples,1)==-1); W(0xa0,1);
    /* All eight table sizes align down to their power-of-two boundary. */
    for(i=0;i<8;i++) {
        unsigned size=256u<<i, base=0xff00u&~(size-1u);
        d.ram[base]=200; W(0x80,255); W(0xc0,i<<3); W(0xa0,3); W(0xa0,2);
        C(es5503_render(&d,samples,1)==0 && samples[0]==3037); W(0xa0,3);
    }
    /* Mix clips instead of wrapping. */
    memset(d.ram,255,sizeof(d.ram)); es5503_master(&d,15);
    for(i=0;i<32;i++){W(i,1);W(0x20+i,0);W(0x40+i,255);W(0x80+i,0);W(0xc0+i,0);W(0xa0+i,0);}
    C(es5503_render(&d,samples,1)==0 && samples[0]==32767 && samples[1]==0);
    /* Extreme legal rate/frequency/size must not truncate the phase step. */
    C(es5503_init(&d,8000)==0); W(0,255); W(0x20,255); W(0xc0,56);
    C(d.voice[0].step>UINT32_MAX);
    d.ram[0]=200; W(0x40,135); W(0xa0,2);
    C(es5503_render(&d,samples,1)==0 && (d.voice[0].control&1));
    return EXIT_SUCCESS;
}
