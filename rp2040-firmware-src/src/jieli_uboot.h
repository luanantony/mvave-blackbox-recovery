#pragma once

#include <stdbool.h>
#include <stdint.h>

// JieLi WL82 UBOOT1.00 + wl82loader (LoaderV2), read-only subset.
// See docs/PROTOCOL.md. Core 1 only.
//
// BLACKBOX V23 RECOVERY BUILD. Writes are limited to whole 4 KiB sectors
// inside the V23 app area [JL_WRITE_MIN, JL_WRITE_END): 0x6000-0x9EFFF.
// Bootloader/MBR/isd_config (0x0000-0x5FFF) and device data from 0x9F000 up
// (VM, BTIF, USR, key_mac) are refused here, whatever the host asks.
// Deliberately absent: block/chip erase, chip-key write. RAM writes exist only
// for the loader upload and the ROM-stage RAM-run calls below (RAM, never flash).

#define JL_CHIP_KEY 0x980F
#define JL_FLASH_ID 0x856014
#define JL_FLASH_SIZE (1024u * 1024u)
#define JL_IO_SIZE 512          // loader upload and flash write chunk
#define JL_READ_MAX 4096        // largest READ_FLASH we issue (see jl_read_chunk)
#define JL_SECTOR_SIZE 0x1000
// BOOT REPAIR build (-DFM1T_BOOT_REPAIR=ON): also opens the bootloader tail
// 0x4000-0x5FFF, which older-layout firmware (app at 0x4000) overwrites on a
// V23 unit. The JLFS table and uboot start (0x0000-0x3FFF) stay refused.
//
// FORCE build (-DFM1T_FORCE=ON): whole V23 image (0x0000-0x9EFFF) plus the
// settings area 0x9F000-0xB1FFF, which V23 recreates when blank. Still refused:
// updater leftovers (0xB2000), BTIF (0xBE000), USR = factory amps/cabs/presets
// (0xBF000, not part of the .fwsc) and key_mac (0xFF000).
#if FM1T_FORCE
#define JL_WRITE_MIN 0x0000
#define JL_WRITE_END 0xB2000
#elif FM1T_BOOT_REPAIR
#define JL_WRITE_MIN 0x4000
#define JL_WRITE_END 0x9F000
#else
#define JL_WRITE_MIN 0x6000
#define JL_WRITE_END 0x9F000
#endif

typedef struct {
    uint16_t chip_key;
    uint8_t dev_type;
    uint32_t flash_id;
} jl_info_t;

// Forget loader state (call on every new mount).
void jl_reset(void);

// True if this firmware was built with the loader blob embedded.
bool jl_have_loader(void);

// Uploads wl82loader to RAM and jumps to it, once per mount.
bool jl_ensure_loader(void);

bool jl_info(jl_info_t *info);

// READ_FLASH size to use: the loader's USB buffer size (GET_USB_BUFF_SIZE),
// clamped to [JL_IO_SIZE, JL_READ_MAX] in 512-byte steps. Each Bulk-Only
// command costs at least three 1 ms frames on the PIO host (CBW, data, CSW),
// so larger reads are what make dumps faster.
uint16_t jl_read_chunk(void);

// Reads len (<= JL_READ_MAX) bytes of SPI flash at addr into buf.
// buf must be word-aligned RAM.
bool jl_flash_read(uint32_t addr, uint16_t len, uint8_t *buf);

// Erases one 4 KiB sector, writes it and reads it back. Returns false (and
// touches nothing) if addr is outside the writable area or misaligned.
bool jl_flash_write_sector(uint32_t addr, const uint8_t *data);

// LoaderV2 RUN_APP: leave UBOOT and boot the installed firmware. No write.
bool jl_run_app(void);

// Sends a harmless GET_ONLINE_DEVICE if the loader has been idle for 1 s.
// The loader resets the chip after ~3 s without a command.
void jl_keepalive(void);

uint16_t jl_crc16(const uint8_t *data, uint32_t len, uint16_t crc);

// RAM-run, ROM UBOOT1.00 stage only (refused once the loader runs). Memory
// data is ciphered/deciphered here; len <= JL_IO_SIZE. jl_rom_jump calls the
// code like a function and fails if it does not return within the host's
// transfer timeout (the ROM resets the chip after ~2 s anyway).
bool jl_loader_running(void);
bool jl_rom_mem_write(uint32_t addr, const uint8_t *data, uint16_t len);
bool jl_rom_mem_read(uint32_t addr, uint16_t len, uint8_t *out);
bool jl_rom_jump(uint32_t addr, uint16_t arg);
