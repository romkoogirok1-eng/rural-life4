# Будинки та господарські споруди. Фасад дивиться в +Z, земля y=0
import numpy as np
from meshkit import Model, vec, unit

WHITE=(1,1,1); TRIM_W=(.93,.92,.88); BLUE=(.22,.42,.68); GREEN=(.22,.42,.28); BROWN=(.34,.21,.12)
DARK=(.12,.10,.09); CREAM=(.98,.90,.70); SKY=(.74,.85,.95); PEACH=(.99,.80,.64); MINT=(.80,.93,.80)
RED_T=(.80,.34,.26); BROWN_T=(.52,.33,.24); GREEN_T=(.34,.56,.42); GRAY_T=(.50,.52,.56); BLUE_T=(.34,.46,.66)
STRAW=(1,.96,.86); WOOD=(.95,.86,.74); OLDWOOD=(.66,.60,.54); STONE=(.9,.88,.84); GOLD=(.98,.76,.24)

def wall(m, mat, col, p0, p1, h, openings, y0=0.0, depth=0.16, inner=DARK):
    """стіна від p0 до p1 (x,z), зовнішня сторона праворуч; openings=[(u,y,w,h,kind,opts)]"""
    a = vec(p0[0], 0, p0[1]); b = vec(p1[0], 0, p1[1])
    L = np.linalg.norm(b - a); d = (b - a) / L
    n = vec(-d[2], 0, d[0])
    xs = {0.0, L}; ys = {y0, y0 + h}
    for u, y, w, hh, *_ in openings:
        xs |= {u - w/2, u + w/2}; ys |= {y, y + hh}
    xs = sorted(xs); ys = sorted(ys)
    P = lambda u, y, o=0.0: a + d * u + vec(0, y, 0) + n * o
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cu, cy = (xs[i] + xs[i+1]) / 2, (ys[j] + ys[j+1]) / 2
            if any(abs(cu - o[0]) < o[2]/2 and o[1] < cy < o[1] + o[3] for o in openings): continue
            m.face(mat, P(xs[i], ys[j]), d * (xs[i+1] - xs[i]), vec(0, ys[j+1] - ys[j], 0), col, n, 1.15)
    ang = np.degrees(np.arctan2(n[0], n[2]))
    for op in openings:
        u, y, w, hh, kind = op[:5]; o = op[5] if len(op) > 5 else {}
        for q, uu, vv in ((P(u - w/2, y), d * w, -n * depth), (P(u - w/2, y + hh, -depth), d * w, n * depth),
                          (P(u - w/2, y, -depth), n * depth, vec(0, hh, 0)), (P(u + w/2, y), -n * depth, vec(0, hh, 0))):
            m.face(mat, q, uu, vv, col)
        c = P(u, y + hh/2)
        m.push(c, (0, ang, 0))
        trim = o.get("trim", TRIM_W)
        if kind == "win":
            m.box("glass", (0, 0, -depth + .02), (w, hh, .02), (.45, .62, .75, .75))
            m.box("matte", (0, 0, -depth - .01), (w, hh, .01), (.10, .13, .17))
            f = .07
            for sx in (-1, 1):
                m.box("paint", (sx * (w/2 - f/2), 0, -depth + .06), (f, hh, .06), trim, .012)
                m.box("paint", (0, sx * (hh/2 - f/2), -depth + .06), (w, f, .06), trim, .012)
            m.box("paint", (0, 0, -depth + .055), (.045, hh, .04), trim)
            m.box("paint", (0, hh * .16, -depth + .055), (w, .04, .04), trim)
            m.box("paint", (0, -hh/2 - .03, .02), (w + .16, .07, .18), trim, .015)          # підвіконня
            if o.get("casing", True):
                cc = o.get("casing_col", trim)
                for sx in (-1, 1):
                    m.box("paint", (sx * (w/2 + .05), 0, .02), (.10, hh + .06, .05), cc, .012)
                m.box("paint", (0, hh/2 + .09, .03), (w + .30, .13, .08), cc, .02)
            if o.get("shutters"):
                sc = o["shutters"]; sw = w * .46
                for sx in (-1, 1):
                    x = sx * (w/2 + .11 + sw/2)
                    m.box("paint", (x, 0, .035), (sw, hh, .05), sc, .012)
                    for k in range(int(hh / .13)):
                        m.box("paint", (x, -hh/2 + .09 + k * .13, .068), (sw - .08, .06, .02), tuple(v * .82 for v in sc), .006, (18, 0, 0))
        elif kind == "door":
            dc = o.get("col", BROWN)
            m.box("paint", (0, 0, -depth + .03), (w, hh, .07), dc, .012)
            for sy in (-.25, .22):
                m.box("paint", (0, sy * hh, -depth + .085), (w * .7, hh * .36, .03), tuple(v * .8 for v in dc), .012)
            m.box("chrome", (w * .34, -.02, -depth + .13), (.05, .16, .06), (.8, .72, .4), .015)
            for sx in (-1, 1):
                m.box("paint", (sx * (w/2 + .05), .02, .02), (.11, hh + .04, .06), trim, .015)
            m.box("paint", (0, hh/2 + .07, .03), (w + .24, .12, .09), trim, .02)
        elif kind == "gate":      # великі ворота
            gc = o.get("col", BROWN); gm = o.get("mat", "planks")
            for sx in (-1, 1):
                x = sx * w/4
                m.box(gm, (x, 0, -depth + .05), (w/2 - .04, hh, .08), gc, .01)
                for yy in (-hh/2 + .12, 0, hh/2 - .12):
                    m.box("paint", (x, yy, -depth + .115), (w/2 - .12, .14, .05), trim, .012)
                m.box("paint", (x, -hh/4, -depth + .115), (.12, np.hypot(w/2, hh/2) - .3, .04), trim, .01, (0, 0, sx * np.degrees(np.arctan2(w/2, hh/2))))
                m.box("paint", (x, hh/4, -depth + .115), (.12, np.hypot(w/2, hh/2) - .3, .04), trim, .01, (0, 0, -sx * np.degrees(np.arctan2(w/2, hh/2))))
        elif kind == "roller":
            gc = o.get("col", (.62, .64, .68))
            for k in range(int(hh / .22)):
                m.box("paint", (0, -hh/2 + .11 + k * .22, -depth + .06), (w - .02, .205, .07), gc, .03)
        m.pop()

def windows(L, count, y=0.9, w=1.0, h=1.15, opts=None, skip=()):
    return [((i + .5) * L / count, y, w, h, "win", dict(opts or {})) for i in range(count) if i not in skip]

