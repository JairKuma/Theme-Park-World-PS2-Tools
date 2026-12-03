#!/usr/bin/env python3
"""
ssh_gm.py - Theme Park World (PS2) .SSH 'GM' textures  <->  PNG
Format (reverse-engineered from the IPU upload routine @0x00223FE0 + dino.ssh):
  'GM' | MBw | MBh | u32 flags/size(low 20 bits = bytes from 'GM' to end) | MPEG-1 intra bitstream
  * bitstream = what the PS2 IPU "IDEC" command eats: NO slice/picture headers.
  * first macroblock: macroblock_type '01' + quantiser_scale(5 bits); later MBs: addr_inc '1' + type '1'
  * macroblocks are stored COLUMN-major (down each column, then next column)
  * default MPEG-1 intra quant matrix, q=2, 8-bit DC, zigzag scan, MPEG-1 VLC table B-14
  * ends with 00 00 01 34 and zero padding to 16 bytes
  * encode never makes a texture bigger than the original one (game buffers are fixed)
Usage:
  python ssh_gm.py decode  file.ssh  outdir          -> outdir/<tag>.png
  python ssh_gm.py encode  file.ssh  pngdir out.ssh  -> re-encodes every <tag>.png found in pngdir
Needs: numpy, pillow
"""
import sys, os, struct
import numpy as np
from PIL import Image

AC = {
  '11':(0,1),
  '011':(1,1),
  '0100':(0,2),
  '0101':(2,1),
  '00101':(0,3),
  '00110':(4,1),
  '00111':(3,1),
  '000100':(7,1),
  '000101':(6,1),
  '000110':(1,2),
  '000111':(5,1),
  '0000100':(2,2),
  '0000101':(9,1),
  '0000110':(0,4),
  '0000111':(8,1),
  '00100000':(13,1),
  '00100001':(0,6),
  '00100010':(12,1),
  '00100011':(11,1),
  '00100100':(3,2),
  '00100101':(1,3),
  '00100110':(0,5),
  '00100111':(10,1),
  '0000001000':(16,1),
  '0000001001':(5,2),
  '0000001010':(0,7),
  '0000001011':(2,3),
  '0000001100':(1,4),
  '0000001101':(15,1),
  '0000001110':(14,1),
  '0000001111':(4,2),
  '000000010000':(0,11),
  '000000010001':(8,2),
  '000000010010':(4,3),
  '000000010011':(0,10),
  '000000010100':(2,4),
  '000000010101':(7,2),
  '000000010110':(21,1),
  '000000010111':(20,1),
  '000000011000':(0,9),
  '000000011001':(19,1),
  '000000011010':(18,1),
  '000000011011':(1,5),
  '000000011100':(3,3),
  '000000011101':(0,8),
  '000000011110':(6,2),
  '000000011111':(17,1),
  '0000000010000':(10,2),
  '0000000010001':(9,2),
  '0000000010010':(5,3),
  '0000000010011':(3,4),
  '0000000010100':(2,5),
  '0000000010101':(1,7),
  '0000000010110':(1,6),
  '0000000010111':(0,15),
  '0000000011000':(0,14),
  '0000000011001':(0,13),
  '0000000011010':(0,12),
  '0000000011011':(26,1),
  '0000000011100':(25,1),
  '0000000011101':(24,1),
  '0000000011110':(23,1),
  '0000000011111':(22,1),
  '00000000010000':(0,31),
  '00000000010001':(0,30),
  '00000000010010':(0,29),
  '00000000010011':(0,28),
  '00000000010100':(0,27),
  '00000000010101':(0,26),
  '00000000010110':(0,25),
  '00000000010111':(0,24),
  '00000000011000':(0,23),
  '00000000011001':(0,22),
  '00000000011010':(0,21),
  '00000000011011':(0,20),
  '00000000011100':(0,19),
  '00000000011101':(0,18),
  '00000000011110':(0,17),
  '00000000011111':(0,16),
  '000000000010000':(0,40),
  '000000000010001':(0,39),
  '000000000010010':(0,38),
  '000000000010011':(0,37),
  '000000000010100':(0,36),
  '000000000010101':(0,35),
  '000000000010110':(0,34),
  '000000000010111':(0,33),
  '000000000011000':(0,32),
  '000000000011001':(1,14),
  '000000000011010':(1,13),
  '000000000011011':(1,12),
  '000000000011100':(1,11),
  '000000000011101':(1,10),
  '000000000011110':(1,9),
  '000000000011111':(1,8),
  '0000000000010000':(1,18),
  '0000000000010001':(1,17),
  '0000000000010010':(1,16),
  '0000000000010011':(1,15),
  '0000000000010100':(6,3),
  '0000000000010101':(16,2),
  '0000000000010110':(15,2),
  '0000000000010111':(14,2),
  '0000000000011000':(13,2),
  '0000000000011001':(12,2),
  '0000000000011010':(11,2),
  '0000000000011011':(31,1),
  '0000000000011100':(30,1),
  '0000000000011101':(29,1),
  '0000000000011110':(28,1),
  '0000000000011111':(27,1)
}
REV = {v: k for k, v in AC.items()}
DCL = {"100":0,"00":1,"01":2,"101":3,"110":4,"1110":5,"11110":6,"111110":7,"1111110":8}
DCC = {"00":0,"01":1,"10":2,"110":3,"1110":4,"11110":5,"111110":6,"1111110":7,"11111110":8}
DCL_R = {v: k for k, v in DCL.items()}; DCC_R = {v: k for k, v in DCC.items()}
ZZ = [0,1,8,16,9,2,3,10,17,24,32,25,18,11,4,5,12,19,26,33,40,48,41,34,27,20,13,6,7,14,21,28,35,42,49,56,57,50,43,36,29,22,15,23,30,37,44,51,58,59,52,45,38,31,39,46,53,60,61,54,47,55,62,63]
W = np.array([8,16,19,22,26,27,29,34,16,16,22,24,27,29,34,37,19,22,26,27,29,34,34,38,22,22,26,27,29,34,37,40,22,26,27,29,32,35,40,48,26,27,29,32,35,40,48,58,26,27,29,34,38,46,56,69,27,29,35,38,46,56,69,83], float)
QS = 2   # quantiser_scale used by the game's textures (also the IDEC QSC in the ASM)

