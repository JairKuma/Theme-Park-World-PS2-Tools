#!/usr/bin/env python3
"""
voz_a_mp2.py - convierte grabaciones (wav/mp3/mp2...) al formato de las frases del asesor de PS2
(MPEG-2 Layer II, mono, 22050 Hz, 48 kbps, cabeceras como las del juego), recorta silencios
(deja 0,10 s delante y 0,15 s detrás) e iguala el volumen (por defecto -19,5 LUFS = media de las
98 frases españolas del PC). Si al subir el volumen el pico pasa de -1 dBFS, aplica un limitador.

El nombre de entrada se saca del principio del nombre del archivo (Adds_37 ch28_p065.wav -> Adds_37.mp2).
Uso:  python voz_a_mp2.py CARPETA_ENTRADA CARPETA_SALIDA [--lufs -19.5] [--presencia 2]
Codifica con libtwolame (el ffmpeg necesita tenerlo: compilación "full").
Luego: python sdt_montar.py SPCHHD.SDT SPCHSFX.MAP CARPETA_CON_TODOS_LOS_MP2 SALIDA
Necesita: Python 3.6+, numpy, ffmpeg/ffprobe (en Windows Server: Install-WindowsFeature Server-Media-Foundation).
"""
import os, re, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdt_ps2_import import mimic_original_flags
from sdt_montar import tramas
SR = 22050

def codificador():
    """libtwolame conserva los agudos (hasta ~9-10 kHz). El codificador 'mp2' interno de ffmpeg, a 48 kbps,
    corta todo lo que pasa de ~5,8 kHz y la voz suena "metida en una caja" (fallo de v1-v10)."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-encoders'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode('latin1')
    if 'libtwolame' in r: return 'libtwolame'
    if '--permitir-mp2-interno' in sys.argv:
        print('AVISO: este ffmpeg no tiene libtwolame; se usa el codificador interno (corta los agudos > 5,8 kHz).'); return 'mp2'
    raise SystemExit('Este ffmpeg no tiene libtwolame. Usa una compilación "full" (p. ej. gyan.dev ffmpeg-full o BtbN gpl).\n'
                     'El codificador interno de ffmpeg corta los agudos y la voz suena apagada. Si aun así quieres usarlo: --permitir-mp2-interno')

def ff(args, data=None):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y'] + args, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode: raise SystemExit(r.stderr.decode('latin1'))
    return r.stdout

def lufs(x):
    r = subprocess.run(['ffmpeg', '-nostats', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'],
                       input=x.astype(np.float64).tobytes(), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE).stderr.decode('latin1')
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])

def main():
    a = sys.argv[1:]
    if len(a) < 2: print(__doc__); return
    target = float(a[a.index('--lufs') + 1]) if '--lufs' in a else -19.5
    pres = float(a[a.index('--presencia') + 1]) if '--presencia' in a else 0.0
    global ENC; ENC = codificador(); print('codificador:', ENC)
    src, dst = a[0], a[1]; os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        m = re.match(r'(Adds_\d+|TUT_\d+[A-Za-z]?|PS2_\d+|PS1_[A-Za-z0-9]+|sp_\d+)', f)
        if not m: print('saltado (nombre no reconocido):', f); continue
        k = m.group(1)
        x = np.frombuffer(ff(['-i', os.path.join(src, f), '-ar', str(SR), '-ac', '1', '-f', 'f64le', '-']), np.float64)
        h = SR // 100; n = len(x) // h
        e = 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-9); v = np.where(e > -45)[0]
        x = x[max(0, v[0] * h - int(0.10 * SR)):min(len(x), (v[-1] + 1) * h + int(0.15 * SR))]
        if pres:   # realce de presencia (voz más clara y "delante"), antes de igualar el volumen
            x = np.frombuffer(ff(['-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
                                  'equalizer=f=4500:t=q:w=0.9:g=%.1f' % pres, '-f', 'f64le', '-'], x.tobytes()), np.float64)
        i0 = lufs(x); y = x * 10 ** ((target - i0) / 20); lim = 20 * np.log10(np.abs(y).max()) > -1.0
        if lim:
            y = np.frombuffer(ff(['-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
                                  'alimiter=limit=0.891:level=false:attack=2:release=60', '-f', 'f64le', '-'], y.tobytes()), np.float64)
        mp2 = ff(['-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', ENC, '-b:a', '48k', '-ar', str(SR), '-ac', '1', '-f', 'mp2', '-'], y.tobytes())
        mp2 = mimic_original_flags(mp2); tramas(mp2)
        open(os.path.join(dst, k + '.mp2'), 'wb').write(mp2)
        print('%-9s %5.1f s  %6.1f -> %.1f LUFS %s' % (k, len(y) / SR, i0, target, '(limitador)' if lim else ''))

if __name__ == '__main__': main()
