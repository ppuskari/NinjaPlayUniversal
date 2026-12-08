#ifndef NPU_NTP_LOAD_H
#define NPU_NTP_LOAD_H
#include <stddef.h>
#include <stdint.h>

#define NTP_DOC_RAM_SIZE 65536u
#define NTP_MAX_TRACKS 31u
#define NTP_MAX_INSTRUMENTS 255u

typedef enum { NTP_OK, NTP_ARGUMENT, NTP_TRUNCATED, NTP_FORMAT, NTP_RANGE } ntp_result;
typedef struct { const uint8_t *data; size_t length; } ntp_span;
typedef struct { uint8_t channel, stream_page, oscillator, oscillator_count; } ntp_track;
typedef struct {
    uint8_t type, volume, finetune_raw, doc_page, doc_size;
    int8_t finetune;
    uint32_t length, repeat_position, repeat_length;
    ntp_span name, sample;
} ntp_instrument;
typedef struct { uint8_t note, instrument, effect, parameter; } ntp_cell;
typedef struct {
    uint8_t version, track_count, instrument_count, pattern_count, order_count;
    ntp_span file, title, order, patterns;
    ntp_track tracks[NTP_MAX_TRACKS];
    ntp_instrument instruments[NTP_MAX_INSTRUMENTS];
} ntp_song;

/* Caller owns the input, which must remain alive and unchanged until the last
 * use of the song. No allocation or I/O. On failure the song is cleared.
 * Strict framing: trailing bytes rejected. This is not effect/loop validation. */
ntp_result ntp_load(ntp_song *song, const uint8_t *data, size_t size);
/* Pattern number (not order index), row 0..63, track zero-based. */
ntp_result ntp_get_cell(const ntp_song *song, unsigned pattern, unsigned row,
                        unsigned track, ntp_cell *cell);
/* Copy resident samples in file order exactly as stored; timer initialization
 * is a sequencer responsibility. Other bytes remain unchanged. RAM must not
 * overlap the borrowed file. Streamed samples are retained as file spans. */
ntp_result ntp_prepare_ram(const ntp_song *song, uint8_t *ram, size_t size);
#endif
