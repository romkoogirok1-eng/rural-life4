# Процедурні безшовні текстури + normal maps (власні, без сторонніх ліцензій)
import numpy as np, os
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "tex")
os.makedirs(OUT, exist_ok=True)
N = 512
rng = np.random.default_rng(11)

def noise(cells, n=N, cy=None):
    """періодичний value-noise 0..1"""
    cy = cy or cells
    g = rng.random((cy, cells))
    y, x = np.mgrid[0:n, 0:n].astype(float)
    return np.clip(map_coordinates(g, [y * cy / n, x * cells / n], order=3, mode="grid-wrap"), 0, 1)

def fbm(cells=4, octs=5, n=N, pers=0.55):
    s = 0; a = 1; t = 0
    for i in range(octs):
        s = s + a * noise(cells << i, n); t += a; a *= pers
    return s / t

def norm01(a):
    return (a - a.min()) / (a.max() - a.min() + 1e-9)

def mix(c1, c2, t):
    t = np.clip(t, 0, 1)[..., None]
    return np.array(c1, float) * (1 - t) + np.array(c2, float) * t

def save(name, rgb, height=None, strength=3.0, alpha=None):
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    if alpha is not None:
        rgb = np.dstack([rgb, np.clip(alpha, 0, 255).astype(np.uint8)])
    Image.fromarray(rgb).save(f"{OUT}/{name}.png", optimize=True)
    if height is not None:
        h = gaussian_filter(height.astype(float), 0.6, mode="wrap")
        dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
        dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
        v = np.dstack([-dx, dy, np.ones_like(h)])
        v /= np.linalg.norm(v, axis=2, keepdims=True)
        Image.fromarray(((v * 0.5 + 0.5) * 255).astype(np.uint8)).save(f"{OUT}/{name}_n.png", optimize=True)

def strokes(base, height, count, length, width, colors, ang=None, spread=3.14, hval=1.0, seed=3):
    """безшовні мазки (травинки, солома, гілочки)"""
    r = np.random.default_rng(seed)
    S = N * 2
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).resize((N, N)).resize((S, S))
    hm = Image.fromarray((height * 255).astype(np.uint8)).resize((S, S))
    d = ImageDraw.Draw(im); dh = ImageDraw.Draw(hm)
    for i in range(count):
        x, y = r.random() * S, r.random() * S
        a = r.random() * 6.283 if ang is None else ang + (r.random() - .5) * spread
        l = length * (0.5 + r.random())
        dx, dy = np.cos(a) * l, np.sin(a) * l
        c = colors[r.integers(len(colors))]
        k = 0.8 + r.random() * 0.4
        c = tuple(int(min(255, v * k)) for v in c)
        hv = int(255 * hval * (0.5 + r.random() * 0.5))
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                if -l <= x + ox <= S + l and -l <= y + oy <= S + l:
                    d.line([x + ox, y + oy, x + ox + dx, y + oy + dy], fill=c, width=width)
                    dh.line([x + ox, y + oy, x + ox + dx, y + oy + dy], fill=hv, width=width)
    return (np.array(im.resize((N, N), Image.LANCZOS), float),
            np.array(hm.resize((N, N), Image.LANCZOS), float) / 255)

def pebbles(base, height, count, rmin, rmax, colors, seed=5):
    r = np.random.default_rng(seed)
    out = base.copy(); h = height.copy()
    yy, xx = np.mgrid[-24:25, -24:25].astype(float)
    for i in range(count):
        cx, cy = r.integers(N), r.integers(N)
        ra = rmin + (rmax - rmin) * r.random() ** 2
        rb = ra * (0.6 + 0.4 * r.random()); a = r.random() * 3.14
        u = xx * np.cos(a) + yy * np.sin(a); v = -xx * np.sin(a) + yy * np.cos(a)
        q = (u / ra) ** 2 + (v / rb) ** 2
        m = q < 1
        ys = (cy + yy[m].astype(int)) % N; xs = (cx + xx[m].astype(int)) % N
        dome = np.sqrt(1 - q[m])
        c = np.array(colors[r.integers(len(colors))], float)
        light = 0.75 + 0.35 * dome - 0.012 * (xx[m] + yy[m]) / max(ra / 4, 1)
        out[ys, xs] = c * light[:, None]
        h[ys, xs] = np.maximum(h[ys, xs], 0.4 + 0.6 * dome)
    return out, h

