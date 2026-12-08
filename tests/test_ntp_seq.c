#include "ntp_seq.h"
#include "doc_scan.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define C(x) do {if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);return EXIT_FAILURE;}}while(0)
static ntp_song song;static ntp_seq seq;static doc_scan doc;static npu_bus bus;
/* v0: one paired track, ideal loop, one pattern, sample starts at page 0. */
static uint8_t data[9+1+7+1+256+256]={'n','f','c','!',0,1,1,1,1,1,5,0,1,48,0,0,0,0,25,1,15,3};
/* v0: whole nonideal loop, attack/nonideal loop, attack/ideal loop. */
static uint8_t paired_data[9+1+5*7+1+256+504+308+504+256+256]={
    'n','f','c','!',0,1,5,1,1,1,
    1,248,1,48,0,0,9,
    2,52,1,48,0,2,9,
    3,248,1,48,0,4,9,
    6,0,1,48,0,6,0,
    7,0,1,48,0,7,0,0
};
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
    data[20]=8;C(ntp_load(&song,data,sizeof(data))==NTP_OK);C(doc_scan_init(&doc,48000)==0);C(npu_bus_init(&bus,&doc,doc_scan_read,doc_scan_write,NULL)==0);C(ntp_seq_start(&seq,&song,&bus,180,0)==-1&&doc.enabled==1);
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
    /* 3xx target is not a retrigger; 300 remembers speed, 5xx continues
       the target with volume slide. 4xy/7xy keep zero-nibble parameters. */
    memset(data+18,0,256);data[14]=0;
    data[18]=25;data[19]=1;
    data[22]=37;data[24]=3;data[25]=16;
    data[28]=3;
    data[32]=5;data[33]=2;
    data[36]=4;data[37]=0x8f;
    data[40]=4;
    data[44]=7;data[45]=0x9f;
    data[48]=7;
    C(ntp_load(&song,data,sizeof(data))==NTP_OK);C(doc_scan_init(&doc,48000)==0);C(npu_bus_init(&bus,&doc,doc_scan_read,doc_scan_write,NULL)==0);
    C(ntp_seq_start(&seq,&song,&bus,180,0)==0);C(tick()==0&&seq.track[0].period==428);
    for(i=0;i<5;i++)C(tick()==0);
    C(tick()==0&&seq.track[0].target_period==214&&seq.track[0].period==428&&seq.track[0].slide_speed==16);
    for(i=0;i<5;i++)C(tick()==0);
    C(seq.track[0].period==348);C(tick()==0&&seq.track[0].slide_speed==16);
    for(i=0;i<5;i++)C(tick()==0);
    C(seq.track[0].period==268);C(tick()==0&&tick()==0&&seq.track[0].period==252&&seq.track[0].volume==46);
    for(i=0;i<4;i++)C(tick()==0);
    C(seq.track[0].period==214&&seq.track[0].volume==38);
    C(tick()==0&&seq.track[0].vibrato_depth==15&&seq.track[0].vibrato_rate==8&&seq.track[0].vibrato_phase==0);
    C(tick()==0&&doc.voice[0].frequency==322);C(tick()==0&&doc.voice[0].frequency==340);
    for(i=0;i<3;i++)C(tick()==0);
    C(tick()==0&&seq.track[0].vibrato_depth==15&&seq.track[0].vibrato_rate==8&&seq.track[0].vibrato_phase==0);
    for(i=0;i<5;i++)C(tick()==0);
    C(tick()==0&&seq.track[0].tremolo_depth==15&&seq.track[0].tremolo_rate==9);
    C(tick()==0&&doc.voice[0].volume==106);C(tick()==0&&doc.voice[0].volume==140);
    for(i=0;i<3;i++)C(tick()==0);
    C(tick()==0&&seq.track[0].tremolo_depth==15&&seq.track[0].tremolo_rate==9&&seq.track[0].tremolo_phase==0);
    /* Paired sample allocation and attack IRQ must not advance tracker ticks. */
    {unsigned off=46+256, old_ticks; uint8_t *q=paired_data+46;
     memset(paired_data+off,180,496);off+=504;
     memset(paired_data+off,170,300);off+=308;
     memset(paired_data+off,190,496);off+=504;
     memset(paired_data+off,170,256);off+=256;memset(paired_data+off,200,256);
     q[0]=25;q[1]=1;q[4]=25;q[5]=2;q[8]=25;q[9]=4;
     C(ntp_load(&song,paired_data,sizeof(paired_data))==NTP_OK);C(doc_scan_init(&doc,48000)==0);C(npu_bus_init(&bus,&doc,doc_scan_read,doc_scan_write,NULL)==0);
     C(ntp_seq_start(&seq,&song,&bus,180,0)==0);
     C(tick()==0&&doc.voice[0].control==22&&doc.voice[1].control==23&&doc.voice[0].page==0&&doc.voice[1].page==0);
     while(seq.rows<2)C(tick()==0);
     C(doc.voice[0].control==30&&doc.voice[1].control==23&&seq.track[0].attack_irq);
     for(i=0;i<10&&!seq.attack_irqs;i++){old_ticks=(unsigned)seq.ticks;C(tick()==0);if(seq.attack_irqs)C(seq.ticks==old_ticks);}
     C(seq.attack_irqs==1&&doc.voice[0].page==4&&doc.voice[0].control==23&&doc.voice[1].page==4&&!(doc.voice[1].control&1));
     while(seq.rows<3)C(tick()==0);
     C(doc.voice[0].control==22&&doc.voice[1].control==17&&!seq.track[0].attack_irq);
     for(i=0;i<5;i++)C(tick()==0);
     C(seq.attack_irqs==1&&(doc.voice[0].control&1)&&!(doc.voice[1].control&1)&&doc.voice[1].page==7);
    }
    return EXIT_SUCCESS;
}
