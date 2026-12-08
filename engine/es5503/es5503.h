#ifndef NPU_ES5503_H
#define NPU_ES5503_H
#include <stddef.h>
#include <stdint.h>
#include "doc_bus.h"
#define ES5503_RAM_SIZE 65536u
#define ES5503_CLOCK_HZ 28636360u
/* M2C: output-rate nearest-neighbor model, not cycle-accurate. */
typedef struct {
    uint16_t frequency;
    uint8_t volume, page, size, control, last;
    uint32_t phase;
    uint64_t step;
} es5503_voice;
typedef struct {
    es5503_voice voice[32];
    uint8_t ram[ES5503_RAM_SIZE];
    uint32_t clock_hz, rate;
    uint8_t enabled, master;
} es5503;
/* Caller owns state. Rate 8000..192000. All voices initially halted. */
int es5503_init(es5503 *d, uint32_t rate);
void es5503_master(es5503 *d, uint8_t volume);
int es5503_write(void *d, npu_space space, uint16_t addr, uint8_t value);
int es5503_read(void *d, npu_space space, uint16_t addr, uint8_t *value);
/* Stereo signed PCM. Unsupported active sync/swap modes return -1 before
 * writing any frames; IRQ generation and GLU latch are deferred to M2D. */
int es5503_render(es5503 *d, int16_t *pcm, size_t frames);
#endif
