#!/usr/bin/env python3
"""
tpw_sign.py - Compositor de carteles de Theme Park World (.sgn de PC) en Python.

Traducción del compositor de OpenTPW (licencia MIT, github.com/meneerkrabs/OpenTPW):
SignFile, SignSurfaceComposer, SignTextLayout, TrueTypeRasterizer (modelo GDI 4x4),
SignMaskShaping, SignEffectShape y SignRelief. La aritmética x87 del original se hace
aquí en float32 (el hilo del juego trabaja a precisión de 24 bits), así que puede haber
diferencias de 1 en algunos bytes.

Uso:
  python tpw_sign.py archivo.sgn|atraccion.wad "LINEA 1" "LINEA 2" salida.png [--fonts carpeta] [--ps2 salida_128x64.png]
    salida.png        : el cartel de PC, 256x128 RGBA (sign1 = mitad izquierda, sign2 = derecha)
    --ps2 archivo.png : además, reducido a 128x64 para PS2
    --fonts carpeta   : carpeta con los .TTF del juego (por defecto, la del script)
    Opciones para retocar (ninguna es del juego original; sin ellas sale igual que en PC):
    --ajustar [m]       : --ajustar-ancho y --ajustar-alto a la vez (m por defecto 8)
    --ajustar-ancho [m] : si una letra o el contorno se salen por los lados, estrecha la línea hasta
                          que quepa con m px de margen (sobre 512) y la centra por lo que se ve
    --ajustar-alto [m]  : si se sale por arriba o por abajo, reduce la línea lo justo para que quepa
    --tam1 P / --tam2 P : tamaño de la línea 1 / 2 en % (p. ej. --tam1 95); mantiene la base
    --mover1 N / --mover2 N : baja (+) o sube (-) la línea N píxeles del cartel de PS2
    --ancho1 P / --ancho2 P : anchura de las letras de la línea en % (p. ej. --ancho1 40 para una
                          palabra corta que sale demasiado estirada); no cambia la altura
    --fuente1 F.TTF / --fuente2 F.TTF : dibuja la línea con otra fuente del juego (p. ej. KRELA___.TTF);
                          útil cuando el .sgn trae una fuente gigante pensada para una palabra corta
    --luz1 B,D,E / --luz2 B,D,E : cambia la luz del relieve de la línea (base, difusa, brillo
                          especular); p. ej. --luz1 0.8,0.4,1.1 aclara las letras sin cambiar el relleno
    --desplazar1 N / --desplazar2 N : mueve la línea N píxeles del cartel de PS2 a la derecha (+) o izquierda (-)
    --espacio1 P / --espacio2 P : separación entre letras en % (100 = normal, 130 = más separadas)
    --cursiva1 N / --cursiva2 N : inclina la línea (cursiva); N en %, p. ej. 20 (negativo = al revés)
    --contorno1 R,G,B[,A] / --contorno2 R,G,B[,A] : color (y opacidad 0-255) del contorno o sombra
    --sombra1 DX,DY[,R,G,B[,A[,DIFUM[,GROSOR]]]] / --sombra2 ... : añade una sombra proyectada
                          bajo la línea (como hizo PS2 en algunos carteles). DX,DY en px del cartel
                          de PS2 (+ = derecha/abajo); color por defecto 0,0,40 con A=170; DIFUM =
                          difuminado (p. ej. 1.5); GROSOR = engordar la sombra N px del raster.
                          Si la línea ya tenía contorno/sombra en el .sgn, lo sustituye.
    --letra1 SEL:OPS / --letra2 SEL:OPS : transforma letras sueltas (como hizo PS2 en algunos carteles).
                          SEL = posición de la letra contando desde 1 sin espacios (p. ej. 2) o la
                          propia letra (p. ej. O = todas las O). OPS, separadas por comas:
                          v = voltear vertical, h = voltear horizontal, rN = girar N grados
                          (+ = sentido horario), eN = escalar N %, yN = subir N px de PS2 (- = bajar),
                          xN = mover N px de PS2 a la derecha (- = izquierda) [v8].
                          Se puede repetir: --letra2 2:v --letra2 4:r-12
    --trazo1 R,G,B[,A[,GROSOR[,DIFUM]]] / --trazo2 ... : contorno (trazo) nítido alrededor de la letra,
                          INDEPENDIENTE de la sombra: se pueden usar --sombra y --trazo a la vez.
                          GROSOR en px del raster (2 = 1 px de PS2; por defecto 2), DIFUM por defecto 0.5.
    --hueco1 N / --hueco2 N : letra HUECA: deja transparente el interior y conserva un borde de N px del
                          raster (2 = 1 px de PS2), como "Aerotron" en PS2.
    --relleno1 img / --relleno2 img : usa esa imagen como relleno (degradado/textura) de la línea;
                          se estira a 16x128: arriba de la imagen = arriba de la línea
Una línea vacía ("") no se dibuja.
"""
import sys, os, struct, math
import numpy as np
from PIL import Image
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

