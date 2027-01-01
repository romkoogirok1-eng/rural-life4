# Генератор світу 2000 x 2000 м (у 100 разів більше за старі 200 x 200 м)
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates, distance_transform_edt, gaussian_filter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gdbin
from gdbin import V2, V3, C4, Floats, Ints, Bytes
from meshkit import Model, vec

ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "assets", "world"); os.makedirs(OUT, exist_ok=True)
rg = np.random.default_rng(2026)
SIZE = 2000.0; HALF = 1000.0; CH = 125.0; NCH = 16; SUB = 32
STEP = CH / SUB; NG = NCH * SUB + 1
MR = 2.0; MN = int(SIZE / MR)          # растр зайнятості

def catmull(pts, step=2.0):
    P = [np.array(p, float) for p in pts]
    P = [2*P[0] - P[1]] + P + [2*P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i-1], P[i], P[i+1], P[i+2]
        n = max(2, int(np.linalg.norm(p2 - p1) / step))
        for k in range(n):
            t = k / n
            out.append(0.5*((2*p1) + (-p0+p2)*t + (2*p0-5*p1+4*p2-p3)*t*t + (-p0+3*p1-3*p2+p3)*t**3))
    out.append(P[-2])
    return np.array(out)

# ---------- вода ----------
RIVER = catmull([(150, -1060), (230, -820), (330, -640), (280, -420), (200, -230), (260, -20), (340, 180), (250, 380), (150, 560), (230, 760), (180, 1060)], 3)
RIVER_W = 20.0
STREAM = catmull([(-1060, 180), (-830, 260), (-690, 420), (-620, 560)], 3)
LAKES = [(-640, 640, 95, 70), (-330, -230, 24, 18), (760, -150, 60, 44), (-80, 760, 34, 26), (650, 700, 22, 18)]
WATER_Y = -0.75

# ---------- дороги ----------
NODES = {
 "home": (30, 12), "hw": (-130, 12), "hn": (30, -130), "c1": (-260, 30), "c2": (100, 16),
 "br1": (440, 40), "e1": (620, 60), "e2": (940, 90), "w_end": (-960, 40),
 "n1": (-240, -330), "verb": (-560, -470), "vw": (-860, -520), "nn": (-270, -700), "ntop": (-230, -960),
 "kal": (600, -480), "kn": (640, -900), "nmid": (120, -520),
 "s1": (-230, 330), "ozr": (-440, 540), "ozw": (-860, 700), "s2": (-200, 800), "sbot": (-190, 960),
 "dub": (560, 520), "de": (880, 560), "se": (480, 880), "smid": (80, 470),
}
# (a, b, тип, проміжні точки)
EDGES = [
 ("home", "hw", "gravel", []), ("hw", "c1", "gravel", [(-195, 22)]), ("home", "c2", "gravel", []),
 ("c2", "br1", "asphalt", [(200, 30), (340, 48)]), ("br1", "e1", "asphalt", []), ("e1", "e2", "asphalt", [(780, 40)]),
 ("c1", "w_end", "asphalt", [(-480, 70), (-700, 20)]), ("c1", "c2", "asphalt", [(-180, 95), (-20, 110)]),
 ("home", "hn", "dirt", [(30, -60)]), ("hn", "n1", "dirt", [(-70, -200), (-170, -240)]),
 ("c1", "n1", "asphalt", [(-280, -130)]), ("n1", "verb", "asphalt", [(-390, -420)]), ("verb", "vw", "asphalt", [(-710, -490)]),
 ("vw", "w_end", "gravel", [(-930, -240)]), ("n1", "nn", "asphalt", [(-200, -520)]), ("nn", "ntop", "asphalt", []),
 ("nn", "nmid", "gravel", [(-90, -620)]), ("nmid", "kal", "gravel", [(230, -540), (420, -520)]),
 ("kal", "e1", "asphalt", [(680, -300), (640, -100)]), ("kal", "kn", "asphalt", [(590, -700)]), ("kn", "ntop", "gravel", [(360, -930), (60, -900)]),
 ("c1", "s1", "asphalt", [(-270, 190)]), ("s1", "ozr", "asphalt", [(-320, 470)]), ("ozr", "ozw", "gravel", [(-520, 760), (-700, 790)]),
 ("ozw", "w_end", "dirt", [(-880, 420), (-920, 200)]), ("ozr", "s2", "asphalt", [(-280, 660)]), ("s2", "sbot", "asphalt", []),
 ("s1", "smid", "gravel", [(-80, 400)]), ("smid", "dub", "gravel", [(330, 500)]), ("dub", "e1", "asphalt", [(640, 340), (600, 180)]),
 ("dub", "de", "asphalt", [(720, 520)]), ("de", "e2", "gravel", [(940, 350)]), ("dub", "se", "gravel", [(540, 720)]),
 ("se", "sbot", "dirt", [(280, 930), (20, 900)]), ("c2", "smid", "dirt", [(120, 200), (60, 330)]),
]
WIDTH = {"asphalt": 7.2, "gravel": 5.6, "dirt": 4.2, "path": 2.2}
YOFF = {"asphalt": .12, "gravel": .085, "dirt": .07, "path": .055}

roads = []   # {"pts","type","w","a","b"}
def add_road(a, b, typ, mid, names=True):
    pa = NODES[a] if names else a; pb = NODES[b] if names else b
    pts = catmull([pa] + list(mid) + [pb], 2.0)
    roads.append({"pts": pts, "type": typ, "w": WIDTH[typ], "a": a if names else None, "b": b if names else None})
    return pts
for e in EDGES:
    add_road(*e)

# ---------- кільцева розв'язка та плавні вузли ----------
RING_NODE = "c1"; RING_R = 17.0; RING_W = 8.0
RING_C = np.array(NODES[RING_NODE], float)
RING_OUT = RING_R + RING_W/2

def nearest_on(p, items):
    """найближча точка на відрізках доріг items"""
    best = (1e9, None, None)
    for r in items:
        a = r["pts"][:-1]; e = r["pts"][1:] - a
        t = np.clip(((p - a)*e).sum(1) / ((e*e).sum(1) + 1e-9), 0, 1)
        q = a + e*t[:, None]
        d = np.linalg.norm(q - p, axis=1); i = int(np.argmin(d))
        if d[i] < best[0]: best = (float(d[i]), q[i], r)
    return best

# у кожному вузлі "головна" пара доріг проходить плавною дугою замість зламу,
# решта доріг вузла плавно підтягуються до неї
def from_node(r, name): return r["pts"] if r["a"] == name else r["pts"][::-1]
def set_from_node(r, name, P): r["pts"] = P if r["a"] == name else P[::-1]
def arc_len(P): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
def point_at(P, L):
    d = arc_len(P); return np.array([np.interp(L, d, P[:, 0]), np.interp(L, d, P[:, 1])])
RANKS = {"dirt": 1, "gravel": 2, "asphalt": 3}
for name in list(NODES):
    if name == RING_NODE: continue
    at = [r for r in roads if name in (r["a"], r["b"])]
    if len(at) < 2: continue
    node = np.array(NODES[name], float)
    def score(pair):
        u, v = [point_at(from_node(r, name), 20) - node for r in pair]
        straight = -float(u @ v/(np.linalg.norm(u)*np.linalg.norm(v) + 1e-9))   # 1 = пряма
        return (min(RANKS[r["type"]] for r in pair), straight)
    main = max([(x, y) for i, x in enumerate(at) for y in at[i+1:]], key=score)
    parts = []
    for r in main:
        P = from_node(r, name); d = arc_len(P); L = min(40.0, d[-1]*.4)
        parts.append((r, P[d > L], point_at(P, L)))
    PA, PB = parts[0][2], parts[1][2]
    t = np.linspace(0, 1, 41)[:, None]
    curve = (1-t)**2*PA + 2*t*(1-t)*node + t**2*PB
    shift = curve[20] - node
    for (r, rest, _), half in zip(parts, (curve[:21], curve[20:][::-1])):
        set_from_node(r, name, np.vstack([half[::-1], rest]))
    for r in at:
        if r is main[0] or r is main[1]: continue
        P = from_node(r, name)
        k = np.clip(1 - arc_len(P)/45.0, 0, 1)
        set_from_node(r, name, P + shift*(k*k*(3 - 2*k))[:, None])
    NODES[name] = (float(curve[20][0]), float(curve[20][1]))

# ---------- села ----------
def along(pts, s):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = min(max(s, 0), d[-1])
    i = min(np.searchsorted(d, s, "right") - 1, len(pts) - 2)
    t = (s - d[i]) / max(d[i+1] - d[i], 1e-6)
    p = pts[i] * (1 - t) + pts[i+1] * t
    u = pts[i+1] - pts[i]
    return p, u / np.linalg.norm(u)
def length(pts): return float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())

VILLAGES = {
 "Вербівка": {"c": (-560, -470), "r": 190, "fence": ["fence_wattle", "fence_picket"], "trees": ["tree_willow", "tree_apple", "tree_poplar"],
              "houses": ["khata_1", "khata_2", "khata_3", "old_3", "khata_4", "old_1"],
              "streets": [[(-560, -470), (-540, -370), (-590, -300)], [(-540, -370), (-420, -330), (-330, -370)], [(-600, -480), (-650, -590), (-600, -640)]]},
 "Калинівка": {"c": (600, -480), "r": 180, "fence": ["fence_metal", "fence_iron"], "trees": ["tree_apple", "tree_linden", "tree_spruce"],
               "houses": ["brick_1", "brick_2", "brick_3", "brick_4", "modern_4", "veranda_2"],
               "streets": [[(600, -480), (500, -420), (400, -430)], [(600, -480), (720, -510), (790, -450)], [(720, -510), (740, -630)]]},
 "Зелений Яр": {"c": (-250, 290), "r": 160, "fence": ["fence_picket", "fence_iron", "fence_wattle"], "trees": ["tree_linden", "tree_apple", "tree_birch"],
               "houses": ["veranda_1", "khata_4", "brick_2", "khata_3", "veranda_3", "brick_1", "old_2"],
               "streets": [[(-231, 300), (-130, 270), (-40, 240)], [(-240, 250), (-360, 280), (-430, 250)]]},
 "Озерне": {"c": (-440, 540), "r": 170, "fence": ["fence_metal", "fence_picket"], "trees": ["tree_birch", "tree_willow", "tree_spruce"],
            "houses": ["modern_1", "modern_2", "modern_3", "modern_4", "veranda_3", "veranda_1", "khata_4"],
            "streets": [[(-440, 540), (-540, 500), (-620, 480)], [(-440, 540), (-400, 620), (-420, 710)]]},
 "Дубрава": {"c": (560, 520), "r": 180, "fence": ["fence_rail", "fence_wattle", "fence_picket"], "trees": ["tree_oak", "tree_apple", "tree_birch"],
             "houses": ["old_1", "old_2", "old_3", "khata_2", "veranda_2", "khata_1", "brick_3"],
             "streets": [[(560, 520), (450, 600), (380, 640)], [(560, 520), (680, 650), (770, 690)], [(560, 520), (500, 420), (400, 390)]]},
}
for v in VILLAGES.values():
    for s in v["streets"]:
        v.setdefault("roads", []).append(add_road(s[0], s[-1], "gravel", s[1:-1], False))
