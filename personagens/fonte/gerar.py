"""Gera os GIFs dos personagens a partir de desenhos.py.
Uso: python3 gerar.py   (precisa de Pillow e numpy). Saída na pasta personagens/."""
import os, random, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import desenhos as mao

DEST = os.path.join(os.path.dirname(__file__), '..')
TEMPOS = [260, 200, 260, 200, 140, 320]

CORTE = (228, 236, 255, 255)

def contorno(f):
    """recorte de TV: 1 pixel claro em volta do boneco (o quadro cresce 1 pixel de cada lado)"""
    a = np.zeros((f.size[1] + 2, f.size[0] + 2, 4), np.uint8)
    a[1:-1, 1:-1] = np.array(f)
    on = a[:, :, 3] > 127
    viz = np.zeros_like(on)
    viz[1:, :] |= on[:-1, :]; viz[:-1, :] |= on[1:, :]; viz[:, 1:] |= on[:, :-1]; viz[:, :-1] |= on[:, 1:]
    a[viz & ~on] = CORTE
    return Image.fromarray(a)

def to_gif(frs, path, sc, bgfn=None):
    big = []
    frs = [contorno(f) for f in frs]
    for i, f in enumerate(frs):
        if bgfn:
            bg = bgfn(i); bg.alpha_composite(f, ((bg.size[0] - f.size[0]) // 2, bg.size[1] - f.size[1] - 2)); f = bg
        big.append(f.resize((f.size[0] * sc, f.size[1] * sc), Image.NEAREST))
    w, h = big[0].size
    strip = Image.new('RGB', (w, h * len(big)), (255, 0, 255))
    for i, b in enumerate(big):
        a = np.array(b); a[a[:, :, 3] < 128] = (255, 0, 255, 255)
        strip.paste(Image.fromarray(a[:, :, :3]), (0, i * h))
    q = strip.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = q.getpalette(); t = None
    for j in range(256):
        if pal[3 * j:3 * j + 3] == [255, 0, 255]: t = j; break
    outs = [q.crop((0, i * h, w, (i + 1) * h)) for i in range(len(big))]
    kw = dict(save_all=True, append_images=outs[1:], duration=TEMPOS, loop=0, disposal=2)
    if t is not None: kw['transparency'] = t
    outs[0].save(path, **kw)

def _hex(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)

# letreiro de LED com "DE" (Disputa Elsys) em amarelo e um losango vermelho
_D = [[1, 1, 1, 1], [1, 0, 0, 1], [0, 1, 1, 0]]; _E = [[1, 1, 1, 1], [1, 1, 0, 1], [1, 0, 0, 1]]; _R = [[0, 1, 1, 0], [1, 1, 1, 1], [0, 1, 1, 0]]
_PAT = [(c, 'y') for c in _D] + [(None, 0)] + [(c, 'y') for c in _E] + [(None, 0)] * 2 + [(c, 'r') for c in _R] + [(None, 0)] * 3

def cenario(t):
    """arena de TV: torcida no escuro, holofotes, placa de LED e piso azul iluminado (perfil)"""
    W, H = 40, 40
    LED = 18; FL = LED + 6; fy = H - 4; cx = W / 2
    img = np.zeros((H, W, 3), float)
    A, B = _hex('#040a1e'), _hex('#0e1f52')
    for y in range(FL): img[y, :] = A + (B - A) * (y / FL)
    rnd = random.Random(7)
    C1, C2 = _hex('#16295f'), _hex('#101f4f')
    for y in range(LED - 12, LED - 1, 3):
        for x in range(y % 2, W, 3):
            if rnd.random() < .82:
                p = C1 if rnd.random() < .5 else C2
                img[y:y + 2, x:x + 2] = p
    Y = _hex('#ffd21f')
    def mistura(x, y, p, k):
        x = int(round(x))
        if 0 <= x < W and 0 <= y < H: img[y, x] = img[y, x] + (p - img[y, x]) * k
    for bx in (3, W - 4):
        for y in range(FL):
            half = 1 + y * .3; c0 = bx + (cx - bx) * (y / FL) * .7
            for x in range(int(np.floor(c0 - half)), int(c0 + half) + 1): mistura(x, y, Y, .09)
    L = _hex('#2a5bdc')
    for y in range(FL):
        for x in range(W):
            r = np.hypot((x - cx) / 1.1, y - (LED - 2))
            if r < 13: mistura(x, y, L, .4 * (1 - r / 13))
    F1, F2 = _hex('#0a2166'), _hex('#1a46c2')
    for y in range(FL, H): img[y, :] = F1 + (F2 - F1) * ((y - FL) / (H - FL))
    for x in range(W): mistura(x, FL + 2, _hex('#dfe8ff'), .32)
    S1, S2 = _hex('#5b8cff'), _hex('#a9c6ff')
    for y in range(FL, H):
        for x in range(W):
            e = ((x - cx + .5) / (W * .3)) ** 2 + ((y - fy - .5) / 3.4) ** 2
            if e < 1: mistura(x, y, S1, .55)
            if e < .4: mistura(x, y, S2, .4)
    # placa de LED
    img[LED, :] = _hex('#262b38'); img[LED + 5, :] = _hex('#262b38'); img[LED + 1:LED + 5, :] = _hex('#06070b')
    aceso = t % 2 == 0 or t == 5
    for x in range(W):
        bits, c = _PAT[(x + 2) % len(_PAT)]
        for r in range(4):
            if bits and bits[r] and c:
                cor = ('#ffd21f' if c == 'y' else '#ff3b4f') if aceso or c == 'r' else '#b8961a'
                img[LED + 1 + r, x] = _hex(cor)
            elif (x + r) % 2 == 0:
                img[LED + 1 + r, x] = _hex('#121722')
    # flashes na torcida
    fr = random.Random(11 + t)
    for _ in range(3):
        img[fr.randrange(LED - 11, LED - 2), fr.randrange(1, W - 1)] = 255
    # sombra embaixo do boneco
    img[fy + 1, int(cx) - 7:int(cx) + 7] = _hex('#081a4d')
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    # o fundo acima da placa fica transparente: no site aparece ali a cor do jogador (só a torcida fica, em silhueta)
    a = np.array(im)
    ceu = np.zeros((H, W), bool); ceu[:LED, :] = True
    torcida = np.zeros((H, W), bool)
    rnd = random.Random(7)
    for y in range(LED - 12, LED - 1, 3):
        for x in range(y % 2, W, 3):
            if rnd.random() < .82:
                rnd.random(); torcida[y:y + 2, x:x + 2] = True
    a[ceu & ~torcida, 3] = 0
    a[ceu & torcida, :3] = (6, 12, 34)
    return Image.fromarray(a)

def slug(n):
    return n.lower().replace(' ', '-').replace('ã', 'a')

if __name__ == '__main__':
    for n in mao.CH:
        fr = mao.frames(n)
        to_gif(fr, os.path.join(DEST, slug(n) + '.gif'), 10)
        to_gif(fr, os.path.join(DEST, slug(n) + '-perfil.gif'), 8, cenario)
        print(n)
