#!/usr/bin/env python3
"""
tpw_sign_gui.py - Ventana para crear carteles de Theme Park World con tpw_sign.py.

Ponlo en la misma carpeta que tpw_sign.py (y las fuentes .TTF) y ábrelo con doble clic
(o: python tpw_sign_gui.py).
  1. "Abrir .wad"        -> elige el .wad de PC de la atracción (o un .sgn).
  2. Escribe las dos líneas y mueve las barras de la derecha: la vista se redibuja sola.
  3. "Cargar referencia" -> el sign_eng / sign_ger de PS2 (PNG o .ssh) para comparar debajo.
  4. "Exportar PC" (256x128) o "Exportar PS2" (128x64): solo guarda el PNG, como antes.
  Extra: "Guardar ajustes" / "Cargar ajustes" (archivo .json por cartel) y "Copiar comando",
  que da la línea de tpw_sign.py equivalente (la vista se dibuja con esa misma línea).
Necesita: numpy, pillow, fonttools (y tkinter, que viene con Python en Windows).
ssh_gm.py es opcional (solo para cargar referencias en .ssh).
"""
import os, sys, json, threading, traceback

def _fallo(msg):
    """Si algo falla al abrir con doble clic, la consola no se cierra sin enseñar el error."""
    print(msg)
    try: input('\nPulsa Enter para cerrar...')
    except Exception: pass
    sys.exit(1)

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
try:
    import numpy as np
    from PIL import Image
    import tpw_sign as S
except Exception:
    _fallo('No se pudo arrancar:\n\n' + traceback.format_exc() +
           '\nPython usado: ' + sys.executable +
           '\nCarpeta del script: ' + AQUI +
           '\n\n- Si dice "No module named tpw_sign": pon tpw_sign.py en esta misma carpeta.'
           '\n- Si dice "No module named numpy/PIL/fontTools": ese Python no los tiene instalados;'
           '\n  ejecuta:  "' + sys.executable + '" -m pip install numpy pillow fonttools')
try:
    import ssh_gm as G
except Exception:
    G = None

# ================================================================== lógica (sin ventanas)
def fmt(v):
    """Número para la línea de comandos: entero si lo es, si no con hasta 2 decimales."""
    v = round(float(v), 2)
    return str(int(v)) if v == int(v) else ('%.2f' % v).rstrip('0').rstrip('.')

def build_args(cfg):
    """Opciones de tpw_sign.py a partir de los ajustes (sin el .wad, textos ni salidas)."""
    a = []
    g = cfg['general']
    if g['ajustar_ancho']: a += ['--ajustar-ancho', str(int(g['margen_ancho']))]
    if g['ajustar_alto']: a += ['--ajustar-alto', str(int(g['margen_alto']))]
    for i, L in enumerate(cfg['lineas']):
        n = str(i + 1)
        if L['fuente']: a += ['--fuente' + n, L['fuente']]
        if int(L['tam']) != 100: a += ['--tam' + n, str(int(L['tam']))]
        if int(L['ancho']) != 100: a += ['--ancho' + n, str(int(L['ancho']))]
        if L['espacio_on']: a += ['--espacio' + n, str(int(L['espacio']))]
        if float(L['cursiva']) != 0: a += ['--cursiva' + n, fmt(L['cursiva'])]
        if int(L['mover']) != 0: a += ['--mover' + n, str(int(L['mover']))]
        if float(L['desplazar']) != 0: a += ['--desplazar' + n, fmt(L['desplazar'])]
        if L['luz_on']: a += ['--luz' + n, ','.join(fmt(v) for v in L['luz'])]
        if L['contorno_on']: a += ['--contorno' + n, ','.join(str(int(v)) for v in list(L['contorno_rgb']) + [L['contorno_a']])]
        if L['sombra_on']:
            v = [L['sombra_dx'], L['sombra_dy']] + list(L['sombra_rgb']) + [L['sombra_a'], L['sombra_difum'], L['sombra_grosor']]
            a += ['--sombra' + n, ','.join(fmt(x) for x in v)]
        if L['trazo_on']:
            v = list(L['trazo_rgb']) + [L['trazo_a'], L['trazo_grosor'], L['trazo_difum']]
            a += ['--trazo' + n, ','.join(fmt(x) for x in v)]
        if int(L['hueco']) > 0: a += ['--hueco' + n, str(int(L['hueco']))]
        if L['relleno']: a += ['--relleno' + n, L['relleno']]
        for r in L['letras']: a += ['--letra' + n, r]
    return a

def reset_globals():
    S.AJUSTE_ANCHO = None; S.AJUSTE_ALTO = None
    S.TAM = [100, 100]; S.MOVER = [0, 0]; S.RELLENO = [None, None]; S.FUENTE = [None, None]
    S.LUZ = [None, None]; S.ESPACIO = [None, None]; S.CURSIVA = [0, 0]; S.DESPLAZAR = [0, 0]
    S.SOMBRA = [None, None]; S.HUECO = [0, 0]; S.TRAZO = [None, None]; S.LETRA = [[], []]
    S.CONTORNO = [None, None]; S.ANCHO = [100, 100]