# ділянки магістралей у межах сіл теж забудовуються
for v in VILLAGES.values():
    c = np.array(v["c"])
    for r in roads[:len(EDGES)]:
        near = r["pts"][np.linalg.norm(r["pts"] - c, axis=1) < v["r"]]
        if len(near) > 25 and r["type"] == "asphalt":
            v["roads"].append(near)

FARMS = [  # (x, z, тип, підключення до вузла/точки)
 (-700, -200, "grain", (-650, -40)), (-800, -780, "cattle", (-720, -505)), (-60, -760, "mixed", (-90, -625)),
 (430, -760, "grain", (600, -700)), (860, -700, "cattle", (640, -700)), (850, 280, "mixed", (940, 280)),
 (-640, 250, "cattle", (-700, 25)), (-600, 900, "grain", (-690, 790)), (60, 640, "mixed", (80, 470)), (820, 860, "cattle", (500, 850)),
 (470, -190, "grain", (640, -110)),
]
for (x, z, t, tgt) in FARMS:
    gap, q, _ = nearest_on(np.array(tgt, float), roads[:len(EDGES)])
    tgt = (float(q[0]), float(q[1]))      # з'їзд починається точно на дорозі
    add_road(tgt, (x, z + 26), "dirt", [((tgt[0] + x)/2 + rg.uniform(-30, 30), (tgt[1] + z + 26)/2 + rg.uniform(-30, 30))], False)

FORESTS = [  # (x, z, rx, rz, склад)
 (-830, -840, 200, 150, "pine"), (-820, -330, 110, 150, "mixed"), (40, -360, 120, 90, "birch"), (430, -250, 90, 120, "oak"),
 (870, -380, 130, 200, "pine"), (460, 230, 90, 100, "birch"), (850, 730, 170, 120, "oak"), (-830, 880, 180, 120, "mixed"),
 (-810, 420, 100, 110, "pine"), (-40, 560, 80, 60, "oak"), (370, 800, 110, 90, "mixed"), (-90, -880, 110, 70, "pine"),
 (850, -880, 160, 120, "mixed"), (-480, -100, 90, 80, "oak"),
]

# з'їзди: кінці вуличок і польових доріг притискаємо до сусідньої дороги
SIDE_ENDS = []; DEAD_ENDS = []
for i in range(len(EDGES), len(roads)):
    r = roads[i]
    for end in (0, -1):
        p = r["pts"][end].copy()
        gap, q, _ = nearest_on(p, [o for k, o in enumerate(roads) if k != i])
        if gap < 16:
            r["pts"][end] = q; SIDE_ENDS.append(q)
        else:
            DEAD_ENDS.append(p)

# ---------- растр ----------
def to_px(p): return ((p[0] + HALF) / MR, (p[1] + HALF) / MR)
def line_mask(polys_w):
    im = Image.new("L", (MN, MN), 0); d = ImageDraw.Draw(im)
    for pts, w in polys_w:
        q = [to_px(p) for p in pts]
        d.line(q, fill=255, width=max(1, int(w / MR)), joint="curve")
    return np.array(im) > 0
ring_line = RING_C + RING_R*np.c_[np.cos(np.linspace(0, 2*np.pi, 73)), np.sin(np.linspace(0, 2*np.pi, 73))]
road_mask = line_mask([(r["pts"], r["w"] + 3) for r in roads] + [(ring_line, RING_W + 3)])
zz, xx = (np.mgrid[0:MN, 0:MN] + .5)*MR - HALF
road_mask |= np.hypot(xx - RING_C[0], zz - RING_C[1]) < RING_OUT + 1
river_mask = line_mask([(RIVER, RIVER_W), (STREAM, 7)])
im = Image.new("L", (MN, MN), 0); d = ImageDraw.Draw(im)
for (x, z, rx, rz) in LAKES:
    d.ellipse([to_px((x - rx, z - rz)), to_px((x + rx, z + rz))], fill=255)
water = river_mask | (np.array(im) > 0)
water_dist = distance_transform_edt(~water) * MR
road_dist = distance_transform_edt(~road_mask) * MR

def sample(a, x, z, order=1):
    return map_coordinates(a, [[(z + HALF)/MR - .5], [(x + HALF)/MR - .5]], order=order, mode="nearest")[0]

# ---------- рельєф ----------
def vnoise(n, cells, seed):
    g = np.random.default_rng(seed).random((cells + 1, cells + 1))
    y, x = np.mgrid[0:n, 0:n] * (cells / (n - 1))
    return map_coordinates(g, [y, x], order=3, mode="nearest")
gx = np.linspace(-HALF, HALF, NG); GX, GZ = np.meshgrid(gx, gx)
H = (vnoise(NG, 7, 1) - .45) * 14 + (vnoise(NG, 17, 2) - .5) * 4 + (vnoise(NG, 50, 3) - .5) * .7
H = np.clip(H, -1.0, 12) if False else H
flat = np.ones_like(H)
def flatten(cx, cz, r, soft):
    global flat
    d = np.hypot(GX - cx, GZ - cz)
    flat *= np.clip((d - r) / soft, 0, 1)
flatten(0, 0, 110, 120)
for v in VILLAGES.values(): flatten(v["c"][0], v["c"][1], v["r"]*.55, 160)
for (x, z, t, _) in FARMS: flatten(x, z, 45, 70)
wd = map_coordinates(water_dist, [(GZ + HALF)/MR - .5, (GX + HALF)/MR - .5], order=1, mode="nearest")
H = np.maximum(H, -0.3) * flat * np.clip((wd - 8) / 110, 0, 1)
H = gaussian_filter(H, 1.0)
H = np.where(wd < 6, np.minimum(H, -2.4 * np.clip((6 - wd) / 5.0, 0, 1)), H)

# ---------- полотно доріг: рельєф під дорогою вирівняний упоперек і згладжений уздовж ----------
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
def _sample(P):
    return map_coordinates(H, [(P[:, 1] + HALF)/STEP, (P[:, 0] + HALF)/STEP], order=1, mode="nearest")
_pts = []; _prof = []; _half = []
for r in roads:
    d = [r["pts"][0]]
    for p, q in zip(r["pts"][:-1], r["pts"][1:]):
        n = max(1, int(np.linalg.norm(q - p)))
        d += [p + (q - p)*k/n for k in range(1, n + 1)]
    d = np.array(d); _pts.append(d); _prof.append(gaussian_filter1d(_sample(d), 14, mode="nearest")); _half.append(np.full(len(d), r["w"]/2))
_pts = np.concatenate(_pts); _prof = np.concatenate(_prof); _half = np.concatenate(_half)
_t = cKDTree(_pts)
_d, _i = _t.query(np.stack([GX, GZ], -1), k=12, distance_upper_bound=30)
_ok = np.isfinite(_d); _i = np.where(_ok, _i, 0); _d = np.where(_ok, _d, 1e3)
_wt = np.where(_ok, 1.0/(_d*_d + 4.0), 0)
_target = (_wt*_prof[_i]).sum(-1) / (_wt.sum(-1) + 1e-12)
_k = np.clip((_half[_i[..., 0]] + 13.0 - _d[..., 0]) / 8.0, 0, 1)
_k *= (wd >= 8)
H = H + (_target - H)*_k*_k*(3 - 2*_k)

def height(x, z):
    """та сама інтерполяція по трикутниках, що й у грі"""
    fx = np.clip((np.asarray(x, float) + HALF) / STEP, 0, NG - 1.001)
    fz = np.clip((np.asarray(z, float) + HALF) / STEP, 0, NG - 1.001)
    i = fx.astype(int); j = fz.astype(int); u = fx - i; v = fz - j
    a = H[j, i]; b = H[j, i+1]; c = H[j+1, i+1]; d_ = H[j+1, i]
    return np.where(u >= v, a + (b - a)*u + (c - b)*v, a + (c - d_)*u + (d_ - a)*v)