def roof(m, w, d, y, rise, kind, mat, col, over=.45, wallmat="plaster", wallcol=WHITE, thick=.12):
    """дах над прямокутником w x d; гребінь вздовж X"""
    hw, hd = w/2 + over, d/2 + over
    drop = over * rise / (d/2)
    ye = y - drop
    yr = y + rise
    if kind == "flat":
        m.box("matte", (0, y + .12, 0), (w + .5, .24, d + .5), (.28, .28, .30), .03)
        for sz in (-1, 1):
            m.box("paint", (0, y + .34, sz * (d/2 + .2)), (w + .55, .2, .12), col, .025)
            m.box("paint", (sz * (w/2 + .2), y + .34, 0), (.12, .2, d + .3), col, .025)
        return
    rx = {"gable": hw, "hip": max(hw - hd * .95, .3), "half": hw - hd * .42}[kind]
    def slab(pts):
        pts = [vec(*p) for p in pts]
        n = unit(np.cross(pts[1] - pts[0], pts[2] - pts[0]))
        if n[1] < 0: n = -n
        for i in range(1, len(pts) - 1):
            m.tri(mat, [pts[0], pts[i], pts[i+1]], col, [n]*3)
            m.tri("planks", [p - vec(0, thick, 0) for p in (pts[0], pts[i], pts[i+1])], (.6, .5, .4), [-n]*3)
        for i in range(len(pts)):
            a, b = pts[i], pts[(i+1) % len(pts)]
            mid = (a + b)/2 - sum(pts)/len(pts)
            out = unit(vec(mid[0], 0, mid[2]))
            m.quad("paint", a, b, b - vec(0, thick, 0), a - vec(0, thick, 0), tuple(v*.55 for v in col), [out]*4)
    if kind == "half":
        t = .55; yh = ye + (yr - ye) * t; zh = hd * (1 - t)
        for sz in (-1, 1):
            slab([(-hw, ye, sz*hd), (hw, ye, sz*hd), (hw, yh, sz*zh), (rx, yr, 0), (-rx, yr, 0), (-hw, yh, sz*zh)])
        for sx in (-1, 1):
            slab([(sx*hw, yh, zh), (sx*hw, yh, -zh), (sx*rx, yr, 0)])
    else:
        for sz in (-1, 1):
            slab([(-hw, ye, sz*hd), (hw, ye, sz*hd), (rx, yr, 0), (-rx, yr, 0)])
        if kind == "hip":
            for sx in (-1, 1):
                slab([(sx*hw, ye, hd), (sx*hw, ye, -hd), (sx*rx, yr, 0)])
    if kind in ("gable", "half"):     # фронтони
        for sx in (-1, 1):
            x = sx * w/2
            top = yr - .1
            if kind == "gable":
                pts = [(x, y, d/2), (x, y, -d/2), (x, top, 0)]
                m.tri(wallmat, pts, wallcol, [(sx, 0, 0)]*3)
            else:
                t = .5; yh = y + rise*t; zh = d/2*(1-t)
                m.quad(wallmat, (x, y, d/2), (x, y, -d/2), (x, yh, -zh), (x, yh, zh), wallcol, [(sx, 0, 0)]*4)
            m.box("paint", (x + sx*.02, y + rise*.34, 0), (.08, .55, .6), TRIM_W, .02)
            m.box("glass", (x + sx*.07, y + rise*.34, 0), (.02, .42, .46), (.3, .42, .55, .9))
            m.box("paint", (x + sx*.085, y + rise*.34, 0), (.02, .42, .04), TRIM_W)
    # гребінь, ринви
    m.tube("paint", [(-rx - .05, yr + .02, 0), (rx + .05, yr + .02, 0)], .09 if mat != "thatch" else .2, tuple(v*.7 for v in col), 8)
    if mat != "thatch":
        for sz in (-1, 1):
            m.tube("paint", [(-hw, ye - .1, sz*(hd + .03)), (hw, ye - .1, sz*(hd + .03))], .055, (.55, .56, .58), 6)
        for sx in (-1, 1):
            m.tube("paint", [(sx*(w/2 + .05), ye - .1, d/2 + over), (sx*(w/2 + .06), ye - .35, d/2 + .09), (sx*(w/2 + .06), .15, d/2 + .09)], .045, (.55, .56, .58), 6)

def chimney(m, x, z, base, top, mat="brick"):
    m.box(mat, (x, (base + top)/2, z), (.55, top - base, .55), WHITE, .02)
    m.box("stone", (x, top + .06, z), (.72, .12, .72), STONE, .02)
    m.cyl("paint", (x, top + .28, z), .13, .34, (.2, .2, .22), 10)

def steps(m, x, z, w, h):
    n = max(1, int(round(h / .17)))
    for i in range(n):
        m.box("stone", (x, h*(n - i)/n/2, z + .3*i + .15), (w, h*(n - i)/n, .3), STONE, .02)

def porch(m, x, zf, w, depth, floor, hh, mat, col, post=BROWN, rail=True, roofcol=None):
    z = zf + depth/2
    m.box("planks", (x, floor - .06, z), (w, .12, depth), WOOD, .02)
    m.box("stone", (x, (floor - .12)/2, z), (w - .2, floor - .12, depth - .2), STONE, .02)
    posts = max(2, int(w / 1.8) + 1)
    for i in range(posts):
        px = x - w/2 + .1 + i*(w - .2)/(posts - 1)
        m.box("paint", (px, floor + hh/2, zf + depth - .1), (.13, hh, .13), post, .025)
        m.box("paint", (px, floor + hh - .25, zf + depth - .1), (.22, .08, .22), post, .02)
        for s in (-1, 1):
            m.box("paint", (px + s*.17, floor + hh - .18, zf + depth - .1), (.45, .07, .07), post, .01, (0, 0, s*-42))
    m.box("paint", (x, floor + hh, zf + depth - .1), (w, .14, .14), post, .02)
    # навіс
    y0 = floor + hh + .42
    m.quad(mat, (x - w/2 - .2, floor + hh + .06, zf + depth + .25), (x + w/2 + .2, floor + hh + .06, zf + depth + .25), (x + w/2 + .2, y0, zf), (x - w/2 - .2, y0, zf), col)
    m.quad("planks", (x - w/2 - .2, floor + hh, zf + depth + .25), (x + w/2 + .2, floor + hh, zf + depth + .25), (x + w/2 + .2, y0 - .06, zf), (x - w/2 - .2, y0 - .06, zf), (.6, .5, .4), [(0, -1, 0)]*4)
    m.box("paint", (x, floor + hh + .03, zf + depth + .25), (w + .4, .08, .05), post, .01)
    for s in (-1, 1):
        xx = x + s*(w/2 + .2)
        m.tri(mat, [(xx, floor + hh, zf), (xx, floor + hh, zf + depth + .25), (xx, y0, zf)], col, [(s, 0, 0)]*3)
    if rail:
        gap = 1.5
        segs = [(x - w/2 + .1, x - gap/2), (x + gap/2, x + w/2 - .1)]
        for a, b in segs:
            if b - a < .3: continue
            m.box("paint", ((a+b)/2, floor + .9, zf + depth - .1), (b - a, .08, .09), post, .015)
            m.box("paint", ((a+b)/2, floor + .22, zf + depth - .1), (b - a, .06, .06), post, .01)
            for k in range(int((b - a)/.2) + 1):
                m.box("paint", (a + k*.2, floor + .56, zf + depth - .1), (.055, .68, .055), TRIM_W, .012)
    steps(m, x, zf + depth, 1.4, floor)