W, SH, H = 256, 256, 128          # superficie 256x256, se empaquetan las 128 filas de arriba
TW, TH = 512, 512                 # raster del texto (doble), reducido 2x2
F32 = np.float32
AJUSTE_ANCHO = None               # margen lateral (px del raster de 512); None = como el juego
AJUSTE_ALTO = None                # margen arriba/abajo (px del raster de 512); None = como el juego
TAM = [100, 100]                  # --tam1 / --tam2: tamaño de cada línea en %
MOVER = [0, 0]
RELLENO = [None, None]
FUENTE = [None, None]
LUZ = [None, None]
ESPACIO = [None, None]            # --espacio1 / --espacio2 P: separación entre letras en % del avance (el .sgn trae ~100)
CURSIVA = [0, 0]
DESPLAZAR = [0, 0]                # --desplazar1 / --desplazar2 N: mueve la línea N píxeles del cartel de PS2 (+ = derecha)                  # --cursiva1 / --cursiva2 N: inclina la línea (N = desplazamiento en % de la altura)
SOMBRA = [None, None]             # --sombra1 / --sombra2: sombra proyectada añadida [no original]
HUECO = [0, 0]                    # --hueco1 / --hueco2: vacía el interior de la letra [no original]
TRAZO = [None, None]              # --trazo1 / --trazo2: contorno independiente de la sombra [no original]
LETRA = [[], []]                  # --letra1 / --letra2: transformaciones por letra [no original]
CONTORNO = [None, None]           # --contorno1 / --contorno2 "R,G,B": color del contorno/sombra de la línea
                # --luz1 / --luz2 "base,difusa,brillo": sustituye la iluminación del relieve             # --fuente1 / --fuente2: archivo .TTF que sustituye al del .sgn
ANCHO = [100, 100]                # --ancho1 / --ancho2: anchura de las letras en % (solo horizontal)           # --relleno1 / --relleno2: imagen (PNG) que sustituye el bloque de relleno de la línea                    # --mover1 / --mover2: desplazamiento vertical en píxeles del cartel de PS2 (+ = abajo)

# ------------------------------------------------------------------ .sgn
def refpack(d):
    big = d[0] & 0x80; p = 2 + ((4 if big else 3) if d[0] & 1 else 0); p += 4 if big else 3
    out = bytearray()
    while p < len(d):
        c = d[p]; p += 1
        if c < 0x80:
            b1 = d[p]; p += 1; lit = c & 3; ln = ((c & 0x1c) >> 2) + 3; off = ((c & 0x60) << 3) + b1 + 1
        elif c < 0xC0:
            b1, b2 = d[p], d[p+1]; p += 2; lit = b1 >> 6; ln = (c & 0x3f) + 4; off = ((b1 & 0x3f) << 8) + b2 + 1
        elif c < 0xE0:
            b1, b2, b3 = d[p], d[p+1], d[p+2]; p += 3; lit = c & 3; ln = ((c & 0x0c) << 6) + b3 + 5; off = ((c & 0x10) << 12) + (b1 << 8) + b2 + 1
        elif c < 0xFC:
            n = ((c & 0x1f) << 2) + 4; out += d[p:p+n]; p += n; continue
        else:
            n = c & 3; out += d[p:p+n]; break
        out += d[p:p+lit]; p += lit
        for _ in range(ln): out.append(out[-off])
    return bytes(out)

def sgn_from_wad(path):
    d = open(path, 'rb').read(); n = struct.unpack('<I', d[0x48:0x4c])[0]
    for i in range(n):
        r = struct.unpack('<10I', d[0x58+40*i:0x58+40*i+40])
        name = d[r[1]:r[1]+r[2]].split(b'\0')[0].decode('latin1')
        if name.lower().endswith('.sgn'):
            raw = d[r[3]:r[3]+r[4]]
            if len(raw) > 2 and raw[1] == 0xFB: raw = refpack(raw)
            return raw
    raise ValueError('el .wad no tiene .sgn')

def u32(d, o): return struct.unpack_from('<I', d, o)[0]
def i32(d, o): return struct.unpack_from('<i', d, o)[0]
def f32(d, o): return struct.unpack_from('<f', d, o)[0]
def cstr(b): return b.split(b'\0')[0].decode('latin1')

class Sign:
    def __init__(self, d):
        self.version = u32(d, 0)
        if self.version not in (100, 101): raise ValueError('versión de .sgn desconocida %d' % self.version)
        self.header_flag = u32(d, 4); self.board_flag = d[8]
        self.styles = [u32(d, 9), u32(d, 13)]
        self.slots = []; self.effects = []
        for i in range(2):
            o = 17 + i * 436
            s = dict(face=cstr(d[o:o+64]), file=cstr(d[o+64:o+324]), width_pct=i32(d, o+324), offset_y=i32(d, o+328),
                     lf_height=i32(d, o+332), lf_width=i32(d, o+336), lf_weight=i32(d, o+348))
            self.slots.append(s)
            e = o + 392
            self.effects.append(dict(style=self.styles[i], mask_word=u32(d, e), params=[f32(d, e+4+4*j) for j in range(8)]))
        pos = 17 + 2 * 436
        self.paints = []
        for i in range(2):
            if self.styles[i] == 0: self.paints.append(None); continue
            self.paints.append(dict(R=d[pos], G=d[pos+1], B=d[pos+2], A=d[pos+3], mask_word=i32(d, pos+4),
                                    mask_param=f32(d, pos+8), dx=i32(d, pos+12), dy=i32(d, pos+16)))
            pos += 20
        self.strips = []
        for i in range(2):
            w, h, b = u32(d, pos), u32(d, pos+4), u32(d, pos+8); pos += 12
            self.strips.append(np.frombuffer(d[pos:pos+w*h*b], np.uint8).reshape(h, w, b).copy()); pos += w*h*b
        self.board = None; self.board_raw = None
        if self.board_flag:
            w, h, b = u32(d, pos), u32(d, pos+4), u32(d, pos+8)
            if self.version == 100:
                self.board = np.frombuffer(d[pos+12:pos+12+w*h*b], np.uint8).reshape(h, w, b).copy()
            else:
                self.board_raw = d[pos:]          # tabla con ondículas (versión 101): ver nota en compose()

