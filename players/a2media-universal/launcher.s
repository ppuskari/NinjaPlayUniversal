.setcpu "6502"
.macpack longbranch
.include "abi.inc"
MLI=$bf00
COUT=$fded
KBD=$c000
STROBE=$c010
.import __RESIDENT_LOAD__, __RESIDENT_RUN__, __RESIDENT_SIZE__
.macro PRINT msg
    lda #<msg
    ldx #>msg
    jsr print
.endmacro
.segment "BOOT"
boot:
    cld
    ; Never steal existing memory: resident $0800-$13ff, OPEN buffer $1400-$17ff.
    lda $bf59
    ora $bf5a
    bne no_ram
    ldx #0
    ldy #>(__RESIDENT_SIZE__+$ff)
copy:
src:lda __RESIDENT_LOAD__,x
dst:sta __RESIDENT_RUN__,x
    inx
    bne copy
    inc src+2
    inc dst+2
    dey
    bne copy
    lda #$ff
    sta $bf59
    lda #$f0
    sta $bf5a
    jmp init
no_ram:
    ldx #0
:   lda failmsg,x
    beq :+
    ora #$80
    jsr COUT
    inx
    bne :-
:   jsr MLI
    .byte $65
    .word boot_quit
    jmp $ff69
boot_quit: .byte 4,0,0,0,0,0,0
failmsg: .byte 13,"A2MEDIA: LOW RAM BUSY.",13,0

.segment "RESIDENT"
    jmp returned
media: .byte 2
doc: .byte 4
mcu_copy: .byte 1
cache: .byte 0
stale: .byte 0
display: .byte 0
.assert media=U_MEDIA, lderror, "media ABI"
.assert doc=U_DOC, lderror, "doc ABI"
.assert mcu_copy=U_COPY, lderror, "copy ABI"
.assert cache=U_CACHE, lderror, "cache ABI"
.assert stale=U_STALE, lderror, "stale ABI"
.assert display=U_DISPLAY, lderror, "display ABI"
init:
    tsx
    stx saved_sp
    lda $bf98
    bmi native80
    PRINT display_prompt
display_key:
    jsr key
    cmp #'V'
    beq videx
    cmp #'4'
    bne display_key
    lda #2
    sta display
    jsr $fe93
    jsr $fe89
    bit $c058
    jmp menu
videx:
    inc display
    bit $cfff
    lda #$8c
    jsr $c300
    jmp menu
native80:
    sta $c00a
    jsr $c300
    lda #$92
    jsr COUT
    jmp menu
returned:
    cld
    ldx saved_sp
    txs
menu:
    lda display
    cmp #2
    bne :+
    jsr $fc58
    jmp menu_text
:   lda #12
    jsr out
menu_text:
    PRINT title
    lda media
    jsr digit
    PRINT doc_label
    lda doc
    jsr digit
    PRINT copy_label
    lda mcu_copy
    jsr yn
    PRINT cache_label
    ldx cache
    lda cache_names,x
    jsr out
    PRINT stale_label
    lda stale
    jsr yn
    PRINT choose_label
key_loop:
    jsr key
    cmp #'Q'
    jeq quit
    cmp #$1b
    jeq quit
    cmp #'L'
    beq edit_media
    cmp #'S'
    beq edit_doc
    cmp #'M'
    beq toggle_copy
    cmp #'C'
    beq cycle_cache
    cmp #'T'
    beq toggle_stale
    cmp #'1'
    bcc key_loop
    cmp #'4'
    bcs key_loop
    and #$0f
    sta mode
    cmp #2
    jeq launch
    lda display
    cmp #2
    jeq need80
    lda mode
    cmp #1
    jne launch
    lda media
    cmp doc
    jeq same_slot
    jmp launch
edit_media:
    PRINT slot_prompt
    jsr slot
    bcs menu_jump
    sta media
menu_jump:
    jmp menu
edit_doc:
    PRINT slot_prompt
    jsr slot
    bcs menu_jump
    sta doc
    jmp menu
toggle_copy:
    lda mcu_copy
    eor #1
    sta mcu_copy
    jmp menu
cycle_cache:
    inc cache
    lda cache
    cmp #3
    bcc menu_jump
    lda #0
    sta cache
    jmp menu
toggle_stale:
    lda stale
    eor #1
    sta stale
    beq menu_jump
    PRINT stale_warn
    jsr key
    cmp #'Y'
    beq menu_jump
    lda #0
    sta stale
    jmp menu
slot:
    jsr key
    cmp #'1'
    bcc bad_slot
    cmp #'8'
    bcs bad_slot
    and #7
    clc
    rts
bad_slot:
    sec
    rts
need80:
    PRINT need80_msg
    jmp wait_menu
same_slot:
    PRINT same_msg
    jmp wait_menu
launch:
    ; Use current ProDOS prefix (the package contains all three siblings).
    ; The module region must be free in the system map. NTP temporarily
    ; owns its own song/cache pages and frees them before returning.
    ldx #0
