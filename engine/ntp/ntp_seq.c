#include "ntp_seq.h"
#include <string.h>
#include "ntp_periods.h"
static unsigned freq(unsigned period) {uint32_t d=1645u*period;return (113500627u+d/2u)/d;}
static int w(ntp_seq *p,uint64_t t,unsigned a,unsigned v){return npu_bus_write(p->bus,t,NPU_REG,(uint16_t)a,(uint8_t)v);}
static int frequency(ntp_seq *p,uint64_t t,unsigned osc,unsigned f){return w(p,t,osc,f&255u)||w(p,t,32+osc,f>>8)?-1:0;}
static int valid(const ntp_song *s,unsigned *page){
    unsigned i,j,k; uint8_t used[256]={0};
    if(!s||!s->file.data) return -1;
    for(i=0;i<s->instrument_count;i++){
        const ntp_instrument *a=&s->instruments[i]; unsigned n=256u<<((a->doc_size>>3)&7u), base=a->doc_page*256u;
        if((a->type!=0&&a->type!=4&&a->type!=5)||!a->length||a->length>n||base%n||base+a->length>65536u) return -1;
        if(a->type==5 && a->length!=n) return -1;
        for(j=base/256;j<(base+n)/256;j++) {if(used[j]) return -1;used[j]=1;}
    }
    for(i=0;i<s->pattern_count;i++) for(j=0;j<64;j++) for(k=0;k<s->track_count;k++){
        ntp_cell c;if(ntp_get_cell(s,i,j,k,&c)!=NTP_OK||c.note>72||c.instrument>s->instrument_count) return -1;
        if(!(c.effect<=2||c.effect==10||c.effect==12||c.effect==15)) return -1;
        if(c.effect==0 && c.parameter && c.note &&
           c.note+((c.parameter>>4)>(c.parameter&15)?(c.parameter>>4):(c.parameter&15))>72) return -1;
    }
    /* Use a dedicated silent timer page; do not corrupt resident waveform data. */
    for(i=0;i<256;i++) if(!used[i]) {*page=i;return 0;}
    return -1;
}
int ntp_seq_stop(ntp_seq *p,uint64_t t){unsigned i;if(!p||!p->bus)return -1;p->playing=0;for(i=0;i<32;i++)if(w(p,t,160+i,3))return -1;return 0;}
int ntp_seq_start(ntp_seq *p,const ntp_song *s,npu_bus *b,unsigned volume,uint64_t t){
    unsigned i,j,page;if(!p||!b||volume>255||valid(s,&page))return -1;
    memset(p,0,sizeof(*p));p->song=s;p->bus=b;p->speed=6;p->play_volume=volume;p->timer_page=page;
    if(w(p,t,225,62)||ntp_seq_stop(p,t))return -1;
    for(i=0;i<s->instrument_count;i++){const ntp_instrument *a=&s->instruments[i];for(j=0;j<a->length;j++)if(npu_bus_write(b,t,NPU_WAVE,(uint16_t)(a->doc_page*256u+j),a->sample.data[j]))return -1;}
    for(i=0;i<256;i++)if(npu_bus_write(b,t,NPU_WAVE,(uint16_t)(page*256u+i),128))return -1;
    if(frequency(p,t,31,249)||w(p,t,95,0)||w(p,t,159,page)||w(p,t,223,0)||w(p,t,191,8))return -1;
    p->playing=1;return 0;
}
static int track_freq(ntp_seq *p,uint64_t t,unsigned i,unsigned period) {
    const ntp_track *tr=&p->song->tracks[i]; unsigned j;
    for(j=0;j<tr->oscillator_count;j++) if(frequency(p,t,tr->oscillator+j,freq(period))) return -1;
    return 0;
}
static int track_volume(ntp_seq *p,uint64_t t,unsigned i) {
    const ntp_track *tr=&p->song->tracks[i]; unsigned j;
    for(j=0;j<tr->oscillator_count;j++) if(w(p,t,64+tr->oscillator+j,p->track[i].volume*p->play_volume/64)) return -1;
    return 0;
}
static int halt_track(ntp_seq *p,uint64_t t,unsigned i) {
    const ntp_track *tr=&p->song->tracks[i]; unsigned j;
    for(j=0;j<tr->oscillator_count;j++) if(w(p,t,160+tr->oscillator+j,3)) return -1;
    return 0;
}
static int note_on(ntp_seq *p,uint64_t t,unsigned i,unsigned note) {
    ntp_seq_track *v=&p->track[i]; const ntp_track *tr=&p->song->tracks[i];
    const ntp_instrument *a; unsigned osc=tr->oscillator;
    if(!note||!v->instrument) return 0;
    if(note>72) return -1;
    a=&p->song->instruments[v->instrument-1];
    v->note=(uint8_t)note; v->period=ntp_periods[a->finetune_raw&15][note-1];
    if(track_freq(p,t,i,v->period)||w(p,t,128+osc,a->doc_page)||w(p,t,192+osc,a->doc_size)||
       w(p,t,160+osc,tr->channel*16u|(a->type==5?0:2))) return -1;
    return 0;
}
static int effect_tick(ntp_seq *p,uint64_t t,unsigned i) {
    ntp_seq_track *v=&p->track[i]; unsigned n; int x;
    switch(v->effect){
    case 0:
        if(!v->parameter||!v->arp_base||!v->instrument) return 0;
        n=v->arp_base+(p->tick%3==1?v->parameter>>4:p->tick%3==2?v->parameter&15:0);
        /* NTP 1.4 restarts the oscillator on arpeggio ticks. */
        if(n>72||halt_track(p,t,i)||note_on(p,t,i,n)) return -1;
        break;
    case 1: case 2:
        if(!v->period) return 0;
        x=(int)v->period+(v->effect==1?-(int)v->parameter:(int)v->parameter);
        v->period=(uint16_t)(x<27?27:x>1814?1814:x);
        if(track_freq(p,t,i,v->period)) return -1;
        break;
    case 10:
        x=(int)v->volume+(v->parameter>>4?(int)(v->parameter>>4):-(int)(v->parameter&15));
        v->volume=(uint8_t)(x<0?0:x>64?64:x);
        if(track_volume(p,t,i)) return -1;
        break;
    default: break;
    }
    return 0;
}
int ntp_seq_irq(ntp_seq *p,uint64_t t){
    unsigned i;uint8_t status;const ntp_song *s;
    if(!p||!p->playing)return -1;
    if(npu_bus_read(p->bus,t,NPU_REG,224,&status)||status!=62)return -1;
    p->ticks++;s=p->song;
    if(p->tick==0){
        ntp_cell cells[31];unsigned speed=p->speed,tempo=0,stop=0;
        if(p->row==64){p->row=0;p->order++;}
        if(p->order>=s->order_count)return ntp_seq_stop(p,t);
        for(i=0;i<s->track_count;i++){
            ntp_seq_track *v=&p->track[i];
            if(ntp_get_cell(s,s->order.data[p->order],p->row,i,&cells[i])!=NTP_OK)return -1;
            if(cells[i].effect==0&&cells[i].parameter&&!cells[i].note) cells[i].note=v->arp_base;
            if(cells[i].note&&(cells[i].instrument||v->instrument)&&halt_track(p,t,i))return -1;
        }
        for(i=0;i<s->track_count;i++){
            ntp_cell c=cells[i];ntp_seq_track *v=&p->track[i];
            v->effect=c.effect;v->parameter=c.parameter;
            if(c.effect==0&&c.parameter&&c.note)v->arp_base=c.note;
            if(c.instrument){v->instrument=c.instrument;v->volume=s->instruments[c.instrument-1].volume;}
            if(c.effect==12)v->volume=c.parameter>64?64:c.parameter;
            if((c.instrument||c.effect==12)&&track_volume(p,t,i))return -1;
            if(note_on(p,t,i,c.note))return -1;
            if(c.effect==15){if(!c.parameter)stop=1;else if(c.parameter<32)speed=c.parameter;else tempo=c.parameter;}
        }
        if(tempo){unsigned f;
            f=(unsigned)((UINT64_C(8912896)*tempo+2237215u)/4474430u);if(frequency(p,t,31,f))return -1;}
        p->speed=speed;p->rows++;p->row++;
        if(stop)return ntp_seq_stop(p,t);
    } else for(i=0;i<s->track_count;i++) if(effect_tick(p,t,i)) return -1;
    p->tick=(p->tick+1)%p->speed;return 0;
}