def house(w=8.0, d=6.0, h=2.8, wallmat="plaster", wallcol=WHITE, roofkind="hip", roofmat="tiles", roofcol=RED_T,
          rise=2.2, trim=TRIM_W, shutters=None, casing=None, porch_w=0.0, veranda=False, door_col=BROWN,
          wing=None, floors=1, big=False, plinth=.45, chim=True, sideporch=False, dormer=False):
    m = Model()
    hw, hd = w/2, d/2
    base = plinth
    m.box("stone", (0, base/2, 0), (w + .14, base, d + .14), STONE, .04, bottom=False)
    wo = {"trim": trim, "shutters": shutters, "casing_col": casing or trim}
    ww, wh, wy = (1.7, 1.75, .55) if big else (1.0, 1.15, .85)
    total = h * floors
    front, back, left, right = [], [], [], []
    for f in range(floors):
        y = base + f*h
        n = max(2, int(w // (2.9 if big else 2.4)))
        if n % 2 == 0: n += 1
        for i in range(n):
            u = (i + .5)*w/n
            if f == 0 and i == n//2:
                front.append((u, base, 1.1, 2.15, "door", {"col": door_col, "trim": trim}))
            else:
                front.append((u, y + wy, ww if w/n > ww*1.9 or not shutters else ww*.8, wh, "win", dict(wo)))
            if i != n//2 or f:
                back.append((u, y + wy, ww*.9, wh, "win", {"trim": trim}))
        for i in range(max(1, int(d // 3))):
            u = (i + .5)*d/max(1, int(d // 3))
            left.append((u, y + wy, ww*.8, wh, "win", dict(wo)))
            right.append((u, y + wy, ww*.8, wh, "win", dict(wo)))
    wall(m, wallmat, wallcol, (-hw, hd), (hw, hd), total, front, base)
    wall(m, wallmat, wallcol, (hw, -hd), (-hw, -hd), total, back, base)
    wall(m, wallmat, wallcol, (-hw, -hd), (-hw, hd), total, left, base)
    wall(m, wallmat, wallcol, (hw, hd), (hw, -hd), total, right, base)
    for sx in (-1, 1):       # кутові деталі
        for sz in (-1, 1):
            if wallmat == "logs":
                for k in range(int(total/.3)):
                    m.cyl("bark", (sx*(hw + .06), base + .15 + k*.3, sz*(hd - .08)), .14, .34, (.8, .7, .6), 8, (90, 0, 0))
            elif wallmat != "plaster":
                m.box("paint", (sx*hw, base + total/2, sz*hd), (.16, total, .16), trim, .025)
    if floors > 1:
        m.box("paint", (0, base + h, 0), (w + .12, .14, d + .12), trim, .025)
    top = base + total
    m.box("paint", (0, top - .16, 0), (w + .08, .12, d + .08), trim, .02)
    roof(m, w, d, top, rise, roofkind, roofmat, roofcol, .5 if roofmat != "thatch" else .65, wallmat, wallcol, .12 if roofmat != "thatch" else .28)
    if chim and roofkind != "flat":
        chimney(m, w*.22, -d*.18, top, top + rise + .35)
    if dormer:
        m.push((-w*.18, top + rise*.30, hd*.55))
        m.box(wallmat, (0, .1, 0), (1.3, 1.0, 1.0), wallcol, .02)
        m.box("paint", (0, .1, .52), (.86, .72, .04), trim, .01)
        m.box("glass", (0, .1, .55), (.72, .58, .02), (.35, .5, .65, .9))
        m.box("paint", (0, .1, .57), (.05, .58, .02), trim)
        for s in (-1, 1):
            m.box(roofmat, (s*.4, .76, .02), (.95, .09, 1.25), roofcol, .01, (0, 0, -s*30))
        m.pop()
    if veranda:
        porch(m, 0, hd, w, 1.9, base, 2.35, roofmat if roofmat != "thatch" else "thatch", roofcol, door_col)
    elif porch_w:
        porch(m, 0, hd, porch_w, 1.6, base, 2.3, roofmat, roofcol, door_col, porch_w > 2.5)
    else:
        steps(m, 0, hd, 1.4, base)
        if roofmat != "thatch":
            m.box(roofmat, (0, base + 2.45, hd + .42), (1.8, .09, .9), roofcol, .02, (12, 0, 0))
    if wing:            # прибудова з гаражем
        ww2, dd2 = wing
        x0, x1 = hw, hw + ww2
        zf = hd - .2; zb = zf - dd2
        wall(m, wallmat, wallcol, (x0, zf), (x1, zf), 2.7, [((x1 - x0)/2, 0.02, ww2 - .8, 2.25, "roller", {"col": (.30, .32, .35)})], 0)
        wall(m, wallmat, wallcol, (x1, zf), (x1, zb), 2.7, [(dd2/2, 1.0, 1.0, .9, "win", {"trim": trim})], 0)
        wall(m, wallmat, wallcol, (x1, zb), (x0, zb), 2.7, [], 0)
        m.push(((x0 + x1)/2, 0, (zf + zb)/2))
        roof(m, ww2, dd2, 2.7, .1, "flat", "metal", trim)
        m.pop()
        m.col.append([(x0 + x1)/2, 1.4, (zf + zb)/2, ww2, 2.8, dd2])
    m.col.append([0, (top + rise*.5)/2, 0, w, top + rise*.5, d + (0 if not (veranda or porch_w) else 0)])
    return m

HOUSES = {
    # українські хати
    "khata_1": dict(w=7.6, d=5.4, h=2.5, roofmat="thatch", roofcol=STRAW, rise=2.7, trim=BLUE, shutters=BLUE, door_col=BLUE, plinth=.3),
    "khata_2": dict(w=8.6, d=5.6, h=2.6, wallcol=(1,.99,.95), roofkind="half", roofmat="thatch", roofcol=(.92,.86,.74), rise=2.6, trim=GREEN, shutters=GREEN, door_col=GREEN, plinth=.3, porch_w=2.2),
    "khata_3": dict(w=8.0, d=5.8, h=2.7, wallcol=SKY, roofkind="hip", roofmat="tiles", roofcol=BROWN_T, trim=TRIM_W, shutters=(.16,.34,.62), porch_w=2.4),
    "khata_4": dict(w=9.2, d=6.0, h=2.7, wallcol=CREAM, roofkind="gable", roofmat="metal", roofcol=GREEN_T, shutters=BROWN, veranda=True),
    # старі будинки
    "old_1": dict(w=7.0, d=5.4, h=2.5, wallmat="logs", wallcol=(.92,.82,.72), roofkind="gable", roofmat="metal", roofcol=(.55,.38,.30), trim=(.62,.74,.82), shutters=(.30,.46,.58), rise=2.0),
    "old_2": dict(w=7.8, d=5.2, h=2.5, wallmat="planks", wallcol=OLDWOOD, roofkind="half", roofmat="tiles", roofcol=(.46,.40,.36), trim=(.75,.72,.66), rise=2.3),
    "old_3": dict(w=6.6, d=5.0, h=2.4, wallmat="plaster", wallcol=(.80,.74,.64), roofkind="hip", roofmat="thatch", roofcol=(.70,.66,.58), trim=BROWN, rise=2.3, chim=True),
    # цегляні
    "brick_1": dict(w=9.0, d=7.0, h=2.9, wallmat="brick", wallcol=WHITE, roofkind="hip", roofmat="metal", roofcol=(.62,.22,.18), porch_w=3.0),
    "brick_2": dict(w=8.4, d=6.6, h=2.9, wallmat="brick", wallcol=(1,.92,.80), roofkind="gable", roofmat="tiles", roofcol=GRAY_T, dormer=True, rise=2.6),
    "brick_3": dict(w=10.0, d=7.0, h=2.8, wallmat="brick", wallcol=(.90,.82,.80), roofkind="gable", roofmat="metal", roofcol=BLUE_T, veranda=True, rise=2.4),
    "brick_4": dict(w=8.0, d=7.0, h=2.7, floors=2, wallmat="brick", wallcol=(1,.96,.92), roofkind="hip", roofmat="tiles", roofcol=RED_T, porch_w=2.6, rise=2.2),
    # сучасні
    "modern_1": dict(w=8.0, d=7.0, h=2.9, floors=2, wallcol=(.96,.96,.95), roofkind="flat", roofcol=(.18,.19,.21), trim=(.16,.17,.19), big=True, door_col=(.55,.36,.2), wing=(4.0,5.5), plinth=.25),
    "modern_2": dict(w=10.0, d=7.6, h=3.0, wallcol=(.86,.84,.80), roofkind="hip", roofmat="tiles", roofcol=(.24,.25,.28), rise=1.8, trim=(.20,.16,.13), big=True, wing=(3.8,5.6), plinth=.3),
    "modern_3": dict(w=9.0, d=7.0, h=2.9, floors=2, wallmat="planks", wallcol=(.90,.68,.48), roofkind="gable", roofmat="metal", roofcol=(.20,.21,.23), trim=(.14,.14,.15), big=True, rise=1.9, chim=False, plinth=.25, porch_w=3.2),
    "modern_4": dict(w=11.0, d=8.0, h=2.9, wallcol=(.98,.93,.84), roofkind="hip", roofmat="tiles", roofcol=(.66,.30,.20), rise=2.4, trim=TRIM_W, big=True, porch_w=4.0, dormer=True),
    # з верандами
    "veranda_1": dict(w=9.0, d=6.0, h=2.8, wallmat="planks", wallcol=(.78,.90,.84), roofkind="gable", roofmat="tiles", roofcol=BROWN_T, veranda=True, shutters=(.20,.36,.30)),
    "veranda_2": dict(w=8.4, d=6.4, h=2.8, wallcol=PEACH, roofkind="half", roofmat="metal", roofcol=(.42,.26,.22), veranda=True, casing=TRIM_W),
    "veranda_3": dict(w=9.6, d=6.2, h=2.9, wallcol=MINT, roofkind="hip", roofmat="tiles", roofcol=(.70,.28,.22), veranda=True, dormer=True),
}

# ---------- господарські та громадські споруди ----------
def plain_box(m, w, d, h, mat, col, front=(), back=(), left=(), right=(), y0=0.0):
    hw, hd = w/2, d/2
    wall(m, mat, col, (-hw, hd), (hw, hd), h, list(front), y0)
    wall(m, mat, col, (hw, -hd), (-hw, -hd), h, list(back), y0)
    wall(m, mat, col, (-hw, -hd), (-hw, hd), h, list(left), y0)
    wall(m, mat, col, (hw, hd), (hw, -hd), h, list(right), y0)

def barn(w=10, d=13, h=3.6, col=(.78,.28,.20), roofcol=(.55,.57,.60), trim=TRIM_W):
    m = Model()
    g = {"col": col, "trim": trim}
    plain_box(m, w, d, h, "planks", col, [(w/2, .02, 4.0, 3.3, "gate", g)], [(w/2, .02, 3.0, 2.8, "gate", g)],
              windows(d, 4, 1.4, .8, .8, {"trim": trim}), windows(d, 4, 1.4, .8, .8, {"trim": trim}))
    # ламаний дах (гребінь уздовж Z)
    hw, hd, o = w/2, d/2 + .5, .45
    pr = [(-hw - o, h - .25), (-hw*.68, h + 2.1), (0, h + 3.1), (hw*.68, h + 2.1), (hw + o, h - .25)]
    for i in range(4):
        (x0, y0), (x1, y1) = pr[i], pr[i+1]
        n = unit(vec(y0 - y1, x1 - x0, 0))
        m.quad("metal", (x0, y0, hd), (x1, y1, hd), (x1, y1, -hd), (x0, y0, -hd), roofcol, [n]*4)
        m.quad("planks", (x0, y0 - .1, hd), (x1, y1 - .1, hd), (x1, y1 - .1, -hd), (x0, y0 - .1, -hd), (.6, .5, .4), [-n]*4)
        for z in (-hd, hd):
            m.tube("paint", [(x0, y0, z), (x1, y1, z)], .09, trim, 6)
    for z, s in ((d/2, 1), (-d/2, -1)):
        pts = [(-hw, h), (-hw*.68, h + 2.0), (0, h + 3.0), (hw*.68, h + 2.0), (hw, h)]
        for i in range(1, 4):
            m.tri("planks", [(pts[0][0], pts[0][1], z), (pts[i][0], pts[i][1], z), (pts[i+1][0], pts[i+1][1], z)], col, [(0, 0, s)]*3)
        m.box("paint", (0, h + 1.2, z + s*.04), (1.5, 1.3, .08), trim, .02)
        m.box("planks", (0, h + 1.2, z + s*.09), (1.25, 1.05, .05), (.45, .2, .15), .01)
        for a in (45, -45):
            m.box("paint", (0, h + 1.2, z + s*.13), (.09, 1.55, .03), trim, .01, (0, 0, a))
    for x in (-hw, hw):
        for z in (-d/2, d/2):
            m.box("paint", (x, h/2, z), (.22, h, .22), trim, .03)
    m.tube("paint", [(0, h + 3.12, -hd), (0, h + 3.12, hd)], .12, (.4, .42, .45), 8)
    m.col.append([0, (h + 2)/2, 0, w, h + 2, d])
    return m

def shed(w=5, d=3.6, col=OLDWOOD, roofcol=(.50,.40,.34), openfront=False):
    m = Model()
    if openfront:
        plain_box_sides = [((w/2, -d/2), (-w/2, -d/2)), ((-w/2, -d/2), (-w/2, d/2)), ((w/2, d/2), (w/2, -d/2))]
        for a, b in plain_box_sides:
            wall(m, "planks", col, a, b, 2.3, [])
        for x in (-w/2 + .1, 0, w/2 - .1):
            m.box("planks", (x, 1.25, d/2 - .1), (.18, 2.5, .18), col, .02)
        for i in range(14):    # дрова
            for j in range(5 - (i % 3)):
                m.cyl("bark", (-w/2 + .5 + i*.3, .16 + j*.27, -d/2 + .6), .14, .8, (1, .9, .75), 7, (90, 0, 0))
    else:
        plain_box(m, w, d, 2.3, "planks", col, [(w*.3, .02, 1.1, 1.95, "door", {"col": (.42,.30,.2), "trim": col})],
                  right=[(d/2, 1.1, .7, .6, "win", {})])
    y0, y1 = 2.85, 2.3
    m.quad("metal", (-w/2 - .3, y1, -d/2 - .3), (w/2 + .3, y1, -d/2 - .3), (w/2 + .3, y0 + .05, d/2 + .5), (-w/2 - .3, y0 + .05, d/2 + .5), roofcol, [unit(vec(0, d, -.6))]*4)
    m.quad("planks", (-w/2 - .3, y1 - .08, -d/2 - .3), (w/2 + .3, y1 - .08, -d/2 - .3), (w/2 + .3, y0 - .03, d/2 + .5), (-w/2 - .3, y0 - .03, d/2 + .5), (.6, .5, .4), [(0, -1, 0)]*4)
    for s in (-1, 1):
        x = s*w/2
        m.tri("planks", [(x, 2.3, -d/2), (x, 2.3, d/2), (x, 2.8, d/2)], col, [(s, 0, 0)]*3)
    m.face("planks", (-w/2, 2.3, d/2), (w, 0, 0), (0, .5, 0), col, (0, 0, 1))
    m.col.append([0, 1.3, -d*.25 if openfront else 0, w, 2.6, d*.5 if openfront else d])
    return m

def garage(w=4.4, d=6.0, mat="brick", col=WHITE, roofcol=(.34,.36,.40)):
    m = Model()
    plain_box(m, w, d, 2.7, mat, col, [(w/2, .02, w - 1.1, 2.25, "roller", {})], right=[(d/2, 1.2, .9, .7, "win", {})])
    roof(m, w, d, 2.7, .9, "gable", "metal", roofcol, .3, mat, col)
    m.col.append([0, 1.6, 0, w, 3.2, d])
    return m

def warehouse(w=14, d=22, col=(.70,.74,.78), accent=(.24,.40,.62)):
    m = Model()
    hw, hd, h = w/2, d/2, 3.6
    plain_box(m, w, d, h, "metal", col, [(w/2, .02, 5.0, 3.4, "roller", {"col": accent}), (w - 1.7, .02, 1.1, 2.2, "door", {"col": accent})],
              left=windows(d, 6, 2.2, 1.2, .7), right=windows(d, 6, 2.2, 1.2, .7))
    m.box("stone", (0, .2, 0), (w + .1, .4, d - .1), STONE, .02)
    seg = 14
    pr = [(np.cos(np.pi*i/seg)*(hw + .25), h + np.sin(np.pi*i/seg)*3.2) for i in range(seg + 1)]
    for i in range(seg):
        (x0, y0), (x1, y1) = pr[i], pr[i+1]
        n0 = unit(vec(x0/(hw*hw), (y0 - h)/10.2, 0)); n1 = unit(vec(x1/(hw*hw), (y1 - h)/10.2, 0))
        m.quad("metal", (x0, y0, hd + .3), (x1, y1, hd + .3), (x1, y1, -hd - .3), (x0, y0, -hd - .3), (.82, .84, .88), [n0, n1, n1, n0])
        for z, s in ((hd, 1), (-hd, -1)):
            m.tri("metal", [(0, h, z), (x0, y0, z), (x1, y1, z)], col, [(0, 0, s)]*3)
            m.tube("paint", [(x0, y0, z + s*.3), (x1, y1, z + s*.3)], .09, accent, 6)
    for k in range(5):
        z = -hd + k*d/4
        for s in (-1, 1):
            m.box("paint", (s*(hw + .05), h/2, z), (.2, h, .24), accent, .03)
    m.col.append([0, 3.2, 0, w, 6.4, d])
    return m

def cowshed(w=9, d=24):
    m = Model()
    col = (.97, .95, .90)
    sides = windows(d, 9, 1.0, 1.1, .8, {"trim": (.35,.25,.18)})
    plain_box(m, w, d, 2.9, "plaster", col, [(w/2, .02, 3.0, 2.5, "gate", {"col": (.6,.45,.3), "trim": BROWN})],
              [(w/2, .02, 3.0, 2.5, "gate", {"col": (.6,.45,.3), "trim": BROWN})], sides, sides)
    m.push((0, 0, 0), (0, 90, 0))
    roof(m, d, w, 2.9, 2.2, "gable", "tiles", (.62,.42,.36), .5, "planks", OLDWOOD)
    m.pop()
    for k in range(3):
        m.box("metal", (0, 5.2, -d/3 + k*d/3), (.7, .7, .7), (.6,.62,.66), .05)
        m.box("metal", (0, 5.65, -d/3 + k*d/3), (.95, .12, .95), (.45,.47,.5), .03)
    m.col.append([0, 2.5, 0, w, 5, d])
    return m

def silo(r=2.4, h=9.0, col=(.78,.80,.84)):
    m = Model()
    m.cyl("stone", (0, .2, 0), r + .35, .4, STONE, 24, bevel=.08)
    m.cyl("metal", (0, .4 + h/2, 0), r, h, col, 28)
    for k in range(int(h/1.0) + 1):
        m.lathe("paint", [(r, -.05), (r + .06, 0), (r, .05)], (.55,.57,.62), 28, (0, .45 + k*1.0, 0))
    m.lathe("metal", [(r + .12, 0), (r*.72, .85), (r*.3, 1.35), (.15, 1.5), (0, 1.5)], (.62,.66,.72), 28, (0, .4 + h, 0))
    for s in (-1, 1):
        m.tube("paint", [(s*.28, .4, r + .14), (s*.28, h + .9, r + .14)], .035, (.85,.7,.15), 6)
    for k in range(int(h/.35)):
        m.box("paint", (0, .7 + k*.35, r + .14), (.56, .035, .035), (.85,.7,.15))
    m.tube("paint", [(r + .2, .5, 0), (r + .9, 1.0, 0), (r + .2, h + .2, 0)], .12, (.6,.62,.66), 8)
    m.col.append([0, (h + 1)/2, 0, r*2, h + 1, r*2])
    return m

def granary():
    m = Model()
    for x in (-2.4, 0, 2.4):
        for z in (-1.7, 1.7):
            m.box("stone", (x, .3, z), (.5, .6, .5), STONE, .05)
    m.box("planks", (0, .7, 0), (5.8, .22, 4.2), WOOD, .03)
    m.push((0, .8, 0))
    plain_box(m, 5.4, 3.8, 2.4, "logs", (.9,.82,.7), [(2.7, .05, 1.2, 1.9, "door", {"col": BROWN})])
    roof(m, 5.4, 3.8, 2.4, 1.8, "gable", "thatch", STRAW, .6, "planks", WOOD, .24)
    m.pop()
    steps(m, 0, 1.95, 1.4, .75)
    m.col.append([0, 2.2, 0, 5.6, 4.4, 4.0])
    return m

def greenhouse(w=5, d=10):
    m = Model()
    m.box("brick", (0, .25, 0), (w, .5, d), WHITE, .03, bottom=False)
    seg = 8
    pr = [(np.cos(np.pi*i/seg)*w/2*.97, .5 + np.sin(np.pi*i/seg)*1.9) for i in range(seg + 1)]
    for k in range(int(d/1.25) + 1):
        z = -d/2 + k*1.25
        m.tube("paint", [(x, y, z) for x, y in pr], .04, TRIM_W, 5)
    for i in range(seg):
        (x0, y0), (x1, y1) = pr[i], pr[i+1]
        n = unit(vec(y0 - y1, x1 - x0, 0))
        if n[1] < 0: n = -n
        m.quad("glass", (x0, y0, d/2), (x1, y1, d/2), (x1, y1, -d/2), (x0, y0, -d/2), (.75,.9,.95,.28), [n]*4)
        for s in (-1, 1):
            m.tri("glass", [(0, .5, s*d/2), (x0, y0, s*d/2), (x1, y1, s*d/2)], (.75,.9,.95,.28), [(0,0,s)]*3)
    for x in (-1.3, 1.3):
        m.box("matte", (x, .55, 0), (1.3, .15, d - .6), (.25,.17,.1), .03)
        for k in range(int(d/.6) - 1):
            m.box("matte", (x, .78, -d/2 + .7 + k*.6), (.4, .32, .35), (.22,.45,.14), .15)
    m.col.append([0, 1.2, 0, w, 2.4, d])
    return m

def well():
    m = Model()
    for k in range(5):
        for i in range(4):
            a = i*90
            m.push((0, .12 + k*.19 + (.09 if i % 2 else 0), 0), (0, a, 0))
            m.cyl("logs", (0, 0, .62), .11, 1.55, (.95,.85,.7), 8, (0, 0, 90))
            m.pop()
    for s in (-1, 1):
        m.box("planks", (s*.75, 1.3, 0), (.14, 2.6, .14), WOOD, .02)
    m.cyl("bark", (0, 1.75, 0), .13, 1.35, (.9,.8,.65), 10, (0, 0, 90))
    m.tube("chrome", [(.75, 1.75, 0), (.98, 1.75, 0), (.98, 1.45, 0), (1.12, 1.45, 0)], .025, (.5,.5,.52), 6)
    m.tube("matte", [(.1, 1.7, .13), (.1, 1.25, .13)], .012, (.5,.42,.3), 4)
    m.lathe("metal", [(0, 0), (.14, 0), (.19, .32), (.17, .32), (.13, .04), (0, .04)], (.7,.72,.76), 14, (.1, .95, .13))
    for s in (-1, 1):
        m.box("tiles", (0, 2.75, s*.42), (1.9, .07, 1.05), RED_T, .01, (s*32, 0, 0))
    m.col.append([0, .6, 0, 1.6, 1.2, 1.6])
    return m

def outhouse():
    m = Model()
    plain_box(m, 1.3, 1.3, 2.1, "planks", OLDWOOD, [(.65, .02, .8, 1.85, "door", {"col": (.45,.34,.25), "trim": OLDWOOD})])
    m.box("metal", (0, 2.2, 0), (1.6, .08, 1.7), (.5,.4,.35), .01, (-8, 0, 0))
    m.col.append([0, 1.1, 0, 1.3, 2.2, 1.3])
    return m

def church():
    m = Model()
    col = (.98,.97,.94)
    m.box("stone", (0, .3, 0), (8.4, .6, 13.4), STONE, .05)
    arch = lambda L, n: windows(L, n, 2.0, .9, 2.0, {"trim": GOLD, "casing": False})
    plain_box(m, 8, 13, 5.0, "plaster", col, [(4, .6, 2.0, 2.9, "door", {"col": BROWN, "trim": GOLD})], [], arch(13, 4), arch(13, 4), .6)
    m.push((0, 0, 0), (0, 90, 0))
    roof(m, 13, 8, 5.6, 2.6, "gable", "metal", (.25,.50,.40), .4, "plaster", col)
    m.pop()
    steps(m, 0, 6.6, 3.0, .6)
    def dome(x, y, z, r):
        m.cyl("plaster", (x, y + r*.55, z), r*.78, r*1.1, col, 16, bevel=.03)
        for i in range(8):
            a = i*np.pi/4
            m.box("matte", (x + np.cos(a)*r*.79, y + r*.55, z + np.sin(a)*r*.79), (.06 + r*.1, r*.6, .06 + r*.1), (.12,.15,.22), .02)
        m.lathe("paint", [(r*.9, 0), (r*.8, .05), (r*1.08, r*.55), (r, r*1.0), (r*.55, r*1.45), (r*.16, r*1.8), (.04, r*2.2), (0, r*2.2)], GOLD, 24, (x, y + r*1.1, z))
        t = y + r*3.3
        m.box("paint", (x, t + .45, z), (.07, .9, .07), GOLD, .015)
        m.box("paint", (x, t + .62, z), (.42, .07, .07), GOLD, .015)
    dome(0, 7.6, 0, 1.7)
    plain = 3.0
    m.box("plaster", (0, 6.3, 5.0), (3.2, 2.4, 3.0), col, .04)
    dome(0, 7.5, 5.0, .95)
    for x in (-2.6, 2.6):
        dome(x, 5.7, -4.6, .6)
    m.col.append([0, 4, 0, 8, 8, 13])
    return m

def shop():
    m = Model()
    col = (.96,.88,.70)
    big = {"trim": (.2,.3,.45), "casing": False}
    plain_box(m, 10, 6.5, 3.2, "plaster", col, [(2.2, .6, 2.6, 1.8, "win", big), (5.0, .12, 1.3, 2.4, "door", {"col": (.2,.35,.55)}), (7.8, .6, 2.6, 1.8, "win", big)],
              right=windows(6.5, 2))
    roof(m, 10, 6.5, 3.2, .1, "flat", "metal", (.2,.3,.45))
    for i in range(16):       # смугастий навіс
        m.box("paint", (-4.7 + i*.627, 2.9, 3.85), (.63, .06, 1.35), (.85,.2,.16) if i % 2 else TRIM_W, .01, (18, 0, 0))
    m.box("paint", (0, 3.75, 3.3), (5.0, .8, .12), (.18,.32,.55), .04)
    for i, ch in enumerate(range(8)):
        m.box("paint", (-1.75 + i*.5, 3.75, 3.38), (.28, .42 if i % 3 else .3, .04), (.98,.85,.3), .05)
    for x in (-3.6, -2.8):
        m.box("planks", (x, .28, 3.9), (.7, .55, .55), WOOD, .03)
    m.col.append([0, 1.8, 0, 10, 3.6, 6.5])
    return m

def busstop():
    m = Model()
    m.box("stone", (0, .06, 0), (4.2, .12, 2.0), STONE, .02)
    for x in (-1.9, 1.9):
        for z in (-.8, .7):
            m.box("paint", (x, 1.25, z), (.1, 2.3, .1), (.2,.4,.65), .02)
    m.box("metal", (0, 2.48, .05), (4.4, .12, 2.1), (.3,.55,.8), .03, (-5, 0, 0))
    m.box("paint", (0, 1.35, -.82), (3.8, 1.7, .06), (.95,.82,.25), .01)
    for k in range(3):
        m.box("planks", (0, .55, -.62 + k*.17), (3.2, .06, .14), WOOD, .01)
    m.col.append([0, 1.2, -.8, 4, 2.4, .3])
    return m

def watertower():
    m = Model()
    for x in (-1, 1):
        for z in (-1, 1):
            m.tube("paint", [(x*1.7, 0, z*1.7), (x*1.0, 8.5, z*1.0)], .13, (.45,.47,.52), 8)
    for y in (2.8, 5.6):
        k = 1.7 - y*.082
        P = [(-k, y, -k), (k, y, -k), (k, y, k), (-k, y, k), (-k, y, -k)]
        m.tube("paint", P, .07, (.45,.47,.52), 6)
        for i in range(4):
            a, b = P[i], P[i+1]
            m.tube("paint", [a, (b[0]*.93, y + 2.6, b[2]*.93)], .035, (.45,.47,.52), 4)
    m.cyl("metal", (0, 10.2, 0), 2.1, 3.2, (.55,.66,.80), 24, bevel=.25)
    m.lathe("metal", [(2.3, 0), (1.2, .7), (0, 1.0)], (.62,.34,.28), 24, (0, 11.8, 0))
    m.col.append([0, 4, 0, 3, 8, 3])
    return m

def windmill():
    m = Model()
    m.lathe("planks", [(0, 0), (3.0, 0), (2.0, 6.6), (0, 6.6)], (.72,.62,.50), 8, smooth=False)
    m.lathe("thatch", [(2.5, 0), (2.3, .5), (1.2, 2.0), (0, 2.5)], (.75,.68,.55), 8, (0, 6.5, 0), smooth=False)
    m.box("planks", (0, 1.1, 2.75), (1.2, 2.2, .3), (.45,.32,.22), .03, (-8, 0, 0))
    m.part("sails", (0, 6.6, 2.6))
    m.push((0, 6.6, 2.6))
    m.cyl("bark", (0, 0, -.3), .22, 1.3, (.9,.8,.65), 10, (90, 0, 0))
    for i in range(4):
        m.push((0, 0, .3 + i*.03), (0, 0, i*90 + 45))
        m.box("planks", (0, 2.4, 0), (.14, 4.8, .1), WOOD, .02)
        for k in range(9):
            m.box("planks", (.55, 1.1 + k*.42, 0), (1.0, .07, .04), OLDWOOD)
        for x in (.1, 1.0):
            m.box("planks", (x, 2.8, .02), (.06, 3.5, .03), OLDWOOD)
        m.pop()
    m.pop()
    m.col.append([0, 4, 0, 4.4, 8, 4.4])
    return m

# ---------- паркани, дрібниці ----------
def fence(kind):
    """секція довжиною 2.4 м уздовж X"""
    m = Model()
    L = 2.4
    if kind == "picket":
        for y in (.35, .85):
            m.box("planks", (0, y, -.04), (L, .09, .05), WOOD)
        for i in range(12):
            m.box("paint", (-L/2 + .1 + i*.2, .58, 0), (.11, 1.1, .03), (.86,.88,.90), .012)
        m.box("planks", (-L/2, .65, -.07), (.13, 1.3, .13), OLDWOOD, .02)
    elif kind == "wattle":       # тин
        n = 7
        for i in range(n):
            x = -L/2 + i*L/n + .1
            m.tube("bark", [(x, 0, 0), (x + .02, 1.25, .01)], .045, (.95,.82,.66), 5)
        for k in range(9):
            y = .18 + k*.11
            pts = [(-L/2 + j*L/14, y + .02*np.sin(j*1.7), .075*(-1)**(j//2 + k)) for j in range(15)]
            m.tube("bark", pts, .034, (1,.84,.62) if k % 2 else (.86,.72,.55), 4, False)
    elif kind == "metal":
        m.box("metal", (0, .85, 0), (L - .08, 1.6, .04), (.45,.26,.20))
        m.box("brick", (-L/2, .95, 0), (.34, 1.9, .34), WHITE, .02)
        m.box("stone", (-L/2, 1.94, 0), (.44, .09, .44), STONE, .02)
    elif kind == "rail":
        for y in (.45, .9):
            m.box("planks", (0, y, 0), (L, .13, .06), OLDWOOD, .015)
        m.box("planks", (-L/2, .6, -.06), (.14, 1.2, .14), OLDWOOD, .025)
    else:
        for y in (.3, 1.0):
            m.box("paint", (0, y, 0), (L, .06, .05), (.14,.15,.17), .01)
        for i in range(16):
            m.box("paint", (-L/2 + .08 + i*.15, .68, 0), (.035, 1.2, .035), (.14,.15,.17), .006)
        m.box("stone", (-L/2, .7, 0), (.32, 1.4, .32), STONE, .04)
    m.col.append([0, .7, 0, L, 1.4, .2])
    return m

def gate(col=(.22,.45,.33)):
    m = Model()
    for x in (-1.9, 1.9):
        m.box("brick", (x, 1.0, 0), (.42, 2.0, .42), WHITE, .03)
        m.lathe("stone", [(.36, 0), (.0, .3)], STONE, 4, (x, 2.0, 0), (0, 45, 0), smooth=False)
    for s in (-1, 1):       # відчинені стулки
        m.push((s*1.68, 0, 0), (0, s*78, 0))
        m.box("metal", (-s*.82, .9, 0), (1.62, 1.55, .06), col, .015)
        for y in (.25, 1.55):
            m.box("paint", (-s*.82, y, .05), (1.62, .09, .05), (.9,.9,.86), .012)
        m.lathe("paint", [(0, -.025), (.2, -.02), (.2, .02), (0, .025)], (.9,.9,.86), 12, (-s*.82, .95, .05), (90, 0, 0))
        m.pop()
    return m

def hay_round():
    m = Model()
    m.cyl("thatch", (0, .65, 0), .65, 1.25, (1,.93,.72), 18, (0, 0, 90), bevel=.14)
    for x in (-.3, .3):
        m.lathe("matte", [(.652, -.02), (.665, 0), (.652, .02)], (.55,.42,.2), 18, (x, .65, 0), (0, 0, 90))
    return m

def haystack():
    m = Model()
    m.lathe("thatch", [(0, 0), (1.7, 0), (2.0, 1.0), (1.6, 2.2), (.8, 3.1), (.1, 3.6), (0, 3.6)], (1,.90,.66), 16)
    m.tube("bark", [(0, 3.3, 0), (.05, 4.2, 0)], .06, (.9,.8,.65), 6)
    m.col.append([0, 1.5, 0, 3.4, 3.0, 3.4])
    return m

def props():
    out = {}
    m = Model()
    m.lathe("planks", [(0, 0), (.3, 0), (.38, .4), (.3, .8), (0, .8)], WOOD, 14)
    for y in (.15, .65):
        m.lathe("chrome", [(.34, -.03), (.36, 0), (.34, .03)], (.3,.3,.32), 14, (0, y, 0))
    out["barrel"] = m
    m = Model()
    m.box("planks", (0, .45, 0), (1.6, .07, .45), WOOD, .015)
    m.box("planks", (0, .8, -.22), (1.6, .28, .06), WOOD, .015, (-8, 0, 0))
    for x in (-.65, .65):
        m.box("paint", (x, .22, 0), (.1, .44, .42), (.16,.17,.2), .02)
        m.box("paint", (x, .65, -.22), (.08, .45, .06), (.16,.17,.2), .012)
    out["bench"] = m
    m = Model()
    m.cyl("bark", (0, 3.8, 0), .16, 7.6, (.75,.66,.55), 8, top=.11)
    m.box("planks", (0, 7.2, 0), (1.4, .1, .1), OLDWOOD, .015)
    for x in (-.55, -.2, .2, .55):
        m.cyl("paint", (x, 7.33, 0), .045, .14, (.3,.5,.45), 8)
    out["pole"] = m
    m = Model()
    m.cyl("chrome", (0, 2.4, 0), .07, 4.8, (.55,.57,.6), 8)
    m.tube("chrome", [(0, 4.75, 0), (0, 5.1, .3), (0, 5.12, .9)], .05, (.55,.57,.6), 6)
    m.box("paint", (0, 5.08, 1.02), (.26, .14, .45), (.3,.32,.36), .05)
    m.box("lamp", (0, 4.99, 1.04), (.18, .04, .32), (1,.95,.75), .01)
    out["lamp"] = m
    # дорожні знаки
    def post(m): m.cyl("chrome", (0, 1.1, 0), .045, 2.2, (.7,.72,.75), 8)
    m = Model(); post(m)
    m.cyl("paint", (0, 2.35, .05), .42, .05, (.82,.1,.1), 24, (90, 0, 0))
    m.cyl("paint", (0, 2.35, .08), .32, .03, (.97,.97,.95), 24, (90, 0, 0))
    for x, w in ((-.11, .09), (.1, .17)):
        m.box("matte", (x, 2.35, .105), (w, .25, .01), (.08,.08,.09), .03)
    out["sign_limit"] = m
    m = Model(); post(m)
    for r, c, z in ((.52, (.82,.1,.1), .05), (.38, (.97,.97,.95), .08)):
        for i in range(3):
            pass
        m.extrude("paint", [(-r*.87, 2.25 - r*.5), (r*.87, 2.25 - r*.5), (0, 2.25 + r)], .03, c, (0, 0, z), (0, 90, 0))
    m.box("matte", (0, 2.3, .11), (.09, .3, .01), (.08,.08,.09), .02)
    m.box("matte", (0, 2.08, .11), (.09, .09, .01), (.08,.08,.09), .02)
    out["sign_warn"] = m
    m = Model(); post(m)
    m.box("paint", (0, 2.4, .05), (1.5, .55, .06), (.96,.96,.94), .03)
    m.box("paint", (0, 2.4, .085), (1.38, .43, .01), (.12,.28,.62), .02)
    for i in range(6):
        m.box("paint", (-.5 + i*.2, 2.4, .095), (.12, .2 if i % 2 else .26, .008), (.96,.96,.94), .03)
    out["sign_village"] = m
    m = Model(); post(m)
    m.box("paint", (0, 2.3, .05), (.66, .66, .05), (.12,.34,.72), .03)
    m.box("paint", (0, 2.3, .09), (.09, .42, .01), (.97,.97,.95))
    m.box("paint", (0, 2.3, .09), (.42, .09, .01), (.97,.97,.95))
    out["sign_cross"] = m
    return out

def all_buildings():
    out = {k: house(**v) for k, v in HOUSES.items()}
    out.update({
        "barn_red": barn(), "barn_brown": barn(11, 14, 3.8, (.55,.36,.24), (.60,.30,.24)), "barn_small": barn(8, 9, 3.0, (.70,.62,.50), (.38,.50,.42)),
        "shed_1": shed(), "shed_2": shed(4.2, 3.2, (.80,.62,.42), (.45,.48,.52)), "shed_open": shed(6, 3.8, OLDWOOD, (.55,.34,.28), True),
        "garage_1": garage(), "garage_2": garage(7.0, 6.4, "plaster", (.86,.88,.90), (.62,.26,.20)),
        "warehouse_1": warehouse(), "warehouse_2": warehouse(11, 17, (.86,.80,.66), (.55,.22,.18)),
        "cowshed": cowshed(), "silo_1": silo(), "silo_2": silo(1.8, 7.0, (.62,.74,.66)), "granary": granary(),
        "greenhouse": greenhouse(), "well": well(), "outhouse": outhouse(), "church": church(), "shop": shop(),
        "busstop": busstop(), "watertower": watertower(), "windmill": windmill(), "haystack": haystack(), "hay_round": hay_round(),
        "fence_picket": fence("picket"), "fence_wattle": fence("wattle"), "fence_metal": fence("metal"),
        "fence_rail": fence("rail"), "fence_iron": fence("iron"), "gate_green": gate(), "gate_brown": gate((.45,.25,.18)),
    })
    out.update(props())
    return out
