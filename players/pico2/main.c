/* M4A: real RP2350 benchmark of the proposed pull producer.
 * UART diagnostics only. The ECM transport is deliberately not enabled yet. */
#include "pico/stdlib.h"
#include "a2p_pcm.h"
#include <stdio.h>
#include <string.h>
extern const uint8_t npu_song_image[];
extern const size_t npu_song_image_size;
static npu_a2p_pcm player;
static uint8_t request[16],reply[NPU_PCM_MAX_REPLY];
static int rpc(unsigned op,uint32_t n,size_t *written){
    unsigned i;memcpy(request,"A2P1",4);request[4]=(uint8_t)op;
    request[5]=request[6]=request[7]=0;request[8]=op==NPU_PCM_CLOSE?0:4;
    request[9]=request[10]=request[11]=0;
    for(i=0;i<4;i++)request[12+i]=(uint8_t)(n>>(8*i));
    return npu_a2p_pcm_request(&player,request,op==NPU_PCM_CLOSE?12:16,reply,sizeof(reply),written);
}
int main(void){
    size_t n;uint64_t begin,elapsed,max_us=0,compute_us=0;uint32_t blocks=0,hash=2166136261u;
    stdio_init_all();sleep_ms(1000);
    printf("NPU M4A: flash song %lu bytes, static player %lu bytes\n",(unsigned long)npu_song_image_size,(unsigned long)sizeof(player));
    if(npu_a2p_pcm_init(&player,npu_song_image,npu_song_image_size)||rpc(NPU_PCM_OPEN,NPU_PCM_RATE,&n)){
        puts("NTP rejected");return 1;
    }
    begin=time_us_64();
    while(player.frames<UINT64_C(30)*NPU_PCM_RATE){
        uint64_t t=time_us_64();uint64_t remain=UINT64_C(30)*NPU_PCM_RATE-player.frames;
        unsigned credit=remain>NPU_PCM_MAX_FRAMES?NPU_PCM_MAX_FRAMES:(unsigned)remain;
        if(rpc(NPU_PCM_PULL,credit,&n)){puts("render error");return 1;}
        elapsed=time_us_64()-t;compute_us+=elapsed;if(elapsed>max_us)max_us=elapsed;
        if(n==12)break;
        for(size_t i=12;i<n;i++)hash=(hash^reply[i])*16777619u;
        blocks++;
    }
    elapsed=time_us_64()-begin;
    printf("frames=%llu ticks=%llu refill=%llu blocks=%lu pcm_fnv1a=%08lx\n",
           (unsigned long long)player.frames,(unsigned long long)player.seq.ticks,
           (unsigned long long)player.seq.stream_irqs,(unsigned long)blocks,(unsigned long)hash);
    printf("elapsed_us=%llu render_us=%llu max_block_us=%llu (512 frames budget 11610 us)\n",
           (unsigned long long)elapsed,(unsigned long long)compute_us,(unsigned long long)max_us);
    if(rpc(NPU_PCM_CLOSE,0,&n))return 1;
    puts("M4A DONE (benchmark only; no USB audio transmitted)");
    for(;;)sleep_ms(1000);
}