# ---------- розміщення ----------
occ = road_mask | (water_dist < 4)
INST = [[{} for _ in range(NCH)] for _ in range(NCH)]
BUILDINGS = []      # для карти
def cidx(x, z): return (min(NCH-1, max(0, int((x + HALF)//CH))), min(NCH-1, max(0, int((z + HALF)//CH))))
def place(model, x, z, rot=0.0, scale=1.0, y=None):
    if abs(x) > HALF - 2 or abs(z) > HALF - 2: return
    cx, cz = cidx(x, z)
    INST[cz][cx].setdefault(model, []).extend([x, float(height(x, z)) if y is None else y, z, rot, scale])

def poly_mask(poly):
    q = [to_px(p) for p in poly]
    xs = [p[0] for p in q]; ys = [p[1] for p in q]
    x0, y0 = max(0, int(min(xs)) - 1), max(0, int(min(ys)) - 1)
    x1, y1 = min(MN, int(max(xs)) + 2), min(MN, int(max(ys)) + 2)
    im = Image.new("1", (max(1, x1 - x0), max(1, y1 - y0)), 0)
    ImageDraw.Draw(im).polygon([(p[0] - x0, p[1] - y0) for p in q], fill=1)
    return (slice(y0, y1), slice(x0, x1)), np.array(im)

def rect(cx, cz, w, d, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + x*c + z*s, cz - x*s + z*c) for x, z in ((-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2))]

def free(poly, m=None):
    sl, mk = poly_mask(poly)
    if any(abs(p[0]) > HALF - 25 or abs(p[1]) > HALF - 25 for p in poly): return False
    return not (occ[sl] & mk).any()
def take(poly):
    sl, mk = poly_mask(poly)
    occ[sl] |= mk

FIELDS = []; PATHS = []; YARDS = []    # YARDS: (poly, канал, сила)
def fence_line(kind, a, b, gap=None):
    a = np.array(a, float); b = np.array(b, float)
    L = np.linalg.norm(b - a)
    if L < 1.5: return
    u = (b - a) / L
    n = max(1, int(round(L / 2.4)))
    ang = math.atan2(-u[1], u[0])
    for i in range(n):
        s = (i + .5) * L / n
        if gap and abs(s - gap[0]) < gap[1]: continue
        p = a + u*s
        if sample(road_mask.astype(float), p[0], p[1], 0) > .5: continue
        place(kind, float(p[0]), float(p[1]), ang, L / n / 2.4 if kind not in ("fence_metal",) else 1.0)

def xf(base, ang, lx, lz):
    c, s = math.cos(ang), math.sin(ang)
    return (base[0] + lx*c + lz*s, base[1] - lx*s + lz*c)

# 1. ферма гравця (оригінальне подвір'я збережено)
take(rect(-20, -4, 118, 46, 0))
YARDS.append((rect(-6, -2, 26, 22, 0), 1, 1.0))
YARDS.append((rect(-48, -4, 46, 30, 0), 2, .9))        # майданчик для купленої техніки
place("khata_4", -16, -12, 0); place("barn_red", 5, -20, 0)
BUILDINGS += [(-16, -12, 10), (5, -20, 12)]
fence_line("fence_rail", (-72, -26), (22, -26))
fence_line("fence_rail", (-72, -26), (-72, 6))
place("well", -26, -6); place("shed_1", -26, -20, 0); place("lamp", -9, 6, math.pi/2)
for p, m in [((-29, -13), "tree_apple"), ((14, -23), "tree_linden"), ((-7, -20), "tree_apple"), ((20, -19), "tree_birch"), ((-76, -12), "tree_oak"), ((-75, 0), "tree_birch")]:
    place(m, p[0], p[1], rg.uniform(0, 6.28))
place("sign_cross", 24, 7.5, 0)
for p in ((-25, 40), (55, -35)):
    FIELDS.append({"poly": rect(p[0], p[1], 36, 30, 0), "kind": "young", "ang": 0.0}); take(rect(p[0], p[1], 38, 32, 0))

# 2. громадські споруди
def special(model, x, z, rot, w, d, yard=0):
    place(model, x, z, rot); take(rect(x, z, w, d, rot)); BUILDINGS.append((x, z, max(w, d)*.6))
    if yard is not None: YARDS.append((rect(x, z, w + 4, d + 4, rot), yard, .8))
def near_free(x, z, w, d, rot=0):
    for r in range(0, 120, 6):
        for a in np.arange(0, 6.28, .5):
            p = (x + math.cos(a)*r, z + math.sin(a)*r)
            if free(rect(p[0], p[1], w, d, rot)): return p
    raise RuntimeError("no place")
def civic(model, x, z, w, d, rot=0):
    p = near_free(x, z, w, d, rot); special(model, p[0], p[1], rot, w, d, 1)
    return p
civic("church", -200, 250, 18, 22); civic("shop", -215, 330, 16, 14, math.pi); civic("watertower", -330, 230, 8, 8)
civic("church", -500, -420, 18, 22); civic("shop", -610, -430, 16, 14); civic("windmill", -690, -360, 14, 12, .5)
civic("shop", 560, -440, 16, 14); civic("watertower", 680, -450, 8, 8); civic("shop", -480, 580, 16, 14, math.pi)
civic("church", 610, 480, 18, 22); civic("windmill", 700, 450, 14, 12, -.6); civic("watertower", -520, 590, 8, 8)

# 3. садиби уздовж вулиць
OUTB = ["shed_1", "shed_2", "shed_open", "garage_1", "garage_2", "barn_small", "granary", "greenhouse", "haystack", "outhouse"]
for vname, v in VILLAGES.items():
    last = None; count = 0
    for street in v["roads"]:
        L = length(street)
        for side in (-1, 1):
            s = 14.0 + rg.uniform(0, 8)
            while s < L - 10:
                p, u = along(street, s)
                nrm = np.array([-u[1], u[0]]) * side
                lw = rg.uniform(22, 30); ld = rg.uniform(30, 44); setback = 6.0
                c = p + nrm*(setback + ld/2)
                face = math.atan2(-nrm[0], -nrm[1])      # +Z моделі дивиться на дорогу
                lot = rect(c[0], c[1], lw, ld, face)
                if not free(lot):
                    s += 7; continue
                take(lot); count += 1
                base = (c[0], c[1])
                choices = [h for h in v["houses"] if h != last]
                hm = choices[rg.integers(len(choices))]; last = hm
                hz = ld/2 - rg.uniform(10.5, 13)
                hx = rg.uniform(-3, 3)
                hp = xf(base, face, hx, hz)
                place(hm, hp[0], hp[1], face); BUILDINGS.append((hp[0], hp[1], 8))
                # паркан із воротами
                kind = v["fence"][rg.integers(len(v["fence"]))]
                gx_ = hx + rg.uniform(-1, 1)
                a = xf(base, face, -lw/2 + .3, ld/2); b = xf(base, face, lw/2 - .3, ld/2)
                fence_line(kind, a, b, (gx_ + lw/2 - .3, 2.6))
                gp = xf(base, face, gx_, ld/2)
                place("gate_green" if rg.random() < .5 else "gate_brown", gp[0], gp[1], face)
                side_kind = kind if rg.random() < .5 else "fence_rail"
                fence_line(side_kind, xf(base, face, -lw/2 + .3, ld/2), xf(base, face, -lw/2 + .3, -ld/2))
                if rg.random() < .7:
                    fence_line(side_kind, xf(base, face, lw/2 - .3, ld/2), xf(base, face, lw/2 - .3, -ld/2))
                PATHS.append([xf(base, face, gx_, ld/2 + 4.5), xf(base, face, gx_, ld/2 - 3), xf(base, face, hx, hz + 5.2)])
                # подвір'я
                YARDS.append((rect(*xf(base, face, hx, hz + 2), 14, 11, face), 1, rg.uniform(.25, .6)))
                ob = OUTB[rg.integers(len(OUTB))]
                ox = rg.choice([-1, 1]) * (lw/2 - 5)
                q = xf(base, face, ox, -ld/2 + rg.uniform(7, 10))
                if ob in ("granary", "barn_small") or lw > 24:
                    place(ob, q[0], q[1], face + (0 if ob not in ("greenhouse",) else 1.57)); BUILDINGS.append((q[0], q[1], 5))
                if rg.random() < .5:
                    q2 = xf(base, face, -ox, -ld/2 + 6); ob2 = ["shed_1", "outhouse", "haystack", "shed_2"][rg.integers(4)]
                    place(ob2, q2[0], q2[1], face)
                if rg.random() < .45:
                    q3 = xf(base, face, -np.sign(hx + .01)*(lw/2 - 4), hz + 6); place("well", q3[0], q3[1], face)
                # город
                gw, gd = lw - 14, 9
                gc = xf(base, face, 0, -ld/2 + 6)
                if rg.random() < .75 and gw > 7:
                    FIELDS.append({"poly": rect(gc[0], gc[1], gw, gd, face), "kind": ["cabbage", "soil", "young", "corn", "sunflower"][rg.integers(5)], "ang": face})
                for k in range(int(rg.integers(3, 7))):
                    lx = rg.choice([-1, 1]) * rg.uniform(lw/2 - 5, lw/2 - 1.8); lz = rg.uniform(-ld/2 + 13, ld/2 - 2.5)
                    q4 = xf(base, face, lx, lz)
                    place(v["trees"][0 if k == 0 else rg.integers(len(v["trees"]))], q4[0], q4[1], rg.uniform(0, 6.28), rg.uniform(.65, .95))
                for k in range(int(rg.integers(2, 6))):
                    q5 = xf(base, face, rg.uniform(-lw/2 + 1, lw/2 - 1), ld/2 - rg.uniform(.7, 1.6))
                    if abs(q5[0] - gp[0]) + abs(q5[1] - gp[1]) > 4:
                        place(["card_flowers", "card_flowers", "bush_green", "bush_berry"][rg.integers(4)], q5[0], q5[1], rg.uniform(0, 6.28), rg.uniform(.7, 1.0))
                if rg.random() < .5:
                    q6 = xf(base, face, gx_ + 3.6, ld/2 + 1.0); place("bench", q6[0], q6[1], face)
                if rg.random() < .35:
                    q7 = xf(base, face, hx + 6.0, hz + 2.0); place("barrel", q7[0], q7[1], 0)
                s += lw + rg.uniform(1, 9)
        # стовпи та ліхтарі
        s = 8.0; k = 0
        while s < L - 5:
            p, u = along(street, s); n = np.array([-u[1], u[0]])
            q = p + n*4.3
            if sample(road_dist, q[0], q[1]) >= 0 and free(rect(q[0], q[1], .5, .5, 0)) is not None:
                place("pole" if k % 2 else "lamp", float(q[0]), float(q[1]), math.atan2(-n[0], -n[1]))
            s += 26; k += 1
    v["lots"] = count
    print(vname, "садиб:", count)

# 4. ферми
for i, (x, z, typ, _) in enumerate(FARMS):
    take(rect(x, z, 80, 66, 0))
    YARDS.append((rect(x, z, 60, 48, 0), 2, .85))
    hm = ["brick_1", "veranda_2", "old_2", "khata_4", "modern_2", "brick_3"][i % 6]
    place(hm, x - 20, z + 10, math.pi/2); BUILDINGS.append((x - 20, z + 10, 9))
    if typ == "grain":
        place("warehouse_1" if i % 2 else "warehouse_2", x + 18, z - 4, 0); place("silo_1", x - 6, z - 22, 0); place("silo_2", x + 1, z - 22, 0)
        BUILDINGS += [(x + 18, z - 4, 18), (x - 6, z - 22, 5)]
        place("trailer_grain", x + 2, z + 8, .7)
    elif typ == "cattle":
        place("cowshed", x + 16, z - 4, 0); place("barn_brown", x - 6, z - 17, 0); place("haystack", x + 3, z - 4); place("haystack", x + 2, z + 3)
        BUILDINGS += [(x + 16, z - 4, 16), (x - 6, z - 17, 13)]
    else:
        place("barn_small", x + 17, z - 14, 0); place("granary", x - 8, z - 22, 0); place("garage_2", x + 20, z + 12, -math.pi/2); place("greenhouse", x + 2, z - 15, 1.57)
        BUILDINGS += [(x + 17, z - 14, 10), (x + 20, z + 12, 7)]
    place("well", x - 20, z + 22); place("barrel", x - 13, z + 14)
    for k in range(5): place("hay_round", x + 26 + (k % 2)*1.6, z + 22 - k*1.5, rg.uniform(-.2, .2))
    fence_line("fence_rail", (x - 34, z - 30), (x + 34, z - 30)); fence_line("fence_rail", (x - 34, z - 30), (x - 34, z + 28))
    fence_line("fence_rail", (x + 34, z - 30), (x + 34, z + 28)); fence_line("fence_rail", (x - 34, z + 28), (x + 34, z + 28), (34, 5))
    for k in range(9):
        place(["tree_poplar", "tree_oak2", "tree_linden"][i % 3], x - 37, z - 28 + k*7 + rg.uniform(-1, 1), rg.uniform(0, 6.28), rg.uniform(.8, 1.1))

# 5. ліси
SPECIES = {"pine": ["tree_pine", "tree_pine", "tree_spruce", "tree_birch"], "birch": ["tree_birch", "tree_birch", "tree_birch", "tree_oak2"],
           "oak": ["tree_oak", "tree_oak2", "tree_linden", "tree_oak"], "mixed": ["tree_oak2", "tree_birch", "tree_spruce", "tree_pine", "tree_linden"]}
forest_w = np.zeros((NG, NG))
edge_noise = vnoise(NG, 40, 9)
def in_forest_shape(x, z, f, n):
    fx, fz, rx, rz, _ = f
    return ((x - fx)/rx)**2 + ((z - fz)/rz)**2 < (1 + (n - .5)*1.1)**2
for f in FORESTS:
    fx, fz, rx, rz, sp = f
    m = in_forest_shape(GX, GZ, f, edge_noise)
    forest_w = np.maximum(forest_w, m.astype(float))
    spacing = 6.6
    for z in np.arange(fz - rz*1.5, fz + rz*1.5, spacing):
        for x in np.arange(fx - rx*1.5, fx + rx*1.5, spacing):
            px, pz = x + rg.uniform(-2.3, 2.3), z + rg.uniform(-2.3, 2.3)
            if abs(px) > HALF - 8 or abs(pz) > HALF - 8: continue
            n = edge_noise[int((pz + HALF)/STEP), int((px + HALF)/STEP)]
            if not in_forest_shape(px, pz, f, n): continue
            if sample(occ.astype(float), px, pz, 0) > .5 or sample(road_dist, px, pz) < 3.5: continue
            place(SPECIES[sp][rg.integers(len(SPECIES[sp]))], px, pz, rg.uniform(0, 6.28), rg.uniform(.75, 1.2))
            if rg.random() < .09: place("bush_dark" if rg.random() < .5 else "bush_green", px + 2.8, pz + 1.5, rg.uniform(0, 6.28), rg.uniform(.7, 1.1))
            if rg.random() < .012: place("rock_1", px - 2.5, pz + 2, rg.uniform(0, 6.28), rg.uniform(.6, 1.3))
    occ |= np.array(Image.fromarray((m*255).astype(np.uint8)).resize((MN, MN))) > 127
# межовий ліс по краях світу
for t in np.arange(-HALF + 4, HALF - 4, 7.5):
    for k, off in enumerate((4, 12, 21)):
        for x, z in ((t, -HALF + off), (t, HALF - off), (-HALF + off, t), (HALF - off, t)):
            x += rg.uniform(-2.5, 2.5); z += rg.uniform(-2.5, 2.5)
            if sample(road_dist, x, z) > 4 and sample(water_dist, x, z) > 4:
                place(["tree_pine", "tree_spruce", "tree_oak2", "tree_birch"][int(abs(x*.013 + z*.017)*3 + k) % 4], x, z, rg.uniform(0, 6.28), rg.uniform(1.0, 1.35))
occ[:14, :] = occ[-14:, :] = True; occ[:, :14] = occ[:, -14:] = True

# 6. поля різних форм
KINDS = ["wheat", "wheat", "stubble", "soil", "corn", "sunflower", "young", "meadow", "cabbage"]
made = 0
for attempt in range(30000):
    cx, cz = rg.uniform(-960, 960, 2)
    big = attempt < 4000
    w = rg.uniform(90, 220) if big else rg.uniform(34, 100)
    dd = rg.uniform(70, 170) if big else rg.uniform(30, 80)
    # орієнтація вздовж найближчої дороги
    r = roads[rg.integers(len(EDGES))]
    d2 = np.linalg.norm(r["pts"] - (cx, cz), axis=1); k = int(np.argmin(d2))
    u = r["pts"][min(k+1, len(r["pts"])-1)] - r["pts"][max(k-1, 0)]
    ang = math.atan2(-u[1], u[0]) if d2[k] < 220 else rg.uniform(-.5, .5)
    poly = rect(cx, cz, w, dd, ang)
    n = len(poly)
    poly = [(p[0] + rg.uniform(-w*.12, w*.12), p[1] + rg.uniform(-dd*.12, dd*.12)) for p in poly]
    if rg.random() < .35:      # п'ятикутники та трапеції
        i = int(rg.integers(4)); a, b = np.array(poly[i]), np.array(poly[(i+1) % 4])
        mid = (a + b)/2 + ((a + b)/2 - (cx, cz))*rg.uniform(-.35, .25)
        poly.insert(i+1, (float(mid[0]), float(mid[1])))
    grown = [(cx + (p[0]-cx)*1.02 + np.sign(p[0]-cx), cz + (p[1]-cz)*1.02 + np.sign(p[1]-cz)) for p in poly]
    if not free(grown): continue
    take(grown)
    FIELDS.append({"poly": poly, "kind": KINDS[made % len(KINDS)] if rg.random() < .6 else KINDS[rg.integers(len(KINDS))], "ang": ang})
    made += 1
print("полів:", made)
for f in FIELDS:
    if f["kind"] == "stubble" and len(f["poly"]) >= 4:
        P = np.array(f["poly"]); c = P.mean(0)
        if np.ptp(P[:, 0]) > 30:
            for k in range(int(rg.integers(5, 16))):
                i = rg.integers(len(P)); q = c + (P[i] - c)*rg.uniform(0, .7) + rg.uniform(-6, 6, 2)
                place("hay_round", float(q[0]), float(q[1]), rg.uniform(0, 3.14))

# 7. узбіччя, алеї, знаки, природа
for ri, r in enumerate(roads[:len(EDGES)]):
    L = length(r["pts"])
    alley = ri % 5 == 3; kind = ["tree_poplar", "tree_birch", "tree_linden"][ri % 3]
    s = 12.0
    while s < L - 12:
        p, u = along(r["pts"], s); n = np.array([-u[1], u[0]])
        for side in (-1, 1):
            q = p + n*side*(r["w"]/2 + 4.2 + rg.uniform(-.6, .6))
            if sample(road_dist, q[0], q[1]) < 1.6 or sample(water_dist, q[0], q[1]) < 5 or sample(occ.astype(float), q[0], q[1], 0) > .5: continue
            if alley or rg.random() < .09:
                place(kind if alley else ["tree_oak2", "tree_birch", "bush_green", "bush_dark"][rg.integers(4)], float(q[0]), float(q[1]), rg.uniform(0, 6.28), rg.uniform(.8, 1.1))
        s += 11.0
def sign(r, s, model, side=1):
    p, u = along(r["pts"], s); n = np.array([-u[1], u[0]])
    q = p + n*side*(r["w"]/2 + 1.6)
    if sample(water_dist, q[0], q[1]) > 2:
        place(model, float(q[0]), float(q[1]), math.atan2(-u[0]*side, -u[1]*side))
deg = {}
for r in roads[:len(EDGES)]:
    for k in (r["a"], r["b"]): deg[k] = deg.get(k, 0) + 1
for r in roads[:len(EDGES)]:
    L = length(r["pts"])
    if L < 80: continue
    if deg[r["a"]] > 2 and r["type"] != "dirt": sign(r, 24, "sign_cross", -1)
    if deg[r["b"]] > 2 and r["type"] != "dirt": sign(r, L - 24, "sign_cross", 1)
    if r["type"] == "asphalt": sign(r, L*.5, "sign_limit", 1)
    for v in VILLAGES.values():
        inside = np.linalg.norm(r["pts"] - v["c"], axis=1) < v["r"]
        ch = np.nonzero(np.diff(inside.astype(int)))[0]
        for i in ch[:2]:
            sign(r, i*2.0, "sign_village", 1 if inside[min(i+1, len(inside)-1)] else -1)

# рослини біля води
for line, w in ((RIVER, RIVER_W), (STREAM, 7)):
    for i in range(0, len(line) - 1):
        u = line[i+1] - line[i]; u = u/np.linalg.norm(u); n = np.array([-u[1], u[0]])
        for side in (-1, 1):
            if rg.random() < .5:
                q = line[i] + n*side*(w/2 + 3.4 + rg.uniform(-.6, .9))
                if sample(road_dist, q[0], q[1]) > 3: place("card_reeds", float(q[0]), float(q[1]), rg.uniform(0, 6.28), rg.uniform(.7, 1.1), max(float(height(q[0], q[1])), WATER_Y - .25))
            if rg.random() < .09:
                q = line[i] + n*side*(w/2 + rg.uniform(4, 14))
                if sample(road_dist, q[0], q[1]) > 4 and sample(occ.astype(float), q[0], q[1], 0) < .5:
                    place(["tree_willow", "tree_willow", "bush_green", "tree_poplar"][rg.integers(4)], float(q[0]), float(q[1]), rg.uniform(0, 6.28), rg.uniform(.75, 1.15))
for (x, z, rx, rz) in LAKES:
    for a in np.arange(0, 6.28, 5.0/max(rx, rz)):
        q = (x + math.cos(a)*(rx + 3.2 + rg.uniform(-.8, .8)), z + math.sin(a)*(rz + 3.2 + rg.uniform(-.8, .8)))
        if rg.random() < .65 and sample(road_dist, *q) > 3: place("card_reeds", q[0], q[1], rg.uniform(0, 6.28), rg.uniform(.7, 1.1), max(float(height(*q)), WATER_Y - .25))
        if rg.random() < .14:
            q = (x + math.cos(a)*(rx + 9), z + math.sin(a)*(rz + 9))
            if sample(road_dist, *q) > 4 and sample(occ.astype(float), q[0], q[1], 0) < .5: place("tree_willow", q[0], q[1], rg.uniform(0, 6.28), rg.uniform(.7, 1.0))
# поодинокі дерева, кущі, камені
for i in range(5200):
    x, z = rg.uniform(-970, 970, 2)
    if sample(occ.astype(float), x, z, 0) > .5 or sample(road_dist, x, z) < 4: continue
    r = rg.random()
    place("tree_oak" if r < .1 else "tree_birch" if r < .2 else "bush_green" if r < .55 else "bush_dark" if r < .72 else "card_flowers" if r < .96 else "rock_2", x, z, rg.uniform(0, 6.28), rg.uniform(.7, 1.15))

# ---------- меші чанків ----------
def surf(mat, V, N, C, U, idx, U2=None):
    d = {"m": mat, "v": V3(V), "n": V3(N), "c": C4(C), "u": V2(U), "i": Ints(idx)}
    if U2 is not None: d["u2"] = V2(U2)
    return d

# нормалі рельєфу
dzr, dxr = np.gradient(H, STEP)
NRM = np.dstack([-dxr, np.ones_like(H), -dzr]); NRM /= np.linalg.norm(NRM, axis=2, keepdims=True)
# ваги шарів ґрунту
W = np.zeros((NG, NG, 4))
def paint(poly, ch, strength):
    P = np.array(poly)
    i0, i1 = [int(np.clip((v + HALF)/STEP, 0, NG-1)) for v in (P[:, 0].min() - 4, P[:, 0].max() + 4)]
    j0, j1 = [int(np.clip((v + HALF)/STEP, 0, NG-1)) for v in (P[:, 1].min() - 4, P[:, 1].max() + 4)]
    X = GX[j0:j1+1, i0:i1+1]; Z = GZ[j0:j1+1, i0:i1+1]
    d = signed(P, X, Z)
    W[j0:j1+1, i0:i1+1, ch] = np.maximum(W[j0:j1+1, i0:i1+1, ch], np.clip(d/4 + .7, 0, 1)*strength)
def signed(P, X, Z):
    """відстань до межі багатокутника, >0 всередині"""
    d = np.full(X.shape, 1e9); inside = np.zeros(X.shape, bool)
    n = len(P)
    for i in range(n):
        a, b = P[i], P[(i+1) % n]; e = b - a
        t = np.clip(((X - a[0])*e[0] + (Z - a[1])*e[1]) / (e @ e + 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(X - a[0] - e[0]*t, Z - a[1] - e[1]*t))
        cond = (a[1] > Z) != (b[1] > Z)
        xi = a[0] + (Z - a[1]) * e[0] / (e[1] if abs(e[1]) > 1e-9 else 1e-9)
        inside ^= cond & (X < xi)
    return np.where(inside, d, -d)
for poly, ch, k in YARDS:
    paint(poly, {0: 0, 1: 1, 2: 2}[ch], k)
W[..., 0] = np.maximum(W[..., 0], gaussian_filter(forest_w, 1.5))
rd = map_coordinates(road_dist, [(GZ + HALF)/MR - .5, (GX + HALF)/MR - .5], order=1, mode="nearest")
wd = map_coordinates(water_dist, [(GZ + HALF)/MR - .5, (GX + HALF)/MR - .5], order=1, mode="nearest")
W[..., 3] = np.clip((5.5 - wd)/3.5, 0, 1)
tint = 1.0 - .22*gaussian_filter(forest_w, 2) + (vnoise(NG, 90, 12) - .5)*.16
blue = 1.0 + (vnoise(NG, 25, 13) - .5)*.3

def terrain_mesh(cx, cz, stride):
    i = np.arange(cx*SUB, cx*SUB + SUB + 1, stride); j = np.arange(cz*SUB, cz*SUB + SUB + 1, stride)
    n = len(i)
    I, J = np.meshgrid(i, j)
    V = np.stack([GX[J, I], H[J, I], GZ[J, I]], 2).reshape(-1, 3)
    N = NRM[J, I].reshape(-1, 3); C = W[J, I].reshape(-1, 4)
    U2 = np.stack([tint[J, I], blue[J, I]], 2).reshape(-1, 2)
    U = V[:, [0, 2]]*.1
    q = np.arange(n*n).reshape(n, n)
    a, b, c, d_ = q[:-1, :-1].ravel(), q[:-1, 1:].ravel(), q[1:, 1:].ravel(), q[1:, :-1].ravel()
    idx = np.stack([a, b, c, a, c, d_], 1).ravel()
    if stride > 1:       # "спідниця" проти щілин між рівнями деталізації
        for edge, flip in ((q[0, :], False), (q[-1, :], True), (q[:, 0], True), (q[:, -1], False)):
            base = len(V)
            low = V[edge].copy(); low[:, 1] -= 2.5
            V = np.vstack([V, low]); N = np.vstack([N, N[edge]]); C = np.vstack([C, C[edge]]); U = np.vstack([U, U[edge]]); U2 = np.vstack([U2, U2[edge]])
            extra = []
            for k in range(n - 1):
                t0, t1, l0, l1 = edge[k], edge[k+1], base + k, base + k + 1
                tri = [t0, l0, l1, t0, l1, t1]
                if flip: tri = [t0, l1, l0, t0, t1, l1]
                extra += tri
            idx = np.concatenate([idx, extra])
    return surf("terrain", V, N, C, U, idx, U2)

class Buf:
    def __init__(s): s.V=[]; s.C=[]; s.U=[]; s.U2=[]; s.I=[]; s.n=0
    def add(s, V, C, U, U2, I):
        s.V.append(V); s.C.append(C); s.U.append(U); s.U2.append(U2); s.I.append(np.asarray(I) + s.n); s.n += len(V)
    def out(s, mat):
        V = np.concatenate(s.V)
        N = np.tile([0, 1, 0], (len(V), 1)).astype(float)
        return surf(mat, V, N, np.concatenate(s.C), np.concatenate(s.U), np.concatenate(s.I), np.concatenate(s.U2))
BUF = [[{} for _ in range(NCH)] for _ in range(NCH)]
def buf(x, z, mat):
    cx, cz = cidx(x, z)
    return BUF[cz][cx].setdefault(mat, Buf())

def seg_dist(P, line):
    return np.min(np.linalg.norm(line - P, axis=1))
rmask_river = line_mask([(RIVER, RIVER_W), (STREAM, 7)])
def on_bridge(p):
    return min(np.linalg.norm(RIVER - p, axis=1).min() - RIVER_W/2, np.linalg.norm(STREAM - p, axis=1).min() - 3.5) < 6.0

def ribbon(pts, width, mat, yoff, color=(1,1,1), xs=(-1.3, -1.0, -.55, -.2, .2, .55, 1.0, 1.3), bridge=None, fade=1.0):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    tang = np.gradient(pts, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None] + 1e-9
    nr = np.stack([-tang[:, 1], tang[:, 0]], 1)
    xs = np.array(xs); k = len(xs)
    P = pts[:, None, :] + nr[:, None, :] * (xs[None, :, None] * width/2)
    Y = road_base(P[..., 0], P[..., 1]) + yoff
    V = np.stack([P[..., 0], Y, P[..., 1]], 2)
    A = np.clip((1.22 - np.abs(xs))*2.6*fade, 0, 1)
    for i in range(len(pts) - 1):
        v = np.vstack([V[i], V[i+1]])
        C = np.tile(np.c_[np.tile(color, (k, 1)), A], (2, 1))
        U = np.vstack([np.c_[xs, np.full(k, d[i])], np.c_[xs, np.full(k, d[i+1])]])
        I = []
        for j in range(k - 1):
            a, b, c_, e = j, j+1, k+j+1, k+j
            # обхід за годинниковою стрілкою при погляді згори
            p0, p1, p2 = v[a], v[b], v[c_]
            cr = (p1[0]-p0[0])*(p2[2]-p0[2]) - (p1[2]-p0[2])*(p2[0]-p0[0])
            I += [a, b, c_, a, c_, e] if cr > 0 else [a, c_, b, a, e, c_]
        buf(pts[i][0], pts[i][1], mat).add(v, C, U, np.zeros((2*k, 2)), I)

bridges = Model()
BR = [[None]*NCH for _ in range(NCH)]
def bridge_model(x, z):
    cx, cz = cidx(x, z)
    if BR[cz][cx] is None: BR[cz][cx] = Model()
    return BR[cz][cx]
DECKS = []
DECK_Y = .28
_bp = [p for r in roads for p in r["pts"] if min(np.linalg.norm(RIVER - p, axis=1).min() - RIVER_W/2, np.linalg.norm(STREAM - p, axis=1).min() - 3.5) < 6.0]
from scipy.spatial import cKDTree
BRIDGE_TREE = cKDTree(np.array(_bp))
def road_base(X, Z):
    h = height(X, Z)
    d = BRIDGE_TREE.query(np.stack([X, Z], -1))[0]
    t = np.clip((20.0 - d) / 14.0, 0, 1)
    return h + t*t*(3 - 2*t) * np.maximum(0, DECK_Y - h)

RANK = {"path": 0, "dirt": 1, "gravel": 2, "asphalt": 3}
from scipy.spatial import cKDTree
def dense(pts, st=.25):
    out = []
    for p, q in zip(pts[:-1], pts[1:]):
        n = max(1, int(np.linalg.norm(q - p) / st))
        out.append(p + (q - p) * (np.arange(n) / n)[:, None])
    out.append(pts[-1:])
    return np.concatenate(out)

# ---------- де потрібні перехрестя: (центр, радіус латки) ----------
JUNC = [(RING_C, RING_OUT + 18.0)]
def add_junction(p, R):
    p = np.array(p, float)
    if all(np.linalg.norm(p - c) > max(12.0, r - R) for c, r in JUNC): JUNC.append((p, R))
for name in NODES:
    at = [r for r in roads[:len(EDGES)] if name in (r["a"], r["b"])]
    if len(at) > 2 or (len(at) == 2 and at[0]["type"] != at[1]["type"]) : add_junction(NODES[name], 38.0)
for q in SIDE_ENDS: add_junction(q, 30.0)
for q in DEAD_ENDS: add_junction(q, 7.0)

PR = .5                                     # растр твердого покриття: прибирає траву з доріг
PN = int(SIZE / PR)
pim = Image.new("L", (PN, PN), 0); pd = ImageDraw.Draw(pim)
for r in roads:
    pd.line([tuple((p + HALF)/PR) for p in dense(r["pts"], 1.0)], fill=255, width=int((r["w"] + (3.0 if r["type"] == "asphalt" else .8))/PR), joint="curve")
PAVED = np.array(pim) > 0

DS = [dense(r["pts"], .5) for r in roads]
RES = .4

def patch_mask(c, ext, sel, extra, fillet, ring):
    """растр доріг біля вузла із заокругленими внутрішніми кутами"""
    n = int(2*ext/RES) + 1
    im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im)
    px = lambda p: tuple((p - c + ext)/RES)
    def dot(p, rad, fill=255):
        x, y = px(p); k = rad/RES; d.ellipse([x-k, y-k, x+k, y+k], fill=fill)
    for i in sel:
        w = roads[i]["w"] + extra
        P = DS[i]
        near = np.linalg.norm(P - c, axis=1) < ext + 6
        if ring: near &= np.linalg.norm(P - RING_C, axis=1) > RING_R
        idx = np.nonzero(near)[0]
        if len(idx) < 2: continue
        for g in np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1):
            if len(g) > 1: d.line([px(p) for p in P[g]], fill=255, width=int(round(w/RES)), joint="curve")
        for end in (P[0], P[-1]):
            if np.linalg.norm(end - c) < ext and not (ring and np.linalg.norm(end - RING_C) < RING_R): dot(end, w/2)
    if ring:
        dot(RING_C, RING_OUT + extra/2); dot(RING_C, RING_R - RING_W/2 - extra/2, 0)
    m = np.array(im) > 0
    dil = distance_transform_edt(~m)*RES <= fillet
    closed = (distance_transform_edt(dil)*RES > fillet) | m
    if ring:
        yy, xx = np.mgrid[0:n, 0:n]*RES - ext
        closed &= np.hypot(xx, yy) > RING_R - RING_W/2 - extra/2
    return (distance_transform_edt(closed) - distance_transform_edt(~closed))*RES

def patch_mesh(c, R, ext, sd, mat, yoff, grow, color):
    step = .8
    g = np.arange(-R, R + step, step)
    X, Z = np.meshgrid(c[0] + g, c[1] + g)
    D = map_coordinates(sd, [(Z - c[1] + ext)/RES, (X - c[0] + ext)/RES], order=1)
    A = np.clip(.5 + (D + grow), 0, 1)
    A *= np.clip((R - np.hypot(X - c[0], Z - c[1]))/.8 + 1, 0, 1)
    Y = road_base(X, Z) + yoff
    cells = {}
    for j in range(len(g) - 1):
        for i in range(len(g) - 1):
            if max(A[j, i], A[j, i+1], A[j+1, i], A[j+1, i+1]) > .05:
                cells.setdefault(cidx(X[j, i], Z[j, i]), []).append((j, i))
    for key, lst in cells.items():
        ids = {}; V = []; C = []; U = []; I = []
        def vid(j, i):
            if (j, i) not in ids:
                ids[(j, i)] = len(V)
                V.append((X[j, i], Y[j, i], Z[j, i])); C.append(color + (A[j, i],)); U.append((1.0, 0.0))
            return ids[(j, i)]
        for j, i in lst:
            a, b, c_, d_ = vid(j, i), vid(j, i+1), vid(j+1, i+1), vid(j+1, i)
            I += [a, b, c_, a, c_, d_]
        BUF[key[1]][key[0]].setdefault(mat, Buf()).add(np.array(V), np.array(C), np.array(U), np.zeros((len(V), 2)), I)

def contour_line(c, R, ext, sd, level, yoff):
    """біла крайова лінія вздовж заокругленого краю асфальту (marching squares)"""
    st = 3
    S = gaussian_filter(sd, 2.0)[::st, ::st] - level
    n = len(S); cell = RES*st
    for j in range(n - 1):
        for i in range(n - 1):
            q = (S[j, i], S[j, i+1], S[j+1, i+1], S[j+1, i])
            if min(q) > 0 or max(q) <= 0: continue
            P = ((i, j), (i+1, j), (i+1, j+1), (i, j+1))
            cut = []
            for k in range(4):
                a, b = q[k], q[(k+1) % 4]
                if (a > 0) != (b > 0):
                    t = a/(a - b)
                    cut.append(c - ext + (np.array(P[k]) + (np.array(P[(k+1) % 4]) - P[k])*t)*cell)
            for k in range(0, len(cut) - 1, 2):
                seg = np.array(cut[k:k+2])
                if np.linalg.norm(seg[0] - c) > R - .4 or np.linalg.norm(seg[1] - seg[0]) < .05: continue
                u = (seg[1] - seg[0])/np.linalg.norm(seg[1] - seg[0])
                mark(np.array([seg[0] - u*.04, seg[1] + u*.04]), yoff)

def mark(pts2, yoff, width=.16):
    ribbon(pts2, width, "matte", yoff, (.86,.86,.82), xs=(-1.0, 1.0))

for c, R in JUNC:
    ring = np.allclose(c, RING_C)
    ext = R + 14.0
    sel = [i for i in range(len(roads)) if np.linalg.norm(DS[i] - c, axis=1).min() < R]
    if not sel: continue
    asph = [i for i in sel if roads[i]["type"] == "asphalt"]
    minor = [i for i in sel if roads[i]["type"] != "asphalt"]
    # "дзвони" з'їздів: ґрунтовий знизу, гравійний поверх нього
    sd = None
    if any(roads[i]["type"] == "dirt" for i in minor):
        sd = patch_mask(c, ext, sel, 0, 8.0, ring)
        patch_mesh(c, R, ext, sd, "gnd_dirt", .09, .1, (1.0, 1.0, 1.0))
    if any(roads[i]["type"] == "gravel" for i in minor):
        hard = [i for i in sel if roads[i]["type"] != "dirt"]
        g = patch_mask(c, ext, hard, 0, 8.0, ring)
        patch_mesh(c, R, ext, g, "gnd_gravel", .097, .1, (1.0, 1.0, 1.0))
        if sd is None: sd = g
    if asph:
        sh = patch_mask(c, ext, asph, 2.2, 8.0, ring)
        patch_mesh(c, R, ext, sh, "gnd_shoulder", .045, .1, (.9, .86, .8))
        sd = patch_mask(c, ext, asph, 0, 9.0, ring)
        patch_mesh(c, R, ext, sd, "gnd_asphalt", .134, .4, (1.0, 1.0, 1.0))
    else:
        sh = sd
    # усе тверде покриття латки — без трави
    n = len(sh); off = ((c - ext + HALF)/PR).astype(int)
    big = np.array(Image.fromarray(((sh > -1.0)*255).astype(np.uint8)).resize((int(n*RES/PR), int(n*RES/PR)))) > 127
    big &= np.hypot(*(np.mgrid[0:len(big), 0:len(big)]*PR - ext)) < R
    x0, y0 = max(off[0], 0), max(off[1], 0); x1, y1 = min(off[0] + len(big), PN), min(off[1] + len(big), PN)
    PAVED[y0:y1, x0:x1] |= big[y0-off[1]:y1-off[1], x0-off[0]:x1-off[0]]

def pieces(pts):
    """частини дороги поза латками перехресть (з невеликим перекриттям)"""
    d = dense(pts, .5)
    outside = np.ones(len(d), bool)
    for c, R in JUNC: outside &= np.linalg.norm(d - c, axis=1) > R - 1.5
    idx = np.nonzero(outside)[0]
    runs = []
    if len(idx) < 3: return runs
    for g in np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1):
        if len(g) > 2:
            keep = np.r_[np.arange(0, len(g) - 1, 4), len(g) - 1]
            runs.append(d[g][keep])
    return runs

ASPH = [(k, cKDTree(DS[k])) for k, o in enumerate(roads) if o["type"] == "asphalt"]
def near_ring(p, extra): return np.linalg.norm(p - RING_C) < RING_OUT + extra

for ri, r in enumerate(roads):
    pts = r["pts"]; typ = r["type"]; w = r["w"]
    br = np.array([on_bridge(p) for p in pts])
    off = YOFF[typ] + ((ri % 9)*.0015 if typ == "asphalt" else (ri % 5)*.002)
    for part in pieces(pts):
        pb = np.array([on_bridge(p) for p in part])
        if typ == "asphalt":
            ribbon(part, w + 2.2, "gnd_shoulder", .05 + (ri % 9)*.0015, (.9,.86,.8), bridge=pb)
            ribbon(part, w, "gnd_asphalt", off, bridge=pb, xs=(-1.2, -1.0, -.55, -.2, .2, .55, 1.0, 1.2), fade=2.0)
        else:
            ribbon(part, w, "gnd_" + typ, off, bridge=pb)
    # розмітка
    if typ == "asphalt":
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        for lat, dash in ((0.0, True), (-.86, False), (.86, False)):
            s = 1.0
            while s < d[-1] - .5:
                step = 3.0 if dash else 2.0
                step = min(step, d[-1] - s)
                p0, u0 = along(pts, s); p1, u1 = along(pts, s + step)
                s += 6.0 if dash else step
                mid = (p0 + p1)/2
                if near_ring(mid, 11.0 if dash else 0.0): continue
                inside = any(np.linalg.norm(mid - c) < R - .6 for c, R in JUNC)
                side = mid + np.array([-u0[1], u0[0]])*lat*w/2
                if inside and any(k != ri and t.query(side)[0] < (5.0 if dash else 2.8) for k, t in ASPH if not dash or np.linalg.norm(DS[k][[0, -1]] - mid, axis=1).min() > 14): continue
                pts2 = np.array([p0 + np.array([-u0[1], u0[0]])*lat*w/2, p1 + np.array([-u1[1], u1[0]])*lat*w/2])
                ribbon(pts2, .16, "matte", .17 if inside else off + .03, (.86,.86,.82), xs=(-1.0, 1.0), bridge=np.array([on_bridge(p0), on_bridge(p1)]))
    # мости
    if br.any():
        idx = np.nonzero(br)[0]
        groups = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1)
        for g in groups:
            a, b = max(g[0] - 1, 0), min(g[-1] + 1, len(pts) - 1)
            seg = pts[a:b+1]
            mid = seg[len(seg)//2]
            m = bridge_model(*mid)
            DECKS.append([float(v) for p in seg[::2] for v in p] + [w/2 + 1.2])
            wood = typ == "dirt"
            for i in range(len(seg) - 1):
                p, q = seg[i], seg[i+1]; u = q - p; L = np.linalg.norm(u); u = u/L
                yaw = math.degrees(math.atan2(u[0], u[1])); c = (p + q)/2
                m.box("planks" if wood else "stone", (c[0], .06, c[1]), (w + 2.4, .42, L + .12), (.82,.7,.55) if wood else (.86,.84,.8), .03, (0, yaw, 0))
                n = np.array([-u[1], u[0]])
                for s_ in (-1, 1):
                    e = c + n*s_*(w/2 + 1.0)
                    if wood:
                        m.box("planks", (e[0], .8, e[1]), (.14, 1.0, .14), (.7,.56,.4), .025, (0, yaw, 0))
                        m.box("planks", (e[0], 1.28, e[1]), (.12, .12, L + .1), (.8,.66,.48), .02, (0, yaw, 0))
                        m.box("planks", (e[0], .82, e[1]), (.06, .1, L + .1), (.8,.66,.48), .01, (0, yaw, 0))
                    else:
                        m.box("paint", (e[0], .82, e[1]), (.12, 1.0, .12), (.2,.34,.45), .025, (0, yaw, 0))
                        m.box("paint", (e[0], 1.34, e[1]), (.16, .12, L + .1), (.55,.62,.68), .035, (0, yaw, 0))
                        m.box("paint", (e[0], .9, e[1]), (.07, .08, L + .1), (.55,.62,.68), .015, (0, yaw, 0))
                        m.box("stone", (e[0], .36, e[1]), (.4, .22, L + .1), (.7,.68,.64), .03, (0, yaw, 0))
                if i % 4 == 2:
                    m.box("stone", (c[0], -1.4, c[1]), (w + .6, 2.6, .9), (.72,.7,.66), .12, (0, yaw, 0))

# ---------- кільце: острів, бордюр, розмітка, знаки ----------
def polar(a, rad): return RING_C + rad*np.array([math.cos(a), math.sin(a)])
curb_r = RING_R - RING_W/2 - .15
for k in range(48):
    p, q = polar(k*math.tau/48, curb_r), polar((k+1)*math.tau/48, curb_r)
    u = q - p; L = np.linalg.norm(u); mid = (p + q)/2
    bridge_model(*mid).box("stone", (mid[0], float(height(*mid)) + .12, mid[1]), (.34, .34, L + .03), (.92,.9,.86) if k % 2 else (.5,.5,.52), .05, (0, math.degrees(math.atan2(u[0], u[1])), 0))
for i in range(260):
    p = polar(rg.uniform(0, math.tau), math.sqrt(rg.uniform(0, 1))*(curb_r - .9))
    kind = "bush_green" if i % 13 == 0 else ("card_flowers" if i % 2 else "card_grass")
    place(kind, float(p[0]), float(p[1]), rg.uniform(0, 6.28), rg.uniform(.55, .9))
place("lamp", float(RING_C[0]), float(RING_C[1]), 0)
for r in roads[:len(EDGES)]:
    if RING_NODE not in (r["a"], r["b"]) or r["type"] != "asphalt": continue
    P = r["pts"] if r["a"] == RING_NODE else r["pts"][::-1]
    def arm(dist):
        s = 0.0
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        p, u = along(P, float(np.interp(dist, np.linalg.norm(P - RING_C, axis=1)[:40], d[:40])))
        return p, u, np.array([-u[1], u[0]])
    p, u, n = arm(RING_OUT + .6)
    a = math.atan2(p[1] - RING_C[1], p[0] - RING_C[0])
    for k in range(4):          # переривчаста лінія "дати дорогу" на в'їзді
        a0 = a - (k*1.05 + .25)/RING_OUT
        mark(np.array([polar(a0, RING_OUT - .15), polar(a0 - .6/RING_OUT, RING_OUT - .15)]), .156, .3)
    far, fu, fn = arm(RING_OUT + 10)
    for side in (-1, 1):        # напрямний острівець
        mark(np.array([far, p + n*side*1.1]), .156)
    for t in (.4, .65, .9):
        mark(np.array([far*(1-t) + (p + n*1.1)*t, far*(1-t) + (p - n*1.1)*t]), .156)
    sp, su, sn = arm(RING_OUT + 24)
    q = sp - sn*(r["w"]/2 + 1.8)       # праворуч для тих, хто під'їжджає
    place("sign_warn", float(q[0]), float(q[1]), math.atan2(su[0], su[1]))

for p in PATHS:
    ribbon(catmull(p, 2.0), 1.4, "gnd_path", YOFF["path"], (1.05,1.02,.98), xs=(-1.3, -.9, 0, .9, 1.3))

# поля
FK = {"wheat": ("gnd_stubble", (1.12,1.0,.78), "crop_wheat", 2.0), "stubble": ("gnd_stubble", (1,.96,.86), None, 0),
      "soil": ("gnd_soil", (1,1,1), None, 0), "corn": ("gnd_soil", (.95,.95,.9), "crop_corn", 2.3),
      "sunflower": ("gnd_soil", (.95,.95,.9), "crop_sunflower", 2.3), "young": ("gnd_soil", (1.02,1,.96), "crop_young", 2.2),
      "cabbage": ("gnd_soil", (1,.98,.95), "crop_cabbage", 2.2), "meadow": ("gnd_crop", (1.05,1.05,.9), "card_flowers", 7.0)}
CROPS = []     # (вид, x0,z0, ux,uz, ...)  культури генеруються в грі біля гравця
for fi, f in enumerate(FIELDS):
    mat, col, crop, sp = FK[f["kind"]]
    P = np.array(f["poly"], float)
    lo = P.min(0) - 1; hi = P.max(0) + 1
    step = 3.9
    xs = np.arange(lo[0], hi[0] + step, step); zs = np.arange(lo[1], hi[1] + step, step)
    X, Z = np.meshgrid(xs, zs)
    D = signed(P, X, Z)
    Y = height(X, Z) + .03 + (fi % 7)*.0015
    c, s = math.cos(f["ang"]), math.sin(f["ang"])
    U2x = X*c - Z*s; U2z = X*s + Z*c
    A = np.clip(D/1.6 + .5, 0, 1)
    shade = .9 + .2*rg.random()
    nz, nx = X.shape
    cells = {}
    for j in range(nz - 1):
        for i in range(nx - 1):
            if max(D[j, i], D[j, i+1], D[j+1, i], D[j+1, i+1]) < -1.0: continue
            cells.setdefault(cidx(X[j, i], Z[j, i]), []).append((j, i))
    for key, lst in cells.items():
        ids = {}; V = []; C = []; U = []; U2 = []; I = []
        def vid(j, i):
            if (j, i) not in ids:
                ids[(j, i)] = len(V)
                V.append((X[j, i], Y[j, i], Z[j, i])); C.append((col[0]*shade, col[1]*shade, col[2]*shade, A[j, i]))
                U.append((0, 0)); U2.append((U2x[j, i], U2z[j, i]))
            return ids[(j, i)]
        for j, i in lst:
            a, b, c_, d_ = vid(j, i), vid(j, i+1), vid(j+1, i+1), vid(j+1, i)
            I += [a, b, c_, a, c_, d_]
        BUF[key[1]][key[0]].setdefault(mat, Buf()).add(np.array(V), np.array(C), np.array(U, float), np.array(U2), I)
    if crop:
        # ряди вздовж напрямку поля
        u = np.array([c, -s]); v = np.array([s, c]); ctr = P.mean(0)
        R = np.linalg.norm(P - ctr, axis=1).max()
        g = np.arange(-R, R, sp)
        A_, B_ = np.meshgrid(g, g)
        Q = ctr + A_[..., None]*u + B_[..., None]*v
        Q = Q.reshape(-1, 2)
        Q = Q[signed(P, Q[:, 0], Q[:, 1]) > 1.2]
        yy = height(Q[:, 0], Q[:, 1])
        for (x, z), y in zip(Q, yy):
            if abs(x) > HALF - 2 or abs(z) > HALF - 2: continue
            cx, cz = cidx(x, z)
            INST[cz][cx].setdefault(crop, []).extend([x, float(y), z, f["ang"] + (rg.uniform(-.1, .1) if crop != "card_flowers" else rg.uniform(0, 6.28)), rg.uniform(.85, 1.12)])

# трава біля доріг і галявини
for r in roads:
    L = length(r["pts"]); s = 2.0
    while s < L:
        p, u = along(r["pts"], s); n = np.array([-u[1], u[0]])
        for side in (-1, 1):
            q = p + n*side*(r["w"]/2 + (1.5 if r["type"] == "asphalt" else .5) + rg.uniform(0, 1.1))
            if rg.random() < .62 and sample(road_dist, q[0], q[1]) >= 0 and sample(water_dist, q[0], q[1]) > 3:
                place("card_grass", float(q[0]), float(q[1]), rg.uniform(0, 6.28), rg.uniform(.55, 1.0))
        s += 1.7
for i in range(52000):
    x, z = rg.uniform(-975, 975, 2)
    if sample(occ.astype(float), x, z, 0) < .5:
        place("card_grass", float(x), float(z), rg.uniform(0, 6.28), rg.uniform(.6, 1.15))
for i in range(9000):     # трава в селах
    v = list(VILLAGES.values())[i % 5]
    x, z = np.array(v["c"]) + rg.normal(0, v["r"]*.45, 2)
    if sample(road_dist, x, z) > 2.5 and sample(water_dist, x, z) > 3:
        place("card_grass", float(x), float(z), rg.uniform(0, 6.28), rg.uniform(.4, .75))

# вода
def water_surface(line, width):
    for i in range(0, len(line) - 1, 2):
        j = min(i + 2, len(line) - 1)
        p, q = line[i], line[j]
        def cross(k):
            u = line[min(k+1, len(line)-1)] - line[max(k-1, 0)]; u = u/np.linalg.norm(u)
            return np.array([-u[1], u[0]])
        V = []; C = []
        xs = (-1, -.55, 0, .55, 1)
        for pt, k in ((p, i), (q, j)):
            n = cross(k)
            for x in xs:
                a = pt + n*x*(width/2 + 4)
                V.append((a[0], WATER_Y, a[1])); C.append((max(0, 1 - abs(x)*1.35), 0, 0, 1))
        I = []
        for t in range(4):
            a, b, c_, d_ = t, t+1, 5+t+1, 5+t
            cr = (V[b][0]-V[a][0])*(V[c_][2]-V[a][2]) - (V[b][2]-V[a][2])*(V[c_][0]-V[a][0])
            I += [a, b, c_, a, c_, d_] if cr > 0 else [a, c_, b, a, d_, c_]
        if abs(p[0]) < HALF + 5 and abs(p[1]) < HALF + 5:
            buf(p[0], p[1], "water").add(np.array(V), np.array(C, float), np.zeros((10, 2)), np.zeros((10, 2)), I)
water_surface(RIVER, RIVER_W); water_surface(STREAM, 7)
for li, (x, z, rx, rz) in enumerate(LAKES):
    n = 28
    V = [(x, WATER_Y + .01, z)]; C = [(1, 0, 0, 1)]
    for k, f in ((1, .55), (2, 1.0), (3, 1.12)):
        for t in range(n):
            a = 6.28318*t/n
            V.append((x + math.cos(a)*(rx*f + (3 if k == 3 else 0)), WATER_Y + .01, z + math.sin(a)*(rz*f + (3 if k == 3 else 0))))
            C.append(((.8, .25, 0)[k-1], 0, 0, 1))
    I = []
    def tri(a, b, c_):
        cr = (V[b][0]-V[a][0])*(V[c_][2]-V[a][2]) - (V[b][2]-V[a][2])*(V[c_][0]-V[a][0])
        I.extend([a, b, c_] if cr > 0 else [a, c_, b])
    for t in range(n):
        tri(0, 1 + t, 1 + (t+1) % n)
        for k in range(2):
            a, b = 1 + k*n + t, 1 + k*n + (t+1) % n
            tri(a, a + n, b + n); tri(a, b + n, b)
    buf(x, z, "water").add(np.array(V), np.array(C, float), np.zeros((len(V), 2)), np.zeros((len(V), 2)), I)

# ---------- нічого не росте і не стоїть на дорозі ----------
removed = 0
LOOSE = ("card_", "crop_", "bush_", "tree_", "rock_", "hay_", "pole", "lamp", "sign_", "fence_", "bench", "barrel")
for cz in range(NCH):
    for cx in range(NCH):
        for name, v in INST[cz][cx].items():
            if not name.startswith(LOOSE): continue
            a = np.array(v).reshape(-1, 5)
            pad = .6 if name.startswith(("card_", "crop_", "bush_")) else 0.0
            bad = np.zeros(len(a), bool)
            for dx, dz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)):
                ix = np.clip(((a[:, 0] + dx + HALF)/PR).astype(int), 0, PN-1)
                iz = np.clip(((a[:, 2] + dz + HALF)/PR).astype(int), 0, PN-1)
                bad |= PAVED[iz, ix]
            bad &= np.hypot(a[:, 0] - RING_C[0], a[:, 2] - RING_C[1]) > RING_R - RING_W/2 - .5
            removed += int(bad.sum())
            INST[cz][cx][name] = a[~bad].ravel().tolist()
