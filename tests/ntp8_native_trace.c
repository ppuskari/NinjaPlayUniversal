/* Run portable native sequencer against an abstract bus, one timer tick per call. */
#include "ntp_seq.h"
#include <stdio.h>
#include <stdlib.h>
static int rd(void *c,npu_space s,uint16_t a,uint8_t *v){
    (void)c;if(s!=NPU_REG||a!=224)return -1;*v=62;return 0;
}
static int wr(void *c,npu_space s,uint16_t a,uint8_t v){
    (void)c;if(s==NPU_REG)printf("%u %u\n",(unsigned)a,(unsigned)v);return 0;
}
int main(int argc,char **argv){
    static unsigned char image[1048576];static ntp_song song;static ntp_seq seq;static npu_bus bus;
    FILE *f;size_t n;unsigned i;
    if(argc!=2||!(f=fopen(argv[1],"rb")))return 1;
    n=fread(image,1,sizeof image,f);fclose(f);
    if(ntp_load(&song,image,n)||npu_bus_init(&bus,NULL,rd,wr,NULL)||ntp_seq_start(&seq,&song,&bus,180,0))return 2;
    for(i=1;i<30000&&seq.playing;i++)if(ntp_seq_irq(&seq,i))return 3;
    fprintf(stderr,"%u\n",(unsigned)seq.ticks);
    return seq.playing?4:0;
}
