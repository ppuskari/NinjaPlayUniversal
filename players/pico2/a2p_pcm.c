#include "a2p_pcm.h"
#include <string.h>
static uint32_t get32(const uint8_t *p){
    return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static void put32(uint8_t *p,uint32_t x){
    p[0]=(uint8_t)x;p[1]=(uint8_t)(x>>8);p[2]=(uint8_t)(x>>16);p[3]=(uint8_t)(x>>24);
}
static void header(uint8_t *p,unsigned op,uint32_t len){
    memcpy(p,"A2P1",4);p[4]=(uint8_t)(op|0x80u);p[5]=p[6]=p[7]=0;put32(p+8,len);
}
int npu_a2p_pcm_init(npu_a2p_pcm *p,const uint8_t *image,size_t length){
    if(!p||!image||!length)return -1;
    memset(p,0,sizeof(*p));p->image=image;p->image_size=length;
    return ntp_load(&p->song,image,length)==NTP_OK?0:-1;
}
int npu_a2p_pcm_close(npu_a2p_pcm *p){
    int rc=0;if(!p)return -1;
    if(p->open&&p->seq.playing)rc=ntp_seq_stop(&p->seq,p->doc.slots);
    p->open=0;return rc;
}
int npu_a2p_pcm_request(npu_a2p_pcm *p,const uint8_t *req,size_t len,
                        uint8_t *reply,size_t cap,size_t *written){
    uint32_t n;unsigned op;size_t i,frames;
    if(!written)return -1;
    *written=0;
    if(!p||!p->image||!req||!reply||len<NPU_PCM_HEADER||cap<NPU_PCM_HEADER)return -1;
    if(memcmp(req,"A2P1",4)||req[5]||req[6]||req[7])return -1;
    op=req[4];n=get32(req+8);
    if(n!=len-NPU_PCM_HEADER)return -1;
    switch(op){
    case NPU_PCM_OPEN:
        if(n!=4||get32(req+12)!=NPU_PCM_RATE||cap<20||p->open)return -1;
        if(doc_scan_init(&p->doc,NPU_PCM_RATE)||doc_scan_glu_write(&p->doc,0,5)||
           npu_bus_init(&p->bus,&p->doc,doc_scan_read,doc_scan_write,NULL)||
           ntp_seq_start(&p->seq,&p->song,&p->bus,180,0))return -1;
        p->frames=0;p->open=1;
        header(reply,op,8);put32(reply+12,NPU_PCM_RATE);put32(reply+16,NPU_PCM_MAX_FRAMES);
        *written=20;return 0;
    case NPU_PCM_PULL:
        if(!p->open||n!=4)return -1;
        n=get32(req+12);
        if(!n||n>NPU_PCM_MAX_FRAMES||cap<NPU_PCM_HEADER+4u*n)return -1;
        if(ntp_render_frames(&p->seq,&p->doc,p->work,n,&frames)){
            npu_a2p_pcm_close(p);return -1;
        }
        header(reply,op,(uint32_t)(frames*4u));
        for(i=0;i<frames*2u;i++){
            uint16_t x=(uint16_t)p->work[i];reply[12+2*i]=(uint8_t)x;reply[13+2*i]=(uint8_t)(x>>8);
        }
        p->frames+=frames;*written=NPU_PCM_HEADER+frames*4u;return 0;
    case NPU_PCM_CLOSE:
        if(n||!p->open||npu_a2p_pcm_close(p))return -1;
        header(reply,op,0);*written=NPU_PCM_HEADER;return 0;
    default:return -1;
    }
}