print("прибрано з доріг:", removed)

# ---------- ліхтарі лише на мощених вулицях сіл; стовпів і кущиків трави немає ----------
road_trees = [(r, cKDTree(dense(r["pts"], .5))) for r in roads]
kept_lamps = []
for cz in range(NCH):
    for cx in range(NCH):
        INST[cz][cx].pop("card_grass", None); INST[cz][cx].pop("pole", None)
        if "lamp" not in INST[cz][cx]: continue
        out = []
        for row in np.array(INST[cz][cx]["lamp"]).reshape(-1, 5):
            p = row[[0, 2]]
            gap, typ = min(((t.query(p)[0] - r["w"]/2, r["type"]) for r, t in road_trees), key=lambda a: a[0])
            village = any(np.linalg.norm(p - np.array(v["c"])) < v["r"]*.75 for v in VILLAGES.values())
            if not village or typ == "dirt" or gap < 1.2 or gap > 3.5 or any(np.linalg.norm(p - q) < 45 for q in kept_lamps): continue
            kept_lamps.append(p); out.extend(float(v) for v in row)
        INST[cz][cx]["lamp"] = out
print("ліхтарів лишилось", len(kept_lamps))

# ---------- фізична поверхня = видиме дорожнє полотно (сітка 1 м, плитки 16 м) ----------
ROAD_TILES = {}
def raster(a, b, c_, al):
    x0 = int(math.ceil(min(a[0], b[0], c_[0]) - 1e-6)); x1 = int(math.floor(max(a[0], b[0], c_[0]) + 1e-6))
    z0 = int(math.ceil(min(a[2], b[2], c_[2]) - 1e-6)); z1 = int(math.floor(max(a[2], b[2], c_[2]) + 1e-6))
    det = (b[2]-c_[2])*(a[0]-c_[0]) + (c_[0]-b[0])*(a[2]-c_[2])
    if abs(det) < 1e-9: return
    for z in range(z0, z1 + 1):
        for x in range(x0, x1 + 1):
            u = ((b[2]-c_[2])*(x-c_[0]) + (c_[0]-b[0])*(z-c_[2])) / det
            v = ((c_[2]-a[2])*(x-c_[0]) + (a[0]-c_[0])*(z-c_[2])) / det
            w = 1 - u - v
            if min(u, v, w) < -1e-6 or u*al[0] + v*al[1] + w*al[2] < .5: continue
            y = u*a[1] + v*b[1] + w*c_[1]
            gx = x + int(HALF); gz = z + int(HALF)
            # вершини на межі плиток записуємо в обидві
            for tx in {gx // 16, (gx - 1) // 16}:
                for tz in {gz // 16, (gz - 1) // 16}:
                    i = gx - tx*16; j = gz - tz*16
                    if tx < 0 or tz < 0 or not (0 <= i <= 16 and 0 <= j <= 16): continue
                    t = ROAD_TILES.setdefault(tz*125 + tx, np.full(289, -1000.0))
                    t[j*17 + i] = max(t[j*17 + i], y)
for row in BUF:
    for cell in row:
        for mat, b in cell.items():
            if mat not in ("gnd_asphalt", "gnd_gravel", "gnd_dirt", "gnd_shoulder"): continue
            V = np.concatenate(b.V); C = np.concatenate(b.C); I = np.concatenate(b.I).reshape(-1, 3)
            for t in I: raster(V[t[0]], V[t[1]], V[t[2]], C[t, 3])
print("плиток дорожнього полотна:", len(ROAD_TILES))

# ---------- запис ----------
total = 0
LOW = []
for cz in range(NCH):
    for cx in range(NCH):
        meshes = [b.out(m) for m, b in BUF[cz][cx].items()]
        bm = BR[cz][cx]
        if bm is not None:
            meshes += bm.data()["parts"][0]["surf"]
        inst = {k: Floats(v) for k, v in INST[cz][cx].items()}
        total += sum(len(v)//5 for v in INST[cz][cx].values())
        gdbin.save(f"{OUT}/c{cx}_{cz}.bin", {"terrain": terrain_mesh(cx, cz, 1), "mesh": meshes, "inst": inst})
        LOW.append(terrain_mesh(cx, cz, 4))
print("об'єктів:", total)
gdbin.save(f"{OUT}/low.bin", LOW)
# тип поверхні з кроком 4 м: 0 трава, 1 асфальт, 2 гравій, 3 ґрунт, 4 поле
SG = Image.new("L", (500, 500), 0); sd = ImageDraw.Draw(SG)
g4 = lambda p: ((p[0] + HALF)/4, (p[1] + HALF)/4)
for f in FIELDS: sd.polygon([g4(p) for p in f["poly"]], fill=4)
for code, typ in ((3, "dirt"), (2, "gravel"), (1, "asphalt")):
    for r in roads:
        if r["type"] == typ: sd.line([g4(p) for p in r["pts"]], fill=code, width=2, joint="curve")
sd.line([g4(p) for p in ring_line], fill=1, width=3, joint="curve")
info = {
    "road": {int(k): Floats(v) for k, v in ROAD_TILES.items()},
    "half": HALF, "chunk": CH, "n": NCH, "grid": NG, "step": STEP, "water_y": WATER_Y,
    "heights": Floats(H), "surf": Bytes(np.array(SG)), "river": V2(RIVER), "river_w": RIVER_W, "stream": V2(STREAM),
    "lakes": [list(map(float, l)) for l in LAKES], "decks": [Floats(d) for d in DECKS],
    "villages": [{"name": k, "x": float(v["c"][0]), "z": float(v["c"][1])} for k, v in VILLAGES.items()],
    "farms": [[float(x), float(z)] for x, z, _, _ in FARMS],
}
# граф доріг для трафіку (без польових)
names = sorted({k for r in roads[:len(EDGES)] for k in (r["a"], r["b"])})
info["nodes"] = V2([NODES[n] for n in names])
edges = []
for r in roads[:len(EDGES)]:
    if r["type"] == "dirt": continue
    pts = r["pts"][::2]
    if np.linalg.norm(pts[-1] - r["pts"][-1]) > .1: pts = np.vstack([pts, r["pts"][-1]])
    y = road_base(pts[:, 0], pts[:, 1]) + YOFF[r["type"]]
    edges.append({"a": names.index(r["a"]), "b": names.index(r["b"]), "type": r["type"], "p": V3(np.c_[pts[:, 0], y, pts[:, 1]])})
info["edges"] = edges
info["ring"] = {"node": names.index(RING_NODE), "r": RING_R}
gdbin.save(f"{OUT}/world.bin", info)

# ---------- карта ----------
S = 1024
def mp(p): return ((p[0] + HALF)/SIZE*S, (p[1] + HALF)/SIZE*S)
hill = np.array(Image.fromarray((np.clip(NRM[..., 0]*1.6 + 1, .6, 1.4)*100).astype(np.uint8)).resize((S, S)), float)/100
base = np.clip(np.array([104, 134, 68])*hill[..., None], 0, 255).astype(np.uint8)
im = Image.fromarray(base); d = ImageDraw.Draw(im)
fc = {"wheat": (208, 174, 84), "stubble": (182, 156, 98), "soil": (122, 90, 62), "corn": (96, 128, 50), "sunflower": (214, 188, 50), "young": (138, 142, 74), "cabbage": (110, 140, 100), "meadow": (132, 162, 80)}
for f in FIELDS:
    d.polygon([mp(p) for p in f["poly"]], fill=fc[f["kind"]], outline=(90, 100, 56))
for cz in range(NCH):
    for cx in range(NCH):
        for k, v in INST[cz][cx].items():
            if k.startswith("tree_"):
                for i in range(0, len(v), 5):
                    x, y = mp((v[i], v[i+2])); d.ellipse([x-2, y-2, x+2, y+2], fill=(46, 82, 40))
for line, w in ((RIVER, RIVER_W), (STREAM, 7)):
    d.line([mp(p) for p in line], fill=(62, 116, 160), width=int(w/SIZE*S) + 2, joint="curve")
for (x, z, rx, rz) in LAKES:
    d.ellipse([mp((x - rx, z - rz)), mp((x + rx, z + rz))], fill=(62, 116, 160))
for r in roads:
    col = {"asphalt": (58, 60, 66), "gravel": (196, 188, 170), "dirt": (164, 128, 88)}[r["type"]]
    d.line([mp(p) for p in r["pts"]], fill=col, width={"asphalt": 4, "gravel": 3, "dirt": 2}[r["type"]], joint="curve")
d.line([mp(p) for p in ring_line], fill=(58, 60, 66), width=5, joint="curve")
for x, z, s in BUILDINGS:
    a, b = mp((x, z)); k = max(1.6, s*.24)
    d.rectangle([a-k, b-k, a+k, b+k], fill=(178, 66, 48), outline=(60, 30, 24))
im.save(os.path.join(ROOT, "assets", "tex", "map.png"))
print("світ згенеровано; перепад висот %.1f м" % (H.max() - H.min()))