def apply_args(sign, args):
    """Lo mismo que hace el bloque principal de tpw_sign.py con las opciones."""
    reset_globals()
    a = list(args)
    def opt(name, default=None):
        if name not in a: return None
        k = a.index(name); del a[k]
        if k < len(a) and a[k].lstrip('-').isdigit(): v = int(a[k]); del a[k]; return v
        return default
    v = opt('--ajustar', 8)
    if v is not None: S.AJUSTE_ANCHO = S.AJUSTE_ALTO = v
    v = opt('--ajustar-ancho', 8)
    if v is not None: S.AJUSTE_ANCHO = v
    v = opt('--ajustar-alto', 8)
    if v is not None: S.AJUSTE_ALTO = v
    for i in (0, 1):
        n = str(i + 1)
        v = opt('--tam' + n)
        if v is not None: S.TAM[i] = v
        v = opt('--mover' + n)
        if v is not None: S.MOVER[i] = v
        v = opt('--ancho' + n)
        if v is not None: S.ANCHO[i] = v
        def take(k):
            if k in a: j = a.index(k); val = a[j + 1]; del a[j:j + 2]; return val
            return None
        v = take('--desplazar' + n)
        if v is not None: S.DESPLAZAR[i] = float(v)
        v = take('--espacio' + n)
        if v is not None: S.ESPACIO[i] = int(v)
        v = take('--cursiva' + n)
        if v is not None: S.CURSIVA[i] = float(v)
        v = take('--contorno' + n)
        if v is not None: S.CONTORNO[i] = [int(x) for x in v.split(',')]
        while ('--letra' + n) in a:
            v = take('--letra' + n); sel, ops = v.split(':', 1); S.LETRA[i].append((sel, ops.split(',')))
        v = take('--hueco' + n)
        if v is not None: S.HUECO[i] = int(v)
        v = take('--trazo' + n)
        if v is not None: S.TRAZO[i] = [float(x) for x in v.split(',')]
        v = take('--sombra' + n)
        if v is not None: S.SOMBRA[i] = [float(x) for x in v.split(',')]
        v = take('--luz' + n)
        if v is not None: S.LUZ[i] = [float(x) for x in v.split(',')]
        v = take('--fuente' + n)
        if v is not None: S.FUENTE[i] = v
        v = take('--relleno' + n)
        if v is not None: S.RELLENO[i] = v
    for i in (0, 1):
        if S.LUZ[i]: sign.effects[i]['luz'] = S.LUZ[i]
        if S.ESPACIO[i] is not None: sign.slots[i]['width_pct'] = S.ESPACIO[i]
        if S.CONTORNO[i] and sign.paints[i]:
            sign.paints[i]['R'], sign.paints[i]['G'], sign.paints[i]['B'] = S.CONTORNO[i][:3]
            if len(S.CONTORNO[i]) > 3: sign.paints[i]['A'] = S.CONTORNO[i][3]
    for i in (0, 1):
        if S.SOMBRA[i]:
            v = S.SOMBRA[i] + [None] * 8
            sign.paints[i] = dict(R=int(v[2] if v[2] is not None else 0), G=int(v[3] if v[3] is not None else 0),
                                  B=int(v[4] if v[4] is not None else 40), A=int(v[5] if v[5] is not None else 170),
                                  mask_word=int(v[7] or 0), mask_param=float(v[6] or 0),
                                  dx=int(round(v[0] * 2)), dy=int(round(v[1] * 2)))
            if sign.effects[i]['style'] == 0: sign.effects[i]['style'] = 2

class Cartel:
    """El .sgn cargado. Guarda los bytes y la tabla ya decodificada para no repetirlo en cada vista."""
    def __init__(self, path):
        d = open(path, 'rb').read()
        if d[:4] == b'DWFB': d = S.sgn_from_wad(path)
        elif len(d) > 2 and d[1] == 0xFB: d = S.refpack(d)
        self.path = path; self.raw = d
        s = S.Sign(d)
        self.board = s.board if s.board is not None else (S.decode_board(s.board_raw) if s.board_raw is not None else None)
        self.info = s
    def nuevo(self):
        s = S.Sign(self.raw)
        if self.board is not None: s.board = self.board.copy(); s.board_raw = None
        return s

def render(cartel, l1, l2, args, fontdir):
    """Devuelve (imagen PC 256x128, imagen PS2 128x64, avisos)."""
    sign = cartel.nuevo()
    apply_args(sign, args)
    img, log = S.compose(sign, [l1, l2], fontdir)
    return img, img.resize((128, 64), Image.LANCZOS), log

def comando(wad, l1, l2, args):
    q = lambda s: '"%s"' % s
    parts = ['python', 'tpw_sign.py', q(os.path.basename(wad)) if wad else '<WAD>', q(l1), q(l2),
             'grande.png', '--ps2', 'sign_ger.png']
    for x in args:
        if os.path.isabs(x) and os.path.dirname(os.path.abspath(x)) == AQUI: x = os.path.basename(x)
        parts.append(q(x) if (' ' in x or x == '' or os.sep in x or '/' in x) else x)
    return ' '.join(parts)

def load_reference(path):
    """PNG o .ssh (primera textura) -> imagen RGBA."""
    d = open(path, 'rb').read()
    if d[:4] == b'SHPS' or path.lower().endswith('.ssh'):
        if G is None: raise ValueError('falta ssh_gm.py en la carpeta para leer .ssh')
        for t, o, e in G.entries(d):
            if d[o + 16:o + 18] == b'GM': return G.decode_gm(d, o + 16).convert('RGBA')
        raise ValueError('el .ssh no tiene texturas GM')
    return Image.open(path).convert('RGBA')

