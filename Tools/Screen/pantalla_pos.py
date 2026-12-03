#!/usr/bin/env python3
"""
pantalla_pos.py - Theme Park World PS2 (SLES_500.32): mueve la imagen en horizontal (modo PAL).

El juego escribe él mismo la posición de la pantalla (registro DISPLAY del GS) en cada cuadro:
    DX = 652 + desplazamiento      (en PAL el desplazamiento de fábrica es 80)
por eso el GSM de OPL no consigue moverla. Este script cambia ese 80.
Cada 4 unidades = 1 píxel aprox. Menos valor = imagen más a la IZQUIERDA.

Uso:
    python pantalla_pos.py SLES_500.32 40        -> escribe SLES_500.32 con el valor 40 (hace copia .bak)
    python pantalla_pos.py SLES_500.32           -> solo muestra el valor actual
Valores razonables: 0 a 80 (de fábrica 80). Prueba 40, y luego ajusta.
"""
import sys, os, shutil, struct
OFF = 0x21aafc - 0xFF000          # addiu v0,zero,80  (desplazamiento X en PAL)
def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    p = sys.argv[1]; d = bytearray(open(p, 'rb').read())
    w = struct.unpack_from('<I', d, OFF)[0]
    if (w & 0xffff0000) != 0x24020000:
        sys.exit('No reconozco este ejecutable (esperaba addiu v0,zero,N en 0x%X, hay %08X).' % (OFF, w))
    act = w & 0xffff
    print('valor actual: %d' % act)
    if len(sys.argv) < 3: return
    v = int(sys.argv[2])
    if not 0 <= v <= 200: sys.exit('usa un valor entre 0 y 200')
    if not os.path.exists(p + '.bak'): shutil.copy2(p, p + '.bak')
    struct.pack_into('<I', d, OFF, 0x24020000 | v)
    open(p, 'wb').write(d)
    print('escrito: %d  (copia del original en %s.bak)' % (v, p))
if __name__ == '__main__': main()
