#!/usr/bin/env python3
"""
ssh_gui.py - Ventana sencilla para cambiar la textura de un .SSH de Theme Park World (PS2).

Ponlo en la misma carpeta que ssh_gm.py y ábrelo con doble clic (o: python ssh_gui.py).
  1. "Abrir .ssh"    -> elige el .ssh (p. ej. sign_ger.ssh) y ves lo que tiene dentro.
  2. "Cargar PNG"    -> elige tu PNG nuevo (cualquier nombre). Si no mide lo mismo, se ajusta.
  3. "Guardar .ssh"  -> elige dónde guardar el .ssh nuevo. Se comprueba solo al terminar.
  Extra: "Exportar PNG" guarda lo que hay dentro del .ssh abierto como PNG.
  Las vistas se ajustan a 384 px (las texturas grandes se reducen, las pequeñas se amplían);
  doble clic en una vista para verla a tamaño real.
Necesita: numpy, pillow (y tkinter, que viene con Python en Windows).
"""
import os, sys, struct, io
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ssh_gm as G

# ------------------------------------------------------------------ lógica (sin ventanas)
def load_ssh(path):
    """Devuelve (datos, lista de entradas). Cada entrada: dict(tag, nombre, ini, fin, imagen o None)."""
    d = open(path, 'rb').read()
    out = []
    for t, o, e in G.entries(d):
        name = G.long_name(d, o, e) or t.rstrip(' \0')
        img = G.decode_gm(d, o + 16) if d[o + 16:o + 18] == b'GM' else None
        out.append(dict(tag=t, nombre=name, ini=o, fin=e, imagen=img))
    return d, out

def fit_png(png, size):
    """Ajusta el PNG al tamaño de la textura original (RGBA). Devuelve (imagen, aviso o None)."""
    im = png.convert('RGBA')
    if im.size == size: return im, None
    return im.resize(size, Image.LANCZOS), 'El PNG medía %dx%d; ajustado a %dx%d.' % (im.size[0], im.size[1], size[0], size[1])

def build_ssh(d, replacements):
    """replacements: {índice de entrada: imagen PIL}. Devuelve los bytes del .ssh nuevo (igual que ssh_gm encode)."""
    es = G.entries(d)
    new = bytearray(d[:es[0][1]]); offs = []
    for i, (t, o, e) in enumerate(es):
        region = d[o:e]
        if i in replacements and d[o + 16:o + 18] == b'GM':
            oldsize = struct.unpack('<I', d[o + 20:o + 24])[0] & 0xFFFFF
            trailer = d[o + 16 + oldsize:e]
            gm = G.encode_gm(replacements[i], d[o + 16:o + 24], max_size=oldsize)   # nunca más grande que el original
            hdr = bytearray(d[o:o + 16])
            if hdr[1:4] != b'\0\0\0': hdr[1:4] = struct.pack('<I', 16 + len(gm))[:3]
            region = bytes(hdr) + gm + trailer
        region += b'\x00' * (-len(region) % 16)
        offs.append(len(new)); new += region
    for i, o in enumerate(offs): new[20 + 8 * i:24 + 8 * i] = struct.pack('<I', o)
    new[4:8] = struct.pack('<I', len(new))
    return bytes(new)

def check(newdata, index):
    """Vuelve a leer el .ssh nuevo y devuelve la imagen de la entrada cambiada."""
    es = G.entries(newdata); t, o, e = es[index]
    return G.decode_gm(newdata, o + 16)

