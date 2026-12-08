#include "doc_scan.h"
#include <string.h>
static unsigned mode(const doc_scan_voice *v) { return (v->control>>1)&3u; }
static void ack(doc_scan *d,unsigned n)
{
    unsigned i;
    for(i=0;i<d->irq_count;i++) if(d->irq_queue[i]==n) {
        if(i==0) d->idle_status=(uint8_t)(0x80u|(n<<1));
        --d->irq_count;
        memmove(d->irq_queue+i,d->irq_queue+i+1,d->irq_count-i);
        return;
    }
}
static void raise_irq(doc_scan *d,unsigned n)
{
    unsigned i;
    for(i=0;i<d->irq_count;i++) if(d->irq_queue[i]==n) return;
    if(d->irq_count<32) d->irq_queue[d->irq_count++]=(uint8_t)n;
}
static void start(doc_scan *d,unsigned n)
{
    doc_scan_voice *v=&d->voice[n];
    if(n>=d->enabled) {v->control|=1;return;}
    v->control&=(uint8_t)~1u;
    v->valid=0;
    /* GSplus-compatible paired SYNC start; physical sync/AM unverified. */
    if(mode(v)==2 && !(n&1u) && n+1u<d->enabled && (d->voice[n+1].control&7u)==5u)
        start(d,n+1);
}
static void end(doc_scan *d,unsigned n,int wrap)
{
    doc_scan_voice *v=&d->voice[n],*p=&d->voice[n^1u];
    unsigned m=mode(v);
    v->accumulator=0;
    if(v->control&8u) raise_irq(d,n);
    if(m==0 && wrap) return;
    v->control|=1; v->valid=0;
    if((m==3 || mode(p)==3) && !(m==1 && !wrap) && (p->control&1u) && (n^1u)<d->enabled) {
        p->accumulator=0; start(d,n^1u);
    }
}
int doc_scan_init(doc_scan *d,uint32_t rate)
{
    unsigned i;
    if(!d || rate<8000 || rate>192000) return -1;
    memset(d,0,sizeof(*d)); d->rate=rate; d->enabled=1; d->master=8; d->idle_status=255;
    for(i=0;i<32;i++) d->voice[i].control=1;
    return 0;
}
int doc_scan_irq(const doc_scan *d) {return d && d->irq_count!=0;}
int doc_scan_write(void *ctx,npu_space space,uint16_t a,uint8_t x)
{
    doc_scan *d=ctx; doc_scan_voice *v; unsigned n,i; uint8_t old;
    if(!d || !d->rate) return -1;
    if(space==NPU_WAVE) {d->ram[a]=x;return 0;}
    if(space!=NPU_REG || a>255) return -1;
    if(a==0xe1) {
        d->enabled=(uint8_t)(1+((x&62u)>>1));
        if(d->slot>=d->enabled+2u) d->slot=0;
        for(i=d->enabled;i<32;i++) {v=&d->voice[i]; if(mode(v)) v->accumulator=0; v->control|=1; v->valid=0; ack(d,i);}
        return 0;
    }
    if(a>=0xe0) return 0;
    n=a&31u; v=&d->voice[n];
    switch(a>>5) {
    case 0: v->frequency=(uint16_t)((v->frequency&0xff00u)|x);break;
    case 1: v->frequency=(uint16_t)((v->frequency&255u)|((unsigned)x<<8));break;
    case 2: v->volume=x;break;
    case 3: break;
    case 4: v->page=x;break;
    case 5:
        old=v->control;
        if(n>=d->enabled) x|=1;
        if(old==x) break;
        ack(d,n); v->control=x;
        if(x&1u) {if(old&6u) v->accumulator=0;v->valid=0;}
        else if(old&1u) start(d,n);
        break;
    case 6: v->size=x;break;
    default: return -1;
    }
    return 0;
}
int doc_scan_read(void *ctx,npu_space space,uint16_t a,uint8_t *x)
{
    doc_scan *d=ctx; doc_scan_voice *v;
    if(!d || !d->rate || !x) return -1;
    if(space==NPU_WAVE) {*x=d->ram[a];return 0;}
    if(space!=NPU_REG || a>255) return -1;
    v=&d->voice[a&31u];
    switch(a>>5) {
    case 0:*x=(uint8_t)v->frequency;break;
    case 1:*x=(uint8_t)(v->frequency>>8);break;
    case 2:*x=v->volume;break;
    case 3:*x=v->last;break;
    case 4:*x=v->page;break;
    case 5:*x=v->control;break;
    case 6:*x=v->size;break;
    default:
        if(a==0xe0) {if(d->irq_count) {*x=(uint8_t)(d->irq_queue[0]<<1);ack(d,d->irq_queue[0]);} else *x=d->idle_status;}
        else *x=a==0xe1?(uint8_t)((d->enabled-1u)<<1):a==0xe2?0x80:0;
        break;
    }
    return 0;
}
void doc_scan_step(doc_scan *d,uint32_t slots)
{
    if(!d || !d->rate) return;
    while(slots--) {
        unsigned n=d->slot;
        if(n<d->enabled) {
            doc_scan_voice *v=&d->voice[n];
            if(!(v->control&1u)) {
                unsigned bits=8u+((v->size>>3)&7u), res=v->size&7u;
                uint32_t bytes=UINT32_C(1)<<bits, limit=UINT32_C(1)<<(17u+res);
                uint32_t base=((uint32_t)v->page<<8)&~(bytes-1u);
                v->accumulator&=limit-1u;
                v->last=d->ram[base+(v->accumulator>>(17u+res-bits))];
                v->valid=v->last!=0;
                if(!v->last) end(d,n,0);
                else {v->accumulator+=v->frequency;if(v->accumulator>=limit) end(d,n,1);}
            }
        }
        if(++d->slot==d->enabled+2u) d->slot=0;
        ++d->slots;
    }
}
static int16_t clip(int32_t x){return (int16_t)(x>32767?32767:x< -32768?-32768:x);}
int doc_scan_render(doc_scan *d,int16_t *pcm,size_t frames)
{
    size_t f; unsigned i; uint32_t denom;
    if(!d || !d->rate || (!pcm && frames) || frames>SIZE_MAX/2) return -1;
    denom=32u*d->rate;
    for(f=0;f<frames;f++) {
        int32_t mix[2]={0,0}; uint32_t n=d->frame_remainder+ES5503_CLOCK_HZ;
        doc_scan_step(d,n/denom); d->frame_remainder=n%denom;
        for(i=0;i<d->enabled;i++) {
            doc_scan_voice *v=&d->voice[i];
            if(!(v->control&1u) && v->valid) {
                int32_t a=((int32_t)v->last-128)*v->volume*d->master;
                mix[(v->control>>4)&1u]+=a>=0?a/16:-((-a+15)/16);
            }
        }
        pcm[2*f]=clip(mix[0]);pcm[2*f+1]=clip(mix[1]);
    }
    return 0;
}
int doc_scan_glu_write(doc_scan *d,unsigned port,uint8_t x)
{
    if(!d || !d->rate || port>3) return -1;
    switch(port) {
    case 0:d->glu_control=x;d->master=x&15u;break;
    case 1:if(doc_scan_write(d,(d->glu_control&64u)?NPU_WAVE:NPU_REG,(d->glu_control&64u)?d->glu_address:d->glu_address&255u,x)) return -1;
        if(d->glu_control&32u) ++d->glu_address;
        break;
    case 2:d->glu_address=(uint16_t)((d->glu_address&0xff00u)|x);break;
    case 3:d->glu_address=(uint16_t)((d->glu_address&255u)|((unsigned)x<<8));break;
    }
    return 0;
}
int doc_scan_glu_read(doc_scan *d,unsigned port,uint8_t *x)
{
    uint8_t next;
    if(!d || !d->rate || !x || port>3) return -1;
    switch(port) {
    case 0:*x=d->glu_control;break;
    case 1:if(doc_scan_read(d,(d->glu_control&64u)?NPU_WAVE:NPU_REG,(d->glu_control&64u)?d->glu_address:d->glu_address&255u,&next)) return -1;
        *x=d->glu_latch;d->glu_latch=next;if(d->glu_control&32u) ++d->glu_address;break;
    case 2:*x=(uint8_t)d->glu_address;break;
    case 3:*x=(uint8_t)(d->glu_address>>8);break;
    }
    return 0;
}
