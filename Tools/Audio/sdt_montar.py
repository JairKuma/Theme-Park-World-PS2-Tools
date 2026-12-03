#!/usr/bin/env python3
"""
sdt_montar.py - Monta el SDT de voz del asesor (PS2) en español + inglés.

Parte del SDT INGLÉS de PS2 (SPCHHD.SDT + SPCHSFX.MAP) y sustituye, por NOMBRE,
cada entrada que tenga un .mp2 en la carpeta de español (sp_001.mp2, ...).
Las que no tengan versión española (Adds_*, PS2_*, TUT_* y algunas sp_) se quedan en inglés.
No se recodifica nada: los .mp2 españoles ya están en el formato del juego
(MPEG-2 Layer II, mono, 22050 Hz, 48 kbps). Se recalculan los offsets del SDT
y la duración (ms) de cada línea en el .MAP.

Uso:
  python sdt_montar.py SPCHHD.SDT SPCHSFX.MAP CARPETA_MP2_ESPANOL SALIDA
Copia también SPCHBANK.MAP a SALIDA si está junto al SDT.
"""
import sys, os, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdt_ps2_spanish import parse_ps2, build_ps2, patch_map

BR = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]; SR = [22050, 24000, 16000]
RETARDO = 4731   # media de (tramas*2304 - DUR) en los SDT originales de PS2

def tramas(b):
    pos = n = 0
    while pos + 4 <= len(b) and b[pos] == 0xFF and (b[pos + 1] & 0xE0) == 0xE0:
        if b[pos + 1] != 0xF5 or BR[b[pos + 2] >> 4] != 48 or SR[(b[pos + 2] >> 2) & 3] != 22050 or (b[pos + 3] >> 6) != 3:
            raise ValueError('no es MPEG-2 Layer II mono 22050 Hz 48 kbps')
        pos += int(144 * 48000 / 22050) + ((b[pos + 2] >> 1) & 1); n += 1
    if len(b) - pos > 4: raise ValueError('datos sobrantes al final (%d bytes)' % (len(b) - pos))
    return n

def main():
    if len(sys.argv) < 5: print(__doc__); return
    sdt, mapa, carpeta, salida = sys.argv[1:5]
    d, magic, ents = parse_ps2(sdt)
    por_nombre = {e['name'].lower(): e for e in ents}
    puestos, ignorados = [], []
    for f in sorted(os.listdir(carpeta)):
        if not f.lower().endswith('.mp2'): continue
        e = por_nombre.get(f.lower())
        if e is None: ignorados.append(f); continue
        b = open(os.path.join(carpeta, f), 'rb').read()
        n = tramas(b)
        e['data'] = b; e['dur'] = max(2, (n * 2304 - RETARDO) // 2 * 2); puestos.append(e['name'])
    nuevo = build_ps2(magic, ents)
    nmapa = patch_map(open(mapa, 'rb').read(), ents)
    os.makedirs(salida, exist_ok=True)
    open(os.path.join(salida, os.path.basename(sdt)), 'wb').write(nuevo)
    open(os.path.join(salida, os.path.basename(mapa)), 'wb').write(nmapa)
    bank = os.path.join(os.path.dirname(os.path.abspath(sdt)), 'SPCHBANK.MAP')
    if os.path.exists(bank): shutil.copy(bank, salida)
    ingles = [e['name'] for e in ents if e['name'] not in puestos]
    rep = ['SDT: %d entradas, %d bytes (el inglés tenía %d)' % (len(ents), len(nuevo), len(d)),
           'En español: %d' % len(puestos), 'En inglés: %d' % len(ingles), '  ' + ', '.join(ingles)]
    if ignorados: rep.append('mp2 sin entrada con ese nombre (ignorados): ' + ', '.join(ignorados))
    open(os.path.join(salida, 'informe.txt'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
    print('\n'.join(rep[:3]) + ('\n' + rep[-1] if ignorados else ''))

if __name__ == '__main__': main()
