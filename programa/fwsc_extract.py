#!/usr/bin/env python3
"""Extrai a imagem de flash (flash.bin) de um pacote oficial .fwsc da M-VAVE BlackBox.

Extracts the flash image (flash.bin) from an official M-VAVE BlackBox .fwsc package.

O .fwsc e um container UFW da JieLi (AC791N) com um marcador de produto
intercalado a cada 0x30 bytes nos primeiros 20 blocos. Cabecalho e lista de
arquivos sao cifrados com o ENC da JieLi (XOR com chave CRC16 rolante).
Formato documentado por kagaimiq (jl-misctools / jielie notes).

Uso / usage:
  python fwsc_extract.py "BlackBox v23.fwsc" flash.stock.bin
"""
import struct
import sys
from pathlib import Path

BLOCKS, BLK, KEEP, NOMARK = 20, 0x30, 0x2F, 0x7D


def crc16(data: bytes, crc: int = 0) -> int:
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
        crc &= 0xFFFF
    return crc


def jl_enc(buf: bytearray, key: int = 0xFFFF) -> bytearray:
    """JieLi ENC stream cipher (self-inverse)."""
    for i in range(len(buf)):
        buf[i] ^= key & 0xFF
        key = ((key << 1) ^ (0x1021 if key & 0x8000 else 0)) & 0xFFFF
    return buf


def product_name(raw: bytes) -> str:
    """Nome do produto gravado nos marcadores (ex.: BlackBox_023)."""
    return "".join(
        chr((raw[i * BLK + KEEP] - i - 1) & 0xFF)
        for i in range(BLOCKS)
        if raw[i * BLK + KEEP] != NOMARK
    )


def logical_image(raw: bytes) -> bytes:
    """Remove o byte marcador de cada um dos 20 primeiros blocos de 0x30."""
    out = bytearray()
    for i in range(BLOCKS):
        out += raw[i * BLK:i * BLK + KEEP]
    return bytes(out + raw[BLOCKS * BLK:])


def ufw_files(logical: bytes) -> dict[str, bytes]:
    hdr = jl_enc(bytearray(logical[:0x40]))
    hcrc, lcrc, _total, n = struct.unpack_from("<HHIH", hdr, 0)
    if crc16(bytes(hdr[2:0x40])) != hcrc or hdr[16:22] != b"AC791N":
        raise ValueError("nao e um pacote UFW AC791N / not an AC791N UFW package")
    if crc16(logical[0x40:0x40 + n * 0x50]) != lcrc:
        raise ValueError("CRC da lista de arquivos invalido / file list CRC mismatch")
    files = {}
    for i in range(n):
        e = jl_enc(bytearray(logical[0x40 + i * 0x50:0x40 + (i + 1) * 0x50]))
        _typ, _idx, dcrc, _r, off, ln, _r2 = struct.unpack_from("<HHHHIII", e, 0)
        name = e[0x40:].split(b"\0")[0].decode("ascii", errors="replace")
        data = bytes(logical[off:off + ln])
        if name == "flash.bin" and crc16(data) != dcrc:
            raise ValueError("CRC do flash.bin invalido / flash.bin CRC mismatch")
        files[name] = data
    return files


def extract_flash(fwsc_bytes: bytes) -> tuple[str, bytes]:
    """Retorna (produto, flash.bin) de um .fwsc."""
    files = ufw_files(logical_image(fwsc_bytes))
    if "flash.bin" not in files:
        raise ValueError("flash.bin ausente no pacote / flash.bin missing")
    return product_name(fwsc_bytes), files["flash.bin"]


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    product, flash = extract_flash(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_bytes(flash)
    print(f"{product}: flash.bin {len(flash)} B -> {sys.argv[2]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