:   lda $bf5c,x
    jne module_ram
    inx
    cpx #9
    bne :-
    lda $bf65
    and #$fc
    jne module_ram
    ldx mode
    lda paths_lo-1,x
    sta file_path
    lda paths_hi-1,x
    sta file_path+1
    jsr MLI
    .byte $c8
    .word open_pb
    jcs load_failed
    lda ref
    sta eof_ref
    sta read_ref
    sta close_ref
    lda #0
    sta load_error
    jsr MLI
    .byte $d1
    .word eof_pb
    bcs bad_read
    lda eof_len+2
    bne bad_read
    lda eof_len+1
    cmp #$4e
    bcc :+
    bne bad_read
    lda eof_len
    bne bad_read
:   lda eof_len+1
    bne :+
    lda eof_len
    cmp #9
    bcc bad_read
:   lda eof_len
    sta count
    lda eof_len+1
    sta count+1
    jsr MLI
    .byte $ca
    .word read_pb
    bcs bad_read
    lda actual
    cmp count
    bne bad_read
    lda actual+1
    cmp count+1
    beq close_file
bad_read:
    inc load_error
close_file:
    jsr MLI
    .byte $cc
    .word close_pb
    bcc closed
    PRINT close_msg
:   jsr key
    cmp #'R'
    bne :-
    jmp close_file
closed:
    lda load_error
    bne load_failed
    lda $2000
    cmp #$4c
    bne load_failed
    ldx #3
:   lda $2003,x
    cmp magic,x
    bne load_failed
    dex
    bpl :-
    lda $2007
    cmp mode
    bne load_failed
    lda $2002
    cmp #$20
    bcc load_failed
    cmp #$6e
    bcs load_failed
    ldx saved_sp
    txs
    jmp $2000
module_ram:
    PRINT module_ram_msg
    jmp wait_menu
load_failed:
    PRINT load_msg
wait_menu:
    jsr key
    jmp menu
quit:
    lda display
    beq :+
    jsr $fe93
    jsr $fe89
    bit $c058
    jmp free_ram
:   lda #$95
    jsr COUT
free_ram:
    lda #0
    sta $bf59
    lda $bf5a
    and #$0f
    sta $bf5a
    jsr MLI
    .byte $65
    .word quit_pb
    jmp $ff69
key:
    lda KBD
    bpl key
    bit STROBE
    and #$7f
    cmp #'a'
    bcc :+
    cmp #'z'+1
    bcs :+
    and #$df
:   rts
digit:
    ora #$30
    jmp out
yn:
    cmp #0
    beq :+
    lda #'Y'
    jmp out
:   lda #'N'
out:
    pha
    txa
    pha
    tya
    pha
    tsx
    lda $0103,x
    ora #$80
    jsr COUT
    pla
    tay
    pla
    tax
    pla
    rts
print:
    sta pchar+1
    stx pchar+2
pchar:
    lda $ffff
    beq :+
    jsr out
    inc pchar+1
    bne pchar
    inc pchar+2
    jmp pchar
:   rts
title: .byte "A2MEDIA UNIVERSAL 1.0 P8",13,13,"1 NTP  2 MOD  3 INTERNET RADIO",13,13,"L MEDIA SLOT: ",0
doc_label: .byte "   S DOC SLOT: ",0
copy_label: .byte 13,"M MCU COPY: ",0
cache_label: .byte "   C CACHE: ",0
stale_label: .byte 13,"T STALE TIMER: ",0
choose_label: .byte 13,"CACHE D=DISK B=DEMAND A=PREFETCH",13,"NTP AUX REQUIRES CONFIRMATION.",13,13,"SELECT PLAYER OR CONFIGURE ABOVE.",13,"Q / ESC = EXIT TO PRODOS",13,0
cache_names: .byte "DBA"
display_prompt: .byte 13,"V VIDEX SLOT 3 / 4 NATIVE 40: ",0
slot_prompt: .byte 13,"SLOT 1-7 (ESC CANCEL): ",0
stale_warn: .byte 13,"TIMER OVERRIDE: NO OTHER USER. Y? ",0
need80_msg: .byte 13,"NTP/RADIO REQUIRE 80 COL IN V1.",13,"ANY KEY TO RETURN.",13,0
same_msg: .byte 13,"NTP SLOTS MUST DIFFER. ANY KEY.",13,0
module_ram_msg: .byte 13,"MODULE RAM BUSY. ANY KEY.",13,0
load_msg: .byte 13,"MODULE LOAD/ABI FAILED. ANY KEY.",13,0
close_msg: .byte 13,"FILE CLOSE FAILED. R TO RETRY.",13,0
ntp_path: .byte 9,"A2NTP.BIN"
mod_path: .byte 9,"A2MOD.BIN"
radio_path: .byte 11,"A2RADIO.BIN"
paths_lo: .byte <ntp_path,<mod_path,<radio_path
paths_hi: .byte >ntp_path,>mod_path,>radio_path
magic: .byte "A2U1"
saved_sp: .byte 0
mode: .byte 0
load_error: .byte 0
open_pb: .byte 3
file_path: .word 0
    .word $1400
ref: .byte 0
eof_pb: .byte 2
eof_ref: .byte 0
eof_len: .byte 0,0,0
read_pb: .byte 4
read_ref: .byte 0
    .word $2000
count: .word 0
actual: .word 0
close_pb: .byte 1
close_ref: .byte 0
quit_pb: .byte 4,0,0,0,0,0,0
