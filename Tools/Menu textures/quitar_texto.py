"""
quitar_texto.py v2 - Quita el texto "Loading..." de los fondos de carga de TPW (PS2)
combinando las versiones inglesa, francesa y alemana.

- Donde al menos una versión tiene el fondo limpio, se usa el fondo REAL.
- El texto está en el mismo sitio en todos los parques, así que su forma se lee
  de mascara_texto_eng/fre/ger.png (sacadas de Jungle, donde se detecta limpio).
  Funciona igual con fondos rojos, azules, etc.
- Los huecos (letra encima en las 3 versiones) se rellenan con tu intento manual
  si lo pasas (vale cualquier tamaño, p. ej. 1024x1024 de una IA; se reduce a 512
  y se le corrige el color con el fondo real de alrededor). Si no, inpainting.

Uso:
  python quitar_texto.py ENG.tga FRE.tga GER.tga salida.png [intento.png]

Genera además salida_huecos.png (en verde lo que NO se pudo recuperar).
Requiere: pip install pillow numpy scipy opencv-python
"""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import cv2

SEGURIDAD = 3   # px alrededor de cada letra que se consideran tocados (antialias)
CARPETA = os.path.dirname(os.path.abspath(__file__))

def carga(f, tam=None):
    im = Image.open(f).convert('RGB')
    if tam and im.size != tam:
        im = im.resize(tam, Image.LANCZOS)
    return np.asarray(im).astype(float)

def main():
    if len(sys.argv) < 5:
        print(__doc__); sys.exit(1)
    eng, fre, ger, salida = sys.argv[1:5]
    manual = sys.argv[5] if len(sys.argv) > 5 else None

    A = np.stack([carga(f) for f in (eng, fre, ger)])
    tam = (A.shape[2], A.shape[1])

    M = []
    for idioma, a in zip(('eng', 'fre', 'ger'), A):
        f = os.path.join(CARPETA, 'mascara_texto_%s.png' % idioma)
        if os.path.exists(f):
            M.append(np.asarray(Image.open(f).convert('L')) > 0)
        else:  # sin máscara: detectar blanco (texto) donde las versiones difieren
            dif = (np.abs(A[0]-A[1]).max(2) > 8) | (np.abs(A[0]-A[2]).max(2) > 8)
            M.append((a.min(2) > 150) & nd.binary_dilation(dif, iterations=6))
    D = np.stack([nd.distance_transform_edt(~m) for m in M])

    limpio = D >= SEGURIDAD
    n = limpio.sum(0)
    out = A[0].copy()
    s = n > 0
    out[s] = (A * limpio[..., None]).sum(0)[s] / n[s, None]
    sin = ~s
    mejor = np.take_along_axis(A, D.argmax(0)[None, ..., None], 0)[0]
    out[sin] = mejor[sin]
    hueco = sin & (D.max(0) < 2)

    if manual:
        T = carga(manual, tam)
        valido = (~nd.binary_dilation(hueco, iterations=1)).astype(float)
        dif = (out - T) * valido[..., None]
        corr = np.stack([nd.gaussian_filter(dif[..., c], 4) for c in range(3)], 2)
        corr /= np.maximum(nd.gaussian_filter(valido, 4), 1e-3)[..., None]
        m = nd.gaussian_filter(nd.binary_dilation(hueco, iterations=1).astype(float), 0.8)[..., None]
        out = out * (1 - m) + (T + corr) * m
        o8 = np.clip(out, 0, 255).astype(np.uint8)
    else:
        o8 = np.clip(out, 0, 255).astype(np.uint8)
        o8 = cv2.inpaint(o8, hueco.astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA)

    Image.fromarray(o8).save(salida)
    v = o8.copy(); v[hueco] = [0, 255, 0]
    Image.fromarray(v).save(salida.rsplit('.', 1)[0] + '_huecos.png')
    print('%s: %d px sin recuperar (rellenos con %s)' %
          (salida, hueco.sum(), 'tu intento' if manual else 'inpainting'))

if __name__ == '__main__':
    main()
