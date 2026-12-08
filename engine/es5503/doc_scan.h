#ifndef NPU_DOC_SCAN_H
#define NPU_DOC_SCAN_H
#include "es5503.h"
/* Experimental slot-clock model, independent of M2C output-rate renderer.
 * A slot is 32 master crystal clocks. One voice is visited per slot. */
typedef struct {
    uint16_t frequency;
    uint8_t volume, page, size, control, last;
    uint32_t accumulator;
    uint8_t valid;
} doc_scan_voice;
typedef struct {
    doc_scan_voice voice[32];
    uint8_t ram[65536];
    uint8_t enabled, master, slot, irq_count, irq_queue[32], idle_status;
    uint8_t glu_control, glu_latch;
    uint16_t glu_address;
    uint32_t rate, frame_remainder;
    uint64_t slots;
} doc_scan;
int doc_scan_init(doc_scan *, uint32_t rate);
int doc_scan_write(void *, npu_space, uint16_t, uint8_t);
int doc_scan_read(void *, npu_space, uint16_t, uint8_t *);
int doc_scan_irq(const doc_scan *);
/* Advance explicitly; a host servicing IRQs should step to an appropriate
 * boundary rather than rendering an uninterruptible large PCM block. */
void doc_scan_step(doc_scan *, uint32_t slots);
int doc_scan_render(doc_scan *, int16_t *, size_t frames);
/* IIgs GLU ports 0..3 correspond to C03C..C03F. */
int doc_scan_glu_write(doc_scan *, unsigned port, uint8_t);
int doc_scan_glu_read(doc_scan *, unsigned port, uint8_t *);
#endif
