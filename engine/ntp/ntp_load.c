#include "ntp_load.h"
#include <string.h>

typedef struct { const uint8_t *p; size_t left; } cursor;
static int take(cursor *c, size_t n, ntp_span *s)
{
    if (n > c->left) return 0;
    s->data = c->p; s->length = n; c->p += n; c->left -= n;
    return 1;
}
static int number(cursor *c, unsigned n, uint32_t *v)
{
    ntp_span s; unsigned i;
    if (!take(c,n,&s)) return 0;
    *v = 0;
    for (i=0;i<n;i++) *v |= (uint32_t)s.data[i] << (8u*i);
    return 1;
}
static int name(cursor *c, ntp_span *s)
{
    uint32_t n;
    return number(c,1,&n) && take(c,(size_t)n,s);
}
#define BYTE(field) do { if (!number(&c,1,&v)) goto truncated; (field)=(uint8_t)v; } while (0)
#define NUM(field,n) do { if (!number(&c,(n),&(field))) goto truncated; } while (0)
ntp_result ntp_load(ntp_song *s, const uint8_t *data, size_t size)
{
    cursor c; ntp_span magic; uint32_t v, used=0; unsigned i,j;
    ntp_result err=NTP_FORMAT;
    if (!s) return NTP_ARGUMENT;
    memset(s,0,sizeof(*s));
    if (!data) return NTP_ARGUMENT;
    c.p=data; c.left=size;
    if (!take(&c,4,&magic)) goto truncated;
    if (memcmp(magic.data,"nfc!",4)) goto fail;
    BYTE(s->version); BYTE(s->track_count); BYTE(s->instrument_count);
    BYTE(s->pattern_count); BYTE(s->order_count);
    if (s->version>2 || !s->track_count || s->track_count>NTP_MAX_TRACKS ||
        !s->instrument_count || !s->pattern_count || !s->order_count) goto fail;
    if (s->version==2 && !name(&c,&s->title)) goto truncated;
    err=NTP_RANGE;
    for (i=0;i<s->track_count;i++) {
        ntp_track *t=&s->tracks[i]; uint8_t raw;
        BYTE(t->channel);
        if (t->channel>7) goto fail;
        if (s->version) BYTE(t->stream_page);
        if (s->version==2) {
            BYTE(raw);
            if (raw&0x60u) goto fail;
            t->oscillator=raw&31u; t->oscillator_count=(uint8_t)(1u+(raw>>7));
        } else { t->oscillator=(uint8_t)(2u*i); t->oscillator_count=2; }
        if ((unsigned)t->oscillator+t->oscillator_count>31u) goto fail;
        for (j=0;j<t->oscillator_count;j++) {
            uint32_t bit=UINT32_C(1)<<(t->oscillator+j);
            if (used&bit) goto fail;
            used|=bit;
        }
    }
    for (i=0;i<s->instrument_count;i++) {
        ntp_instrument *a=&s->instruments[i];
        BYTE(a->type); NUM(a->length,s->version?3:2);
        if (s->version) { NUM(a->repeat_position,3); NUM(a->repeat_length,3); }
        BYTE(a->volume); BYTE(a->finetune_raw); BYTE(a->doc_page); BYTE(a->doc_size);
        a->finetune=(int8_t)((int)(a->finetune_raw&15u)-((a->finetune_raw&8u)?16:0));
        if (a->type>(s->version?15u:7u) || a->volume>64u) goto fail;
        if (!(a->type&8u) && a->length>NTP_DOC_RAM_SIZE-(uint32_t)a->doc_page*256u) goto fail;
        if (s->version==2 && !name(&c,&a->name)) goto truncated;
    }
    if (!take(&c,s->order_count,&s->order)) goto truncated;
    for (i=0;i<s->order_count;i++) if (s->order.data[i]>=s->pattern_count) goto fail;
#if SIZE_MAX < UINT32_MAX
    if ((uint32_t)s->pattern_count*s->track_count*256u>SIZE_MAX) goto fail;
#endif
    if (!take(&c,(size_t)s->pattern_count*s->track_count*256u,&s->patterns)) goto truncated;
    for (i=0;i<s->instrument_count;i++) {
        ntp_instrument *a=&s->instruments[i];
#if SIZE_MAX < UINT32_MAX
        if (a->length>SIZE_MAX) goto fail;
#endif
        if (!take(&c,(size_t)a->length,&a->sample)) goto truncated;
    }
    err=NTP_FORMAT;
    if (c.left) goto fail;
    s->file.data=data; s->file.length=size;
    return NTP_OK;
truncated: err=NTP_TRUNCATED;
fail: memset(s,0,sizeof(*s)); return err;
}
#undef BYTE
#undef NUM
ntp_result ntp_get_cell(const ntp_song *s,unsigned p,unsigned r,unsigned t,ntp_cell *out)
{
    size_t offset; const uint8_t *b;
    if (!s || !out || !s->file.data) return NTP_ARGUMENT;
    if (p>=s->pattern_count || r>=64 || t>=s->track_count) return NTP_RANGE;
    offset=(((size_t)p*64+r)*s->track_count+t)*4;
    if (!s->patterns.data || offset>s->patterns.length || s->patterns.length-offset<4) return NTP_RANGE;
    b=s->patterns.data+offset;
    out->note=b[0]; out->instrument=b[1]; out->effect=b[2]; out->parameter=b[3];
    return NTP_OK;
}
ntp_result ntp_prepare_ram(const ntp_song *s,uint8_t *ram,size_t size)
{
    unsigned i;
    if (!s || !s->file.data || !ram) return NTP_ARGUMENT;
    if (size<NTP_DOC_RAM_SIZE) return NTP_RANGE;
    for (i=0;i<s->instrument_count;i++) {
        const ntp_instrument *a=&s->instruments[i];
        if (!(a->type&8u) && (!a->sample.data || a->sample.length!=a->length ||
            a->length>NTP_DOC_RAM_SIZE-(uint32_t)a->doc_page*256u)) return NTP_RANGE;
    }
    for (i=0;i<s->instrument_count;i++) {
        const ntp_instrument *a=&s->instruments[i];
        if (!(a->type&8u)) memcpy(ram+(size_t)a->doc_page*256u,a->sample.data,a->sample.length);
    }
    return NTP_OK;
}