def ground():
    f = fbm(6); g = fbm(32, 3)
    base = mix((66, 92, 32), (104, 126, 44), f) * (0.85 + 0.3 * g)[..., None]
    c, h = strokes(base, g * 0.4, 9000, 17, 2, [(92, 128, 40), (116, 146, 52), (70, 104, 30), (134, 150, 66), (150, 140, 78)])
    save("grass", c, h, 2.0)
    base = mix((74, 62, 38), (100, 82, 50), fbm(5))
    c, h = strokes(base, fbm(24, 3) * .3, 3500, 16, 3, [(126, 92, 48), (96, 70, 36), (70, 88, 34), (146, 116, 66), (60, 46, 30)], seed=8)
    save("forest", c, h, 2.5)
    base = mix((150, 118, 80), (182, 150, 106), fbm(4)) * (0.9 + 0.2 * fbm(64, 2))[..., None]
    c, h = pebbles(base, fbm(16) * 0.5, 1500, 1.2, 6, [(160, 140, 112), (128, 108, 84), (190, 172, 140), (112, 96, 76)])
    save("dirt", c, h, 2.5)
    base = mix((112, 102, 90), (140, 128, 110), fbm(8))
    c, h = pebbles(base, fbm(32) * 0.3, 5200, 2.5, 9, [(164, 156, 142), (132, 124, 114), (188, 182, 170), (108, 100, 92), (160, 138, 112)])
    save("gravel", c, h, 3.5)
    y = np.mgrid[0:N, 0:N][0] / N
    fur = 0.5 + 0.5 * np.sin(y * 2 * np.pi * 8 + fbm(8) * 2.0)
    base = mix((66, 44, 28), (112, 80, 52), fur * 0.8 + 0.2 * fbm(16))
    c, h = pebbles(base, fur * 0.7, 1400, 2, 7, [(100, 72, 48), (78, 54, 36), (120, 90, 60)], seed=9)
    save("soil", c, h * 0.4 + fur * 0.6, 7.0)
    base = mix((138, 112, 66), (172, 146, 90), fur) * (0.85 + 0.3 * fbm(32, 3))[..., None]
    c, h = strokes(base, fur * .5, 6000, 14, 2, [(206, 180, 110), (184, 154, 88), (158, 130, 76), (220, 198, 134)], ang=1.5708, spread=1.0, seed=12)
    save("stubble", c, h * .5 + fur * .5, 4.0)
    a = fbm(96, 2)
    base = mix((66, 68, 72), (92, 92, 94), a * 0.7 + fbm(5) * 0.3)
    c, h = pebbles(base, a * .3, 2600, 1.0, 2.6, [(128, 126, 122), (60, 60, 62), (104, 100, 96)], seed=21)
    crack = np.exp(-((fbm(5, 4) - 0.5) / 0.006) ** 2) * (fbm(3) > 0.55)
    save("asphalt", c * (1 - 0.45 * crack)[..., None], h * 0.6 - crack * 0.6, 2.0)
    save("sand", mix((158, 138, 100), (196, 178, 136), fbm(6)) * (0.9 + 0.2 * fbm(128, 2))[..., None], fbm(24), 3.0)
    wv = fbm(6, 4)
    save("water_n_src", mix((0, 0, 0), (255, 255, 255), wv), wv, 14.0)

