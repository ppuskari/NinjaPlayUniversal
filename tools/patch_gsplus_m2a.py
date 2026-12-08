#!/usr/bin/env python3
"""Instrument a clean, pinned GSplus checkout for the M2A reference fixture."""
import argparse
from pathlib import Path

def change(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f"Expected one anchor, got {s.count(old)}: {old!r}")
    return s.replace(old, new, 1)

def patch(root):
    root = root / "gsplus/src"
    doc, proto, snd, drv = (root / n for n in
                           ("doc.c", "protos_base.h", "sound.c", "sdl_driver.c"))
    s = doc.read_text()
    s = change(s, "#define DOC_LOG(a,b,c,d)", '''#define DOC_LOG(a,b,c,d)
static FILE *npu_trace;
static unsigned long long npu_sequence;
static void npu_event(dword64 t, const char *op, unsigned a, unsigned v, unsigned latch, unsigned ctl) {
    if (!npu_trace) { const char *p = getenv("NPU_TRACE"); if (!p) return; npu_trace = fopen(p, "w"); if (!npu_trace) abort(); }
    if (fprintf(npu_trace, "%llu,%llu,%s,%u,%u,%u,%u\\n", ++npu_sequence, (unsigned long long)t, op, a,v,latch,ctl)<0) abort();
}
extern dword64 g_cur_dfcyc;
''')
    a = '\t//DOC_LOG("read c03d", -1, dsamps, (g_c03ef_doc_ptr << 16) +'
    s = change(s,a,'\tnpu_event(dfcyc, "R", g_c03ef_doc_ptr, g_doc_saved_val, ret, g_doc_sound_ctl);\n'+a)
    a = 'dbg_log_info(dfcyc, g_c03ef_doc_ptr, val, 0xc03d);'
    s = change(s,a,a+'\n\tnpu_event(dfcyc, "W", g_c03ef_doc_ptr, val, g_doc_saved_val, g_doc_sound_ctl);')
    a = 'doc_write_c03c(dword64 dfcyc, word32 val)\n{\n\tint\tvol;'
    s = change(s,a,a+'\n\tnpu_event(dfcyc, "CTL", 0, val, g_doc_saved_val, g_doc_sound_ctl);')
    a = 'add_irq(IRQ_PENDING_DOC);'
    s = change(s,a,'npu_event(g_cur_dfcyc, "IRQ+", osc, num_osc_interrupting, 0, 0);\n\t'+a)
    a = 'g_num_osc_interrupting--;\n'
    s = change(s,a,'npu_event(dfcyc, "IRQ-", osc, g_num_osc_interrupting, 0, 0);\n\t\t'+a)
    s = change(s,'doc_remove_sound_irq(int osc, int must)','doc_remove_sound_irq(dword64 dfcyc, int osc, int must)')
    s = change(s,'doc_remove_sound_irq(osc, 0)','doc_remove_sound_irq(dfcyc, osc, 0)')
    s = change(s,'doc_remove_sound_irq(doc_reg_e0 >> 1,','doc_remove_sound_irq(dfcyc, doc_reg_e0 >> 1,')
    h = change(proto.read_text(),'doc_remove_sound_irq(int osc, int must)','doc_remove_sound_irq(dword64 dfcyc, int osc, int must)')
    w = snd.read_text()
    w = change(w,"\tif(!real_samps && g_sound_file_bytes) {\n\t\t// Don't do anything\n\t\treturn;\n\t}",'\tif(!real_samps && !getenv("NPU_TRACE") && g_sound_file_bytes) {\n\t\treturn;\n\t}')
    w = change(w,'size = real_samps * 4;', 'size = getenv("NPU_TRACE") ? num_samps * 4 : real_samps * 4;\n        g_sound_file_bytes += size;')
    d = drv.read_text()
    a = 'while(!g_quit_requested) {\n\t\tret = run_16ms();'
    d = change(d,a,'int npu_frame = 0;\n\t'+a+'\n\t\tnpu_frame++;')
    a = 'sdl_update_display(&g_mainwin_info);\n\t}'
    d = change(d,a,'''sdl_update_display(&g_mainwin_info);
        if (getenv("NPU_TRACE") && npu_frame == 360) {
            sdl_save_screenshot(&g_mainwin_info);
            sound_file_start(strdup("arnesune.wav"));
            sdl_handle_key(&g_mainwin_info, SDL_SCANCODE_B, 0, 0);
        }
        if (getenv("NPU_TRACE") && npu_frame == 365) sdl_handle_key(&g_mainwin_info, SDL_SCANCODE_B, 1, 0);
        if (getenv("NPU_TRACE") && npu_frame == 960) {
            sdl_save_screenshot(&g_mainwin_info);
            sound_file_close(); fflush(NULL); _Exit(0);
        }
    }''')
    for p, value in ((doc,s),(proto,h),(snd,w),(drv,d)):
        p.write_text(value)

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    patch(parser.parse_args().root)
