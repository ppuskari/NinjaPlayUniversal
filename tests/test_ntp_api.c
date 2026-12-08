#include "ntp_load.h"
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) return EXIT_FAILURE; } while (0)
static ntp_song song;
static uint8_t ram[NTP_DOC_RAM_SIZE];
/* Version zero: one track, one 2-byte resident sample at page 1. */
static uint8_t data[9+1+7+1+256+2] = {
    'n','f','c','!',0,1,1,1,1, 0, 0,2,0,64,15,1,0, 0, 12,1,15,6
};
int main(void)
{
    ntp_cell cell;
    data[sizeof(data)-2]=128; data[sizeof(data)-1]=0;
    CHECK(ntp_load(&song,data,sizeof(data))==NTP_OK);
    CHECK(song.tracks[0].oscillator_count==2 && song.instruments[0].finetune==-1);
    CHECK(ntp_get_cell(&song,0,0,0,&cell)==NTP_OK && cell.note==12 && cell.instrument==1 && cell.effect==15 && cell.parameter==6);
    CHECK(ntp_get_cell(&song,0,63,0,&cell)==NTP_OK && cell.note==0);
    CHECK(ntp_get_cell(&song,1,0,0,&cell)==NTP_RANGE);
    CHECK(ntp_get_cell(&song,0,64,0,&cell)==NTP_RANGE);
    CHECK(ntp_get_cell(&song,0,0,1,&cell)==NTP_RANGE);
    memset(ram,0x55,sizeof(ram));
    CHECK(ntp_prepare_ram(&song,ram,sizeof(ram)-1)==NTP_RANGE && ram[0]==0x55);
    CHECK(ntp_prepare_ram(&song,ram,sizeof(ram))==NTP_OK);
    CHECK(ram[0]==0x55 && ram[255]==0x55 && ram[256]==128 && ram[257]==0 && ram[258]==0x55 && ram[65535]==0x55);
    CHECK(ntp_load(&song,data,sizeof(data)-1)==NTP_TRUNCATED && !song.file.data && !song.track_count);
    CHECK(ntp_get_cell(&song,0,0,0,&cell)==NTP_ARGUMENT);
    CHECK(ntp_prepare_ram(&song,ram,sizeof(ram))==NTP_ARGUMENT);
    return EXIT_SUCCESS;
}
