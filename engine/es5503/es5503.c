#include "es5503.h"
#include <string.h>

#define PHASE_BITS 14u
static unsigned size_bits(const es5503_voice *v) { return 8u + ((v->size >> 3) & 7u); }
static void recalc(es5503 *d, es5503_voice *v)
{
    /* DOC scan clock = crystal/32; one update per enabled+2 scan slots.
     * Sample address shift = 17 - log2(table bytes) + resolution.
     * Convert to Q14 byte phase per output frame using integer arithmetic. */
    int shift=(int)PHASE_BITS-17+(int)size_bits(v)-(int)(v->size&7u);
    uint64_t n=(uint64_t)v->frequency*d->clock_hz;
    uint64_t den=(uint64_t)32*(d->enabled+2u)*d->rate;
    if(shift>=0) n<<=(unsigned)shift; else den<<=(unsigned)(-shift);
    v->step=n/den;
}
int es5503_init(es5503 *d, uint32_t rate)
{
    unsigned i;
    if(!d || rate<8000 || rate>192000) return -1;
    memset(d,0,sizeof(*d)); d->clock_hz=ES5503_CLOCK_HZ; d->rate=rate;
    d->enabled=1; d->master=8;
    for(i=0;i<32;i++) d->voice[i].control=1;
    return 0;
}
void es5503_master(es5503 *d, uint8_t volume) { if(d) d->master=volume&15u; }
int es5503_write(void *ctx,npu_space space,uint16_t addr,uint8_t value)
{
    es5503 *d=ctx; es5503_voice *v; unsigned i;
    if(!d || !d->rate) return -1;
    if(space==NPU_WAVE) { d->ram[addr]=value; return 0; }
    if(space!=NPU_REG || addr>255) return -1;
    if(addr==0xe1) {
        d->enabled=(uint8_t)(1+((value&0x3e)>>1));
        for(i=0;i<32;i++) {
            if(i>=d->enabled) d->voice[i].control|=1;
            recalc(d,&d->voice[i]);
        }
        return 0;
    }
    if(addr>=0xe0) return 0;
    v=&d->voice[addr&31u];
    switch(addr>>5) {
    case 0: v->frequency=(uint16_t)((v->frequency&0xff00u)|value); break;
    case 1: v->frequency=(uint16_t)((v->frequency&255u)|((unsigned)value<<8)); break;
    case 2: v->volume=value; return 0;
    case 3: return 0; /* read-only sample latch */
    case 4: v->page=value; return 0;
    case 5:
        if((value&1u) && (v->control&6u)) v->phase=0;
        v->control=(uint8_t)(value|((addr&31u)>=d->enabled)); return 0;
    case 6: v->size=value; break;
    default: return -1;
    }
    recalc(d,v); return 0;
}
int es5503_read(void *ctx,npu_space space,uint16_t addr,uint8_t *value)
{
    es5503 *d=ctx; es5503_voice *v;
    if(!d || !d->rate || !value) return -1;
    if(space==NPU_WAVE) { *value=d->ram[addr]; return 0; }
    if(space!=NPU_REG || addr>255) return -1;
    v=&d->voice[addr&31u];
    switch(addr>>5) {
    case 0: *value=(uint8_t)v->frequency; break;
    case 1: *value=(uint8_t)(v->frequency>>8); break;
    case 2: *value=v->volume; break;
    case 3: *value=v->last; break;
    case 4: *value=v->page; break;
    case 5: *value=v->control; break;
    case 6: *value=v->size; break;
    default: *value=addr==0xe0?0xff:addr==0xe1?(uint8_t)((d->enabled-1)<<1):addr==0xe2?0x80:0; break;
    }
    return 0;
}
static int16_t clip(int32_t v) { return (int16_t)(v>32767?32767:v< -32768?-32768:v); }
int es5503_render(es5503 *d,int16_t *pcm,size_t frames)
{
    unsigned i; size_t f;
    if(!d || !d->rate || (!pcm && frames) || frames>SIZE_MAX/2) return -1;
    for(i=0;i<d->enabled;i++) if(!(d->voice[i].control&1u) && (d->voice[i].control&4u)) return -1;
    for(f=0;f<frames;f++) {
        int32_t mix[2]={0,0};
        for(i=0;i<d->enabled;i++) {
            es5503_voice *v=&d->voice[i]; uint32_t size,limit,base; uint64_t next; int32_t a;
            if((v->control&1u) || !v->step) continue;
            size=UINT32_C(1)<<size_bits(v); limit=size<<PHASE_BITS;
            base=((uint32_t)v->page<<8)&~(size-1u);
            v->phase&=limit-1u;
            v->last=d->ram[base+(v->phase>>PHASE_BITS)];
            if(!v->last) { v->phase=0; v->control|=1; continue; }
            a=((int32_t)v->last-128)*v->volume*d->master;
            /* Defined floor division, including negative samples. */
            a=a>=0?a/16:-((-a+15)/16);
            mix[(v->control>>4)&1u]+=a;
            next=v->phase+v->step;
            if(next>=limit) {
                v->phase=0;
                if(v->control&2u) v->control|=1;
            } else v->phase=(uint32_t)next;
        }
        pcm[2*f]=clip(mix[0]); pcm[2*f+1]=clip(mix[1]);
    }
    return 0;
}
