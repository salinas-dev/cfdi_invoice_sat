#!/usr/bin/env python3
"""Genera icon.png para el módulo Odoo."""
import struct
import zlib
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / 'addons' / 'cfdi_invoice_sat' / 'static' / 'description' / 'icon.png'
W = H = 128


def chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', crc)


def main() -> None:
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            if 20 <= x <= 108 and 20 <= y <= 108:
                raw.extend((113, 75, 103, 255))
            else:
                raw.extend((255, 255, 255, 0))
    comp = zlib.compress(bytes(raw), 9)
    png = (
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 6, 0, 0, 0))
        + chunk(b'IDAT', comp)
        + chunk(b'IEND', b'')
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(png)
    print(f'Icono creado: {OUT}')


if __name__ == '__main__':
    main()
