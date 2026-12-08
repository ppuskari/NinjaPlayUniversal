#include "ntp_seq.h"
#include "doc_scan.h"
#include "ntp_render.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static ntp_song song;static doc_scan doc;static ntp_seq seq;static npu_bus bus;static FILE *out;
static void u16(unsigned v){fputc(v&255,out);fputc((v>>8)&255,out);}
static void u32(uint32_t v){u16(v&65535);u16(v>>16);}
int main(int argc,char **argv){FILE *f;long n;uint8_t *b;unsigned frames=0,limit=48000*120u;int rc=1;int16_t pcm[2048];
 if(argc<3||argc>4)return 2;if(argc==4){long sec=strtol(argv[3],NULL,10);if(sec<1||sec>600)return 2;limit=(unsigned)sec*48000u;}
 f=fopen(argv[1],"rb");if(!f)return 2;if(fseek(f,0,SEEK_END)||(n=ftell(f))<=0||fseek(f,0,SEEK_SET)){fclose(f);return 2;}b=malloc((size_t)n);if(!b){fclose(f);return 2;}if(fread(b,1,(size_t)n,f)!=(size_t)n){fclose(f);free(b);return 2;}fclose(f);
 if(ntp_load(&song,b,(size_t)n)!=NTP_OK||doc_scan_init(&doc,48000)||doc_scan_glu_write(&doc,0,5)||npu_bus_init(&bus,&doc,doc_scan_read,doc_scan_write,NULL)||ntp_seq_start(&seq,&song,&bus,180,0)){fprintf(stderr,"Unsupported NTP or initialization error\n");free(b);return 1;}
 out=fopen(argv[2],"wb");if(!out){free(b);return 2;}fwrite("RIFF",1,4,out);u32(0);fwrite("WAVEfmt ",1,8,out);u32(16);u16(1);u16(2);u32(48000);u32(192000);u16(4);u16(16);fwrite("data",1,4,out);u32(0);
 while(seq.playing&&frames<limit){size_t n,i,cap=limit-frames>1024?1024:limit-frames;if(ntp_render_frames(&seq,&doc,pcm,cap,&n))goto done;for(i=0;i<n*2;i++)u16((uint16_t)pcm[i]);frames+=(unsigned)n;}
 if(ferror(out)||fseek(out,4,SEEK_SET))goto done;u32(36+frames*4);if(fseek(out,40,SEEK_SET))goto done;u32(frames*4);if(ferror(out))goto done;
 fprintf(stderr,"%u frames, %llu timer ticks, %llu rows, %s\n",frames,(unsigned long long)seq.ticks,(unsigned long long)seq.rows,seq.playing?"time limit":"song ended");fprintf(stderr,"stream: %llu IRQs, %llu bytes copied\n",(unsigned long long)seq.stream_irqs,(unsigned long long)seq.stream_bytes);rc=0;
 done:if(fclose(out))rc=1;if(rc)remove(argv[2]);free(b);return rc;
}
