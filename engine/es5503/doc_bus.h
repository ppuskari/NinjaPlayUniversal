#ifndef NPU_DOC_BUS_H
#define NPU_DOC_BUS_H
#include <stdint.h>
#include <stdio.h>

/* Logical DOC transaction boundary, not Apple II slot or IIgs MMIO. */
typedef enum { NPU_REG, NPU_WAVE } npu_space;
typedef int (*npu_read_fn)(void *, npu_space, uint16_t, uint8_t *);
typedef int (*npu_write_fn)(void *, npu_space, uint16_t, uint8_t);
typedef struct {
    void *context;
    npu_read_fn read;
    npu_write_fn write;
    FILE *trace;
    uint64_t last_cycle;
    int started;
    int failed;
} npu_bus;

/* Caller owns trace stream and backend; cycle units fixed by capture manifest.
 * Equal cycle timestamps are allowed and ordered by file position.
 * Return 0 on success, -1 on invalid input or any failure. A failed bus
 * is latched; do not retry the last operation (backend may have accepted it). */
int npu_bus_init(npu_bus *, void *, npu_read_fn, npu_write_fn, FILE *);
int npu_bus_read(npu_bus *, uint64_t, npu_space, uint16_t, uint8_t *);
int npu_bus_write(npu_bus *, uint64_t, npu_space, uint16_t, uint8_t);
#endif