# ------------------------------------------------------------------ texto (GDI, 4x4 muestras)
class Font:
    cache = {}
    def __init__(self, path):
        self.t = TTFont(path); self.gs = self.t.getGlyphSet(); self.cmap = self.t.getBestCmap()
        self.upm = self.t['head'].unitsPerEm; os2 = self.t['OS/2']
        self.avg = os2.xAvgCharWidth; self.asc = os2.usWinAscent; self.desc = os2.usWinDescent
        if self.asc == 0 and self.desc == 0: self.asc = self.t['hhea'].ascent; self.desc = -self.t['hhea'].descent
        self.hmtx = self.t['hmtx']; self.order = self.t.getGlyphOrder()
    @classmethod
    def get(cls, path):
        if path not in cls.cache: cls.cache[path] = Font(path)
        return cls.cache[path]
    def glyph(self, ch):
        g = self.cmap.get(ord(ch)); return g if g else self.order[0]
    def contours(self, gname):
        pen = DecomposingRecordingPen(self.gs); self.gs[gname].draw(pen)
        out = []; cur = []; start = None
        def flat_q(p0, p1, p2, n=8):
            return [((1-t)**2*p0[0]+2*(1-t)*t*p1[0]+t*t*p2[0], (1-t)**2*p0[1]+2*(1-t)*t*p1[1]+t*t*p2[1]) for t in [k/n for k in range(1, n+1)]]
        for op, args in pen.value:
            if op == 'moveTo':
                if cur: out.append(cur)
                cur = [args[0]]
            elif op == 'lineTo': cur.append(args[0])
            elif op == 'qCurveTo':
                pts = list(args); p0 = cur[-1]
                if pts[-1] is None: pts = pts[:-1]; pts.append(cur[0])
                for k in range(len(pts) - 1):
                    c = pts[k]; e = pts[k+1] if k == len(pts) - 2 else ((pts[k][0]+pts[k+1][0])/2, (pts[k][1]+pts[k+1][1])/2)
                    cur += flat_q(p0, c, e); p0 = e
            elif op == 'curveTo':
                p0 = cur[-1]; c1, c2, e = args
                for t in [k/8 for k in range(1, 9)]:
                    cur.append(((1-t)**3*p0[0]+3*(1-t)**2*t*c1[0]+3*(1-t)*t*t*c2[0]+t**3*e[0], (1-t)**3*p0[1]+3*(1-t)**2*t*c1[1]+3*(1-t)*t*t*c2[1]+t**3*e[1]))
            elif op in ('closePath', 'endPath'):
                if cur: out.append(cur); cur = []
        if cur: out.append(cur)
        return out

def text_advance(font, text, em, hscale, pct):
    scale = em / font.upm; ppu = scale * hscale; pen = 0.0; placed = []
    for ch in text:
        g = font.glyph(ch); placed.append((g, pen)); adv = font.hmtx[g][0]
        pen += adv if pct == 100 else math.trunc(adv * ppu * pct / 100.0) / ppu
    return placed, pen * scale * hscale

def hscale_for(font, em, lfw):
    return 1.0 if lfw <= 0 or font.avg <= 0 else lfw / (font.avg * em / font.upm)

def fit_width(font, text, em, lfw, canvas, pct):
    ext = lambda w: text_advance(font, text, em, hscale_for(font, em, w), pct)[1]
    if ext(lfw) < canvas: return lfw
    lo = 1; hi = lfw if lfw != 0 else int(round(em)); mid = ((hi - 1) >> 1) + 1
    for _ in range(64):
        fits = ext(mid) < canvas
        if fits and hi - lo < 3: return mid
        if fits: lo = mid; mid += (hi - mid) >> 1
        else: hi = mid; mid = lo + ((mid - lo) >> 1)
    return mid

def ink_extent(font, placed, sx):
    """Extremos horizontales de la tinta (en píxeles desde el inicio de la línea)."""
    lo, hi = 1e9, -1e9
    for g, pen in placed:
        for c in font.contours(g):
            for x, _ in c: lo = min(lo, (pen + x) * sx); hi = max(hi, (pen + x) * sx)
    return (0.0, 0.0) if lo > hi else (lo, hi)

def ink_vertical(font, placed):
    """Extremos verticales de la tinta en unidades de fuente (ymin, ymax)."""
    lo, hi = 1e9, -1e9
    for g, _ in placed:
        for c in font.contours(g):
            for _, y in c: lo = min(lo, y); hi = max(hi, y)
    return (0.0, 0.0) if lo > hi else (lo, hi)

def letter_ops(text, rules):
    """Devuelve {índice en text: [ops]} a partir de las reglas SEL:OPS."""
    out = {}; n = 0
    for k, ch in enumerate(text):
        if ch == ' ': continue
        n += 1
        for sel, ops in rules:
            if (sel.isdigit() and int(sel) == n) or (not sel.isdigit() and sel == ch):
                out.setdefault(k, []).extend(ops)
    return out

def transform_contours(cs, ops, em, scale, sx=None):
    pts = [p for c in cs for p in c]
    if not pts or not ops: return cs
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    cx = (min(xs) + max(xs)) / 2.0; cy = (min(ys) + max(ys)) / 2.0
    out = []
    for c in cs:
        q = []
        for x, y in c:
            x -= cx; y -= cy
            for op in ops:
                if op == 'v': y = -y
                elif op == 'h': x = -x
                elif op[0] == 'r':
                    a = -math.radians(float(op[1:])); x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
                elif op[0] == 'e': f = float(op[1:]) / 100.0; x *= f; y *= f
            q.append((x + cx, y + cy))
        for op in ops:
            if op[0] == 'y': q = [(x, y + float(op[1:]) * 4.0 / scale) for x, y in q]
            elif op[0] == 'x': q = [(x + float(op[1:]) * 4.0 / (sx or scale), y) for x, y in q]
        out.append(q)
    return out

