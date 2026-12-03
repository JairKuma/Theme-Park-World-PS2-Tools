#!/usr/bin/env python3
"""
xa_extract.py (v2) - extract the voice channels of a PS1 CD-XA file (e.g. Theme Park World's ADVISOR.TPW) to WAV

Input: the file extracted in RAW mode (ISOBuster "Extraer Datos RAW (2352 bytes/bloque)").  Found in ADVISOR.TPW:
32 channels interleaved round-robin (sector n -> channel n mod 32), Level C mono 18.9 kHz 4-bit ADPCM, silent filler
sectors on channel 255, and a pair of "dummy data sector" sectors between two clips of the same channel.

Usage:
  python xa_extract.py FILE OUTDIR [options]
Options:
  --stats               count only: per channel sectors, clips and minutes (and check that no audio sector is lost). Writes nothing.
  --channels 4,12,20    only these channels
  --split-silence 0.5   a clip can hold several phrases: also cut it wherever there is silence of at least 0.5 s
  --min-seconds 1.0     ignore pieces shorter than this
  --preview 3           ALSO write chNN_preview.wav (first 3 s of every piece, a beep before each) + chNN_preview.csv
  --only-preview        with --preview: do not write one WAV per piece (fast and small)
  --pieces 5,9          write only these piece numbers (full WAV)
  --channel-wav         write ONE continuous WAV per channel (chNN_all.wav: every piece, 1 s of silence before each) and chNN_map.csv
                        (piece, clip, start second inside chNN_all.wav, seconds). Listen to it (or transcribe it) and look the time up.
  --first-sectors N     only read the first N sectors (quick tests)
Pieces are numbered per channel in file order; index.csv lists channel, piece, sector, offset inside its clip and seconds.
Needs: Python 3 and numpy.
"""
import sys, os, wave
import numpy as np

K0 = np.array([0, 60, 115, 98], np.int64); K1 = np.array([0, 0, -52, -55], np.int64)
RATE = 18900; SPS = 4032          # samples per sector (mono 4-bit)

