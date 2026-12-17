#!/usr/bin/env python3
"""Build the launcher and three private NMOS BIN overlays from frozen engines."""
import argparse, subprocess, sys, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SRC=Path(__file__).resolve().parent

def replace(s,a,b):
    assert s.count(a)==1,repr(a)
    return s.replace(a,b,1)
def span(s,a,b,body):
    assert s.count(a)==s.count(b)==1,(a,b)
    l=s.index(a); r=s.index(b,l)
    return s[:l]+body+s[r:]
def header(label,mode):
    return f'.include "abi.inc"\n    jmp {label}\n    .byte "A2U1",{mode}\n{label}:\n'
def ntp(s):
    # Replace only setup and return plumbing. Preserve all playback code.
    s=span(s,'entry:\n','setup_start:\n',header('entry',1)+'''    cld
    lda U_MEDIA
    asl
    asl
    asl
    asl
    sta mailbox_offset
    ora #$80
    sta mb_base
    jsr patch_mailbox
    lda U_DOC
    asl
    asl
    asl
    asl
    sta slot_offset
    lda U_COPY
    sta mcu_copy
    lda U_STALE
    sta stale_allowed
    lda U_CACHE
    beq setup_start
    cmp #2
    beq :+
    lda #0
    beq :++
:   lda #1
:   sta aux_prefetch_enabled
    jsr aux_consent
    jmp setup_start
choose:
    jsr key
    jmp quit
''')
    s=span(s,'mailbox_choose:\n','mb_patch_loop:\n','patch_mailbox:\n    ldx #0\n')
    s=replace(s,'mb_choice_done:\n    jmp setup_show','    rts')
    s=span(s,'    jsr MLI\n    .byte $65\n    .word quit_params\n','; Y=DOC register, A=value.', '    jmp U_RETURN\n')
    return s
def mod(s):
    s=replace(s,'Start:\n',header('Start',2))
    s=span(s,'ConfigureHost:\n','@patch:\n','''ConfigureHost:
    lda U_MEDIA
    sta MailboxSlot
    lda U_DISPLAY
    sta DisplayMode
''')
    s=span(s,'ExitProgram:\n','.segment "RODATA"','''ExitProgram:
    ; A successful STOP plus idle now-playing snapshot precedes handoff.
    lda Online
    beq @restore
    lda #STOP
    jsr SendCommand
    lda LastResult
    bne @refuse
    lda M2Ready
    beq @restore
    lda #NOWPLAY
    jsr SendCommand
    lda LastResult
    bne @refuse
    jsr MBReadFLAG
    and #$80
    beq @refuse
    jsr MBReadDATA
    beq @refuse
    cmp #65
    bcs @refuse
    tax
    jsr MBReadDATA
    sta ExitActive
    dex
    beq @checked
@drain:
    jsr MBReadDATA
    dex
    bne @drain
@checked:
    lda ExitActive
    bne @refuse
    lda #DIR_CLOSE
    jsr SendCommand
    lda LastResult
    bne @refuse
@restore:
    lda Old06
    sta PTR
    lda Old07
    sta PTR+1
    lda Old08
    sta TMPPTR
    lda Old09
    sta TMPPTR+1
    jmp U_RETURN
@refuse:
    SAY ExitBusy
    jsr CR
    jsr StartupKey
    jsr Draw
    jmp MainLoop
ExitActive: .byte 0
ExitBusy: .asciiz "STOP/CLOSE NOT CONFIRMED. ANY KEY. Q RETRIES."

''')
    s=replace(s,'.segment "BSS"','.segment "DATA"')
    s=replace(s,'A2MEDIA / a2fpga M2 MEDIA BROWSER','A2MEDIA UNIVERSAL / MOD BROWSER ')
    s=replace(s,'Q QUIT"','Q MENU"')
    return s
def radio(s):
    s=span(s,'entry:\n',"    asl\n    asl\n    asl\n    asl\n    ora #$80\n",header('entry',3)+'''    cld
    lda U_MEDIA
''')
    s=span(s,'    ; Same explicit Videx/native 80-column path as NTPDIAG.SYSTEM.\n','start:\n','''    lda #1
    sta UniversalReady
''')
    s=span(s,'quit:\n','slotmsg:', '''quit:
    lda UniversalReady
    beq @return
    lda #$54
    jsr cmd
    bcs @refuse
    cmp #0
    bne @refuse
    ; Resource status is selected ID + active ID; require no active ID.
    lda #$23
    sta op
    lda #0
    sta req_len
    jsr rpc
    bcs @refuse
    lda reply_len
    cmp #8
    bne @refuse
    lda reply+4
    ora reply+5
    ora reply+6
    ora reply+7
    bne @refuse
@return:
    jmp U_RETURN
@refuse:
    PRINT exit_busy
    jsr key
    jmp choose
UniversalReady: .byte 0
exit_busy: .byte 13,"RADIO STOP NOT CONFIRMED. ANY KEY; Q RETRIES.",13,0
''')
    s=replace(s,'A2RADIO A5 / A2XBUS RESOURCE CLIENT','A2MEDIA UNIVERSAL / INTERNET RADIO')
    s=replace(s,'K STOP Q QUIT','K STOP Q MENU')
    return s

def assemble(out,stem,linker,target):
    subprocess.run(['ca65','--cpu','6502','-o',stem+'.o',stem+'.s'],cwd=out,check=True)
    subprocess.run(['ld65','-C',linker,'-m',stem+'.map','-o',target,stem+'.o'],cwd=out,check=True)
def main():
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);a=a.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    for name in ['launcher.s','launcher.cfg','module.cfg','abi.inc']:
        shutil.copyfile(SRC/name,out/name)
    subprocess.run([sys.executable,str(ROOT/'players/ntp8-6502/prepare.py'),str(out)],check=True)
    (out/'ntp.s').write_text(ntp((ROOT/'players/ntp8-6502/player.s').read_text()))
    (out/'mod.s').write_text(mod((SRC/'mod_snapshot.s').read_text()))
    (out/'radio.s').write_text(radio((SRC/'radio_snapshot.s').read_text()))
    assemble(out,'launcher','launcher.cfg','A2MEDIA.SYSTEM')
    for i,(stem,name) in enumerate([('ntp','A2NTP.BIN'),('mod','A2MOD.BIN'),('radio','A2RADIO.BIN')],1):
        assemble(out,stem,'module.cfg',name)
        data=(out/name).read_bytes()
        assert 8<len(data)<=0x4e00 and data[0]==0x4c and data[3:8]==b'A2U1'+bytes([i]),name
        print(name,len(data),'bytes')
    print('A2MEDIA.SYSTEM', (out/'A2MEDIA.SYSTEM').stat().st_size,'bytes')
if __name__=='__main__':main()
