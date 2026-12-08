#include "ntp_seq.h"
#include "doc_scan.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define C(x) do {if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);return EXIT_FAILURE;}}while(0)
static ntp_song song;static ntp_seq seq;static doc_scan doc;static npu_bus bus;
/* v0: one paired track, ideal loop, one pattern, sample starts at page 0. */
static uint8_t data[9+1+7+1+256+256]={'n','f','c','!',0,1,1,1,1,1,5,0,1,48,0,0,0,0,25,1,15,3};
static int tick(void){unsigned n=0;while(!doc_scan_irq(&doc)&&n++<100000)doc_scan_step(&doc,1);return doc_scan_irq(&doc)?ntp_seq_irq(&seq,doc.slots):-1;}
int main(void){unsigned i; uint8_t v;
    memset(data+sizeof(data)-256,200,256);data[18+4+2]=12;data[18+4+3]=0;data[18+8]=37;data[18+8+2]=12;data[18+8+3]=48;data[18+12+2]=15;data[18+12+3]=0;
    C(ntp_load(&song,data,sizeof(data))==NTP_OK);C(doc_scan_init(&doc,48000)==0);C(npu_bus_init(&bus,&doc,doc_scan_read,doc_scan_write,NULL)==0);
    C(ntp_seq_start(&seq,&song,&bus,180,0)==0&&seq.timer_page==1&&doc.ram[0]==200&&doc.ram[256]==128);
    C(tick()==0&&seq.rows==1&&seq.speed==3&&doc.voice[0].frequency==161&&doc.voice[0].volume==135&&doc.voice[0].control==16&&doc.voice[1].control&1);
    C(tick()==0&&tick()==0&&seq.rows==1);C(tick()==0&&seq.rows==2&&doc.voice[0].volume==0);
    C(tick()==0&&tick()==0&&tick()==0&&seq.rows==3&&doc.voice[0].frequency==322&&doc.voice[0].volume==135);
    C(tick()==0&&tick()==0&&tick()==0&&seq.rows==4&&!seq.playing&&seq.ticks==10);
    C(doc_scan_read(&doc,NPU_REG,191,&v)==0&&(v&1));for(i=0;i<32;i++)C(doc.voice[i].control&1);
    /* Unsupported effect rejected before writing to backend. */
    data[20]=3;C(ntp_load(&song,data,sizeof(data))==NTP_OK);C(doc_scan_init(&doc,48000)==0);C(npu_bus_init(&bus,&doc,doc_scan_read,doc_scan_write,NULL)==0);C(ntp_seq_start(&seq,&song,&bus,180,0)==-1&&doc.enabled==1);
    /* Tempo 150 -> timer register 299. */
    data[20]=15;data[21]=150;C(ntp_load(&song,data,sizeof(data))==NTP_OK);C(ntp_seq_start(&seq,&song,&bus,180,0)==0);C(tick()==0&&doc.voice[31].frequency==299);
    /* Original NTP trace: tuning +5, arpeggio C-Eb-G, pitch up/down,
       volume slide. Check tick zero and subsequent ticks independently. */
    memset(data+18,0,256);data[14]=5;
    data[18]=25;data[19]=1;data[20]=0;data[21]=0x37;
    data[24]=1;data[25]=4; /* row 1: up 4 */
    data[28]=2;data[29]=4; /* row 2: down 4 */
    data[32]=10;data[33]=3; /* row 3: fade */
    C(ntp_load(&song,data,sizeof(data))==NTP_OK);C(doc_scan_init(&doc,48000)==0);C(npu_bus_init(&bus,&doc,doc_scan_read,doc_scan_write,NULL)==0);
    C(ntp_seq_start(&seq,&song,&bus,180,0)==0);
    C(tick()==0&&doc.voice[0].frequency==167&&seq.track[0].period==413);
    C(tick()==0&&doc.voice[0].frequency==199);C(tick()==0&&doc.voice[0].frequency==250);
    C(tick()==0&&doc.voice[0].frequency==167);C(tick()==0&&tick()==0&&doc.voice[0].frequency==250);
    C(tick()==0&&doc.voice[0].frequency==250);C(tick()==0&&seq.track[0].period==272&&doc.voice[0].frequency==254);
    for(i=0;i<4;i++)C(tick()==0);
    C(seq.track[0].period==256);C(tick()==0&&seq.track[0].period==256);C(tick()==0&&seq.track[0].period==260);
    for(i=0;i<4;i++)C(tick()==0);
    C(seq.track[0].period==276);C(tick()==0&&doc.voice[0].volume==135);C(tick()==0&&doc.voice[0].volume==126);
    return EXIT_SUCCESS;
}