def linea_defecto(info, i):
    """Ajustes por defecto de una línea (sin cambios = igual que el PC)."""
    eff = info.effects[i]['params'] if info else [0, 0, 1.0, 0.3, 1.1]
    p = info.paints[i] if info else None
    return dict(fuente='', tam=100, ancho=100, espacio_on=False,
                espacio=info.slots[i]['width_pct'] if info else 100,
                cursiva=0.0, mover=0, desplazar=0.0,
                luz_on=False, luz=[round(float(eff[2]), 2), round(float(eff[3]), 2), round(float(eff[4]), 2)],
                contorno_on=False, contorno_rgb=[p['R'], p['G'], p['B']] if p else [0, 0, 0], contorno_a=p['A'] if p else 255,
                sombra_on=False, sombra_dx=1.0, sombra_dy=2.0, sombra_rgb=[0, 0, 40], sombra_a=170,
                sombra_difum=1.5, sombra_grosor=0,
                trazo_on=False, trazo_rgb=[0, 0, 0], trazo_a=255, trazo_grosor=2, trazo_difum=0.5,
                hueco=0, relleno='', letras=[])

def config_defecto(info=None):
    return dict(general=dict(ajustar_ancho=False, margen_ancho=8, ajustar_alto=False, margen_alto=8),
                lineas=[linea_defecto(info, 0), linea_defecto(info, 1)])

def numerar(texto):
    """'Ciclón' -> 'C=1 i=2 c=3 l=4 ó=5 n=6' (posiciones para --letra, sin espacios)."""
    out = []; n = 0
    for ch in texto.strip():
        if ch == ' ': continue
        n += 1; out.append('%s=%d' % (ch, n))
    return '  '.join(out)