# ------------------------------------------------------------------ ventana
def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    from PIL import ImageTk

    VISTA = 384      # tamaño máximo de cada vista previa en pantalla (px)
    ZOOM_MAX = 3     # ampliación máxima para texturas pequeñas (carteles)
    FONDO = (60, 90, 60, 255)
    NOMBRES = dict(old='Textura del .ssh', new='PNG nuevo')
    st = dict(path=None, data=None, ents=[], idx=0, png=None, png_path=None)

    root = tk.Tk(); root.title('TPW - Editor de .SSH'); root.resizable(False, False)
    top = tk.Frame(root, padx=8, pady=8); top.pack(fill='x')
    b_open = tk.Button(top, text='1. Abrir .ssh', width=16)
    b_png = tk.Button(top, text='2. Cargar PNG', width=16, state='disabled')
    b_save = tk.Button(top, text='3. Guardar .ssh', width=16, state='disabled')
    b_exp = tk.Button(top, text='Exportar PNG', width=14, state='disabled')
    for b in (b_open, b_png, b_save, b_exp): b.pack(side='left', padx=3)

    mid = tk.Frame(root, padx=8); mid.pack()
    titulos = dict(old=tk.Label(mid, text=NOMBRES['old']), new=tk.Label(mid, text=NOMBRES['new']))
    titulos['old'].grid(row=0, column=0); titulos['new'].grid(row=0, column=1)
    # marco de tamaño fijo: la ventana ya no crece con imágenes grandes
    marcos = []
    for col in (0, 1):
        f = tk.Frame(mid, width=VISTA + 8, height=VISTA + 8, relief='sunken', bd=2, bg='#3c5a3c')
        f.grid(row=1, column=col, padx=4, pady=4); f.grid_propagate(False); f.pack_propagate(False)
        marcos.append(f)
    lbl_old = tk.Label(marcos[0], bg='#3c5a3c'); lbl_old.pack(expand=True)
    lbl_new = tk.Label(marcos[1], bg='#3c5a3c'); lbl_new.pack(expand=True)
    lbl_old.bind('<Double-Button-1>', lambda e: full('old'))
    lbl_new.bind('<Double-Button-1>', lambda e: full('new'))
    tk.Label(mid, text='Doble clic en una imagen para verla a tamaño real.', fg='#666').grid(row=2, column=0, columnspan=2)
    sel = tk.Frame(root, padx=8); sel.pack(fill='x')
    tk.Label(sel, text='Entrada:').pack(side='left')
    combo = ttk.Combobox(sel, state='disabled', width=40); combo.pack(side='left', padx=4)
    status = tk.Label(root, text='Abre un .ssh para empezar.', anchor='w', padx=8, pady=6, fg='#333')
    status.pack(fill='x')
    keep = {}; imgs = {}

    def preview(img):
        """Escala la imagen para que quepa en VISTA x VISTA px: las pequeñas se amplían
        (x2, x3... con píxeles nítidos) y las grandes se reducen."""
        bg = Image.new('RGBA', img.size, FONDO); bg.alpha_composite(img.convert('RGBA'))
        w, h = img.size
        esc = min(VISTA / w, VISTA / h)
        if esc >= 1:
            z = max(1, min(ZOOM_MAX, int(esc)))
            return bg.resize((w * z, h * z), Image.NEAREST), '%d%%' % (z * 100)
        return bg.resize((max(1, round(w * esc)), max(1, round(h * esc))), Image.LANCZOS), '%d%%' % round(esc * 100)

    def show(label, img, key):
        imgs[key] = img
        if img is None: label.configure(image='', text='(sin imagen)'); return
        vista, pct = preview(img)
        keep[key] = ImageTk.PhotoImage(vista)
        label.configure(image=keep[key])
        titulos[key].configure(text='%s  (%dx%d, vista %s)' % (
            NOMBRES[key], img.size[0], img.size[1], pct))

    def full(key):
        """Ventana aparte a tamaño real (con barras de desplazamiento si no cabe)."""
        img = imgs.get(key)
        if img is None: return
        win = tk.Toplevel(root); win.title('%s - %dx%d (100%%)' % (NOMBRES[key], img.size[0], img.size[1]))
        bg = Image.new('RGBA', img.size, FONDO); bg.alpha_composite(img.convert('RGBA'))
        ph = ImageTk.PhotoImage(bg); keep['full_' + key] = ph
        w, h = img.size
        cv = tk.Canvas(win, width=min(w, root.winfo_screenwidth() - 100), height=min(h, root.winfo_screenheight() - 150),
                       scrollregion=(0, 0, w, h), highlightthickness=0)
        sx = tk.Scrollbar(win, orient='horizontal', command=cv.xview); sy = tk.Scrollbar(win, command=cv.yview)
        cv.configure(xscrollcommand=sx.set, yscrollcommand=sy.set)
        cv.create_image(0, 0, image=ph, anchor='nw')
        cv.grid(row=0, column=0); sy.grid(row=0, column=1, sticky='ns'); sx.grid(row=1, column=0, sticky='ew')

    def say(msg, ok=True): status.configure(text=msg, fg='#1a6b1a' if ok else '#a01010')

    def on_combo(_=None):
        st['idx'] = combo.current(); e = st['ents'][st['idx']]
        show(lbl_old, e['imagen'], 'old')
        if st['png'] is not None: refresh_png()

    def refresh_png():
        e = st['ents'][st['idx']]
        if e['imagen'] is None: say('Esa entrada no es una textura GM; elige otra.', False); return
        im, aviso = fit_png(st['png'], e['imagen'].size)
        st['fit'] = im; show(lbl_new, im, 'new')
        say((aviso + ' ' if aviso else '') + 'Listo para guardar.', aviso is None)
        b_save.configure(state='normal')

    def do_open():
        p = filedialog.askopenfilename(title='Abrir .ssh', filetypes=[('Texturas SSH', '*.ssh'), ('Todos', '*.*')])
        if not p: return
        try: d, ents = load_ssh(p)
        except Exception as ex: messagebox.showerror('Error', 'No se pudo leer el .ssh:\n%s' % ex); return
        st.update(path=p, data=d, ents=ents, idx=0)
        combo.configure(values=['%d: %s  %s' % (i, e['nombre'], '%dx%d' % e['imagen'].size if e['imagen'] else '(no GM)') for i, e in enumerate(ents)], state='readonly')
        first = next((i for i, e in enumerate(ents) if e['imagen'] is not None), 0)
        combo.current(first); on_combo()
        b_png.configure(state='normal'); b_exp.configure(state='normal')
        say('Abierto: %s (%d entrada%s).' % (os.path.basename(p), len(ents), '' if len(ents) == 1 else 's'))
        root.title('TPW - Editor de .SSH - ' + os.path.basename(p))

    def do_png():
        p = filedialog.askopenfilename(title='Cargar PNG', filetypes=[('PNG', '*.png'), ('Imágenes', '*.png;*.tga;*.bmp'), ('Todos', '*.*')])
        if not p: return
        try: st['png'] = Image.open(p); st['png'].load()
        except Exception as ex: messagebox.showerror('Error', 'No se pudo abrir la imagen:\n%s' % ex); return
        st['png_path'] = p; refresh_png()

    def do_save():
        base = os.path.splitext(os.path.basename(st['path']))[0]
        p = filedialog.asksaveasfilename(title='Guardar .ssh nuevo', defaultextension='.ssh', initialfile=base + '.ssh',
                                         initialdir=os.path.dirname(st['png_path'] or st['path']), filetypes=[('Texturas SSH', '*.ssh')])
        if not p: return
        if os.path.abspath(p) == os.path.abspath(st['path']):
            if not messagebox.askyesno('Sobrescribir', 'Vas a sobrescribir el .ssh original. ¿Seguro?'): return
        try:
            new = build_ssh(st['data'], {st['idx']: st['fit']})
            img = check(new, st['idx'])
            open(p, 'wb').write(new)
        except Exception as ex: messagebox.showerror('Error', 'No se pudo codificar:\n%s' % ex); return
        show(lbl_new, img, 'new')
        say('Guardado y comprobado: %s (%d bytes). La vista de la derecha es el .ssh nuevo ya leído.' % (os.path.basename(p), len(new)))

    def do_export():
        e = st['ents'][st['idx']]
        if e['imagen'] is None: say('Esa entrada no es una textura GM.', False); return
        p = filedialog.asksaveasfilename(title='Exportar PNG', defaultextension='.png', initialfile=e['nombre'] + '.png', filetypes=[('PNG', '*.png')])
        if p: e['imagen'].save(p); say('Exportado: %s' % os.path.basename(p))

    b_open.configure(command=do_open); b_png.configure(command=do_png)
    b_save.configure(command=do_save); b_exp.configure(command=do_export)
    combo.bind('<<ComboboxSelected>>', on_combo)
    root.mainloop()

if __name__ == '__main__':
    run_gui()
