; SMM3 staging diagnostic, NMOS 6502, ProDOS SYS $2000.
; No DOC writes, no source-file writes. Any ProDOS pathname is accepted.
.setcpu "6502"
.segment "CODE"
MLI=$BF00
COUT=$FDED
KBD=$C000
STRB=$C010
MB=$C0B0
BUF=$6000
IOBUF=$B000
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
    lda MB
    cmp #'M'
    beq :+
    jmp no_mailbox
:
    lda MB+1
    cmp #'B'
    beq :+
    jmp no_mailbox
:
    lda MB+2
    cmp #1
    beq :+
    jmp no_mailbox
:
    lda #$30
    jsr command
    bcc :+
    jmp no_mailbox
:
    cmp #$53
    beq :+
    jmp no_mailbox
:
    ; ProDOS bitmap: 1=protected, 0=available for MLI READ/OPEN.
    lda $BF64
    and #$80
    beq :+
    jmp no_memory
:
    lda $BF6E
    and #$F0
    beq :+
    jmp no_memory
:
    PRINT path_msg
path_loop:
    jsr key
    cmp #$1b
    bne :+
    jmp quit
:
    cmp #13
    beq open_file
    cmp #8
    bne :+
    lda path
    beq path_loop
    dec path
    lda #$88
    jsr COUT
    jmp path_loop
:
    cmp #32
    bcc path_loop
    ldx path
    cpx #64
    bcs path_loop
    cmp #'a'
    bcc :+
    cmp #'z'+1
    bcs :+
    and #$df
:
    inx
    sta path,x
    stx path
    ora #$80
    jsr COUT
    jmp path_loop
open_file:
    lda #$8d
    jsr COUT
    lda path
    bne :+
    jmp quit
:
    lda path
    cmp #1
    bne normal_open
    lda path+1
    cmp #'!'
    bne normal_open
    lda #1
    sta direct_mode
    lda #0
    sta eof
    sta eof+1
    lda #$48
    sta eof+2
    jmp size_ok
normal_open:
    lda #$c8
    sta mli_op
    jsr MLI
    .byte $c8
    .word open_params
    bcc :+
    jmp disk_error
:
    lda #1
    sta opened
    lda file_ref
    sta eof_ref
    sta read_ref
    sta close_ref
    lda #$d1
    sta mli_op
    jsr MLI
    .byte $d1
    .word eof_params
    bcc :+
    jmp disk_error
:
    ; Only size range 9..$4C0000; allocator may have less available.
    lda eof+2
    cmp #$4c
    bcc size_low
    bne bad_size
    lda eof
    ora eof+1
    bne bad_size
size_low:
    lda eof+2
    ora eof+1
    bne size_ok
    lda eof
    cmp #9
    bcs size_ok
bad_size:
    PRINT size_msg
    jmp cleanup
size_ok:
    lda eof
    sta remaining
    sta MB+8
    lda eof+1
    sta remaining+1
    sta MB+9
    lda eof+2
    sta remaining+2
    sta MB+10
    lda #0
    sta MB+11
    lda #$31
    jsr command
    bcc :+
    jmp uncertain
:
    cmp #0
    beq :+
    pha
    PRINT allocation_msg
    pla
    jsr print_error_byte
    jmp cleanup
:
    lda #1
    sta owned
    PRINT loading_msg
    lda direct_mode
    beq :+
    jmp generate
:
    lda #$ff
    ldx #3
init_crc:
    sta crc,x
    dex
    bpl init_crc
next_chunk:
    lda remaining+1
    ora remaining+2
    beq partial
    lda #0
    sta request
    lda #1
    sta request+1
    bne read
partial:
    lda remaining
    bne :+
    jmp finish_upload
:
    sta request
    lda #0
    sta request+1
read:
    lda #$ca
    sta mli_op
    jsr MLI
    .byte $ca
    .word read_params
    bcc :+
    jmp disk_error
:
    lda actual
    cmp request
    bne short_read
    lda actual+1
    cmp request+1
    beq :+
short_read:
    PRINT short_msg
    jmp cleanup
:
    lda #0
    sta byte_index
