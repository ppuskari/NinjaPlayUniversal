#ifndef NPU_NTP_SEQ_H
#define NPU_NTP_SEQ_H
#include "ntp_load.h"
#include "doc_bus.h"
/* M2H experimental streaming and resident sequencer.
 * Caller owns song and backend. Service each native timer interrupt promptly. */
typedef struct {
    uint8_t instrument, sounding, attack_irq, volume, note, arp_base, effect, parameter;
    uint8_t slide_speed, vibrato_rate, vibrato_depth, vibrato_phase;
    uint8_t tremolo_rate, tremolo_depth, tremolo_phase;
    uint8_t retrigger_count, cut_count, delay_count, delayed_note;
    uint8_t stream_active, stream_half;
    uint32_t stream_pos, sample_offset, offset_memory;
    uint16_t period, target_period;
} ntp_seq_track;
typedef struct {
    const ntp_song *song;
    npu_bus *bus;
    ntp_seq_track track[31];
    unsigned order,row,tick,speed,playing,play_volume,timer_page;
    unsigned loop_row, loop_remaining, loop_active, pattern_delay;
    uint8_t finetune[NTP_MAX_INSTRUMENTS];
    uint64_t ticks,rows,attack_irqs,stream_irqs,stream_bytes;
} ntp_seq;
/* Return 0 success, -1 invalid/unsupported or bus error. */
int ntp_seq_start(ntp_seq *, const ntp_song *, npu_bus *, unsigned play_volume, uint64_t time);
int ntp_seq_irq(ntp_seq *, uint64_t time);
int ntp_seq_stop(ntp_seq *, uint64_t time);
#endif
