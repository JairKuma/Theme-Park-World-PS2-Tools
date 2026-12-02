#!/usr/bin/env python3
"""
bfst_decode.py - decodifica los textos .str del PC de Theme Park World (formato BFST)
(OBJECT_NAMES.str, UITEXT.str, UIHELPTEXT.str...) a un .txt legible.

Formato: 'BFST' | u32 ? | u32 n | u32 offsets[n] ; cada cadena empieza en offset+12:
  u8 1 | u16 longitud | u8 0 | bytes cifrados.  Cifrado: carácter = 0x113 - byte,
  0x0C = espacio. Bytes < 0x40 (saltos de línea, formato, algunas tildes) se muestran como {xx}.
Uso:  python bfst_decode.py UIHELPTEXT.str [salida.txt]
"""
import struct, sys

def dec(path):
    b = open(path, 'rb').read()
    n = struct.unpack_from('<I', b, 8)[0]; offs = struct.unpack_from('<%dI' % n, b, 12); out = []
    for o in offs:
        o += 12
        if b[o] != 1: out.append(''); continue
        L = b[o + 1] | (b[o + 2] << 8); s = ''
        for x in b[o + 4:o + 4 + L]:
            if x == 0x0c: s += ' '
            elif x > 0x40: s += chr(0x113 - x)
            else: s += '{%02x}' % x
        out.append(s)
    return out

if __name__ == '__main__':
    if len(sys.argv) < 2: print(__doc__); sys.exit()
    t = dec(sys.argv[1]); dst = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1] + '.txt'
    with open(dst, 'w', encoding='utf-8') as f:
        for i, s in enumerate(t): f.write('%d\t%s\n' % (i, s))
    print('%d cadenas -> %s' % (len(t), dst))