def building():
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    # штукатурка
    p = fbm(8) * 0.5 + fbm(64, 3) * 0.5
    save("plaster", mix((214, 210, 202), (250, 247, 240), p) * (0.94 + 0.08 * fbm(3))[..., None], p, 2.5)
    # цегла
    bw, bh = 64, 32
    row = (yy // bh).astype(int); sx = (xx + (row % 2) * bw // 2) % N
    col = (sx // bw).astype(int)
    tone = rng.random((N // bh, N // bw))[row, col]
    mortar = ((yy % bh < 4) | (sx % bw < 4))
    c = mix((146, 66, 46), (184, 96, 62), tone) * (0.8 + 0.4 * fbm(48, 3))[..., None]
    c[mortar] = (188, 180, 168)
    save("brick", c, np.where(mortar, 0.0, 0.7 + 0.3 * fbm(32)), 4.0)
    # дошки (вертикальні)
    pw = 64
    pl = (xx // pw).astype(int)
    tone = rng.random(N // pw)[pl]
    grain = noise(128, cy=6) * 0.6 + noise(256, cy=12) * 0.4
    c = mix((124, 92, 62), (172, 134, 94), grain) * (0.75 + 0.4 * tone)[..., None]
    gap = (xx % pw < 4)
    c[gap] *= 0.45
    save("planks", c, np.where(gap, 0.0, 0.6 + grain * 0.4), 3.5)
    # зруб (горизонтальні колоди)
    lh = 64; ly = (yy % lh) / lh
    rnd = np.sin(ly * np.pi)
    gr = noise(8, cy=128)
    c = mix((86, 60, 40), (142, 104, 70), gr) * (0.55 + 0.55 * rnd)[..., None]
    save("logs", c, rnd + gr * 0.15, 9.0)
    # черепиця
    th, tw = 64, 64
    row = (yy // th).astype(int); sx = (xx + (row % 2) * tw // 2) % N
    col = (sx // tw).astype(int)
    tone = rng.random((N // th, N // tw))[row, col]
    u = (sx % tw) / tw; v = (yy % th) / th
    curve = np.sin(u * np.pi) ** 0.5
    h = curve * 0.6 + v * 0.6
    c = mix((168, 168, 168), (232, 232, 232), tone) * (0.55 + 0.35 * v + 0.2 * curve)[..., None] * (0.85 + 0.3 * fbm(48, 3))[..., None]
    c[v > 0.9] *= 0.6
    save("tiles", c, h, 9.0)
    # профнастил / метал
    r = 0.5 + 0.5 * np.cos(xx / N * 2 * np.pi * 12)
    r = r ** 2
    c = mix((182, 182, 182), (236, 236, 236), r) * (0.88 + 0.2 * fbm(6))[..., None]
    save("metal", c, r, 7.0)
    # солома
    base = mix((150, 122, 68), (186, 156, 90), fbm(8))
    c, h = strokes(base, fbm(16) * .4, 9000, 30, 2, [(212, 180, 104), (170, 138, 76), (130, 104, 60), (228, 200, 128)], ang=1.5708, spread=0.5, seed=31)
    band = 0.75 + 0.25 * ((yy % 128) / 128)
    save("thatch", c * band[..., None], h * 0.6 + (yy % 128) / 128 * 0.5, 5.0)
    # камінь (фундамент)
    base = np.full((N, N, 3), (100, 96, 90), float)
    c, h = pebbles(base, np.zeros((N, N)), 900, 12, 23, [(148, 142, 132), (122, 118, 110), (170, 162, 148), (134, 120, 102)], seed=44)
    save("stone", c * (0.8 + 0.4 * fbm(32, 3))[..., None], h, 5.0)
    g = fbm(48, 3)
    save("bark", mix((64, 50, 38), (132, 112, 90), noise(64, cy=6) * .7 + g * .3), noise(64, cy=6) * .8 + g * .2, 7.0)
    bb = mix((214, 212, 204), (240, 238, 232), g)
    dark = (noise(12, cy=48) > 0.72) & (fbm(6) > 0.45)
    bb[dark] = (48, 44, 40)
    save("birch", bb, g, 2.0)

def leaves(name, colors, kind, count, size, seed):
    """картка гілки з листям, прозорий фон"""
    r = np.random.default_rng(seed)
    S = 512
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if kind != "needle":
        for i in range(14):
            a = r.random() * 6.283
            d.line([S/2, S/2, S/2 + np.cos(a) * 180, S/2 + np.sin(a) * 180], fill=(78, 58, 38, 255), width=5)
    for i in range(count):
        rad = np.sqrt(r.random()) * 225
        a = r.random() * 6.283
        x, y = S/2 + np.cos(a) * rad, S/2 + np.sin(a) * rad
        c = colors[r.integers(len(colors))]
        k = 0.65 + 0.5 * (i / count)
        col = tuple(int(min(255, v * k)) for v in c) + (255,)
        ang = r.random() * 6.283
        if kind == "needle":
            ang = a + (r.random() - .5) * 1.4
            d.line([x, y, x + np.cos(ang) * size, y + np.sin(ang) * size], fill=col, width=5)
        else:
            l = size * (0.7 + 0.6 * r.random()); w = l * (0.55 if kind == "oval" else 0.3)
            ca, sa = np.cos(ang), np.sin(ang)
            pts = [(-l, 0), (-l*.5, -w), (l*.3, -w*.8), (l, 0), (l*.3, w*.8), (-l*.5, w)]
            d.polygon([(x + px*ca - py*sa, y + px*sa + py*ca) for px, py in pts], fill=col)
            d.line([x - l*ca, y - l*sa, x + l*ca, y + l*sa], fill=tuple(int(v*.8) for v in col[:3]) + (255,), width=2)
    bleed(im).save(f"{OUT}/{name}.png", optimize=True)

def bleed(im):
    """розтягнути колір у прозорі пікселі, щоб не було темної облямівки"""
    a = np.array(im, float)
    al = a[..., 3] / 255
    w = gaussian_filter(al, 8)
    for i in range(3):
        fill = gaussian_filter(a[..., i] * al, 8) / (w + 1e-6)
        a[..., i] = np.where(al > 0.5, a[..., i], fill)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def plants():
    leaves("leaf_oak", [(78, 122, 38), (96, 140, 44), (64, 104, 32), (118, 152, 52)], "oval", 520, 21, 1)
    leaves("leaf_birch", [(128, 164, 56), (150, 180, 66), (108, 146, 48)], "oval", 560, 16, 2)
    leaves("leaf_willow", [(142, 162, 80), (120, 148, 68), (162, 176, 96)], "thin", 500, 30, 3)
    leaves("leaf_pine", [(40, 82, 46), (56, 100, 54), (32, 66, 40), (70, 112, 58)], "needle", 1500, 36, 4)
    leaves("leaf_apple", [(72, 116, 40), (92, 134, 48), (110, 146, 54)], "oval", 460, 22, 5)
    im = Image.open(f"{OUT}/leaf_apple.png"); d = ImageDraw.Draw(im)
    r = np.random.default_rng(6)
    for i in range(28):
        x, y = 256 + (r.random()-.5)*340, 256 + (r.random()-.5)*340
        d.ellipse([x-13, y-13, x+13, y+13], fill=(186, 42, 34, 255))
        d.ellipse([x-8, y-9, x-1, y-2], fill=(228, 104, 76, 255))
    im.save(f"{OUT}/leaf_apple.png")
    def blades(name, cols, n, hmin, hmax, head=None, width=9, seed=7):
        r = np.random.default_rng(seed)
        im = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for i in range(n):
            x = 30 + r.random() * 196; h = hmin + r.random() * (hmax - hmin)
            bend = (r.random() - .5) * 60
            c = cols[r.integers(len(cols))] + (255,)
            d.polygon([(x - width/2, 256), (x + width/2, 256), (x + bend*.4 + width/4, 256 - h*.6), (x + bend, 256 - h)], fill=c)
            if head:
                head(d, x + bend, 256 - h, r)
        bleed(im).resize((256, 256)).save(f"{OUT}/{name}.png", optimize=True)
    blades("tuft", [(122, 164, 56), (146, 182, 66), (108, 146, 46), (170, 184, 84)], 60, 80, 210)
    def ear(d, x, y, r):
        d.ellipse([x-6, y-4, x+6, y+34], fill=(226, 190, 96, 255))
        for k in range(4):
            d.line([x, y+k*7, x+(8 if k%2 else -8), y+k*7-12], fill=(238, 208, 120, 255), width=2)
    blades("wheat", [(206, 172, 84), (184, 150, 70), (222, 192, 104)], 46, 160, 225, ear, 6, 13)
    def flower(d, x, y, r):
        c = [(240, 240, 232), (232, 196, 40), (150, 92, 184), (214, 60, 48)][r.integers(4)]
        for k in range(6):
            a = k * 1.047
            d.ellipse([x+np.cos(a)*9-6, y+np.sin(a)*9-6, x+np.cos(a)*9+6, y+np.sin(a)*9+6], fill=c + (255,))
        d.ellipse([x-5, y-5, x+5, y+5], fill=(230, 180, 30, 255))
    blades("flowers", [(86, 128, 40), (110, 148, 48)], 22, 70, 170, flower, 7, 17)
    blades("reeds", [(112, 134, 62), (146, 154, 82), (90, 112, 52)], 30, 150, 240, lambda d, x, y, r: r.random() < .35 and d.ellipse([x-6, y, x+6, y+50], fill=(104, 66, 38, 255)), 10, 19)
    # соняшник
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(20):
        a = k / 20 * 6.283
        d.ellipse([128+np.cos(a)*80-30, 128+np.sin(a)*80-30, 128+np.cos(a)*80+30, 128+np.sin(a)*80+30], fill=(240, 188 + (k % 2) * 24, 24, 255))
    d.ellipse([58, 58, 198, 198], fill=(84, 52, 24, 255))
    r = np.random.default_rng(2)
    for i in range(260):
        a, q = r.random()*6.283, np.sqrt(r.random())*62
        d.ellipse([128+np.cos(a)*q-4, 128+np.sin(a)*q-4, 128+np.cos(a)*q+4, 128+np.sin(a)*q+4], fill=(122, 82, 34, 255))
    bleed(im).save(f"{OUT}/sunhead.png")

if __name__ == "__main__":
    ground(); building(); plants()
    os.remove(f"{OUT}/water_n_src.png"); os.rename(f"{OUT}/water_n_src_n.png", f"{OUT}/water_n.png")
    print("textures ok", len(os.listdir(OUT)))
