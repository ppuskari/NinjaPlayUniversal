#include "ntp_seq.h"
#include <string.h>
#include "ntp_periods.h"
static unsigned freq(unsigned period) {uint32_t d=1645u*period;return (113500627u+d/2u)/d;}
static int w(ntp_seq *p,uint64_t t,unsigned a,unsigned v){return npu_bus_write(p->bus,t,NPU_REG,(uint16_t)a,(uint8_t)v);}
static int frequency(ntp_seq *p,uint64_t t,unsigned osc,unsigned f){return w(p,t,osc,f&255u)||w(p,t,32+osc,f>>8)?-1:0;}
static unsigned paired(unsigned type) {return type==1||type==2||type==6||type==8||type==9;}
static int valid(const ntp_song *s,unsigned *page){
    unsigned i,j,k,has_stream=0; uint8_t used[256]={0}, payload[256]={0};
    if(!s||!s->file.data) return -1;
    for(i=0;i<s->instrument_count;i++){
        const ntp_instrument *a=&s->instruments[i]; unsigned n=256u<<((a->doc_size>>3)&7u), base=a->doc_page*256u;
        if(a->type==8||a->type==9){
            if(!a->length||a->sample.length!=a->length)return -1;
            if(a->type==9&&(!a->repeat_length||a->repeat_position>=a->length||a->repeat_length>a->length-a->repeat_position))return -1;
            if(a->type==9&&memchr(a->sample.data,0,a->repeat_position+a->repeat_length))return -1;
            has_stream=1;continue;
        }
        if(a->type>7||!a->length||a->length>n||base%n||base+a->length>65536u) return -1;
        if((a->type&4u) && a->length!=n) return -1;
        if((a->type&3u)==2 && (i+1u>=s->instrument_count || (s->instruments[i+1].type&3u)!=3)) return -1;
        if((a->type&3u)==3 && (!i || (s->instruments[i-1].type&3u)!=2)) return -1;
        if(!(a->type&4u) && a->length<n){
            /* Nonideal waveforms can share unused address-window tails.
               Require the converter's eight trailing stop bytes before
               permitting the unused tail to hold other instruments. */
            if(a->length<8)return -1;
            for(j=0;j<8;j++)if(a->sample.data[a->length-1-j])return -1;
        }
        for(j=base/256;j<(base+a->length+255u)/256;j++){if(payload[j])return -1;payload[j]=1;}
        for(j=base/256;j<(base+n)/256;j++)used[j]=1;
    }
    if(has_stream)for(i=0;i<s->track_count;i++){
        unsigned pg=s->tracks[i].stream_page;
        if(!pg)continue;
        if((pg&1u)||pg>=255||payload[pg]||payload[pg+1])return -1;
        payload[pg]=payload[pg+1]=used[pg]=used[pg+1]=1;
    }
    for(i=0;i<s->pattern_count;i++) for(j=0;j<64;j++) for(k=0;k<s->track_count;k++){
        ntp_cell c;if(ntp_get_cell(s,i,j,k,&c)!=NTP_OK||c.note>72||c.instrument>s->instrument_count) return -1;
        if(c.instrument){unsigned type=s->instruments[c.instrument-1].type;
            if((type&8u)&&!s->tracks[k].stream_page)return -1;
            if((type&3u)==3 || (paired(type)&&(s->tracks[k].oscillator_count!=2||(s->tracks[k].oscillator&1u)))) return -1;}
        /* E0 and E8 are explicit no-ops in the reference. 9xx only affects
           streamed instruments, which the resident loader rejects. */
        if(c.effect>15 || (c.effect==14 &&
           !((c.parameter>>4)<=2 || (c.parameter>>4)==5 ||
             (c.parameter>>4)==6 || ((c.parameter>>4)>=8 && (c.parameter>>4)<=14)))) return -1;
        if(c.effect==8 && c.parameter<8) return -1; /* GS routing deferred */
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
    for(i=0;i<s->instrument_count;i++)p->finetune[i]=s->instruments[i].finetune_raw&15u;
    if(w(p,t,225,62)||ntp_seq_stop(p,t))return -1;
    for(i=0;i<s->instrument_count;i++){const ntp_instrument *a=&s->instruments[i];if(a->type&8u)continue;for(j=0;j<a->length;j++)if(npu_bus_write(b,t,NPU_WAVE,(uint16_t)(a->doc_page*256u+j),a->sample.data[j]))return -1;}
    for(i=0;i<256;i++)if(npu_bus_write(b,t,NPU_WAVE,(uint16_t)(page*256u+i),128))return -1;
    if(frequency(p,t,31,249)||w(p,t,95,0)||w(p,t,159,page)||w(p,t,223,0)||w(p,t,191,8))return -1;
    p->playing=1;return 0;
}
static unsigned voice_count(const ntp_seq *p,unsigned i) {
    unsigned n=p->track[i].sounding;
    return n&&paired(p->song->instruments[n-1].type)?2:1;
}
static int track_freq(ntp_seq *p,uint64_t t,unsigned i,unsigned period) {
    const ntp_track *tr=&p->song->tracks[i]; unsigned j,n=voice_count(p,i),f=freq(period);
    for(j=0;j<n;j++)if(w(p,t,tr->oscillator+j,f&255u))return -1;
    for(j=0;j<n;j++)if(w(p,t,32+tr->oscillator+j,f>>8))return -1;
    return 0;
}
static int track_gain(ntp_seq *p,uint64_t t,unsigned i,unsigned volume) {
    const ntp_track *tr=&p->song->tracks[i]; unsigned j;
    unsigned n=p->track[i].sounding;
    int stream=n&&(p->song->instruments[n-1].type&8u);
    for(j=0;j<voice_count(p,i);j++) if(w(p,t,64+tr->oscillator+j,stream&&!j?0:volume*p->play_volume/64)) return -1;
    return 0;
}
static int track_volume(ntp_seq *p,uint64_t t,unsigned i) {return track_gain(p,t,i,p->track[i].volume);}
static int halt_track(ntp_seq *p,uint64_t t,unsigned i) {
    const ntp_track *tr=&p->song->tracks[i]; unsigned j;
    p->track[i].attack_irq=0;p->track[i].stream_active=0;
    for(j=0;j<tr->oscillator_count;j++) if(w(p,t,160+tr->oscillator+j,3)) return -1;
    return 0;
}
static int select_sounding(ntp_seq *p,unsigned i) {
    ntp_seq_track *v=&p->track[i]; const ntp_track *tr=&p->song->tracks[i];
    unsigned type;
    if(!v->instrument)return 0;
    type=p->song->instruments[v->instrument-1].type;
    if((type&8u)&&!tr->stream_page)return -1;
    if(paired(type)&&(tr->oscillator_count!=2||(tr->oscillator&1u)))return -1;
    v->sounding=v->instrument;
    return 0;
}
/* One 256-byte half of the circular buffer. Never read outside a sample.
 * Wrap at the declared repeat boundary, including short loops. */
static int stream_fill(ntp_seq *p,uint64_t t,unsigned i,unsigned half){
    ntp_seq_track *v=&p->track[i];const ntp_instrument *a=&p->song->instruments[v->sounding-1];
    unsigned j,base=((unsigned)p->song->tracks[i].stream_page+half)*256u;
    uint32_t end=a->type==9?a->repeat_position+a->repeat_length:a->length;
    for(j=0;j<256;j++){
        uint8_t x=0;
        if(a->type==9&&v->stream_pos>=end)v->stream_pos=a->repeat_position+(v->stream_pos-a->repeat_position)%a->repeat_length;
        if(v->stream_pos<a->length)x=a->sample.data[v->stream_pos++];
        if(npu_bus_write(p->bus,t,NPU_WAVE,(uint16_t)(base+j),x))return -1;
    }
    p->stream_bytes+=256;return 0;
}
static int stream_start(ntp_seq *p,uint64_t t,unsigned i){
    ntp_seq_track *v=&p->track[i];const ntp_track *tr=&p->song->tracks[i];
    const ntp_instrument *a=&p->song->instruments[v->sounding-1];unsigned osc=tr->oscillator;
    uint32_t off=v->sample_offset;
    if(off>=a->length)off=a->type==9?a->length-1:(a->length>=8?a->length-8:0);
    v->stream_pos=off;v->stream_half=0;v->stream_active=1;
    /* Two distinct halted modes force phase reset even after free-running notes. */
    if(w(p,t,160+osc,3)||w(p,t,161+osc,3)||w(p,t,160+osc,1)||w(p,t,161+osc,1)||
       stream_fill(p,t,i,0)||stream_fill(p,t,i,1)||track_gain(p,t,i,v->volume)||track_freq(p,t,i,v->period)||
       w(p,t,128+osc,p->timer_page)||w(p,t,129+osc,tr->stream_page)||w(p,t,192+osc,0)||w(p,t,193+osc,9)||
       w(p,t,160+osc,8)||w(p,t,161+osc,tr->channel*16u))return -1;
    return 0;
}
static int stream_irq(ntp_seq *p,uint64_t t,unsigned i){
    ntp_seq_track *v=&p->track[i];const ntp_track *tr=&p->song->tracks[i];
    const ntp_instrument *a=&p->song->instruments[v->sounding-1];uint8_t ctl;
    /* The audible voice may already have hit a stopper. Otherwise continue
       feeding zero-padded halves until it stops. */
    if(npu_bus_read(p->bus,t,NPU_REG,(uint16_t)(161+tr->oscillator),&ctl))return -1;
    p->stream_irqs++;
    if((ctl&1u)&&a->type==8){v->stream_active=0;return w(p,t,160+tr->oscillator,3);}
    if(stream_fill(p,t,i,v->stream_half))return -1;
    v->stream_half^=1u;return 0;
}
static int start_voice(ntp_seq *p,uint64_t t,unsigned i,unsigned note,int retrigger) {
    ntp_seq_track *v=&p->track[i]; const ntp_track *tr=&p->song->tracks[i];
    const ntp_instrument *a,*b; unsigned osc=tr->oscillator,ctl=tr->channel*16u,ca,cb=0,n;
    if(retrigger){if(!v->sounding)return 0;}
    else {if(!note||!v->instrument)return 0;if(note>72||select_sounding(p,i))return -1;}
    a=&p->song->instruments[v->sounding-1]; b=a;
    n=voice_count(p,i);
    ca=a->type==5?0:2;
    v->attack_irq=0;
    if(a->type==1){ca=6;cb=7;}
    else if((a->type&3u)==2){b=a+1;ca=(b->type&4u)?6:14;cb=(b->type&4u)?1:7;v->attack_irq=(uint8_t)(ca==14);}
    if(!retrigger){v->note=(uint8_t)note;v->period=ntp_periods[p->finetune[v->sounding-1]][note-1];}
    if(a->type&8u)return stream_start(p,t,i);
    if((!retrigger&&track_freq(p,t,i,v->period))||w(p,t,128+osc,a->doc_page)||(n==2&&w(p,t,129+osc,b->doc_page))||
       w(p,t,192+osc,a->doc_size)||(n==2&&w(p,t,193+osc,b->doc_size))||
       w(p,t,160+osc,ctl|ca)||(n==2&&w(p,t,161+osc,ctl|cb))) return -1;
    return 0;
}
static int note_on(ntp_seq *p,uint64_t t,unsigned i,unsigned note) {
    return start_voice(p,t,i,note,0);
}
static int attack_end(ntp_seq *p,uint64_t t,unsigned osc) {
    unsigned i;
    for(i=0;i<p->song->track_count;i++){
        ntp_seq_track *v=&p->track[i];const ntp_track *tr=&p->song->tracks[i];
        if(tr->oscillator==osc&&v->stream_active)return stream_irq(p,t,i);
        if(tr->oscillator==osc&&v->attack_irq){
            const ntp_instrument *loop=&p->song->instruments[v->sounding];
            v->attack_irq=0;p->attack_irqs++;
            return w(p,t,128+osc,loop->doc_page)||w(p,t,192+osc,loop->doc_size)||w(p,t,160+osc,tr->channel*16u|7u)?-1:0;
        }
    }
    return -1;
}
/* 64-phase sine, rounded to integral depth units, using a Q15 quarter wave. */
static int modulation(unsigned depth,unsigned phase) {
    static const uint16_t quarter[17]={0,3212,6393,9512,12540,15447,18205,20788,23170,25330,27246,28899,30274,31357,32138,32610,32768};
    unsigned j=phase&31u; int delta;
    if(j>16u)j=32u-j;
    delta=(int)(((uint32_t)quarter[j]*depth+16384u)/32768u);
    return phase&32u?-delta:delta;
}
static unsigned clamp_period(int x){return (unsigned)(x<27?27:x>1814?1814:x);}
static unsigned clamp_volume(int x){return (unsigned)(x<0?0:x>64?64:x);}
static void volume_delta(ntp_seq_track *v) {
    int x=(int)v->volume+(v->parameter>>4?(int)(v->parameter>>4):-(int)(v->parameter&15));
    v->volume=(uint8_t)clamp_volume(x);
}
static int portamento(ntp_seq_track *v) {
    int x;
    if(!v->period||!v->target_period||v->period==v->target_period) return 0;
    if(v->period>v->target_period){x=(int)v->period-v->slide_speed;if(x<v->target_period)x=v->target_period;}
    else {x=(int)v->period+v->slide_speed;if(x>v->target_period)x=v->target_period;}
    v->period=(uint16_t)x;return 1;
}
static unsigned vibrato(ntp_seq_track *v) {
    unsigned period=clamp_period((int)v->period-modulation(v->vibrato_depth,v->vibrato_phase));
    v->vibrato_phase=(uint8_t)((v->vibrato_phase+v->vibrato_rate)&63u);
    return period;
}
static void setup_modulation(ntp_seq_track *v,unsigned e,unsigned param) {
    if(e==4){if(param>>4)v->vibrato_rate=(uint8_t)(param>>4);if(param&15)v->vibrato_depth=(uint8_t)(param&15);v->vibrato_phase=0;}
    if(e==7){if(param>>4)v->tremolo_rate=(uint8_t)(param>>4);if(param&15)v->tremolo_depth=(uint8_t)(param&15);v->tremolo_phase=0;}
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
        v->period=(uint16_t)clamp_period(x);
        if(track_freq(p,t,i,v->period)) return -1;
        break;
    case 3:
        if(portamento(v)&&track_freq(p,t,i,v->period))return -1;
        break;
    case 4:
        if(v->period&&track_freq(p,t,i,vibrato(v)))return -1;
        break;
    case 5:
        x=portamento(v);volume_delta(v);
        if(track_volume(p,t,i)||(x&&track_freq(p,t,i,v->period)))return -1;
        break;
    case 6:
        n=v->period?vibrato(v):0;volume_delta(v);
        if(track_volume(p,t,i)||(n&&track_freq(p,t,i,n)))return -1;
        break;
    case 7:
        n=clamp_volume((int)v->volume+modulation(v->tremolo_depth,v->tremolo_phase));
        v->tremolo_phase=(uint8_t)((v->tremolo_phase+v->tremolo_rate)&63u);
        if(track_gain(p,t,i,n))return -1;
        break;
    case 10:
        volume_delta(v);
        if(track_volume(p,t,i)) return -1;
        break;
    case 14:
        n=v->parameter&15u;
        switch(v->parameter>>4){
        case 9:
            if(++v->retrigger_count>=n){
                v->retrigger_count=0;
                if(v->sounding&&(halt_track(p,t,i)||start_voice(p,t,i,0,1)))return -1;
            }
            break;
        case 12:
            if(v->cut_count&&!--v->cut_count){v->volume=0;if(track_volume(p,t,i))return -1;}
            break;
        case 13:
            if(v->delay_count&&!--v->delay_count){
                if(v->delayed_note&&v->instrument){
                    if(halt_track(p,t,i)||select_sounding(p,i)||track_volume(p,t,i)||note_on(p,t,i,v->delayed_note))return -1;
                }
                v->delayed_note=0;
            }
            break;
        default:break;
        }
        break;
    default: break;
    }
    return 0;
}
int ntp_seq_irq(ntp_seq *p,uint64_t t){
    unsigned i;uint8_t status;const ntp_song *s;
    if(!p||!p->playing)return -1;
    if(npu_bus_read(p->bus,t,NPU_REG,224,&status)||status>62||(status&1u))return -1;
    if(status!=62)return attack_end(p,t,status>>1);
    p->ticks++;s=p->song;
    if(p->tick==0&&p->pattern_delay){
        --p->pattern_delay;
        for(i=0;i<s->track_count;i++)if(effect_tick(p,t,i))return -1;
    } else if(p->tick==0){
        ntp_cell cells[31];unsigned speed=p->speed,tempo=0,stop=0,flow=0,dest=0,loop_jump=0;
        if(p->row==64){p->row=0;p->order++;p->loop_row=0;p->loop_active=0;}
        if(p->order>=s->order_count)return ntp_seq_stop(p,t);
        for(i=0;i<s->track_count;i++){
            ntp_seq_track *v=&p->track[i];
            if(ntp_get_cell(s,s->order.data[p->order],p->row,i,&cells[i])!=NTP_OK)return -1;
            if(cells[i].effect==0&&cells[i].parameter&&!cells[i].note) cells[i].note=v->arp_base;
            if(cells[i].instrument&&!cells[i].note&&v->sounding){
                unsigned type=s->instruments[v->sounding-1].type;
                if(type==1||type==2)cells[i].note=v->note;
            }
            /* EDx must leave the previous oscillator running until its tick. */
            if(!(cells[i].effect==14&&(cells[i].parameter>>4)==13)&&cells[i].effect!=3&&cells[i].note&&(cells[i].instrument||v->instrument)&&halt_track(p,t,i))return -1;
        }
        for(i=0;i<s->track_count;i++){
            ntp_cell c=cells[i];ntp_seq_track *v=&p->track[i];
            v->effect=c.effect;v->parameter=c.parameter;
            if(c.effect==0&&c.parameter&&c.note)v->arp_base=c.note;
            if(c.instrument){v->instrument=c.instrument;v->volume=s->instruments[c.instrument-1].volume;v->sample_offset=0;}
            if(c.effect==9&&v->instrument&&(s->instruments[v->instrument-1].type&8u)){
                if(c.parameter)v->offset_memory=(uint32_t)c.parameter*256u;
                v->sample_offset=v->offset_memory;
            }
            if(c.effect==14&&(c.parameter>>4)==13){
                v->delayed_note=c.note;v->delay_count=c.parameter&15u;c.note=0;
            }
            if(c.effect!=3&&c.note&&select_sounding(p,i))return -1;
            if(c.effect==12)v->volume=c.parameter>64?64:c.parameter;
            if(c.effect==14){
                unsigned n=c.parameter&15u;
                switch(c.parameter>>4){
                case 1:case 2:
                    if(v->period&&!c.note){
                        int x=(int)v->period+((c.parameter>>4)==1?-(int)n:(int)n);
                        v->period=(uint16_t)clamp_period(x);
                        if(track_freq(p,t,i,v->period))return -1;
                    }
                    break;
                case 5:if(v->instrument)p->finetune[v->instrument-1]=(uint8_t)n;break;
                case 6:
                    if(!n)p->loop_row=p->row;
                    else if(!p->loop_active){p->loop_active=1;p->loop_remaining=n;loop_jump=1;}
                    else if(--p->loop_remaining)loop_jump=1;
                    else p->loop_active=0;
                    break;
                case 9:v->retrigger_count=0;break;
                case 10:v->volume=(uint8_t)clamp_volume((int)v->volume+(int)n);break;
                case 11:v->volume=(uint8_t)clamp_volume((int)v->volume-(int)n);break;
                case 12:v->cut_count=(uint8_t)n;break;
                case 14:p->pattern_delay=n;break;
                default:break;
                }
            }
            if((c.instrument||c.effect==12||(c.effect==14&&((c.parameter>>4)==10||(c.parameter>>4)==11)))&&track_volume(p,t,i))return -1;
            if(c.effect==1||c.effect==2||(c.effect==3&&c.parameter))v->slide_speed=c.parameter;
            setup_modulation(v,c.effect,c.parameter);
            if(c.effect==3){
                if(c.note&&v->instrument)v->target_period=ntp_periods[p->finetune[v->instrument-1]][c.note-1];
            } else if(note_on(p,t,i,c.note))return -1;
            if(c.effect==11){flow=1;dest=c.parameter&127u;}
            if(c.effect==13){unsigned n=(c.parameter>>4)*10u+(c.parameter&15u);flow=2;dest=((c.parameter&15u)>9||n>63)?0:n;}
            if(c.effect==15){if(!c.parameter)stop=1;else if(c.parameter<32)speed=c.parameter;else tempo=c.parameter;}
        }
        if(tempo){unsigned f;
            f=(unsigned)((UINT64_C(8912896)*tempo+2237215u)/4474430u);if(frequency(p,t,31,f))return -1;}
        p->speed=speed;p->rows++;
        if(flow){p->order=flow==1?dest:p->order+1;p->row=flow==1?0:dest;p->loop_row=0;p->loop_active=0;}
        else if(loop_jump)p->row=p->loop_row;
        else p->row++;
        if(stop)return ntp_seq_stop(p,t);
    } else for(i=0;i<s->track_count;i++) if(effect_tick(p,t,i)) return -1;
    p->tick=(p->tick+1)%p->speed;return 0;
}
