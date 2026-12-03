#!/usr/bin/env python3
"""
sdt_extract.py - Theme Park World: extrae los .mp2 de un .SDT (PC o PS2, se detecta solo)

  PC  .SDT : u32 nº | u32 offsets[nº] | en cada offset: cabecera de 40 bytes + audio
  PS2 .SDT : u16 nº | u16 12345 | u32 offsets[nº] | índice de registros de 40 bytes | audio

Uso:
  python sdt_extract.py archivo.SDT carpeta_salida            -> extrae todo + lista.csv
  python sdt_extract.py archivo.SDT carpeta_salida sp_314 sp_323   -> solo ese rango (por nombre)
  python sdt_extract.py archivo.SDT --lista                   -> solo muestra la tabla
lista.csv: nombre, bytes del audio, DUR, duración en segundos (DUR / 44100).
"""
import sys, os, struct

def parse(path):
    d = open(path, 'rb').read()
    n16, magic = struct.unpack('<HH', d[:4])
    out = []
    if magic == 12345:                                   # PS2 (asesor)
        offs = struct.unpack('<%dI' % n16, d[4:4 + 4 * n16]); p = 4 + 4 * n16
        for i in range(n16):
            hs, sz = struct.unpack('<II', d[p:p + 8])
            name = d[p + 8:p + 24].split(b'\0')[0].decode('latin1')
            dur = struct.unpack('<I', d[p + 32:p + 36])[0]
            out.append((name, d[offs[i]:offs[i] + sz], dur)); p += hs
        return 'PS2', out
    n = struct.unpack('<I', d[:4])[0]                    # PC (y SDT de PS2 tipo PC)
    offs = struct.unpack('<%dI' % n, d[4:4 + 4 * n])
    for o in offs:
        hs, sz = struct.unpack('<II', d[o:o + 8])
        name = d[o + 8:o + 24].split(b'\0')[0].decode('latin1')
        dur = struct.unpack('<I', d[o + 32:o + 36])[0]
        out.append((name, d[o + hs:o + hs + sz], dur))
    return 'PC', out

def num(name):
    base = name.lower().replace('.mp2', '')
    s = ''.join(c for c in base if c.isdigit())
    return int(s) if s else -1

def main():
    a = sys.argv[1:]
    if not a: print(__doc__); return
    kind, ents = parse(a[0])
    print('Formato %s, %d entradas' % (kind, len(ents)))
    if len(a) > 1 and a[1] == '--lista':
        for name, data, dur in ents:
            print('%-16s %9d bytes  %6.2f s' % (name, len(data), dur / 44100.0))
        return
    outdir = a[1]; os.makedirs(outdir, exist_ok=True)
    lo = num(a[2]) if len(a) > 2 else None
    hi = num(a[3]) if len(a) > 3 else lo
    rows = []
    for name, data, dur in ents:
        if lo is not None and not (name.lower().startswith('sp_') and lo <= num(name) <= hi):
            continue
        fn = name if name.lower().endswith('.mp2') else name + '.mp2'
        open(os.path.join(outdir, fn), 'wb').write(data)
        rows.append('%s,%d,%d,%.2f' % (name, len(data), dur, dur / 44100.0))
        print('%-16s %9d bytes  %6.2f s' % (name, len(data), dur / 44100.0))
    open(os.path.join(outdir, 'lista.csv'), 'w').write('nombre,bytes,DUR,segundos\n' + '\n'.join(rows) + '\n')
    print('Extraídas %d -> %s' % (len(rows), outdir))

if __name__ == '__main__':
    main()
