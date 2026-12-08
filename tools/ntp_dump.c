#include "ntp_load.h"
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
static void hex(ntp_span s) { size_t i; for(i=0;i<s.length;i++) printf("%02x",(unsigned)s.data[i]); }
static uint32_t hash(const uint8_t *p,size_t n) { uint32_t h=2166136261u; while(n--) h=(h^*p++)*16777619u; return h; }
static ntp_song song;
static uint8_t ram[NTP_DOC_RAM_SIZE];
int main(int argc,char **argv)
{
    FILE *f; long n; uint8_t *b; unsigned i,p,r,t; ntp_result e; uint32_t h=2166136261u;
    if(argc!=2 && argc!=3) return 2;
    f=fopen(argv[1],"rb"); if(!f) return 2;
    if(fseek(f,0,SEEK_END) || (n=ftell(f))<0 || (uintmax_t)n>SIZE_MAX || fseek(f,0,SEEK_SET)) { fclose(f); return 2; }
    b=malloc(n?(size_t)n:1); if(!b) { fclose(f); return 2; }
    if(fread(b,1,(size_t)n,f)!=(size_t)n) { free(b); fclose(f); return 2; }
    fclose(f);
    e=ntp_load(&song,b,(size_t)n);
    if(e!=NTP_OK) { fprintf(stderr,"NTP error %d\n",(int)e); free(b); return 1; }
    printf("H %u %u %u %u %u %zu ",song.version,song.track_count,song.instrument_count,song.pattern_count,song.order_count,(size_t)(song.patterns.data-b)); hex(song.title); puts("");
    for(i=0;i<song.track_count;i++) { ntp_track *x=&song.tracks[i]; printf("T %u %u %u %u\n",x->channel,x->stream_page,x->oscillator,x->oscillator_count); }
    for(i=0;i<song.instrument_count;i++) { ntp_instrument *x=&song.instruments[i]; printf("I %u %" PRIu32 " %" PRIu32 " %" PRIu32 " %u %u %d %u %u %zu %" PRIu32 " ",x->type,x->length,x->repeat_position,x->repeat_length,x->volume,x->finetune_raw,x->finetune,x->doc_page,x->doc_size,(size_t)(x->sample.data-b),hash(x->sample.data,x->sample.length)); hex(x->name); puts(""); }
    printf("O "); hex(song.order); puts("");
    for(p=0;p<song.pattern_count;p++) for(r=0;r<64;r++) for(t=0;t<song.track_count;t++) {
        ntp_cell c; if(ntp_get_cell(&song,p,r,t,&c)!=NTP_OK) {free(b);return 2;}
        h=(h^c.note)*16777619u; h=(h^c.instrument)*16777619u; h=(h^c.effect)*16777619u; h=(h^c.parameter)*16777619u;
    }
    if(ntp_prepare_ram(&song,ram,sizeof(ram))!=NTP_OK) {free(b);return 2;}
    printf("P %" PRIu32 "\nD %" PRIu32 "\n",h,hash(ram,sizeof(ram)));
    if(argc==3) {
        int ok; f=fopen(argv[2],"wb"); if(!f) {free(b);return 2;}
        ok=fwrite(ram,1,sizeof(ram),f)==sizeof(ram);
        if(fclose(f)!=0 || !ok) {free(b);return 2;}
    }
    free(b); return 0;
}