def raster_line(font, text, em, hscale, pct, cell_top, ink_center=False, rules=None):
    """Cobertura 0..255 del texto en el raster 512x512 (4x4 muestras por píxel, regla no nula)."""
    placed, advance = text_advance(font, text, em, hscale, pct)
    scale = em / font.upm; sx = scale * hscale
    penx0 = round((TW - advance) / 2.0); base = round(cell_top + font.asc * scale)
    if ink_center:
        lo, hi = ink_extent(font, placed, sx); penx0 = round((TW - (hi - lo)) / 2.0 - lo)
    edges = []; lops = letter_ops(text, rules or [])
    for k, (g, pen) in enumerate(placed):
        for c in transform_contours(font.contours(g), lops.get(k), em, scale, sx):
            pts = [(penx0 + (pen + x) * sx, base - y * scale) for x, y in c]
            for k in range(len(pts)):
                (x0, y0), (x1, y1) = pts[k], pts[(k+1) % len(pts)]
                if y0 != y1: edges.append((x0, y0, x1, y1))
    cov = np.zeros((TH, TW), np.int32)
    if not edges: return np.zeros((TH, TW), np.uint8)
    E = np.array(edges, np.float64)
    x0, y0, x1, y1 = E.T; wind = np.where(y1 > y0, 1, -1)
    ylo = np.minimum(y0, y1); yhi = np.maximum(y0, y1)
    xs_samp = (np.arange(TW * 4) + 0.5) / 4.0
    for sy in range(int(max(0, math.floor(ylo.min() * 4))), int(min(TH * 4, math.ceil(yhi.max() * 4)))):
        yc = (sy + 0.5) / 4.0
        act = (ylo <= yc) & (yhi > yc)
        if not act.any(): continue
        t = (yc - y0[act]) / (y1[act] - y0[act]); xc = x0[act] + t * (x1[act] - x0[act]); wd = wind[act]
        o = np.argsort(xc); xc = xc[o]; wd = wd[o]
        acc = np.cumsum(wd)
        row = np.zeros(TW * 4, np.int8)
        for k in range(len(xc) - 1):
            if acc[k] != 0:
                a = int(np.searchsorted(xs_samp, xc[k])); b = int(np.searchsorted(xs_samp, xc[k+1]))
                row[a:b] = 1
        cov[sy // 4] += row.reshape(TW, 4).sum(1)
    return ((cov * 255 + 8) // 16).clip(0, 255).astype(np.uint8)

def render_mask(sign, slot_i, text, fontdir, log):
    if not text or not text.strip(): return np.zeros((SH, W), np.uint8)
    s = sign.slots[slot_i]
    fpath = None
    want = FUENTE[slot_i] or s['file']
    for f in os.listdir(fontdir):
        if f.lower() == want.lower(): fpath = os.path.join(fontdir, f)
    if not FUENTE[slot_i] and s['face'].startswith('Intruder') and s['lf_weight'] >= 700:     # GDI elige el archivo negrita
        for f in os.listdir(fontdir):
            if f.lower() == 'intrab__.ttf': fpath = os.path.join(fontdir, f)
    if not fpath:
        log.append('falta la fuente %s' % want); return np.zeros((SH, W), np.uint8)
    font = Font.get(fpath); text = text.strip()
    em = max(1, abs(s['lf_height']))
    cell_top = s['offset_y'] + 4 * MOVER[slot_i]
    lfw0 = s['lf_width']
    if TAM[slot_i] != 100:                        # tamaño manual: escala alto y ancho, manteniendo la base
        sc0 = em / font.upm; base0 = cell_top + font.asc * sc0
        em = max(1, int(round(em * TAM[slot_i] / 100.0))); lfw0 = int(round(lfw0 * TAM[slot_i] / 100.0))
        cell_top = int(round(base0 - font.asc * em / font.upm))
    lfw = fit_width(font, text, em, lfw0, TW, s['width_pct'])
    if ANCHO[slot_i] != 100:      # después del ajuste del juego, para que siempre tenga efecto
        lfw = max(1, int(round((lfw if lfw > 0 else font.avg * em / font.upm) * ANCHO[slot_i] / 100.0)))
    p = sign.paints[slot_i]; extra = 2 * max(0, p['mask_word']) + 2 * abs(p['dx']) + 4 if p else 0
    if AJUSTE_ANCHO is not None:
        # [no original] la tinta entera (y el contorno) debe caber con AJUSTE_ANCHO px de margen a cada lado
        lim = TW - 2 * (AJUSTE_ANCHO + extra)
        w = lfw if lfw > 0 else int(round(em))
        while w > 1:
            pl, _ = text_advance(font, text, em, hscale_for(font, em, w), s['width_pct'])
            lo, hi = ink_extent(font, pl, (em / font.upm) * hscale_for(font, em, w))
            if hi - lo <= lim: break
            w -= 1
        if w != lfw: log.append('línea %d estrechada para que quepa (ancho %d -> %d)' % (slot_i + 1, lfw, w))
        lfw = w
    if AJUSTE_ALTO is not None:
        # [no original] si la tinta se sale por arriba o por abajo, se reduce la línea manteniendo su base (o su parte de arriba)
        pl, _ = text_advance(font, text, em, hscale_for(font, em, lfw), s['width_pct'])
        ymin, ymax = ink_vertical(font, pl); sc = em / font.upm
        base = cell_top + font.asc * sc
        top_px, bot_px = base - ymax * sc, base - ymin * sc
        m = AJUSTE_ALTO + extra; f = 1.0
        if top_px < m and ymax > 0: f = (base - m) / (ymax * sc)
        if bot_px > 2 * H - m and ymin < 0: f = min(f, (2 * H - m - top_px) / ((ymax - ymin) * sc))
        if f < 1.0:
            new_em = max(1, int(em * f)); sc2 = new_em / font.upm
            if top_px < m: cell_top = int(round(base - font.asc * sc2))
            else: cell_top = int(round(top_px + ymax * sc2 - font.asc * sc2))
            log.append('línea %d reducida al %d%% porque se salía por arriba o por abajo' % (slot_i + 1, round(100 * new_em / em)))
            lfw = int(round(lfw * new_em / em)); em = new_em
    t = raster_line(font, text, em, hscale_for(font, em, lfw), s['width_pct'], cell_top, ink_center=AJUSTE_ANCHO is not None, rules=LETRA[slot_i]).astype(np.int32)
    if CURSIVA[slot_i]:                           # [no original] cursiva sintética: inclina las filas alrededor del centro de la tinta
        rows = np.where(t.max(1) > 0)[0]
        if len(rows):
            yc = (rows[0] + rows[-1]) / 2.0; k = CURSIVA[slot_i] / 100.0; o = np.zeros_like(t)
            for y in rows:
                d = int(round((yc - y) * k))
                if d > 0: o[y, d:] = t[y, :-d]
                elif d < 0: o[y, :d] = t[y, -d:]
                else: o[y] = t[y]
            t = o
    if DESPLAZAR[slot_i]:                         # [no original] desplazamiento horizontal (1 px de PS2 = TW/128 px del raster)
        d = int(round(DESPLAZAR[slot_i] * TW / 128.0)); o = np.zeros_like(t)
        if d > 0: o[:, d:] = t[:, :-d]
        else: o[:, :d] = t[:, -d:]
        t = o
    return ((t[0::2, 0::2] + t[0::2, 1::2] + t[1::2, 0::2] + t[1::2, 1::2]) >> 2).astype(np.uint8)

# ------------------------------------------------------------------ máscaras y efectos
def gauss_taps(sigma, dists):
    s = F32(sigma)
    n = 3 - math.trunc(float(s) * -2.5)
    t = np.exp(F32(-0.5) * np.asarray(dists, np.float64) / (float(s) * float(s))) / (float(s) * float(s) * 6.2831853)
    return t / t.sum()

def kernel_size(sigma): return 3 - math.trunc(float(F32(sigma)) * -2.5)

def shift(m, dx, dy):
    o = np.zeros_like(m); h, w = m.shape
    ys = slice(max(0, dy), min(h, h + dy)); xs = slice(max(0, dx), min(w, w + dx))
    yd = slice(max(0, -dy), min(h, h - dy)); xd = slice(max(0, -dx), min(w, w - dx))
    o[ys, xs] = m[yd, xd]; return o

def morph(m, r, fn):
    from scipy.ndimage import maximum_filter1d, minimum_filter1d
    f = maximum_filter1d if fn == 'max' else minimum_filter1d
    m = f(m, 2 * r + 1, axis=1, mode='constant', cval=0)
    return f(m, 2 * r + 1, axis=0, mode='constant', cval=0)

def blur1d(m, sigma):
    n = kernel_size(sigma)
    if n <= 0: return np.zeros_like(m)
    c = (n - 1) // 2; taps = gauss_taps(sigma, [(k - c) ** 2 for k in range(n)])
    def pass_(a, axis):
        a = a.astype(np.float64); out = np.zeros_like(a); L = a.shape[axis]
        for k in range(n):
            off = k - c
            if axis == 1:
                if off >= 0: out[:, :L-off] += taps[k] * a[:, off:]
                else: out[:, -off:] += taps[k] * a[:, :L+off]
            else:
                if off >= 0: out[:L-off] += taps[k] * a[off:]
                else: out[-off:] += taps[k] * a[:L+off]
        return np.trunc(out).astype(np.int64).astype(np.uint8)
    return pass_(pass_(m, 1), 0)

def shape_paint(mask, p):
    m = shift(mask, p['dx'], p['dy'])
    if p['mask_word'] < 0: m = morph(m, -p['mask_word'], 'min')
    elif p['mask_word'] > 0: m = morph(m, p['mask_word'], 'max')
    if p['mask_param'] != 0 and not math.isnan(p['mask_param']): m = blur1d(m, p['mask_param'])
    return m

def bevel(cov, iters):
    h, w = cov.shape
    shape = np.zeros((h, w), np.uint8); ink = np.where(cov != 0, 255, 0).astype(np.uint8)
    for step in range(iters):
        u = F32(1.0) - F32(step) / F32(iters); u2 = u * u; cub = u * u2
        level = int(math.trunc(float((cub + cub - u2 * F32(3.0)) * F32(256.0)))) & 0xFF
        mn = ink.copy(); P = np.pad(ink, 1, constant_values=255)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0: continue
                nb = P[1+dy:1+dy+h, 1+dx:1+dx+w].copy()
                if dy == 1: nb[h-2:, :] = 255          # las 2 últimas filas no miran abajo
                if dx == 1: nb[:, w-2:] = 255          # las 2 últimas columnas no miran a la derecha
                mn = np.minimum(mn, nb)
        ch = mn != ink
        if not ch.any(): break
        shape[ch] = level; ink = mn
    return shape | ink

def blur2d(shape, cov, sigma):
    n = kernel_size(sigma)
    if n <= 0: return shape
    c = (n - 1) // 2; below = (n + 2) // 2 - 1
    taps = gauss_taps(sigma, [(a - c) ** 2 + (b - c) ** 2 for a in range(n) for b in range(n)]).reshape(n, n)
    h, w = shape.shape; P = np.pad(shape.astype(np.float64), ((c, below), (c, below)), mode='edge')
    out = np.zeros((h, w))
    for a in range(n):
        for b in range(n):
            out += taps[a, b] * P[a:a+h, b:b+w]
    res = shape.copy(); sel = cov != 0
    res[sel] = np.trunc(out[sel]).astype(np.int64).astype(np.uint8)
    return res

def descimate(strip, height):
    sh, sw = strip.shape[:2]
    if height > sh:
        idx = [min(sh - 1, r * sh // height) for r in range(height)]; return strip[idx]
    step = ((sh << 16) + 32768) // height; out = np.zeros((height, sw, 4), np.uint8)
    for r in range(height):
        a = r * step >> 16; b = min(sh, (r + 1) * step >> 16); cnt = max(1, b - a)
        out[r] = ((strip[a:a+cnt].astype(np.int64).sum(0) & 0xFFFF) // cnt).astype(np.uint8)
    return out

def blend(dst, src, alpha):
    d = dst.astype(np.int64)
    return np.clip(d + ((alpha.astype(np.int64) * (np.asarray(src, np.int64) - d)) >> 8), 0, 255).astype(np.uint8)

def paint(surface, mask, p):
    if p is None: return
    a = (mask.astype(np.int64) * p['A']) >> 8
    surface[..., 0] = np.maximum(surface[..., 0], a)
    for ch, key in ((1, 'R'), (2, 'G'), (3, 'B')):
        surface[..., ch] = blend(surface[..., ch], (p[key] * p['A']) >> 8, a)

def light(params):
    th = F32(params[6]) * F32(-0.01745329238474369); ph = F32(params[7]) * F32(0.01745329238474369)
    ct = F32(math.cos(th)); ay = -(F32(math.sin(ph)) * ct); ax = F32(math.cos(ph)) * ct; az = -F32(math.sin(F32(th)))
    s = F32(1.0) / F32(math.sqrt(ay*ay + az*az + ax*ax)); lx, ly, lz = F32(s*ax), F32(s*ay), F32(s*az)
    hx, hy, hz = lx * F32(0.5), ly * F32(0.5), (lz + F32(1)) * F32(0.5)
    hs = F32(1.0) / F32(math.sqrt(hz*hz + hy*hy + hx*hx))
    return (lx, ly, lz), (F32(hs*hx), F32(hs*hy), F32(hs*hz))

def effect(surface, mask, strip, eff):
    if not mask.any(): return
    rows = np.where(mask[:, :W-1].any(1))[0]
    top, bottom = rows.min(), rows.max(); ext = bottom - top + 1
    mat = descimate(strip, ext)
    shape = bevel(mask, eff['mask_word'])
    if eff['params'][1] > 0: shape = blur2d(shape, mask, eff['params'][1])
    p = [F32(v) for v in eff['params']]
    if eff.get('luz'): p[2], p[3], p[4] = (F32(v) for v in eff['luz'])
    (lx, ly, lz), (hX, hY, hZ) = light(eff['params'])
    flat = np.concatenate([shape.ravel().astype(np.int64), [0] * (W + 1)])
    ys, xs = np.nonzero(mask[top:bottom+1]); ys = ys + top
    at = ys * W + xs
    dxi = flat[at + 1] - flat[at]; dyi = flat[at + W] - flat[at]
    inv = F32(0.003921568859368563)
    dx = (dxi.astype(F32) * p[0]) * inv; dy = (dyi.astype(F32) * p[0]) * inv
    sc = (F32(1.0) / np.sqrt((dx*dx + dy*dy) + F32(1.0))).astype(F32)
    ny = (sc * dy).astype(F32); nx = (sc * dx).astype(F32); nz = sc
    dd = ((nx*lx + ny*ly) + nz*lz).astype(F32); sd = ((nx*hX + ny*hY) + nz*hZ).astype(F32)
    with np.errstate(invalid='ignore', over='ignore'):
        spec = np.where(sd > 0, (np.power(np.maximum(sd, F32(0)), p[5]) * p[4]).astype(F32), F32(0))
    src = mat[ys - top, xs % strip.shape[1]]
    alpha = mask[ys, xs]
    surface[ys, xs, 0] = np.maximum(surface[ys, xs, 0], alpha)
    for ch in (1, 2, 3):
        unit = (src[:, ch].astype(F32) * inv).astype(F32)
        s = (unit * p[2]).astype(F32)
        s = np.where(dd > 0, ((dd * p[3]) * unit).astype(F32) + s, s).astype(F32)
        s = np.where(sd > 0, spec + s, s).astype(F32)
        v = (s * F32(255)).astype(F32)
        v = np.where(v > 255, 255, np.where(v < 0, 0, np.trunc(np.nan_to_num(v, nan=0.0)))).astype(np.int64)
        surface[ys, xs, ch] = blend(surface[ys, xs, ch], v, alpha)

def straighten(s):
    a = s[..., 0].astype(np.int64); out = s.copy()
    part = (a > 0) & (a < 255)
    for ch in (1, 2, 3):
        c = s[..., ch].astype(np.int64)
        out[..., ch] = np.where(part, np.minimum(255, (c * 255 + a // 2) // np.maximum(a, 1)), c)
    return out

def compose(sign, lines, fontdir, board=None):
    """Devuelve el cartel 256x128 en RGBA (alfa recto). board: tabla 256x128 RGBA opcional para v101."""
    log = []
    surface = np.zeros((SH, W, 4), np.uint8)   # ARGB
    b = sign.board
    if b is None and sign.board_raw is not None and board is None:
        b = decode_board(sign.board_raw)
    if b is None and board is not None:
        b = np.zeros((H, W, 4), np.uint8); bb = np.asarray(board.convert('RGBA'))
        b[..., 0] = bb[..., 3]; b[..., 1:] = bb[..., :3]
    if b is not None:
        for ch in (1, 2, 3): surface[:H, :, ch] = blend(surface[:H, :, ch], b[..., ch], b[..., 0])
        surface[:H, :, 0] = np.maximum(surface[:H, :, 0], b[..., 0])
    masks = [render_mask(sign, i, lines[i] if i < len(lines) else '', fontdir, log) for i in range(2)]
    for i in range(2):                            # [no original] letra hueca: la letra pasa a ser solo su borde
        if HUECO[i]:                              # (el relieve se calcula sobre el borde, como un tubo)
            inner = morph(masks[i], int(HUECO[i]), 'min').astype(np.int64)
            masks[i] = np.clip(masks[i].astype(np.int64) - inner, 0, 255).astype(np.uint8)
    pm = [shape_paint(masks[i], sign.paints[i]) if sign.effects[i]['style'] != 0 and sign.paints[i] else np.zeros((SH, W), np.uint8) for i in range(2)]
    st = [e['style'] for e in sign.effects]
    if st[0] == 2 and st[1] == 2: paint(surface, np.maximum(pm[0], pm[1]), sign.paints[0])
    else:
        for i in range(2):
            if st[i] == 2: paint(surface, pm[i], sign.paints[i])
    for step in range(2):
        i = step if sign.header_flag == 0 else 1 - step
        if st[i] == 1: paint(surface, pm[i], sign.paints[i])
        if TRAZO[i]:                              # [no original] trazo encima de la sombra y debajo de la letra
            v = TRAZO[i] + [None] * 6
            tp = dict(R=int(v[0]), G=int(v[1]), B=int(v[2]), A=int(v[3] if v[3] is not None else 255),
                      mask_word=int(v[4] if v[4] is not None else 2), mask_param=float(v[5] if v[5] is not None else 0.5), dx=0, dy=0)
            paint(surface, shape_paint(masks[i], tp), tp)
        strip = sign.strips[i]
        if RELLENO[i]:
            im = Image.open(RELLENO[i]).convert('RGB').resize((16, 128), Image.LANCZOS); rgb = np.asarray(im)
            strip = np.zeros((128, 16, 4), np.uint8); strip[..., 0] = 255; strip[..., 1:] = rgb
        effect(surface, masks[i], strip, sign.effects[i])
    s = straighten(surface[:H])
    rgba = np.dstack([s[..., 1], s[..., 2], s[..., 3], s[..., 0]])
    return Image.fromarray(rgba, 'RGBA'), log

def load_sign(path):
    d = open(path, 'rb').read()
    if d[:4] == b'DWFB': d = sgn_from_wad(path)
    elif len(d) > 2 and d[1] == 0xFB: d = refpack(d)
    return Sign(d)

# ------------------------------------------------------------------ tabla (ondículas D4, versión 101)
def _d4():
    r3 = math.sqrt(3.0); r2 = math.sqrt(2.0)
    f = lambda n: F32(n * 0.25 / r2)
    return f(r3 + 1), f(r3 + 3), f(3 - r3), f(1 - r3)
_A, _B, _C, _D = _d4()

def _pairs(s0, s1, w0, w1, kind_wrap=None, last=False):
    if kind_wrap == 'colour':
        sm = ((w1*_D + w0*_B) + s0*_C) + s1*_A; wv = ((s0*_D + s1*_B) - w0*_A) - w1*_C
    elif kind_wrap == 'alpha':
        sm = ((s0*_C + w0*_B) + w1*_D) + s1*_A; wv = ((s0*_D + s1*_B) - w0*_A) - w1*_C
    else:
        sm = (s1*_A + w1*_D) + (w0*_B + s0*_C)
        wv = (s0*_D + (s1*_B - (w0*_A + w1*_C))) if last else ((s1*_B + s0*_D) - (w0*_A + w1*_C))
    return sm.astype(F32), wv.astype(F32)

def _inverse_rows(src):            # src (n, size): cada fila
    n, size = src.shape; half = size // 2; out = np.zeros_like(src)
    sm, wv = _pairs(src[:, half-1], src[:, 0], src[:, size-1], src[:, half], 'alpha'); out[:, 0] = sm; out[:, 1] = wv
    for p in range(1, half):
        s0, s1, w0, w1 = src[:, p-1], src[:, p], src[:, half+p-1], src[:, half+p]
        if size < 6:
            sm = (((w1*_D + s0*_C) + s1*_A) + w0*_B).astype(F32); wv = (((s0*_D + s1*_B) - w0*_A) - w1*_C).astype(F32)
        else:
            sm, wv = _pairs(s0, s1, w0, w1, last=(p == half - 1))
        out[:, 2*p] = sm; out[:, 2*p+1] = wv
    return out

def _inverse_cols(src, kind):
    size = src.shape[0]; half = size // 2; out = np.zeros_like(src)
    for p in range(1, half):
        s0, s1, w0, w1 = src[p-1], src[p], src[half+p-1], src[half+p]
        sm, wv = _pairs(s0, s1, w0, w1)
        sml, wvl = _pairs(s0[-1:], s1[-1:], w0[-1:], w1[-1:], last=True)
        sm[-1] = sml[0]; wv[-1] = wvl[0]
        out[2*p] = sm; out[2*p+1] = wv
    sm, wv = _pairs(src[half-1], src[0], src[size-1], src[half], kind); out[0] = sm; out[1] = wv
    return out

def _channel(buf, pos, size, scale, kind):
    rows = np.zeros((size, size), F32); sc = F32(scale)
    for r in range(size):
        vals = []
        for i in range(size):
            v = buf[pos] - 256 if buf[pos] > 127 else buf[pos]; pos += 1
            if v == -128: v = struct.unpack_from('<h', buf, pos)[0]; pos += 2
            vals.append(v)
        rows[r] = (np.array(vals, F32) * sc).astype(F32)
    return _inverse_cols(_inverse_rows(rows), kind), pos

def decode_board(raw):
    import zlib
    w, h, b = u32(raw, 0), u32(raw, 4), u32(raw, 8); p = raw[12:]
    scales = struct.unpack_from('<4f', p, 0); cl, al = u32(p, 16), u32(p, 20)
    side = 8
    while side < max(w, h): side *= 2
    col = zlib.decompress(p[24+28:24+cl]); alp = zlib.decompress(p[24+cl+28:24+cl+al])
    y, q = _channel(col, 0, side, scales[0], 'colour'); cb, q = _channel(col, q, side//2, scales[1], 'colour')
    cr, q = _channel(col, q, side//2, scales[2], 'colour'); a, _ = _channel(alp, 0, side, scales[3], 'alpha')
    magic = F32(12583040.0)
    cbf = np.repeat(np.repeat(cb, 2, 0), 2, 1)[:h, :w]; crf = np.repeat(np.repeat(cr, 2, 0), 2, 1)[:h, :w]
    bt = (cbf * F32(1.772) + magic).astype(F32); rt = (crf * F32(1.402) + magic).astype(F32)
    gt = ((magic - cbf * F32(0.344136)) - crf * F32(0.714136)).astype(F32); L = y[:h, :w]
    tb = lambda v: np.clip((v.astype(F32).view(np.int32) & 0x1FF) - 128, 0, 255).astype(np.uint8)
    out = np.zeros((h, w, 4), np.uint8)
    aa = a[:h, :w]; out[..., 0] = np.where(~(aa >= 0), 0, np.where(aa > 255, 255, np.trunc(np.nan_to_num(aa)))).astype(np.uint8)
    out[..., 3] = tb(L + rt); out[..., 2] = tb(L + gt); out[..., 1] = tb(L + bt)   # planos de croma cruzados respecto a ARGB
    return out

if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 4: print(__doc__); sys.exit(1)
    fontdir = os.path.dirname(os.path.abspath(__file__)); ps2 = None
    if '--fonts' in a: k = a.index('--fonts'); fontdir = a[k+1]; del a[k:k+2]
    if '--ps2' in a: k = a.index('--ps2'); ps2 = a[k+1]; del a[k:k+2]
    def opt(name, default=None, number=True):
        if name not in a: return None
        k = a.index(name); del a[k]
        if k < len(a) and a[k].lstrip('-').isdigit(): v = int(a[k]); del a[k]; return v
        return default
    v = opt('--ajustar', 8)
    if v is not None: AJUSTE_ANCHO = AJUSTE_ALTO = v
    v = opt('--ajustar-ancho', 8)
    if v is not None: AJUSTE_ANCHO = v
    v = opt('--ajustar-alto', 8)
    if v is not None: AJUSTE_ALTO = v
    for i in (0, 1):
        v = opt('--tam%d' % (i + 1))
        if v is not None: TAM[i] = v
        v = opt('--mover%d' % (i + 1))
        if v is not None: MOVER[i] = v
        v = opt('--ancho%d' % (i + 1))
        if v is not None: ANCHO[i] = v
        k = '--desplazar%d' % (i + 1)
        if k in a: j = a.index(k); DESPLAZAR[i] = float(a[j + 1]); del a[j:j + 2]
        k = '--espacio%d' % (i + 1)
        if k in a: j = a.index(k); ESPACIO[i] = int(a[j + 1]); del a[j:j + 2]
        k = '--cursiva%d' % (i + 1)
        if k in a: j = a.index(k); CURSIVA[i] = float(a[j + 1]); del a[j:j + 2]
        k = '--contorno%d' % (i + 1)
        if k in a: j = a.index(k); CONTORNO[i] = [int(v) for v in a[j + 1].split(',')]; del a[j:j + 2]
        k = '--letra%d' % (i + 1)
        while k in a:
            j = a.index(k); sel, ops = a[j + 1].split(':', 1); LETRA[i].append((sel, ops.split(','))); del a[j:j + 2]
        k = '--hueco%d' % (i + 1)
        if k in a: j = a.index(k); HUECO[i] = int(a[j + 1]); del a[j:j + 2]
        k = '--trazo%d' % (i + 1)
        if k in a: j = a.index(k); TRAZO[i] = [float(v) for v in a[j + 1].split(',')]; del a[j:j + 2]
        k = '--sombra%d' % (i + 1)
        if k in a: j = a.index(k); SOMBRA[i] = [float(v) for v in a[j + 1].split(',')]; del a[j:j + 2]
        k = '--luz%d' % (i + 1)
        if k in a: j = a.index(k); LUZ[i] = [float(v) for v in a[j + 1].split(',')]; del a[j:j + 2]
        k = '--fuente%d' % (i + 1)
        if k in a: j = a.index(k); FUENTE[i] = a[j + 1]; del a[j:j + 2]
        k = '--relleno%d' % (i + 1)
        if k in a: j = a.index(k); RELLENO[i] = a[j + 1]; del a[j:j + 2]
    sign = load_sign(a[0])
    for i in (0, 1):
        if LUZ[i]: sign.effects[i]['luz'] = LUZ[i]
        if ESPACIO[i] is not None: sign.slots[i]['width_pct'] = ESPACIO[i]
        if CONTORNO[i] and sign.paints[i]: 
            sign.paints[i]['R'], sign.paints[i]['G'], sign.paints[i]['B'] = CONTORNO[i][:3]
            if len(CONTORNO[i]) > 3: sign.paints[i]['A'] = CONTORNO[i][3]
    for i in (0, 1):
        if SOMBRA[i]:
            v = SOMBRA[i] + [None] * 8
            sign.paints[i] = dict(R=int(v[2] if v[2] is not None else 0), G=int(v[3] if v[3] is not None else 0),
                                  B=int(v[4] if v[4] is not None else 40), A=int(v[5] if v[5] is not None else 170),
                                  mask_word=int(v[7] or 0), mask_param=float(v[6] or 0),
                                  dx=int(round(v[0] * 2)), dy=int(round(v[1] * 2)))
            if sign.effects[i]['style'] == 0: sign.effects[i]['style'] = 2
    img, log = compose(sign, [a[1], a[2]], fontdir)
    for l in log: print('aviso:', l)
    img.save(a[3]); print('escrito', a[3])
    if ps2: img.resize((128, 64), Image.LANCZOS).save(ps2); print('escrito', ps2)
