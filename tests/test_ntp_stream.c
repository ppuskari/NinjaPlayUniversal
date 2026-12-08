#include "ntp_render.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define C(x) do{if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);return EXIT_FAILURE;}}while(0)
static ntp_song song;static ntp_seq seq;static doc_scan doc;static npu_bus bus;
static uint8_t file[9+2+14+1+256+1024];
static int16_t pcm[2048];
static int prepare(unsigned type){
    static const uint8_t header[]={'n','f','c','!',1,1,1,1,1,1,2,8,0,4,0,0,1,0,126,0,0,48,0,0,0,0};
    unsigned i;memset(file,0,sizeof(file));memcpy(file,header,sizeof(header));file[11]=(uint8_t)type;
    file[26]=25;file[27]=1;
    for(i=0;i<1016;i++)file[282+i]=(uint8_t)(1+i%254);
    if(type==9)for(i=1016;i<1024;i++)file[282+i]=128;
    return ntp_load(&song,file,sizeof(file))!=NTP_OK||doc_scan_init(&doc,48000)||npu_bus_init(&bus,&doc,doc_scan_read,doc_scan_write,NULL)||ntp_seq_start(&seq,&song,&bus,180,0);
}
static int render(unsigned frames){size_t n;while(frames&&seq.playing){unsigned cap=frames>1024?1024:frames;if(ntp_render_frames(&seq,&doc,pcm,cap,&n)||!n)return -1;frames-=(unsigned)n;}return 0;}
int main(void){unsigned i;
    C(prepare(8)==0);C(render(1000)==0&&seq.track[0].stream_active&&seq.stream_bytes==512);
    C(doc.voice[0].volume==0&&doc.voice[1].volume==135&&doc.voice[1].page==2&&doc.voice[1].size==9);
    C(!memcmp(doc.ram+512,file+282,512));C(render(5000)==0&&seq.stream_irqs>0);
    C(render(48000)==0&&!seq.track[0].stream_active&&(doc.voice[0].control&1)&&(doc.voice[1].control&1));
    C(prepare(9)==0);C(render(1000)==0);
    for(i=0;i<512;i++)C(doc.ram[512+i]==file[282+(i<382?i:256+(i-256)%126)]);
    C(render(48000)==0&&seq.track[0].stream_active&&seq.stream_irqs>10&&seq.stream_bytes>512);
    /* Offset 9xx uses 256-byte units and 900 retains the previous value. */
    C(prepare(8)==0);file[28]=9;file[29]=2;file[30]=25;file[32]=9;
    C(render(1000)==0&&seq.track[0].sample_offset==512&&doc.ram[512]==file[794]);
    C(render(6000)==0&&seq.track[0].sample_offset==512);
    /* odd stream page, invalid loop and zero within loop rejected. */
    C(prepare(9)==0);file[10]=3;C(ntp_load(&song,file,sizeof(file))==NTP_OK&&ntp_seq_start(&seq,&song,&bus,180,doc.slots)==-1);
    file[10]=2;file[18]=0;C(ntp_load(&song,file,sizeof(file))==NTP_OK&&ntp_seq_start(&seq,&song,&bus,180,doc.slots)==-1);
    return EXIT_SUCCESS;
}