# 8x8 orthonormal DCT matrix (no scipy needed)
_n = np.arange(8)
C = np.sqrt(2 / 8) * np.cos((2 * _n[None, :] + 1) * _n[:, None] * np.pi / 16); C[0] /= np.sqrt(2)
dct2 = lambda b: C @ b @ C.T
idct2 = lambda f: C.T @ f @ C

# ---------------------------------------------------------------- decoder
class BR:
    def __init__(s, b, bit): s.b = b; s.p = bit
    def peek(s, n):
        v = 0
        for i in range(n):
            q = s.p + i
            v = (v << 1) | (((s.b[q >> 3] >> (7 - (q & 7))) & 1) if (q >> 3) < len(s.b) else 0)
        return v
    def get(s, n): v = s.peek(n); s.p += n; return v

def read_block(br, chroma, pred):
    tab = DCC if chroma else DCL; c = ''
    while c not in tab: c += str(br.get(1))
    sz = tab[c]; diff = 0
    if sz:
        v = br.get(sz); diff = v if v >= (1 << (sz - 1)) else v - (1 << sz) + 1
    co = [0] * 64; co[0] = pred + diff; k = 1
    while True:
        if br.peek(2) == 2: br.get(2); break                      # EOB
        if br.peek(6) == 1:                                       # ESC
            br.get(6); r = br.get(6); l = br.get(8)
            if l == 0: l = br.get(8)
            elif l == 128: l = br.get(8) - 256
            elif l > 128: l -= 256
        else:
            c = ''
            while c not in AC: c += str(br.get(1))
            r, l = AC[c]
            if br.get(1): l = -l
        k += r; co[k] = l; k += 1
    return co

