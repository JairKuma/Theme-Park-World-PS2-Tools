#!/usr/bin/env python3
"""
wct_decode.py - Theme Park World (PC) .WCT -> PNG        (v2, PROVISIONAL: verified on 2 samples)

Container, outermost to innermost
  [optional] RefPack/QFS wrapper (file starts 10 FB / 11 FB / 90 FB / 91 FB)  -> unwrapped first
  28-byte header: type(0x12 zlib / 0x13 lzss), ver, bits, ?, w, h, qY, qCb, qCr, qA, size0, size1, ?
  block0 = Y (W*H) + Cb (W/2*H/2) + Cr (W/2*H/2) coefficients      block1 = A (W*H) coefficients
  type 0x13: LZSS, bits read LSB-first, flag 0 = literal byte, flag 1 = copy (12-bit offset, 7-bit len+1, offset 0 = end)
  type 0x12: each block = 28-byte 'BILZ' header (reversed "ZLIB") + a normal zlib stream
Coefficients: one signed byte each; the byte 0x80 is an escape followed by a little-endian int16.
Each plane is a 1-level Haar-lifting wavelet (even = low pass, odd = high pass), stored either
  'inplace': columns interleaved (even/odd), rows split top half / bottom half    (seen in the LZSS sample, 64x64)
  'quad'   : Mallat quadrants, LL top-left, horizontal detail top-right, vertical detail bottom-left (zlib sample, 128x128)
The layout is chosen from the compression type; override with --layout inplace|quad if the picture looks striped.
Step sizes: Y=(1+0.5*qY)/2   Cb,Cr=(1+0.25*q)/2   A=(qA+1)/2   (white background of the logo lands on exactly 255)
Colour: Y/Cb/Cr (Cb/Cr centred on 0) -> RGB, full-range BT.601.   (video-range might be the real one; difference is small)
Usage: python wct_decode.py file.wct out.png [--layout inplace|quad]       Needs numpy, pillow
"""
import sys, struct, zlib
import numpy as np
from PIL import Image

def refpack(d):
    big = d[0] & 0x80; hasc = d[0] & 1; p = 2
    if hasc: p += 4 if big else 3
    p += 4 if big else 3
    out = bytearray()
    while p < len(d):
        c = d[p]; p += 1
        if c < 0x80:
            b1 = d[p]; p += 1; lit = c & 3; ln = ((c & 0x1c) >> 2) + 3; off = ((c & 0x60) << 3) + b1 + 1
        elif c < 0xC0:
            b1, b2 = d[p], d[p + 1]; p += 2; lit = b1 >> 6; ln = (c & 0x3f) + 4; off = ((b1 & 0x3f) << 8) + b2 + 1
        elif c < 0xE0:
            b1, b2, b3 = d[p], d[p + 1], d[p + 2]; p += 3
            lit = c & 3; ln = ((c & 0x0c) << 6) + b3 + 5; off = ((c & 0x10) << 12) + (b1 << 8) + b2 + 1
        elif c < 0xFC:
            n = ((c & 0x1f) << 2) + 4; out += d[p:p + n]; p += n; continue
        else:
            n = c & 3; out += d[p:p + n]; break
        out += d[p:p + lit]; p += lit
        for _ in range(ln): out.append(out[-off])
    return bytes(out)

def lzss(buf):
    pos = 0; out = bytearray(); nbits = len(buf) * 8
    def bits(n):
        nonlocal pos
        v = 0
        for i in range(n):
            if pos >= nbits: raise EOFError
            v |= ((buf[pos >> 3] >> (pos & 7)) & 1) << i; pos += 1
        return v
    try:
        while True:
            if bits(1) == 0: out.append(bits(8))
            else:
                off = bits(12); ln = bits(7) + 1
                if off == 0: break
                for _ in range(ln): out.append(out[-off])
    except EOFError: pass
    return bytes(out)

def unblock(b, t):
    if t == 0x13: return lzss(b)
    if b[:4] == b'BILZ': b = b[28:]
    return zlib.decompress(b)

def unescape(a):
    v = []; p = 0
    while p < len(a):
        c = a[p]
        if c == 0x80 and p + 2 < len(a): v.append(struct.unpack('<h', a[p + 1:p + 3])[0]); p += 3
        else: v.append(c - 256 if c > 127 else c); p += 1
    return np.array(v, float)

def aligned(n):
    v = n - 1; k = 1
    while True:
        v >>= 1
        if v == 0: break
        k += 1
    return 1 << max(k, 3)

def _hor(L, Hh, W):
    o = np.zeros((L.shape[0], W)); ev = L - Hh / 2; o[:, 0::2] = ev; o[:, 1::2] = ev + Hh; return o

def inv(P, layout):
    H, W = P.shape; h2, w2 = H // 2, W // 2
    if layout == 'inplace': LL, HLr, LHr, HH = P[:h2, 0::2], P[:h2, 1::2], P[h2:, 0::2], P[h2:, 1::2]
    else:                   LL, HLr, LHr, HH = P[:h2, :w2], P[:h2, w2:], P[h2:, :w2], P[h2:, w2:]
    Lr, Hr = _hor(LL, HLr, W), _hor(LHr, HH, W)
    o = np.zeros((H, W)); ev = Lr - Hr / 2; o[0::2] = ev; o[1::2] = ev + Hr; return o

def decode(d, layout=None):
    if d[1] == 0xFB and d[0] in (0x10, 0x11, 0x90, 0x91): d = refpack(d)
    t = d[0]; w, h, qy, qb, qr, qa = struct.unpack('<6H', d[4:16]); s0, s1 = struct.unpack('<2I', d[16:24])
    layout = layout or ('inplace' if t == 0x13 else 'quad')
    b0 = unblock(d[28:28 + s0], t); b1 = unblock(d[28 + s0:28 + s0 + s1], t) if s1 else b''
    W, H = aligned(w), aligned(h); n = (W // 2) * (H // 2)
    a = unescape(b0)
    Y = a[:W * H].reshape(H, W)
    Cb = a[W * H:W * H + n].reshape(H // 2, W // 2); Cr = a[W * H + n:W * H + 2 * n].reshape(H // 2, W // 2)
    y = inv(Y, layout) * (1 + qy * .5) / 2
    cb = inv(Cb, layout) * (1 + qb * .25) / 2; cr = inv(Cr, layout) * (1 + qr * .25) / 2
    cb = cb.repeat(2, 0).repeat(2, 1); cr = cr.repeat(2, 0).repeat(2, 1)
    rgb = np.clip(np.stack([y + 1.402 * cr, y - 0.344 * cb - 0.714 * cr, y + 1.772 * cb], -1), 0, 255).astype('uint8')
    if b1:
        al = inv(unescape(b1).reshape(H, W), layout) * (qa + 1) / 2
        return Image.fromarray(np.dstack([rgb, np.clip(al, 0, 255).astype('uint8')]), 'RGBA').crop((0, 0, w, h))
    return Image.fromarray(rgb).crop((0, 0, w, h))

if __name__ == '__main__':
    if len(sys.argv) < 3: print(__doc__); sys.exit()
    lay = sys.argv[sys.argv.index('--layout') + 1] if '--layout' in sys.argv else None
    decode(open(sys.argv[1], 'rb').read(), lay).save(sys.argv[2]); print('ok')