push_byte:
    lda KBD
    bpl :+
    bit STRB
    and #$7f
    cmp #$1b
    bne :+
    jmp cleanup
:
    ; Bounded FIFO wait; preserve index across wait.
    ldx #0
    ldy #0
wait_fifo:
    lda MB+3
    and #2
    bne fifo_ready
    dey
    bne wait_fifo
    dex
    bne wait_fifo
    jmp uncertain
fifo_ready:
    ldy byte_index
    lda BUF,y
    sta MB+5
    eor crc
    tax
    lda crc+1
    eor crc_t0,x
    sta crc
    lda crc+2
    eor crc_t1,x
    sta crc+1
    lda crc+3
    eor crc_t2,x
    sta crc+2
    lda crc_t3,x
    sta crc+3
    inc byte_index
    lda byte_index
    cmp request
    bne push_byte
    sec
    lda remaining
    sbc request
    sta remaining
    lda remaining+1
    sbc request+1
    sta remaining+1
    lda remaining+2
    sbc #0
    sta remaining+2
    lda remaining
    ora remaining+1
    bne no_dot
    lda #$ae
    jsr COUT
no_dot:
    inc chunk_count
    lda chunk_count
    and #15
    bne :+
    jsr checkpoint
:
    jmp next_chunk
generate:
    PRINT generate_msg
generate_loop:
    jsr esc_check
    lda #$37
    jsr command
    bcc :+
    jmp uncertain
:
    cmp #$54
    beq generated
    cmp #0
    beq :+
    jmp diag_error
:
    jsr step_dot
    jmp generate_loop
generated:
    ; CRC32 of 0x480000 bytes: x xor x>>8 xor x>>16 xor x>>24.
    lda #$38
    sta crc
    lda #$86
    sta crc+1
    lda #$b2
    sta crc+2
    lda #$b9
    sta crc+3
finish_upload:
    ; Send CRC32 via transfer-size write registers, then COMMIT.
    lda crc
    eor #$ff
    sta MB+8
    lda crc+1
    eor #$ff
    sta MB+9
    lda crc+2
    eor #$ff
    sta MB+10
    lda crc+3
    eor #$ff
    sta MB+11
    lda #$32
    jsr command
    bcc :+
    jmp uncertain
:
    cmp #0
    beq :+
    pha
    PRINT verify_msg
    pla
    jsr print_error_byte
    jmp cleanup
:
    lda opened
    beq scan_start
    jsr close_file
    bcc scan_start
    jmp disk_error
scan_start:
    PRINT scan_msg
    lda #0
    sta step_count
scan_loop:
    jsr esc_check
    lda #$38
    jsr command
    bcc :+
    jmp uncertain
:
    cmp #$54
    beq scan_pass
    cmp #0
    beq :+
    jmp diag_error
:
    jsr step_dot
    jmp scan_loop
scan_pass:
    PRINT pass_msg
    jsr key
    jmp cleanup
diag_error:
    pha
    PRINT diag_msg
    pla
    jsr print_error_byte
    jmp cleanup
; checkpoint is called by JSR: unwind the caller frame on error.
checkpoint:
    sec
    lda eof
    sbc remaining
    sta MB+8
    lda eof+1
    sbc remaining+1
    sta MB+9
    lda eof+2
    sbc remaining+2
    sta MB+10
    lda #0
    sta MB+11
    lda #$36
    jsr command
    bcc check_result
    pla
    pla
    jmp uncertain
check_result:
    cmp #0
    beq check_ok
    tax
    pla
    pla
    txa
    jmp diag_error
check_ok:
    rts
esc_check:
    lda KBD
    bpl esc_return
    bit STRB
    and #$7f
    cmp #$1b
    bne esc_return
    pla
    pla
    jmp cleanup
esc_return:
    rts
step_dot:
    inc step_count
    lda step_count
    and #63
    bne :+
    lda #$ae
    jsr COUT
:
    rts
disk_error:
    pha
    PRINT disk_msg
    pla
    jsr $FDDA
    PRINT op_msg
    lda mli_op
    jsr print_error_byte
    jmp cleanup
no_mailbox:
    PRINT mb_msg
    jmp quit
