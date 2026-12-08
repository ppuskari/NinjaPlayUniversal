#include "doc_bus.h"
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) return EXIT_FAILURE; } while (0)
typedef struct { uint8_t regs[256], wave[65536]; } memory;
static int rd(void *p, npu_space s, uint16_t a, uint8_t *v)
{ memory *m = p; *v = s == NPU_REG ? m->regs[a] : m->wave[a]; return 0; }
static int wr(void *p, npu_space s, uint16_t a, uint8_t v)
{ memory *m = p; if (s == NPU_REG) m->regs[a] = v; else m->wave[a] = v; return 0; }
int main(void)
{
    static memory m;
    npu_bus b;
    uint8_t v;
    CHECK(npu_bus_init(&b, &m, rd, wr, stdout) == 0);
    CHECK(npu_bus_write(&b, 0, NPU_WAVE, 65535, 128) == 0);
    CHECK(npu_bus_write(&b, 10, NPU_REG, 0, 42) == 0);
    CHECK(npu_bus_read(&b, 10, NPU_REG, 0, &v) == 0 && v == 42);
    CHECK(npu_bus_read(&b, 11, NPU_WAVE, 65535, &v) == 0 && v == 128);
    CHECK(npu_bus_write(&b, 9, NPU_REG, 0, 99) == -1 && m.regs[0] == 42);
    CHECK(npu_bus_write(&b, 12, NPU_REG, 0, 99) == -1);
    CHECK(npu_bus_init(&b, &m, rd, wr, NULL) == 0);
    CHECK(npu_bus_write(&b, 0, NPU_REG, 256, 0) == -1);
    CHECK(fflush(stdout) == 0);
    return EXIT_SUCCESS;
}