# ================================================================== ventana
def run_gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, colorchooser
    from PIL import ImageTk

    FONDOS = {'Cuadros': None, 'Negro': (0, 0, 0), 'Gris': (110, 110, 110), 'Blanco': (255, 255, 255),
              'Verde': (60, 90, 60)}

    root = tk.Tk(); root.title('TPW - Creador de carteles')
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    # vistas de 512x256 (PS2 x4) si la pantalla es alta; si no, 384x192 (PS2 x3)
    VW, VH = (512, 256) if sh >= 900 else (384, 192)
    root.geometry('%dx%d+0+0' % (min(1220, sw - 20), min(800, sh - 80))); root.minsize(900, 560)
    st = dict(cartel=None, ref=None, ref_path=None, pc=None, ps2=None, busy=False, pending=False,
              after=None, result=None, loading=False, fontdir=AQUI)

    # ---------------------------------------------------------- variables
    t1 = tk.StringVar(); t2 = tk.StringVar()
    gv = dict(ajustar_ancho=tk.BooleanVar(), margen_ancho=tk.IntVar(value=8),
              ajustar_alto=tk.BooleanVar(), margen_alto=tk.IntVar(value=8))
    vista = tk.StringVar(value='PS2'); fondo = tk.StringVar(value='Cuadros')

    def mk_line_vars():
        d = config_defecto()['lineas'][0]
        v = {}
        for k, x in d.items():
            if k in ('letras',): v[k] = []
            elif k.endswith('_rgb'): v[k] = list(x)
            elif k == 'luz': v[k] = [tk.DoubleVar(value=y) for y in x]
            elif isinstance(x, bool): v[k] = tk.BooleanVar(value=x)
            elif isinstance(x, int): v[k] = tk.IntVar(value=x)
            elif isinstance(x, float): v[k] = tk.DoubleVar(value=x)
            else: v[k] = tk.StringVar(value=x)
        return v
    LV = [mk_line_vars(), mk_line_vars()]

    def gget(var, default=0):
        try: return var.get()
        except (tk.TclError, ValueError): return default

    def read_cfg():
        cfg = dict(general={k: gget(v) for k, v in gv.items()}, lineas=[])
        for v in LV:
            L = {}
            for k, x in v.items():
                if k == 'letras' or k.endswith('_rgb'): L[k] = list(x)
                elif k == 'luz': L[k] = [gget(y) for y in x]
                else: L[k] = gget(x)
            cfg['lineas'].append(L)
        return cfg

    def write_cfg(cfg):
        st['loading'] = True
        try:
            for k, v in gv.items(): v.set(cfg['general'][k])
            for i, v in enumerate(LV):
                L = cfg['lineas'][i]
                for k, x in v.items():
                    if k not in L: continue
                    if k == 'letras': x[:] = list(L[k])
                    elif k.endswith('_rgb'): x[:] = list(L[k])
                    elif k == 'luz':
                        for y, val in zip(x, L[k]): y.set(val)
                    else: x.set(L[k])
            for f in refreshers: f()
        finally:
            st['loading'] = False
        changed()

    # ---------------------------------------------------------- barra de arriba
    top = tk.Frame(root, padx=6, pady=6); top.pack(fill='x')
    def boton(txt, cmd, w=None):
        b = ttk.Button(top, text=txt, command=cmd, width=w); b.pack(side='left', padx=2); return b
    lbl_wad = None

    # ---------------------------------------------------------- cuerpo
    body = tk.PanedWindow(root, orient='horizontal', sashwidth=6); body.pack(fill='both', expand=True)
    left = tk.Frame(body, padx=6); right = tk.Frame(body)
    body.add(left, minsize=VW + 28); body.add(right, minsize=420)

    texts = tk.Frame(left); texts.pack(fill='x', pady=(0, 4))
    tk.Label(texts, text='Línea 1:').grid(row=0, column=0, sticky='w')
    e1 = ttk.Entry(texts, textvariable=t1, width=40, font=('Segoe UI', 11)); e1.grid(row=0, column=1, sticky='we', padx=4)
    tk.Label(texts, text='Línea 2:').grid(row=1, column=0, sticky='w')
    e2 = ttk.Entry(texts, textvariable=t2, width=40, font=('Segoe UI', 11)); e2.grid(row=1, column=1, sticky='we', padx=4)
    num1 = tk.Label(texts, fg='#666', font=('Consolas', 9)); num1.grid(row=0, column=2, sticky='w')
    num2 = tk.Label(texts, fg='#666', font=('Consolas', 9)); num2.grid(row=1, column=2, sticky='w')
    texts.columnconfigure(1, weight=1)

    opts = tk.Frame(left); opts.pack(fill='x')
    tk.Label(opts, text='Vista:').pack(side='left')
    for v in ('PS2', 'PC'):
        ttk.Radiobutton(opts, text=v + (' 128x64' if v == 'PS2' else ' 256x128'), value=v, variable=vista,
                        command=lambda: show()).pack(side='left')
    tk.Label(opts, text='   Fondo:').pack(side='left')
    cb_f = ttk.Combobox(opts, values=list(FONDOS), textvariable=fondo, width=8, state='readonly')
    cb_f.pack(side='left'); cb_f.bind('<<ComboboxSelected>>', lambda e: show())

    tk.Label(left, text='Tu cartel', font=('Segoe UI', 9, 'bold')).pack(anchor='w', pady=(6, 0))
    cv1 = tk.Canvas(left, width=VW, height=VH, highlightthickness=1, highlightbackground='#999'); cv1.pack(anchor='w')
    tk.Label(left, text='Referencia (PS2 original)', font=('Segoe UI', 9, 'bold')).pack(anchor='w', pady=(6, 0))
    cv2 = tk.Canvas(left, width=VW, height=VH, highlightthickness=1, highlightbackground='#999'); cv2.pack(anchor='w')
    status = tk.Label(left, anchor='w', justify='left', fg='#a33', wraplength=VW); status.pack(fill='x', pady=4)
    cmdbox = tk.Text(left, height=4, wrap='word', font=('Consolas', 9), bg='#f4f4f4'); cmdbox.pack(fill='x')

    # panel derecho con scroll
    gen = ttk.LabelFrame(right, text='General', padding=4); gen.pack(fill='x', padx=4, pady=4)
    info_lbl = tk.Label(right, anchor='w', justify='left', fg='#225', font=('Segoe UI', 9))
    info_lbl.pack(fill='x', padx=6)
    nb = ttk.Notebook(right); nb.pack(fill='both', expand=True, padx=4, pady=4)

    scroll_canvases = []
    def wheel(e):
        w = root.winfo_containing(e.x_root, e.y_root)
        while w is not None and w not in scroll_canvases:
            w = getattr(w, 'master', None)
        if w is None: return
        if isinstance(e.widget, (tk.Spinbox, ttk.Combobox, tk.Scale)): return 'break'
        w.yview_scroll(int(-e.delta / 120) if e.delta else (1 if e.num == 5 else -1), 'units')
    root.bind_all('<MouseWheel>', wheel); root.bind_all('<Button-4>', wheel); root.bind_all('<Button-5>', wheel)

    def scroll_tab(title):
        outer = tk.Frame(nb); nb.add(outer, text=title)
        c = tk.Canvas(outer, highlightthickness=0); sb = ttk.Scrollbar(outer, orient='vertical', command=c.yview)
        inner = tk.Frame(c); win = c.create_window((0, 0), window=inner, anchor='nw')
        c.configure(yscrollcommand=sb.set); sb.pack(side='right', fill='y'); c.pack(side='left', fill='both', expand=True)
        inner.bind('<Configure>', lambda e: c.configure(scrollregion=c.bbox('all')))
        c.bind('<Configure>', lambda e: c.itemconfigure(win, width=e.width))
        scroll_canvases.append(c)
        return inner

    refreshers = []     # funciones que repintan botones de color, listas... tras cargar ajustes

    def fila(parent, texto, var, lo, hi, res=1, default=None, w=180):
        f = tk.Frame(parent); f.pack(fill='x', pady=1)
        tk.Label(f, text=texto, width=14, anchor='w').pack(side='left')
        sc = tk.Scale(f, from_=lo, to=hi, resolution=res, orient='horizontal', variable=var, showvalue=0, length=w)
        sc.pack(side='left', fill='x', expand=True)
        sp = tk.Spinbox(f, from_=lo, to=hi, increment=res, textvariable=var, width=7); sp.pack(side='left', padx=3)
        if default is not None:
            ttk.Button(f, text='↺', width=2, command=lambda: var.set(default)).pack(side='left')
        return f

    def color_btn(parent, lst, texto='Color'):
        f = tk.Frame(parent); f.pack(fill='x', pady=1)
        tk.Label(f, text=texto, width=14, anchor='w').pack(side='left')
        b = tk.Button(f, width=6, relief='groove')
        txt = tk.StringVar()                      # [v12] el color también se puede escribir: R,G,B (Enter)
        ent = ttk.Entry(f, textvariable=txt, width=12)
        tk.Label(f, text='(escribe R,G,B y Enter)', fg='#888').pack(side='right')
        def hexcol():
            return '#%02x%02x%02x' % tuple(max(0, min(255, int(x))) for x in lst[:3])
        def pintar():
            try:
                b.configure(bg=hexcol(), activebackground=hexcol())
                txt.set('%d,%d,%d' % tuple(int(x) for x in lst[:3]))
            except Exception as e:
                status.configure(text='Error al pintar el color: %s' % e, fg='#c00')
        def poner(rgb):
            lst[:3] = [max(0, min(255, int(round(float(x))))) for x in rgb[:3]]; pintar(); changed()
        def elegir():
            try:
                root.lift(); root.focus_force()   # que el selector salga delante de la ventana
                r = colorchooser.askcolor(color=hexcol(), parent=b.winfo_toplevel(), title=texto)
                if r and r[0] is not None: poner(r[0])
            except Exception:
                status.configure(text='Error en el selector de color:\n' + traceback.format_exc(limit=2), fg='#c00')
        def escrito(e=None):
            try:
                v = [x for x in txt.get().replace(';', ',').replace(' ', ',').split(',') if x]
                if len(v) < 3: raise ValueError('hacen falta 3 números')
                poner(v)
            except Exception as ex:
                status.configure(text='Color no válido (%s): escribe por ejemplo 255,128,0' % ex, fg='#c00'); pintar()
        ent.bind('<Return>', escrito); ent.bind('<FocusOut>', escrito)
        b.configure(command=elegir); b.pack(side='left'); ent.pack(side='left', padx=6)
        pintar(); refreshers.append(pintar)

    def seccion(parent, texto, var_on=None):
        if var_on is None:
            return ttk.LabelFrame(parent, text=texto, padding=4)
        chk = ttk.Checkbutton(parent, text=texto, variable=var_on)
        return ttk.LabelFrame(parent, labelwidget=chk, padding=4)

    # ---------------------------------------------------------- General
    ttk.Checkbutton(gen, text='Ajustar ancho (estrecha y centra si se sale)', variable=gv['ajustar_ancho']).pack(anchor='w')
    fila(gen, '  margen', gv['margen_ancho'], 0, 60, 1, 8)
    ttk.Checkbutton(gen, text='Ajustar alto (reduce si se sale arriba/abajo)', variable=gv['ajustar_alto']).pack(anchor='w')
    fila(gen, '  margen', gv['margen_alto'], 0, 60, 1, 8)

    # ---------------------------------------------------------- pestañas de línea
    font_lists = []
    def fuentes():
        try: fs = sorted(f for f in os.listdir(st['fontdir']) if f.lower().endswith('.ttf'))
        except OSError: fs = []
        return ['(la del cartel)'] + fs

    def build_line_tab(i):
        v = LV[i]; tab = scroll_tab('Línea %d' % (i + 1))
        s = seccion(tab, 'Letra'); s.pack(fill='x', padx=4, pady=3)
        f = tk.Frame(s); f.pack(fill='x', pady=1)
        tk.Label(f, text='Fuente', width=14, anchor='w').pack(side='left')
        disp = tk.StringVar(value='(la del cartel)')
        cb = ttk.Combobox(f, textvariable=disp, values=fuentes(), state='readonly', width=22); cb.pack(side='left')
        font_lists.append(cb)
        def cb_sel(e=None):
            x = disp.get(); v['fuente'].set('' if x.startswith('(') else x)
        cb.bind('<<ComboboxSelected>>', cb_sel)
        refreshers.append(lambda: disp.set(v['fuente'].get() or '(la del cartel)'))
        fila(s, 'Tamaño %', v['tam'], 30, 250, 1, 100)
        fila(s, 'Ancho letras %', v['ancho'], 20, 250, 1, 100)
        fila(s, 'Cursiva', v['cursiva'], -60, 60, 1, 0)
        e = seccion(tab, 'Espacio entre letras % (del cartel si no se marca)', v['espacio_on']); e.pack(fill='x', padx=4, pady=3)
        fila(e, 'Espacio %', v['espacio'], 40, 250, 1, None)

        s = seccion(tab, 'Posición (px de PS2)'); s.pack(fill='x', padx=4, pady=3)
        fila(s, 'Mover (+ abajo)', v['mover'], -40, 40, 1, 0)
        fila(s, 'Desplazar (+ der.)', v['desplazar'], -40, 40, 0.5, 0)

        s = seccion(tab, 'Luz del relieve', v['luz_on']); s.pack(fill='x', padx=4, pady=3)
        for k, name in enumerate(('Base', 'Difusa', 'Brillo')):
            fila(s, name, v['luz'][k], 0, 3, 0.05, None)

        s = seccion(tab, 'Contorno del cartel (recolorea el del .sgn)', v['contorno_on']); s.pack(fill='x', padx=4, pady=3)
        color_btn(s, v['contorno_rgb']); fila(s, 'Opacidad', v['contorno_a'], 0, 255, 1, 255)

        s = seccion(tab, 'Sombra (sustituye la del .sgn)', v['sombra_on']); s.pack(fill='x', padx=4, pady=3)
        fila(s, 'DX (+ der.)', v['sombra_dx'], -10, 10, 0.5, 1)
        fila(s, 'DY (+ abajo)', v['sombra_dy'], -10, 10, 0.5, 2)
        tk.Label(s, text='DX y DY a 0 = halo alrededor', fg='#666').pack(anchor='w')
        color_btn(s, v['sombra_rgb']); fila(s, 'Opacidad', v['sombra_a'], 0, 255, 1, 170)
        fila(s, 'Difuminado', v['sombra_difum'], 0, 3, 0.05, 1.5)
        fila(s, 'Grosor', v['sombra_grosor'], 0, 10, 1, 0)

        s = seccion(tab, 'Trazo (contorno nítido, aparte de la sombra)', v['trazo_on']); s.pack(fill='x', padx=4, pady=3)
        color_btn(s, v['trazo_rgb']); fila(s, 'Opacidad', v['trazo_a'], 0, 255, 1, 255)
        fila(s, 'Grosor', v['trazo_grosor'], 1, 10, 1, 2)
        fila(s, 'Difuminado', v['trazo_difum'], 0, 3, 0.05, 0.5)

        s = seccion(tab, 'Hueco y relleno'); s.pack(fill='x', padx=4, pady=3)
        fila(s, 'Hueco (0 = no)', v['hueco'], 0, 8, 1, 0)
        f = tk.Frame(s); f.pack(fill='x', pady=1)
        tk.Label(f, text='Relleno', width=14, anchor='w').pack(side='left')
        rl = tk.Label(f, text='(el del cartel)', fg='#555', anchor='w')
        def rpaint(): rl.configure(text=os.path.basename(v['relleno'].get()) or '(el del cartel)')
        def relegir():
            p = filedialog.askopenfilename(parent=root, title='Imagen de relleno', initialdir=AQUI,
                                           filetypes=[('Imágenes', '*.png *.bmp *.jpg'), ('Todo', '*.*')])
            if p: v['relleno'].set(p); rpaint()
        ttk.Button(f, text='Elegir…', command=relegir).pack(side='left')
        ttk.Button(f, text='Quitar', command=lambda: (v['relleno'].set(''), rpaint())).pack(side='left', padx=2)
        rl.pack(side='left', padx=6); refreshers.append(rpaint)

        # letras sueltas
        s = seccion(tab, 'Letras sueltas'); s.pack(fill='x', padx=4, pady=3)
        lb = tk.Listbox(s, height=4, font=('Consolas', 10), exportselection=False); lb.pack(fill='x')
        g = tk.Frame(s); g.pack(fill='x', pady=2)
        sel = tk.StringVar(); fv = tk.BooleanVar(); fh = tk.BooleanVar()
        rot = tk.DoubleVar(value=0); esc = tk.DoubleVar(value=100); lx = tk.DoubleVar(value=0); ly = tk.DoubleVar(value=0)
        tk.Label(g, text='Letra (nº o carácter):').grid(row=0, column=0, sticky='w')
        ttk.Entry(g, textvariable=sel, width=6).grid(row=0, column=1, sticky='w')
        ttk.Checkbutton(g, text='Voltear vert.', variable=fv).grid(row=0, column=2, sticky='w')
        ttk.Checkbutton(g, text='Voltear horiz.', variable=fh).grid(row=0, column=3, sticky='w')
        for r, (name, var, lo, hi, inc) in enumerate((('Girar °', rot, -180, 180, 1), ('Escala %', esc, 10, 300, 1),
                                                       ('X (+ der.)', lx, -20, 20, 0.1), ('Y (+ arriba)', ly, -20, 20, 0.1))):
            tk.Label(g, text=name).grid(row=1 + r // 2, column=(r % 2) * 2, sticky='w')
            tk.Spinbox(g, from_=lo, to=hi, increment=inc, textvariable=var, width=7).grid(row=1 + r // 2, column=(r % 2) * 2 + 1, sticky='w')
        def regla():
            x = sel.get().strip()
            if not x: messagebox.showinfo('Letras', 'Escribe la posición (1, 2…) o la letra.', parent=root); return None
            ops = []
            if fv.get(): ops.append('v')
            if fh.get(): ops.append('h')
            if gget(rot): ops.append('r' + fmt(gget(rot)))
            if gget(esc, 100) != 100: ops.append('e' + fmt(gget(esc, 100)))
            if gget(lx): ops.append('x' + fmt(gget(lx)))
            if gget(ly): ops.append('y' + fmt(gget(ly)))
            if not ops: messagebox.showinfo('Letras', 'No hay ningún cambio para esa letra.', parent=root); return None
            return x + ':' + ','.join(ops)
        def lpaint():
            lb.delete(0, 'end')
            for r in v['letras']: lb.insert('end', r)
        def ladd():
            r = regla()
            if r: v['letras'].append(r); lpaint(); changed()
        def lupd():
            k = lb.curselection(); r = regla()
            if k and r: v['letras'][k[0]] = r; lpaint(); lb.selection_set(k[0]); changed()
        def ldel():
            k = lb.curselection()
            if k: del v['letras'][k[0]]; lpaint(); changed()
        def lpick(e=None):
            k = lb.curselection()
            if not k: return
            x, ops = v['letras'][k[0]].split(':', 1)
            sel.set(x); fv.set(False); fh.set(False); rot.set(0); esc.set(100); lx.set(0); ly.set(0)
            for o in ops.split(','):
                try:
                    if o == 'v': fv.set(True)
                    elif o == 'h': fh.set(True)
                    elif o[0] == 'r': rot.set(float(o[1:]))
                    elif o[0] == 'e': esc.set(float(o[1:]))
                    elif o[0] == 'x': lx.set(float(o[1:]))
                    elif o[0] == 'y': ly.set(float(o[1:]))
                except ValueError: pass
        lb.bind('<<ListboxSelect>>', lpick)
        bb = tk.Frame(s); bb.pack(fill='x')
        ttk.Button(bb, text='Añadir', command=ladd).pack(side='left')
        ttk.Button(bb, text='Cambiar la elegida', command=lupd).pack(side='left', padx=2)
        ttk.Button(bb, text='Quitar la elegida', command=ldel).pack(side='left')
        tk.Label(s, text='Las posiciones se cuentan desde 1 sin espacios (las ves junto al texto).',
                 fg='#666', wraplength=380, justify='left').pack(anchor='w')
        refreshers.append(lpaint)

        ttk.Button(tab, text='Restablecer esta línea', command=lambda: reset_line(i)).pack(anchor='w', padx=6, pady=6)

    def reset_line(i):
        cfg = read_cfg(); cfg['lineas'][i] = linea_defecto(st['cartel'].info if st['cartel'] else None, i); write_cfg(cfg)

    build_line_tab(0); build_line_tab(1)

    # ---------------------------------------------------------- dibujo
    tkimgs = {}
    def checker(w, h):
        y, x = np.mgrid[0:h, 0:w]; c = (((x // 12) + (y // 12)) % 2).astype(np.uint8)
        a = np.where(c[..., None] == 1, 205, 160).astype(np.uint8)
        return Image.fromarray(np.dstack([a[..., 0]] * 3 + [np.full((h, w), 255, np.uint8)]), 'RGBA')

    def over_bg(img, w, h):
        col = FONDOS.get(fondo.get())
        bg = checker(w, h) if col is None else Image.new('RGBA', (w, h), col + (255,))
        bg.paste(img, (0, 0), img); return bg

    def fit(img):
        """Amplía sin suavizar para que quepa en la vista."""
        k = max(1, min(VW // img.width, VH // img.height))
        im = img.resize((img.width * k, img.height * k), Image.NEAREST)
        if im.width > VW or im.height > VH: im.thumbnail((VW, VH), Image.LANCZOS)
        return im

    def draw(cv, img, key, empty):
        cv.delete('all')
        if img is None:
            cv.create_text(VW // 2, VH // 2, text=empty, fill='#777'); return
        im = over_bg(fit(img), *fit(img).size)
        tkimgs[key] = ImageTk.PhotoImage(im)
        cv.create_image((VW - im.width) // 2, (VH - im.height) // 2, anchor='nw', image=tkimgs[key])

    def show():
        mine = st['ps2'] if vista.get() == 'PS2' else st['pc']
        draw(cv1, mine, 'mine', 'Abre un .wad de PC para empezar')
        ref = st['ref']
        if ref is not None and vista.get() == 'PS2' and ref.size != (128, 64) and ref.width >= 256:
            ref = ref.resize((128, 64), Image.LANCZOS)
        draw(cv2, ref, 'ref', 'Carga el sign_eng / sign_ger de PS2 (PNG o .ssh) para comparar')

    def current_args():
        return build_args(read_cfg())

    def update_cmd():
        c = comando(st['cartel'].path if st['cartel'] else None, t1.get(), t2.get(), current_args())
        cmdbox.configure(state='normal'); cmdbox.delete('1.0', 'end'); cmdbox.insert('1.0', c); cmdbox.configure(state='disabled')
        num1.configure(text=numerar(t1.get())); num2.configure(text=numerar(t2.get()))

    def changed(*_):
        if st['loading']: return
        update_cmd()
        if st['after']: root.after_cancel(st['after'])
        st['after'] = root.after(250, start_render)

    def start_render():
        st['after'] = None
        if not st['cartel']: return
        if st['busy']: st['pending'] = True; return
        try: args = current_args()
        except Exception as e: status.configure(text='Valor no válido: %s' % e); return
        job = (st['cartel'], t1.get(), t2.get(), args, st['fontdir'])
        st['busy'] = True; st['pending'] = False; status.configure(text='Dibujando…', fg='#666')
        def work():
            try: st['result'] = ('ok', render(*job))
            except Exception as e: st['result'] = ('error', e)
        threading.Thread(target=work, daemon=True).start()
        root.after(40, poll)

    def poll():
        if st['result'] is None: root.after(40, poll); return
        kind, res = st['result']; st['result'] = None; st['busy'] = False
        if kind == 'ok':
            st['pc'], st['ps2'], log = res
            status.configure(text='\n'.join('Aviso: ' + l for l in log), fg='#a33')
        else:
            status.configure(text='Error: %s' % res, fg='#c00')
        show()
        if st['pending']: start_render()

    def vigilar(var):                     # trace_add no existe en Python antiguos
        if hasattr(var, 'trace_add'): var.trace_add('write', changed)
        else: var.trace('w', changed)
    for x in (t1, t2): vigilar(x)
    for x in gv.values(): vigilar(x)
    for v in LV:
        for k, x in v.items():
            if k == 'luz':
                for y in x: vigilar(y)
            elif hasattr(x, 'trace_add') or hasattr(x, 'trace'): vigilar(x)

    # ---------------------------------------------------------- acciones
    def info_text(c):
        s = c.info; out = []
        for i in (0, 1):
            sl = s.slots[i]; stl = s.effects[i]['style']
            efx = {0: 'sin contorno/sombra', 1: 'con sombra', 2: 'con contorno/sombra'}.get(stl, 'estilo %d' % stl)
            out.append('Línea %d: %s (%s), espacio %d%%, %s' % (i + 1, sl['file'], sl['face'], sl['width_pct'], efx))
        return '\n'.join(out)

    def abrir_wad():
        p = filedialog.askopenfilename(parent=root, title='Abrir .wad (o .sgn) de PC', initialdir=AQUI,
                                       filetypes=[('Carteles', '*.wad *.sgn'), ('Todo', '*.*')])
        if p: cargar_wad(p, reset=True)

    def cargar_wad(p, reset):
        try: c = Cartel(p)
        except Exception as e: messagebox.showerror('Error', 'No se pudo leer el cartel:\n%s' % e, parent=root); return False
        st['cartel'] = c
        root.title('TPW - Creador de carteles - %s' % os.path.basename(p))
        info_lbl.configure(text=info_text(c))
        if reset: write_cfg(config_defecto(c.info))
        else: changed()
        return True

    def carpeta_fuentes():
        p = filedialog.askdirectory(parent=root, title='Carpeta con las .TTF del juego', initialdir=st['fontdir'])
        if p:
            st['fontdir'] = p
            for cb in font_lists: cb.configure(values=fuentes())
            changed()

    def cargar_ref():
        p = filedialog.askopenfilename(parent=root, title='Referencia de PS2 (sign_eng / sign_ger)', initialdir=AQUI,
                                       filetypes=[('PNG o .ssh', '*.png *.ssh'), ('Todo', '*.*')])
        if not p: return
        try: st['ref'] = load_reference(p); st['ref_path'] = p
        except Exception as e: messagebox.showerror('Error', str(e), parent=root); return
        show()

    def exportar(cual):
        if not st['cartel']: messagebox.showinfo('Exportar', 'Abre antes un .wad.', parent=root); return
        name = 'grande.png' if cual == 'PC' else 'sign_ger.png'
        p = filedialog.asksaveasfilename(parent=root, title='Exportar PNG para %s' % cual, initialfile=name,
                                         defaultextension='.png', filetypes=[('PNG', '*.png')])
        if not p: return
        def hacer():
            if st['busy']: root.after(100, hacer); return
            guardar_png(cual, p)
        hacer()

    def guardar_png(cual, p):
        try:
            pc, ps2, log = render(st['cartel'], t1.get(), t2.get(), current_args(), st['fontdir'])
            (pc if cual == 'PC' else ps2).save(p)
            status.configure(text='Guardado %s (%s)' % (os.path.basename(p), '256x128' if cual == 'PC' else '128x64'), fg='#262')
        except Exception as e:
            messagebox.showerror('Error', str(e), parent=root)

    def copiar():
        root.clipboard_clear(); root.clipboard_append(cmdbox.get('1.0', 'end').strip())
        status.configure(text='Comando copiado.', fg='#262')

    def guardar_aj():
        base = os.path.splitext(os.path.basename(st['cartel'].path))[0] if st['cartel'] else 'cartel'
        p = filedialog.asksaveasfilename(parent=root, title='Guardar ajustes', initialfile=base + '_cartel.json',
                                         defaultextension='.json', filetypes=[('Ajustes', '*.json')])
        if not p: return
        d = dict(programa='tpw_sign_gui', wad=st['cartel'].path if st['cartel'] else None,
                 linea1=t1.get(), linea2=t2.get(), referencia=st['ref_path'], ajustes=read_cfg(),
                 comando=cmdbox.get('1.0', 'end').strip())
        with open(p, 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False, indent=1)
        status.configure(text='Ajustes guardados en %s' % os.path.basename(p), fg='#262')

    def cargar_aj():
        p = filedialog.askopenfilename(parent=root, title='Cargar ajustes', filetypes=[('Ajustes', '*.json')])
        if not p: return
        try:
            with open(p, encoding='utf-8') as f: d = json.load(f)
        except Exception as e: messagebox.showerror('Error', str(e), parent=root); return
        wad = d.get('wad')
        if wad and not os.path.exists(wad):
            alt = os.path.join(os.path.dirname(p), os.path.basename(wad))
            wad = alt if os.path.exists(alt) else None
            if not wad:
                messagebox.showinfo('Ajustes', 'No encuentro el .wad %s; elígelo.' % os.path.basename(d['wad']), parent=root)
                wad = filedialog.askopenfilename(parent=root, title='Abrir .wad', filetypes=[('Carteles', '*.wad *.sgn')])
        if wad and not cargar_wad(wad, reset=False): return
        rp = d.get('referencia')
        if rp and os.path.exists(rp):
            try: st['ref'] = load_reference(rp); st['ref_path'] = rp
            except Exception: pass
        st['loading'] = True; t1.set(d.get('linea1', '')); t2.set(d.get('linea2', '')); st['loading'] = False
        cfg = config_defecto(st['cartel'].info if st['cartel'] else None)
        a = d.get('ajustes', {})
        cfg['general'].update(a.get('general', {}))
        for i, L in enumerate(a.get('lineas', [])[:2]): cfg['lineas'][i].update(L)
        write_cfg(cfg)

    boton('Abrir .wad', abrir_wad, 12)
    boton('Cargar referencia', cargar_ref, 17)
    ttk.Separator(top, orient='vertical').pack(side='left', fill='y', padx=6)
    boton('Exportar PC', lambda: exportar('PC'), 12)
    boton('Exportar PS2', lambda: exportar('PS2'), 12)
    ttk.Separator(top, orient='vertical').pack(side='left', fill='y', padx=6)
    boton('Guardar ajustes', guardar_aj, 15)
    boton('Cargar ajustes', cargar_aj, 15)
    boton('Copiar comando', copiar, 15)
    ttk.Separator(top, orient='vertical').pack(side='left', fill='y', padx=6)
    boton('Carpeta fuentes…', carpeta_fuentes, 16)

    if not any(f.lower().endswith('.ttf') for f in os.listdir(AQUI)):
        status.configure(text='No hay fuentes .TTF junto al script: usa "Carpeta fuentes…".', fg='#a33')
    update_cmd(); show()
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]): cargar_wad(sys.argv[1], reset=True)
    root.mainloop()

if __name__ == '__main__':
    try:
        run_gui()
    except Exception:
        _fallo('Error en la ventana:\n\n' + traceback.format_exc() + '\nPython usado: ' + sys.executable)