def blocks_from_sectors(payloads):
    S = len(payloads); g = payloads.reshape(S * 18, 128); h = g[:, :16]
    par = np.concatenate([h[:, 0:4], h[:, 8:12]], axis=1).reshape(-1)
    rng = (par & 0x0F).astype(np.int64); rng = np.where(rng > 12, 9, rng); flt = ((par >> 4) & 0x03).astype(np.int64)
    dat = g[:, 16:].reshape(S * 18, 28, 4); nib = np.zeros((S * 18, 8, 28), np.int64)
    for b in range(8):
        v = ((dat[:, :, b // 2] >> (4 * (b % 2))) & 0x0F).astype(np.int64); nib[:, b, :] = np.where(v >= 8, v - 16, v)
    return rng, flt, nib.reshape(-1, 28)

def decode_mono(rng, flt, nib, passes=10):
    """XA-ADPCM decode; the filter state of a block depends on the previous block, so it is solved by iteration."""
    B = len(rng); s = nib << (12 - rng)[:, None]; k0 = K0[flt]; k1 = K1[flt]
    o1 = np.zeros(B, np.int64); o2 = np.zeros(B, np.int64); out = np.zeros((B, 28), np.int64)
    for _ in range(passes):
        a, b = o1.copy(), o2.copy()
        for i in range(28):
            v = np.clip(s[:, i] + ((a * k0 + b * k1 + 32) >> 6), -32768, 32767); out[:, i] = v; b = a; a = v
        o1 = np.zeros(B, np.int64); o2 = np.zeros(B, np.int64); o1[1:] = out[:-1, 27]; o2[1:] = out[:-1, 26]
    return out.reshape(-1).astype(np.int16)

def split_silence(pcm, min_sil):
    """return [(start, end)] sample ranges of the non-silent parts (silence >= min_sil seconds separates phrases)"""
    h = int(0.02 * RATE); n = len(pcm) // h
    if n == 0: return [(0, len(pcm))]
    e = np.sqrt((pcm[:n * h].astype(float).reshape(n, h) ** 2).mean(1)); thr = max(40.0, 0.04 * e.max())
    loud = e > thr; need = max(1, int(round(min_sil / 0.02))); out = []; start = None; quiet = 0
    for i, v in enumerate(loud):
        if v:
            if start is None: start = i
            quiet = 0
        elif start is not None:
            quiet += 1
            if quiet >= need: out.append((start, i - quiet + 1)); start = None; quiet = 0
    if start is not None: out.append((start, n))
    pad = int(0.15 * RATE)
    return [(max(0, a * h - pad), min(len(pcm), b * h + pad)) for a, b in out]

def write_wav(path, pcm):
    w = wave.open(path, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(pcm.astype(np.int16).tobytes()); w.close()

def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--') and not x.replace('.', '', 1).replace(',', '').isdigit()]
    if len(a) < 1 or ('--stats' not in sys.argv and len(a) < 2): print(__doc__); return
    opt = lambda n, default=None: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else default
    wanted = {int(x) for x in opt('--channels', '').split(',') if x.strip()}
    first = int(opt('--first-sectors', 0)); minsec = float(opt('--min-seconds', 1.0)); prev = float(opt('--preview', 0))
    sil = float(opt('--split-silence', 0)); onlyprev = '--only-preview' in sys.argv; stats = '--stats' in sys.argv; chanwav = '--channel-wav' in sys.argv
    pick = {int(x) for x in opt('--pieces', '').split(',') if x.strip()}
    path = a[0]; outdir = a[1] if len(a) > 1 else None; sz = os.path.getsize(path)
    head = open(path, 'rb').read(16)
    if head[:12] == bytes([0, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 0]): ssz, sh0, pl0 = 2352, 16, 24
    elif sz % 2336 == 0: ssz, sh0, pl0 = 2336, 0, 8
    else: raise SystemExit('this file is not raw (2352 with sync, or 2336): extract it with ISOBuster "Extraer Datos RAW (2352 bytes/bloque)"')
    n = sz // ssz
    if first: n = min(n, first)
    d = np.memmap(path, dtype=np.uint8, mode='r', shape=(n, ssz))
    ch = np.array(d[:, sh0 + 1]); sub = np.array(d[:, sh0 + 2]); cod = np.array(d[:, sh0 + 3])
    audio = ((sub & 4) != 0) & (ch != 255); marker = (sub & 4) == 0
    print('file: %s | %d sectors of %d bytes | audio sectors on real channels: %d | silent filler (ch 255): %d | data/marker sectors: %d' %
          (os.path.basename(path), n, ssz, int(audio.sum()), int(((sub & 4) != 0).sum() - audio.sum()), int(marker.sum())))
    if (cod[audio] & 1).any(): print('WARNING: stereo sectors present - this tool decodes mono only')
    if not stats: os.makedirs(outdir, exist_ok=True)
    chans = sorted(set(ch[audio].tolist())); index = []; tot_clip_sec = 0
    for c in chans:
        if wanted and c not in wanted: continue
        idx = np.where(ch == c)[0]; clips = []; cur = []
        for i in idx:
            if audio[i]: cur.append(i)
            elif marker[i] and cur: clips.append(cur); cur = []
        if cur: clips.append(cur)
        asec = int(audio[idx].sum()); inclips = sum(len(x) for x in clips)
        if stats:
            print('channel %2d: %5d audio sectors = %5.1f min | %3d clips (%d sectors in clips) | longest clip %.1f s' %
                  (c, asec, asec * SPS / RATE / 60, len(clips), inclips, max(len(x) for x in clips) * SPS / RATE if clips else 0))
            tot_clip_sec += inclips * SPS / RATE; continue
        k = 0; reel = []; rows = []; t = 0.0; allw = []; allrows = []; tt = 0.0
        for ci, cl in enumerate(clips, 1):
            full = np.array(d[cl, pl0:pl0 + 2304]); clip_secs = len(cl) * SPS / RATE
            need_full = bool(sil) or chanwav or not (onlyprev and prev)
            if not need_full and clip_secs < minsec: continue
            if sil or chanwav or not (onlyprev and prev):
                pcm = decode_mono(*blocks_from_sectors(full)); pieces = [(0, len(pcm))] if not sil else split_silence(pcm, sil)
            else:
                nn = min(len(cl), int(prev * RATE / SPS) + 2); pcm = decode_mono(*blocks_from_sectors(full[:nn])); pieces = [(0, len(pcm))]
            for a0, b0 in pieces:
                secs = (b0 - a0) / RATE if (sil or chanwav or not (onlyprev and prev)) else clip_secs
                if secs < minsec: continue
                k += 1; seg = pcm[a0:b0]
                index.append((c, k, cl[0], round(a0 / RATE, 2), round(secs, 2)))
                if chanwav:
                    lead = np.zeros(RATE, np.int16); allrows.append((k, ci, round(tt + 1.0, 2), round(secs, 2))); allw += [lead, seg]; tt += 1.0 + len(seg) / RATE
                if pick and k not in pick and not prev: continue
                if (not onlyprev and not chanwav) or (pick and k in pick):
                    if not pick or k in pick: write_wav(os.path.join(outdir, 'ch%02d_p%03d.wav' % (c, k)), seg)
                if prev:
                    beep = (6000 * np.sin(2 * np.pi * 1000 * np.arange(int(0.25 * RATE)) / RATE)).astype(np.int16)
                    part = seg[:int(prev * RATE)]; gap = np.zeros(int(0.6 * RATE), np.int16)
                    rows.append((k, round(t + 0.25, 2), round(secs, 2))); reel += [beep, part, gap]; t += 0.25 + len(part) / RATE + 0.6
        if chanwav and allw:
            write_wav(os.path.join(outdir, 'ch%02d_all.wav' % c), np.concatenate(allw))
            open(os.path.join(outdir, 'ch%02d_map.csv' % c), 'w').write('piece,clip,start_second,seconds\n' + ''.join('%d,%d,%.2f,%.2f\n' % r for r in allrows))
        if prev and reel:
            write_wav(os.path.join(outdir, 'ch%02d_preview.wav' % c), np.concatenate(reel))
            open(os.path.join(outdir, 'ch%02d_preview.csv' % c), 'w').write('piece,reel_second,piece_seconds\n' + ''.join('%d,%.2f,%.2f\n' % r for r in rows))
        print('channel %2d: %d pieces' % (c, k))
    if stats: print('TOTAL audio in clips: %.1f min (sum over the selected channels)' % (tot_clip_sec / 60))
    else:
        with open(os.path.join(outdir, 'index.csv'), 'w') as fh:
            fh.write('channel,piece,first_sector,offset_in_clip_s,seconds\n'); fh.writelines('%d,%d,%d,%.2f,%.2f\n' % r for r in index)

if __name__ == '__main__': main()
