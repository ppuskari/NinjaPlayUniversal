#include "a2p_pcm.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define C(x) do{if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);return EXIT_FAILURE;}}while(0)
static npu_a2p_pcm player;
static ntp_song song;static doc_scan doc;static ntp_seq seq;static npu_bus bus;
static int16_t ref[1024];
static uint8_t reply[NPU_PCM_MAX_REPLY],req[16];
static uint8_t image[9+1+7+1+256+256]={'n','f','c','!',0,1,1,1,1,1,5,0,1,48,0,0,0,0,25,1,15,3};
static size_t request(unsigned op,uint32_t x){
    memcpy(req,"A2P1",4);req[4]=(uint8_t)op;req[5]=req[6]=req[7]=0;
    req[8]=(uint8_t)(op==NPU_PCM_CLOSE?0:4);req[9]=req[10]=req[11]=0;
    req[12]=(uint8_t)x;req[13]=(uint8_t)(x>>8);req[14]=(uint8_t)(x>>16);req[15]=(uint8_t)(x>>24);
    return op==NPU_PCM_CLOSE?12:16;
}
static int call(unsigned op,uint32_t x,size_t *written){
    size_t n=request(op,x);return npu_a2p_pcm_request(&player,req,n,reply,sizeof(reply),written);
}
int main(void){
    unsigned i,j;size_t n,got,count;uint64_t frames=0;int heard=0;
    /* 3 ticks per row, cut on row 1 and stop on row 2. */
    image[24]=12;image[25]=0;image[28]=15;image[29]=0;
    for(i=0;i<256;i++)image[18+256+i]=(uint8_t)(i&16?200:56);
    C(npu_a2p_pcm_init(&player,image,sizeof(image))==0);
    C(call(NPU_PCM_PULL,512,&n)==-1);
    C(call(NPU_PCM_OPEN,48000,&n)==-1);
    C(call(NPU_PCM_OPEN,NPU_PCM_RATE,&n)==0&&n==20&&reply[4]==0x90);
    C(call(NPU_PCM_OPEN,NPU_PCM_RATE,&n)==-1);
    C(call(NPU_PCM_PULL,513,&n)==-1&&player.frames==0);
    request(NPU_PCM_PULL,512);
    C(npu_a2p_pcm_request(&player,req,16,reply,100,&n)==-1&&player.frames==0);
    req[5]=1;C(npu_a2p_pcm_request(&player,req,16,reply,sizeof(reply),&n)==-1);req[5]=0;
    C(ntp_load(&song,image,sizeof(image))==NTP_OK&&doc_scan_init(&doc,NPU_PCM_RATE)==0&&doc_scan_glu_write(&doc,0,5)==0);
    C(npu_bus_init(&bus,&doc,doc_scan_read,doc_scan_write,NULL)==0&&ntp_seq_start(&seq,&song,&bus,180,0)==0);
    /* Vary credits and check exact PCM equality with independent renderer. */
    for(j=0;j<200;j++){
        count=j%2?512:127;
        C(call(NPU_PCM_PULL,(uint32_t)count,&n)==0&&reply[4]==0x91);
        C(ntp_render_frames(&seq,&doc,ref,count,&got)==0&&n==12+got*4);
        for(i=0;i<got*2;i++){
            uint16_t x=(uint16_t)ref[i];
            C(reply[12+2*i]==(uint8_t)x&&reply[13+2*i]==(uint8_t)(x>>8));
            if(x)heard=1;
        }
        frames+=got;if(!got)break;
    }
    C(j<200&&heard&&frames>0&&player.frames==frames&&!player.seq.playing);
    C(call(NPU_PCM_PULL,512,&n)==0&&n==12);
    C(call(NPU_PCM_CLOSE,0,&n)==0&&n==12&&!player.open);
    C(call(NPU_PCM_OPEN,NPU_PCM_RATE,&n)==0&&player.frames==0&&player.doc.slots==0);
    C(call(NPU_PCM_PULL,512,&n)==0&&player.frames==512);
    C(call(NPU_PCM_CLOSE,0,&n)==0&&!player.seq.playing);
    printf("M4 PCM: %llu frames equal to independent 44100 Hz render; state %lu bytes\n",
           (unsigned long long)frames,(unsigned long)sizeof(player));
    return EXIT_SUCCESS;
}
