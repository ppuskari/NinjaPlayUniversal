#include "ntp_seq.h"
#include "doc_scan.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);return EXIT_FAILURE;}}while(0)
static ntp_song song;static ntp_seq seq;static doc_scan doc;static npu_bus bus;
static uint8_t file[9+1+7+3+3*256+256];
static void cell(unsigned pat,unsigned row,unsigned note,unsigned inst,unsigned fx,unsigned arg){
    uint8_t *p=file+20+(pat*64+row)*4;
    p[0]=(uint8_t)note;p[1]=(uint8_t)inst;p[2]=(uint8_t)fx;p[3]=(uint8_t)arg;
}
static int start(void){
    static const uint8_t header[]={ 'n','f','c','!',0,1,1,3,3,0,5,0,1,48,0,0,0,0,1,2 };
    memcpy(file,header,sizeof(header));memset(file+sizeof(file)-256,200,256);
    if(ntp_load(&song,file,sizeof(file))!=NTP_OK||doc_scan_init(&doc,48000)||npu_bus_init(&bus,&doc,doc_scan_read,doc_scan_write,NULL))return -1;
    return ntp_seq_start(&seq,&song,&bus,180,0);
}
static int tick(void){
    unsigned n=0;
    while(!doc_scan_irq(&doc)&&n++<100000)doc_scan_step(&doc,1);
    return doc_scan_irq(&doc)?ntp_seq_irq(&seq,doc.slots):-1;
}
static int ticks(unsigned n){while(n--)if(tick())return -1;return 0;}
int main(void){
    /* Bxx jumps at the next row; Dxx starts at BCD row. */
    cell(0,0,25,1,11,1);cell(1,0,0,0,13,0x12);cell(2,12,37,1,15,0);
    CHECK(start()==0);CHECK(tick()==0&&seq.order==1&&seq.row==0);
    CHECK(ticks(6)==0&&seq.order==2&&seq.row==12);
    CHECK(ticks(6)==0&&!seq.playing&&seq.rows==3);
    /* Global E60/E62 repeats twice, then resumes; EE2 consumes two extra rows of ticks. */
    memset(file,0,sizeof(file));cell(0,0,25,1,14,0x60);cell(0,1,0,0,14,0x62);
    cell(0,2,0,0,14,0xe2);cell(0,3,0,0,15,0);
    CHECK(start()==0);CHECK(ticks(31)==0&&seq.rows==6&&seq.row==2);
    CHECK(ticks(6)==0&&seq.rows==7&&seq.pattern_delay==2);
    CHECK(ticks(12)==0&&seq.rows==7&&seq.pattern_delay==0);
    CHECK(ticks(6)==0&&!seq.playing&&seq.rows==8);
    /* Fine slides, fine volume, delayed note, retrigger and cut. */
    memset(file,0,sizeof(file));cell(0,0,25,1,0,0);cell(0,1,0,0,14,0x13);
    cell(0,2,0,0,14,0x23);cell(0,3,0,0,14,0xa4);cell(0,4,0,0,14,0xb4);
    cell(0,5,37,0,14,0xd3);cell(0,6,0,0,14,0x93);cell(0,7,0,0,14,0xc2);
    CHECK(start()==0);CHECK(tick()==0&&seq.track[0].period==428);
    CHECK(ticks(6)==0&&seq.track[0].period==425);
    CHECK(ticks(6)==0&&seq.track[0].period==428);
    CHECK(ticks(6)==0&&seq.track[0].volume==52);
    CHECK(ticks(6)==0&&seq.track[0].volume==48);
    CHECK(ticks(6)==0&&seq.track[0].note==25&&seq.track[0].delay_count==3);
    CHECK(ticks(2)==0&&seq.track[0].note==25);
    CHECK(tick()==0&&seq.track[0].note==37&&seq.track[0].period==214);
    CHECK(ticks(3)==0&&seq.track[0].retrigger_count==0);
    CHECK(ticks(2)==0&&seq.track[0].retrigger_count==2);
    CHECK(tick()==0&&seq.track[0].retrigger_count==0&&seq.track[0].period==214);
    CHECK(ticks(3)==0&&seq.track[0].cut_count==2);
    CHECK(tick()==0&&seq.track[0].volume==48);
    CHECK(tick()==0&&seq.track[0].volume==0);
    /* Nonideal waveform window overlaps a disjoint resident payload. */
    {
        static uint8_t packed[9+1+14+1+256+264+256]={
            'n','f','c','!',0,1,2,1,1,0,
            0,8,1,48,0,0,18, 5,0,1,48,0,2,0, 0
        };
        memset(packed+25+256,200,256);
        memset(packed+25+256+264,180,256);
        CHECK(ntp_load(&song,packed,sizeof(packed))==NTP_OK);
        CHECK(doc_scan_init(&doc,48000)==0&&npu_bus_init(&bus,&doc,doc_scan_read,doc_scan_write,NULL)==0);
        CHECK(ntp_seq_start(&seq,&song,&bus,180,0)==0&&seq.timer_page==4);
        CHECK(doc.ram[255]==200&&doc.ram[256]==0&&doc.ram[263]==0&&doc.ram[512]==180);
        packed[25+256+263]=1;
        CHECK(ntp_load(&song,packed,sizeof(packed))==NTP_OK);
        CHECK(ntp_seq_start(&seq,&song,&bus,180,0)==-1);
        packed[25+256+263]=0;packed[22]=1; /* second sample page overlaps first payload */
        CHECK(ntp_load(&song,packed,sizeof(packed))==NTP_OK);
        CHECK(ntp_seq_start(&seq,&song,&bus,180,0)==-1);
    }
    return EXIT_SUCCESS;
}
