; AUX1 RamWorks probe for real IIe only, ProDOS SYS at $2000.
; No persistent bank reservation. All aux RAM must be idle.
.setcpu "6502"
.segment "CODE"
COUT=$FDED
PRBYTE=$FDDA
KBD=$C000
STRB=$C010
AUXMOVE=$C311
BANK=$C073
AUXADDR=$6000
MLI=$BF00
.macro PRINT msg
.local loop,done
    ldx #0
loop:
    lda msg,x
    beq done
    ora #$80
    stx print_idx
    jsr COUT
    ldx print_idx
    inx
    bne loop
done:
.endmacro
entry:
    cld
    PRINT title
    lda $BF98
    and #$F8
    cmp #$B0
    beq :+
    jmp unsupported
:
    sec
    jsr $FE1F
    bcs :+
    jmp unsupported
:
    lda $FBB3
    cmp #$06
    beq :+
    jmp unsupported
:
    lda $FBC0
    cmp #$EA
    beq confirm
    cmp #$E0
    beq :+
    jmp unsupported
:
    lda $FBDD
    cmp #$02
    bne confirm
    jmp unsupported
confirm:
    PRINT warn
    jsr key
    and #$DF
    cmp #'Y'
    beq :+
    jmp quit
:
    ; Require main RAM read/write and zero page. No forced switch from
    ; an unknown execution environment. $6000 is outside 80STORE windows.
    lda $C013
    ora $C014
    ora $C016
    bpl :+
    jmp unsupported
:
    PRINT working
    php
    sei
    ldx #7
save_zp:
    lda $3C,x
    sta saved_zp,x
    dex
    bpl save_zp
    lda $C017
    sta saved_c3
    sta $C00A
    lda #0
    sta bank
save_loop:
    jsr read_pair
    ldx bank
    lda pair
    sta saved_lo,x
    lda pair+1
    sta saved_hi,x
    inc bank
    bne save_loop
    ; Distinct bank IDs, second byte different from bank zero's original.
    lda saved_hi
    eor #$FF
    sta marker
    lda #1
    sta bank
mark_loop:
    lda bank
    sta pair
    lda marker
    sta pair+1
    jsr write_pair
    inc bank
    bne mark_loop
    ; If bank 0 changed, exclude whichever bank ID actually aliases it.
    jsr read_pair
    lda pair+1
    cmp marker
    bne no_zero_alias
    lda pair
    sta zero_alias
no_zero_alias:
    lda #1
    sta bank
check_loop:
    jsr read_pair
    ldx bank
    cpx zero_alias
    beq next_check
    cpx pair
    bne next_check
    lda pair+1
    cmp marker
    bne next_check
    lda #1
    sta bank_map,x
    inc count
next_check:
    inc bank
    bne check_loop
    ; Restore all saved bytes, including bank 0 last, even if bank
    ; selectors alias. Never leave markers behind on a normal exit.
    lda #1
    sta bank
restore_loop:
    ldx bank
    lda saved_lo,x
    sta pair
    lda saved_hi,x
    sta pair+1
    jsr write_pair
    inc bank
    bne restore_loop
    lda saved_lo
    sta pair
    lda saved_hi
    sta pair+1
    jsr write_pair
    ; Verify restored bytes at every selector.
verify_loop:
    jsr read_pair
    ldx bank
    lda pair
    cmp saved_lo,x
    bne restore_bad
    lda pair+1
    cmp saved_hi,x
    beq verify_next
restore_bad:
    lda #1
    sta restore_fail
verify_next:
    inc bank
    bne verify_loop
    ; Restore bank zero and original slot-3 ROM selection, ZP, IRQ state.
    lda #0
    sta BANK
    lda saved_c3
    bpl :+
    sta $C00B
:
    ldx #7
restore_zp:
    lda saved_zp,x
    sta $3C,x
    dex
    bpl restore_zp
    plp
    PRINT result
    lda count
    jsr PRBYTE
    lda #$8D
    jsr COUT
    lda restore_fail
    beq restored
    PRINT badrestore
    jmp quit
restored:
    PRINT goodrestore
    PRINT mapmsg
    lda #1
    sta bank
map_loop:
    ldx bank
    lda bank_map,x
    beq skip_print
    txa
    jsr PRBYTE
    lda #$A0
    jsr COUT
skip_print:
    inc bank
    bne map_loop
    lda #$8D
    jsr COUT
    jmp quit
unsupported:
    PRINT no_machine
quit:
    PRINT quitmsg
    jsr key
    jsr MLI
    .byte $65
    .word quit_params
    jmp $FF69
key:
    lda KBD
    bpl key
    bit STRB
    and #$7F
    rts
; AUXMOVE: A1 source, A2 inclusive end, A4 destination.
; Main buffers live inside the SYS image, not the aux probe address.
read_pair:
    lda bank
    sta BANK
    lda #<AUXADDR
    sta $3C
    lda #>AUXADDR
    sta $3D
    lda #<(AUXADDR+1)
    sta $3E
    lda #>(AUXADDR+1)
    sta $3F
    lda #<pair
    sta $42
    lda #>pair
    sta $43
    clc
    jsr AUXMOVE
    rts
write_pair:
    lda bank
    sta BANK
    lda #<pair
    sta $3C
    lda #>pair
    sta $3D
    lda #<(pair+1)
    sta $3E
    lda #>(pair+1)
    sta $3F
    lda #<AUXADDR
    sta $42
    lda #>AUXADDR
    sta $43
    sec
    jsr AUXMOVE
    rts
title: .byte "AUX1 RAMWORKS BANK PROBE",13,0
warn: .byte "REAL IIE ONLY. ALL AUX RAM MUST BE IDLE.",13,"NO RAMDISKS OR RESIDENT AUX PROGRAMS.",13,"BANK ZERO REQUIRED AT ENTRY.",13,"2 BYTES PER BANK TEMPORARILY CHANGED.",13,"DO NOT RESET DURING TEST. Y TO RUN: ",0
working: .byte 13,"PROBING AND RESTORING 256 SELECTORS...",13,0
result: .byte "UNIQUE NONZERO BANKS (HEX): $",0
goodrestore: .byte "RESTORE VERIFIED.",13,0
badrestore: .byte "RESTORE VERIFY FAILED. DO NOT REUSE AUX.",13,0
mapmsg: .byte "INDEPENDENT SELECTORS (HEX):",13,0
no_machine: .byte "UNSUPPORTED MACHINE OR MEMORY STATE.",13,0
quitmsg: .byte "PRESS KEY TO RETURN.",13,0
print_idx:.byte 0
bank:.byte 0
count:.byte 0
zero_alias:.byte 0
marker:.byte 0
restore_fail:.byte 0
saved_c3:.byte 0
pair:.res 2,0
saved_zp:.res 8,0
saved_lo:.res 256,0
saved_hi:.res 256,0
bank_map:.res 256,0
quit_params:.byte 4,0
    .word 0
    .byte 0
    .word 0
