#pragma once

// Mac-facing data channel on the second CDC interface (tools/fm1t.py).
//
// Requests are text lines; replies are text lines, and `read` replies carry
// a raw binary payload:
//
//   ping                  -> PONG
//   status                -> OK uboot=<0|1> v15=<0|1> loader=<0|1>
//   uboot                 -> OK uboot | OK softkey | ERR no-v15
//                            (soft key: stock V15 -> mask ROM UBOOT1.00)
//   runapp                -> OK | ERR no-loader  (loader RUN_APP: boot firmware)
//   rekey                 -> OK rekey, then the transporter reboots into
//                            USB_KEY mode (for a unit stuck with USB up)
//   info                  -> OK key=980F type=3 id=856014 win=6000-9F000 | ERR <why>
//   read <addr> <len>     -> DATA <len>\n <len raw bytes> END <crc32>\n | ERR <why>
//   wsec <addr> <crc32>\n <4096 raw bytes>
//                         -> OK | ERR <why>   (erase + write + read-back verify)
//
// Writes are accepted only for whole 4 KiB sectors in [JL_WRITE_MIN, JL_WRITE_END)
// (0x6000-0x9F000 in the normal BlackBox V23 build, see jieli_uboot.h);
// see jieli_uboot.h. No block/chip erase exists.

// core 0: feed bytes received on CDC 1; drain queued output to CDC 1.
void fm1_proto_rx(const char *buf, unsigned len);
void fm1_proto_drain(void);

// core 1: handle a pending request, if any.
void fm1_proto_poll(void);
