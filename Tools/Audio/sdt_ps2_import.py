#!/usr/bin/env python3
"""
sdt_ps2_import.py - put YOUR OWN recordings (wav/mp3/ogg/flac/m4a) into a PS2 advisor .SDT (+ its SPCHSFX .MAP)

For every file in WAVDIR whose name (without extension) equals an entry of the SDT (case does not matter),
e.g.  PS2_1.wav  ->  entry PS2_1.mp2   /   Adds_03.wav -> Adds_03.mp2   /   sp_300.mp3 -> sp_300.mp2
the audio is converted to exactly what the game uses (MPEG-2 Layer II, mono, 22050 Hz, 48 kbps), its loudness is
matched to the lines already in the SDT (use --no-normalize to keep your level), and the SDT index and the MAP are rewritten.
Entries without a file are left untouched.

Usage:   python sdt_ps2_import.py PS2.SDT PS2_SPCHSFX.MAP WAVDIR OUTDIR [--no-normalize]
Needs:   Python 3, numpy and ffmpeg (ffmpeg.exe must be reachable from the command line: run "ffmpeg -version" to check)
"""
import sys, os, struct, subprocess, shutil
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdt_ps2_spanish import parse_ps2, build_ps2, patch_map

EXT = ('.wav', '.mp3', '.ogg', '.flac', '.m4a', '.aac', '.wma')

def ff(args, data=None):
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y'] + args, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)   # capture_output no existe en Python 3.6
    if r.returncode: raise SystemExit('ffmpeg failed: ' + r.stderr.decode('latin1')[:300])
    return r.stdout

def decode_pcm(blob_path_or_bytes, is_file):
    if is_file: return ff(['-i', blob_path_or_bytes, '-ar', '22050', '-ac', '1', '-f', 's16le', '-'])
    return ff(['-i', '-', '-f', 's16le', '-ar', '22050', '-ac', '1', '-'], blob_path_or_bytes)

def rms(pcm):
    x = np.frombuffer(pcm, np.int16).astype(np.float64)
    return float(np.sqrt((x ** 2).mean())) if len(x) else 0.0

def mimic_original_flags(mp2):
    """ffmpeg sets the 'original' bit in every frame header (ff f5 60 c4); the game's own files have c0. Make them identical."""
    BR = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]; SR = [22050, 24000, 16000]
    b = bytearray(mp2); pos = 0
    while pos + 4 <= len(b) and b[pos] == 0xFF and (b[pos + 1] & 0xE0) == 0xE0:
        br = BR[b[pos + 2] >> 4]; sr = SR[(b[pos + 2] >> 2) & 3]; pad = (b[pos + 2] >> 1) & 1
        b[pos + 3] &= 0xF0; pos += int(144 * br * 1000 / sr) + pad
    return bytes(b)

def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if len(a) < 4 or not shutil.which('ffmpeg'): print(__doc__); return
    norm = '--no-normalize' not in sys.argv
    ps2_path, map_path, wavdir, outdir = a[:4]
    d, magic, ents = parse_ps2(ps2_path)
    by = {e['name'][:-4].lower(): e for e in ents if e['name'].lower().endswith('.mp2')}
    files = sorted(f for f in os.listdir(wavdir) if f.lower().endswith(EXT))
    ref = None
    if norm:   # reference level = median RMS of the lines already in the SDT (speech lines only)
        levels = [rms(decode_pcm(e['data'], False)) for e in ents if len(e['data']) > 8000]
        ref = float(np.median([l for l in levels if l > 0]))
    done, skipped = [], []
    for f in files:
        key = os.path.splitext(f)[0].lower()
        if key not in by: skipped.append(f); continue
        pcm = decode_pcm(os.path.join(wavdir, f), True); x = np.frombuffer(pcm, np.int16).astype(np.float64)
        if len(x) < 2205: print('skip (shorter than 0.1 s):', f); continue
        if norm and rms(pcm) > 0:
            g = ref / rms(pcm); peak = np.abs(x).max() * g
            if peak > 32000: g *= 32000 / peak                     # never clip
            x = np.clip(x * g, -32768, 32767)
        raw = x.astype(np.int16).tobytes()
        mp2 = ff(['-f', 's16le', '-ar', '22050', '-ac', '1', '-i', '-', '-c:a', 'mp2', '-b:a', '48k', '-f', 'mp2', '-'], raw)
        mp2 = mimic_original_flags(mp2)
        e = by[key]; e['data'] = mp2; e['dur'] = len(decode_pcm(mp2, False)); done.append((e['name'], len(mp2), round(e['dur'] / 44100, 2)))
    new = build_ps2(magic, ents); newmap = patch_map(open(map_path, 'rb').read(), ents)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, os.path.basename(ps2_path)), 'wb').write(new)
    open(os.path.join(outdir, os.path.basename(map_path)), 'wb').write(newmap)
    print('imported %d recording(s): %s' % (len(done), ', '.join('%s (%.1fs)' % (n, s) for n, _, s in done)))
    if skipped: print('files whose name matches no SDT entry (ignored):', ', '.join(skipped))
    print('new SDT: %d bytes (was %d)' % (len(new), len(d)))

if __name__ == '__main__': main()
