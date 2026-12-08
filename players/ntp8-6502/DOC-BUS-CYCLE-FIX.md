# M5D3A native upload

Hardware diagnostic: 256 completions, zero drops, 251 mismatches; expected sample 0..7 observed at odd offsets 1..15. NMOS STA abs,X performs a dummy read; native GLU increments on reads and writes. Patch absolute STA operand according to selected slot, avoiding the read. The GLU model increments on reads and the file runner injects the NMOS indexed-store dummy read at the modeled slot. Physical test pending. No FPGA/MCU change.
