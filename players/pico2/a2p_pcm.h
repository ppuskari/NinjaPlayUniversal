#ifndef NPU_A2P_PCM_H
#define NPU_A2P_PCM_H
#include "ntp_render.h"
/* Proposed M10 A2 extension, not implemented by M10 A1 firmware.
 * Host must keep the input image immutable for the lifetime of the player.
 * No file I/O, allocation, socket, USB, or platform dependencies. */
#define NPU_PCM_RATE 44100u
#define NPU_PCM_MAX_FRAMES 512u
#define NPU_PCM_HEADER 12u
#define NPU_PCM_MAX_REPLY (NPU_PCM_HEADER+NPU_PCM_MAX_FRAMES*4u)
#define NPU_PCM_OPEN 0x10u
#define NPU_PCM_PULL 0x11u
#define NPU_PCM_CLOSE 0x12u
typedef struct {
    ntp_song song;
    ntp_seq seq;
    doc_scan doc;
    npu_bus bus;
    const uint8_t *image;
    size_t image_size;
    int16_t work[NPU_PCM_MAX_FRAMES*2u];
    uint64_t frames;
    uint8_t open;
} npu_a2p_pcm;
/* Single owner. Request/reply buffers must not alias state or each other.
 * Whole 12-byte A2P1 header plus exact payload. On any error close connection;
 * no retry on an engine error. Validate response capacity before advancing.
 * CLOSE leaves waveform state halted. OPEN explicitly starts song from row 0. */
int npu_a2p_pcm_init(npu_a2p_pcm *,const uint8_t *,size_t);
int npu_a2p_pcm_close(npu_a2p_pcm *);
int npu_a2p_pcm_request(npu_a2p_pcm *,const uint8_t *,size_t,
                        uint8_t *,size_t,size_t *);
#endif
