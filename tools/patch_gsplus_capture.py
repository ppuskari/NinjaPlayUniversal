#!/usr/bin/env python3
"""Apply the experimental M1d capture hooks to a CLEAN pinned GSplus tree."""
import argparse
from pathlib import Path

def replace(s, old, new):
    if s.count(old) != 1:
        raise ValueError("expected exactly one match: " + repr(old))
    return s.replace(old, new, 1)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    a = ap.parse_args()
    root = a.root / "gsplus/src"
    doc, driver = root/"doc.c", root/"sdl_driver.c"
    s, d = doc.read_text(), driver.read_text()
    s = replace(s, "#define DOC_LOG(a,b,c,d)", '''#define DOC_LOG(a,b,c,d)
static FILE *npu_trace;
static void npu_event(dword64 t, const char *op, unsigned a, unsigned v, unsigned latch, unsigned ctl) {
    if (!npu_trace) { const char *p = getenv("NPU_TRACE"); if (!p) return; npu_trace = fopen(p, "w"); if (!npu_trace) abort(); }
    if (fprintf(npu_trace, "%llu,%s,%u,%u,%u,%u\\n", (unsigned long long)t, op, a,v,latch,ctl)<0) abort();
}
extern dword64 g_cur_dfcyc;
''')
    a = '\t//DOC_LOG("read c03d", -1, dsamps, (g_c03ef_doc_ptr << 16) +'
    s = replace(s, a, '\tnpu_event(dfcyc, "R", g_c03ef_doc_ptr, g_doc_saved_val, ret, g_doc_sound_ctl);\n'+a)
    a = 'dbg_log_info(dfcyc, g_c03ef_doc_ptr, val, 0xc03d);'
    s = replace(s, a, a+'\n\tnpu_event(dfcyc, "W", g_c03ef_doc_ptr, val, g_doc_saved_val, g_doc_sound_ctl);')
    a = 'doc_write_c03c(dword64 dfcyc, word32 val)\n{\n\tint\tvol;'
    s = replace(s, a, a+'\n\tnpu_event(dfcyc, "CTL", 0, val, g_doc_saved_val, g_doc_sound_ctl);')
    a = 'add_irq(IRQ_PENDING_DOC);'
    s = replace(s, a, 'npu_event(g_cur_dfcyc, "IRQ+", osc, num_osc_interrupting, 0, 0);\n\t'+a)
    a = 'g_num_osc_interrupting--;\n'
    s = replace(s, a, 'npu_event(g_cur_dfcyc, "IRQ-", osc, g_num_osc_interrupting, 0, 0);\n\t\t'+a)
    a = 'while(!g_quit_requested) {\n\t\tret = run_16ms();'
    d = replace(d, a, 'int npu_frame = 0;\n\t'+a+'\n\t\tnpu_frame++;')
    a = 'sdl_update_display(&g_mainwin_info);\n\t}'
    d = replace(d, a, '''sdl_update_display(&g_mainwin_info);
        if (getenv("NPU_TRACE")) {
            if (npu_frame == 360) {
                sdl_save_screenshot(&g_mainwin_info);
                sound_file_start(strdup("arnesune.wav"));
                sdl_handle_key(&g_mainwin_info, SDL_SCANCODE_B, 0, 0);
            }
            if (npu_frame == 365) sdl_handle_key(&g_mainwin_info, SDL_SCANCODE_B, 1, 0);
            if (npu_frame == 960) {
                sdl_save_screenshot(&g_mainwin_info);
                sound_file_close(); fflush(NULL); _Exit(0);
            }
        }
    }''')
    doc.write_text(s)
    driver.write_text(d)

if __name__ == "__main__":
    main()
