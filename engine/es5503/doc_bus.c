#include "doc_bus.h"
#include <inttypes.h>

int npu_bus_init(npu_bus *b, void *context, npu_read_fn r, npu_write_fn w, FILE *trace)
{
    if (!b || !r || !w) return -1;
    *b = (npu_bus){context, r, w, trace, 0, 0, 0};
    return 0;
}
static int valid(npu_bus *b, uint64_t cycle, npu_space s, uint16_t a)
{
    if (!b || b->failed || !b->read || !b->write) return 0;
    if ((b->started && cycle < b->last_cycle) ||
        (s != NPU_REG && s != NPU_WAVE) || (s == NPU_REG && a > 255)) {
        b->failed = 1; return 0;
    }
    return 1;
}
static int record(npu_bus *b, uint64_t cycle, npu_space s, uint16_t a, uint8_t v, char op)
{
    b->last_cycle = cycle; b->started = 1;
    if (b->trace && fprintf(b->trace,
        "{\"cycle\":%" PRIu64 ",\"op\":\"%c\",\"space\":\"%s\",\"addr\":%u,\"value\":%u}\n",
        cycle, op, s == NPU_REG ? "reg" : "wave", (unsigned)a, (unsigned)v) < 0) {
        b->failed = 1; return -1;
    }
    return 0;
}
int npu_bus_read(npu_bus *b, uint64_t cycle, npu_space s, uint16_t a, uint8_t *v)
{
    if (!v || !valid(b, cycle, s, a)) return -1;
    if (b->read(b->context, s, a, v)) { b->failed = 1; return -1; }
    return record(b, cycle, s, a, *v, 'R');
}
int npu_bus_write(npu_bus *b, uint64_t cycle, npu_space s, uint16_t a, uint8_t v)
{
    if (!valid(b, cycle, s, a)) return -1;
    if (b->write(b->context, s, a, v)) { b->failed = 1; return -1; }
    return record(b, cycle, s, a, v, 'W');
}