no_memory:
    PRINT mem_msg
    jmp quit
uncertain:
    PRINT timeout_msg
    lda command_byte
    jsr print_error_byte
cleanup:
    lda opened
    beq :+
    jsr close_file
:
    lda owned
    beq quit
    lda #$34
    jsr command
    bcs release_failed
    cmp #0
    bne release_failed
    lda #0
    sta owned
    PRINT release_msg
    jmp quit
release_failed:
    PRINT release_error_msg
quit:
    PRINT quit_msg
    jsr key
    jsr MLI
    .byte $65
    .word quit_params
    jmp $FF69
print_error_byte:
    jsr $FDDA
    lda #$8d
    jmp COUT
close_file:
    lda #$cc
    sta mli_op
    jsr MLI
    .byte $cc
    .word close_params
    bcs :+
    lda #0
    sta opened
    clc
:
    rts
key:
    lda KBD
    bpl key
    bit STRB
    and #$7f
    rts
; A=command; C=timeout/rejected, A=result on success.
command:
    sta command_byte
    jsr idle
    bcs command_bad
    lda MB+10
    clc
    adc #1
    sta expected_seq
    lda command_byte
    sta MB+4
    jsr idle
    bcs command_bad
    lda MB+11
    cmp expected_seq
    bne command_bad
    lda MB+12
    clc
    rts
command_bad:
    sec
    rts
idle:
    ldx #0
    ldy #0
idle_loop:
    lda MB+3
    and #4
    beq idle_ready
    dey
    bne idle_loop
    dex
    bne idle_loop
    sec
    rts
idle_ready:
    lda MB+3
    and #$40
    bne command_bad
    clc
    rts
title: .byte "SMM3 R3 NTP / SDRAM DIAGNOSTIC",13,0
path_msg: .byte "PRODOS PATH OR ! FOR DIRECT 4.5M: ",0
size_msg: .byte "FILE OUTSIDE 9..4.75 MIB RANGE.",13,0
allocation_msg: .byte "SMM BEGIN RESULT $",0
loading_msg: .byte "LOADING AND CHECKING SDRAM. ESC ABORTS.",13,0
short_msg: .byte "SHORT PRODOS READ.",13,0
disk_msg: .byte "PRODOS ERROR $",0
op_msg: .byte " MLI $",0
mb_msg: .byte "SMM3 MAILBOX NOT AVAILABLE.",13,0
mem_msg: .byte "PRODOS BUFFER MEMORY NOT AVAILABLE.",13,0
timeout_msg: .byte "MAILBOX TIMEOUT; LAST COMMAND $",0
verify_msg: .byte "SMM COMMIT RESULT $",0
generate_msg: .byte 13,"MCU DIRECT 4.5M TEST. ESC ABORTS.",13,0
scan_msg: .byte 13,"FULL SDRAM READBACK. ESC ABORTS.",13,0
diag_msg: .byte 13,"SMM CHECK/SCAN RESULT $",0
pass_msg: .byte 13,"WHOLE FILE VERIFIED. ALLOCATION HELD.",13,"PRESS KEY TO RELEASE.",13,0
release_msg: .byte "SDRAM ALLOCATION RELEASED.",13,0
release_error_msg: .byte "RELEASE NOT ACKED. CHECK MCU/RESET.",13,0
quit_msg: .byte "PRESS KEY TO RETURN.",13,0
print_idx:.byte 0
opened:.byte 0
owned:.byte 0
byte_index:.byte 0
chunk_count:.byte 0
step_count:.byte 0
direct_mode:.byte 0
command_byte:.byte 0
mli_op:.byte 0
expected_seq:.byte 0
crc:.res 4,0
remaining:.res 3,0
path:.res 65,0
open_params:.byte 3
    .word path,IOBUF
file_ref:.byte 0
eof_params:.byte 2
eof_ref:.byte 0
eof:.res 3,0
read_params:.byte 4
read_ref:.byte 0
    .word BUF
request:.word 0
actual:.word 0
close_params:.byte 1
close_ref:.byte 0
quit_params:.byte 4,0
    .word 0
    .byte 0
    .word 0
.include "smm_crc.inc"
