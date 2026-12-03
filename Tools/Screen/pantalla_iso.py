#!/usr/bin/env python3
"""
pantalla_iso.py - Theme Park World PS2: cambia la posición horizontal de la pantalla (PAL)
DIRECTAMENTE DENTRO DE LA ISO, sin extraer ni reconstruir nada (escribe 4 bytes).

    DX = 652 + desplazamiento   (de fábrica 80; cada 4 unidades = 1 píxel aprox.)
    Menos valor = imagen más a la IZQUIERDA. Admite negativos.

Uso:
    python pantalla_iso.py juego.iso          -> muestra el valor actual
    python pantalla_iso.py juego.iso 0        -> lo cambia a 0
    python pantalla_iso.py juego.iso -20      -> negativo (más a la izquierda aún)

La primera vez que escribe guarda el valor original en juego.iso.pos_bak.txt
(no copia la ISO entera). Para volver a fábrica: python pantalla_iso.py juego.iso 80
"""
import sys, os, struct

EXE = b'SLES_500.32'
OFF_EXE = 0x21aafc - 0xFF000          # addiu v0,zero,N  (desplazamiento X en PAL)
SECTOR = 2048

def buscar_exe(f):
    f.seek(16 * SECTOR)
    pvd = f.read(SECTOR)
    if pvd[1:6] != b'CD001':
        sys.exit('No parece una ISO 9660 (¿es .bin/.cue o .chd? Necesito la .iso).')
    raiz = pvd[156:156 + 34]
    lba, tam = struct.unpack_from('<I', raiz, 2)[0], struct.unpack_from('<I', raiz, 10)[0]
    f.seek(lba * SECTOR)
    d = f.read(tam)
    i = 0
    while i < len(d):
        n = d[i]
        if n == 0:                      # resto del sector vacío: saltar al siguiente
            i = (i // SECTOR + 1) * SECTOR
            continue
        nl = d[i + 32]
        nombre = d[i + 33:i + 33 + nl].split(b';')[0]
        if nombre.upper() == EXE:
            return struct.unpack_from('<I', d, i + 2)[0] * SECTOR, struct.unpack_from('<I', d, i + 10)[0]
        i += n
    sys.exit('No encuentro %s en la raíz de la ISO.' % EXE.decode())

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    iso = sys.argv[1]
    with open(iso, 'r+b' if len(sys.argv) > 2 else 'rb') as f:
        ini, tam = buscar_exe(f)
        if OFF_EXE + 4 > tam: sys.exit('El ejecutable de la ISO es demasiado pequeño.')
        pos = ini + OFF_EXE
        f.seek(pos)
        w = struct.unpack('<I', f.read(4))[0]
        if (w & 0xffff0000) != 0x24020000:
            sys.exit('No reconozco el ejecutable (esperaba addiu v0,zero,N, hay %08X).' % w)
        act = struct.unpack('<h', struct.pack('<H', w & 0xffff))[0]
        print('SLES_500.32 en la ISO: byte 0x%X' % pos)
        print('valor actual: %d   (DX = %d)' % (act, 652 + act))
        if len(sys.argv) < 3: return
        v = int(sys.argv[2])
        if not -200 <= v <= 200: sys.exit('usa un valor entre -200 y 200')
        bak = iso + '.pos_bak.txt'
        if not os.path.exists(bak):
            open(bak, 'w').write('valor original: %d\n' % act)
        f.seek(pos)
        f.write(struct.pack('<I', 0x24020000 | (v & 0xffff)))
        print('escrito: %d   (DX = %d)' % (v, 652 + v))

if __name__ == '__main__': main()