def decode_gm(d, o):
    assert d[o:o + 2] == b'GM', 'not a GM block'
    mbw, mbh = d[o + 2], d[o + 3]
    br = BR(d, (o + 8) * 8); q = QS; preds = [128] * 3; mbs = []
    for m in range(mbw * mbh):
        if m: assert br.get(1) == 1, 'bad MB increment'
        if br.peek(1) == 1: br.get(1)
        else: br.get(2); q = br.get(5)
        blks = []
        for b in range(6):
            ci = 0 if b < 4 else b - 3
            co = read_block(br, b >= 4, preds[ci]); preds[ci] = co[0]; blks.append(co)
        mbs.append((q, blks))
    Y = np.zeros((mbh * 16, mbw * 16)); Cb = np.zeros((mbh * 8, mbw * 8)); Cr = Cb.copy()
    for m, (q, blks) in enumerate(mbs):
        my, mx = m % mbh, m // mbh                                # column-major
        for b, co in enumerate(blks):
            f = np.zeros(64); f[0] = co[0] * 8
            for k in range(1, 64):
                if co[k]:
                    v = (2 * abs(co[k]) * q * int(W[ZZ[k]])) >> 4
                    if v % 2 == 0: v -= 1
                    f[ZZ[k]] = v if co[k] > 0 else -v
            px = idct2(f.reshape(8, 8))
            if b < 4:
                y0, x0 = my * 16 + (b // 2) * 8, mx * 16 + (b % 2) * 8; Y[y0:y0 + 8, x0:x0 + 8] = px
            elif b == 4: Cb[my * 8:my * 8 + 8, mx * 8:mx * 8 + 8] = px
            else: Cr[my * 8:my * 8 + 8, mx * 8:mx * 8 + 8] = px
    Cb = Cb.repeat(2, 0).repeat(2, 1); Cr = Cr.repeat(2, 0).repeat(2, 1)
    r = 1.164 * (Y - 16) + 1.596 * (Cr - 128)
    g = 1.164 * (Y - 16) - 0.813 * (Cr - 128) - 0.392 * (Cb - 128)
    bl = 1.164 * (Y - 16) + 2.017 * (Cb - 128)
    rgb = np.clip(np.stack([r, g, bl], -1).round(), 0, 255).astype('uint8')
    flags = struct.unpack('<I', d[o + 4:o + 8])[0]
    if flags & 0x08000000:                       # bit 27: raw alpha plane (1 byte/pixel) after the MPEG part
        size = flags & 0xFFFFF; n = mbw * 16 * mbh * 16
        al = np.frombuffer(d[o + size - n:o + size], np.uint8).reshape(mbh * 16, mbw * 16)
        a = np.minimum(al.astype(int) * 2, 255).astype('uint8')   # stored as half (0x40 -> 0x80 = opaque)
        return Image.fromarray(np.dstack([rgb, a]), 'RGBA')
    return Image.fromarray(rgb)

# ---------------------------------------------------------------- encoder
class BW:
    def __init__(s): s.bits = []
    def put(s, code): s.bits.append(code)                         # code is a '0101' string
    def val(s, v, n): s.bits.append(format(v, '0%db' % n) if n else '')
    def bytes(s):
        t = ''.join(s.bits); t += '0' * (-len(t) % 8)
        return int(t, 2).to_bytes(len(t) // 8, 'big') if t else b''

def write_block(bw, co, chroma, pred):
    diff = co[0] - pred; sz = abs(diff).bit_length()
    bw.put((DCC_R if chroma else DCL_R)[sz])
    if sz: bw.val(diff if diff > 0 else diff + (1 << sz) - 1, sz)
    last = 0
    for k in range(1, 64):
        l = co[k]
        if not l: continue
        r = k - 1 - last; last = k
        if (r, abs(l)) in REV:
            bw.put(REV[(r, abs(l))]); bw.put('1' if l < 0 else '0')
        else:                                                     # escape
            bw.put('000001'); bw.val(r, 6)
            if -127 <= l <= 127: bw.val(l & 255, 8)
            elif 128 <= l <= 255: bw.val(0, 8); bw.val(l, 8)
            else: bw.val(128, 8); bw.val(l + 256, 8)
    bw.put('10')                                                  # EOB
    return co[0]

def encode_gm(img, head8, max_size=None):
    """img: PIL image (w,h multiples of 16). head8: original 8-byte 'GM' header (flag bits are kept).
    max_size: if given, the result is never bigger than this (normally the size of the ORIGINAL texture):
    the game has fixed buffers (jungle1 at 56 KB hung the loading screen; the original is 52 KB), so the
    quantiser dead zone is raised step by step until it fits. Quality loss is tiny (PSNR -0.4 dB at dz 0.15).
    v9: textures with alpha: what is under transparent pixels is not seen, so it is filled with the colour
    of the nearest letters (no hard edge = far fewer bits) and fully transparent blocks are stored flat.
    If it still does not fit, the dead zone goes further and, as a last resort, quantiser_scale 3..4."""
    img = _bleed(img, head8)
    tries = [(QS, dz) for dz in (0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.2)]
    tries += [(q, dz) for q in (3, 4) for dz in (0, 0.2, 0.4, 0.6, 0.8)]
    for q, dz in tries:
        gm = _encode_gm(img, head8, dz, q)
        if max_size is None or len(gm) <= max_size:
            if q != QS or dz > 0.8: print('  (ajuste extra: q=%d, dz=%.2f)' % (q, dz))
            return gm
    raise ValueError('cannot fit the texture in %d bytes (got %d)' % (max_size, len(gm)))

def _bleed(img, head8):
    """Fill RGB under transparent pixels (alpha < 16 of 255) with the colour of the nearest visible pixels."""
    if not (struct.unpack('<I', head8[4:8])[0] & 0x08000000): return img
    a = np.asarray(img.convert('RGBA')).astype(float)
    rgb, al = a[..., :3].copy(), a[..., 3]
    known = al >= 16
    if known.all() or not known.any(): return img
    k = known.astype(float)
    acc = rgb * k[..., None]
    for _ in range(64):                       # grow the visible colours outwards
        if known.all(): break
        sh = lambda x: sum(np.roll(np.roll(x, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
        s_acc = sh(acc); s_k = sh(k)
        new = (~known) & (s_k > 0)
        acc[new] = s_acc[new]; rgb[new] = s_acc[new] / s_k[new][..., None]
        k = k.copy(); k[new] = 1; acc[new] = rgb[new]; known = known | new
    out = np.dstack([np.clip(rgb.round(), 0, 255), al]).astype('uint8')
    return Image.fromarray(out, 'RGBA')

def _encode_gm(img, head8, dz, qs=QS):
    has_alpha = bool(struct.unpack('<I', head8[4:8])[0] & 0x08000000)
    alpha = np.asarray(img.convert('RGBA'))[..., 3] if has_alpha else None
    img = img.convert('RGB'); w, h = img.size; mbw, mbh = w // 16, h // 16
    a = np.asarray(img, float); R, G, B = a[..., 0], a[..., 1], a[..., 2]
    Y = 16 + 0.257 * R + 0.504 * G + 0.098 * B
    Cb = 128 - 0.148 * R - 0.291 * G + 0.439 * B
    Cr = 128 + 0.439 * R - 0.368 * G - 0.071 * B
    sub = lambda P: P.reshape(h // 2, 2, w // 2, 2).mean((1, 3))
    Cb, Cr = sub(Cb), sub(Cr)
    def quant(blk, flat=False):
        f = dct2(blk).reshape(64); co = [0] * 64
        co[0] = max(0, min(255, int(round(f[0] / 8))))
        if flat: return co                                          # block nobody can see
        for k in range(1, 64):
            x = f[ZZ[k]] * 8 / (qs * W[ZZ[k]]); m = max(0, int(abs(x) + 0.5 - dz))   # dz = dead zone
            co[k] = min(255, m) if x >= 0 else -min(255, m)
        return co
    bw = BW(); preds = [128] * 3
    for m in range(mbw * mbh):
        my, mx = m % mbh, m // mbh
        if m == 0: bw.put('01'); bw.val(qs, 5)
        else: bw.put('1'); bw.put('1')
        blocks = []
        for b in range(4):
            y0, x0 = my * 16 + (b // 2) * 8, mx * 16 + (b % 2) * 8; blocks.append(Y[y0:y0 + 8, x0:x0 + 8])
        blocks += [Cb[my * 8:my * 8 + 8, mx * 8:mx * 8 + 8], Cr[my * 8:my * 8 + 8, mx * 8:mx * 8 + 8]]
        if alpha is not None:
            am = alpha[my * 16:my * 16 + 16, mx * 16:mx * 16 + 16]
            vis = [am[(b // 2) * 8:(b // 2) * 8 + 8, (b % 2) * 8:(b % 2) * 8 + 8].max() >= 16 for b in range(4)]
            vis += [am.max() >= 16] * 2
        else: vis = [True] * 6
        for b, blk in enumerate(blocks):
            ci = 0 if b < 4 else b - 3
            preds[ci] = write_block(bw, quant(blk, not vis[b]), b >= 4, preds[ci])
    body = bw.bytes() + b'\x00\x00\x01\x34'
    body += b'\x00' * (-(8 + len(body)) % 16)
    if has_alpha: body += (alpha >> 1).astype(np.uint8).tobytes()
    size = 8 + len(body)
    flags = struct.unpack('<I', head8[4:8])[0]
    return b'GM' + bytes([mbw, mbh]) + struct.pack('<I', (flags & ~0xFFFFF) | size) + body

# ---------------------------------------------------------------- SHPS container
def entries(d):
    assert d[:4] == b'SHPS', 'not an SHPS file'
    total, n = struct.unpack('<II', d[4:12])
    ents = [(d[16 + 8 * i:20 + 8 * i].decode('latin1'), struct.unpack('<I', d[20 + 8 * i:24 + 8 * i])[0]) for i in range(n)]
    offs = [o for _, o in ents] + [total]
    return [(t, o, offs[i + 1]) for i, (t, o) in enumerate(ents)]

def long_name(d, o, e):
    """Entries may end with a 16-byte record: 'p' 00 00 00 + long name (e.g. 'rc-wall')."""
    size = struct.unpack('<I', d[o + 20:o + 24])[0] & 0xFFFFF if d[o + 16:o + 18] == b'GM' else 0
    tr = d[o + 16 + size:e]
    if size and len(tr) > 4 and tr[0] == 0x70: return tr[4:].split(b'\0')[0].decode('latin1')
    return None

def main():
    if len(sys.argv) < 4 or sys.argv[1] not in ('decode', 'encode'): print(__doc__); return
    d = open(sys.argv[2], 'rb').read(); es = entries(d)
    if sys.argv[1] == 'decode':
        os.makedirs(sys.argv[3], exist_ok=True)
        for t, o, e in es:
            if d[o + 16:o + 18] != b'GM': print('skip', t, '(not GM, header type 0x%02x)' % d[o]); continue
            decode_gm(d, o + 16).save(os.path.join(sys.argv[3], (long_name(d, o, e) or t.rstrip(' \0')) + '.png')); print('ok', t)
    else:
        pngdir, out = sys.argv[3], sys.argv[4]
        new = bytearray(d[:es[0][1]]); offs = []
        for t, o, e in es:
            p = os.path.join(pngdir, (long_name(d, o, e) or t.rstrip(' \0')) + '.png'); region = d[o:e]
            if os.path.exists(p) and d[o + 16:o + 18] == b'GM':
                oldsize = struct.unpack('<I', d[o + 20:o + 24])[0] & 0xFFFFF
                trailer = d[o + 16 + oldsize:e]                  # e.g. the long-name record ('p', 'rc-wall')
                gm = encode_gm(Image.open(p), d[o + 16:o + 24], max_size=oldsize)
                hdr = bytearray(d[o:o + 16])
                if hdr[1:4] != b'\0\0\0': hdr[1:4] = struct.pack('<I', 16 + len(gm))[:3]   # entry-size field
                region = bytes(hdr) + gm + trailer; print('re-encoded', t)
            region += b'\x00' * (-len(region) % 16)
            offs.append(len(new)); new += region
        for i, o in enumerate(offs): new[20 + 8 * i:24 + 8 * i] = struct.pack('<I', o)
        new[4:8] = struct.pack('<I', len(new))
        open(out, 'wb').write(new); print('wrote', out, len(new), 'bytes')

if __name__ == '__main__': main()
