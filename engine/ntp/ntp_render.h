#ifndef NPU_NTP_RENDER_H
#define NPU_NTP_RENDER_H
#include "ntp_seq.h"
#include "doc_scan.h"
/* Render at most capacity frames. IRQs are serviced after every PCM frame.
 * A refill waits until the paired audible voice has completed its scan visit. */
static inline int ntp_render_frames(ntp_seq *s,doc_scan *d,int16_t *pcm,size_t capacity,size_t *written){
    size_t n=0;
    if(!s||!d||!written||(!pcm&&capacity)||capacity>SIZE_MAX/2)return -1;
    *written=0;
    while(n<capacity&&s->playing){
        if(doc_scan_render(d,pcm+2*n,1))return -1;
        n++;
        while(doc_scan_irq(d)&&s->playing){
            unsigned osc=d->irq_queue[0],i;
            int defer=0;
            for(i=0;i<s->song->track_count;i++)if(s->track[i].stream_active&&s->song->tracks[i].oscillator==osc&&d->slot==osc+1u){defer=1;break;}
            if(defer)break;
            if(ntp_seq_irq(s,d->slots))return -1;
        }
    }
    *written=n;return 0;
}
#endif
