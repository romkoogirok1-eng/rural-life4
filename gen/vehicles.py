# Техніка та авто. Перед дивиться в -Z. Колеса — окремі частини wheel_* (f* — керовані)
import numpy as np
from meshkit import Model, vec, unit

BLACK=(.07,.07,.08); TYRE=(.085,.082,.08); STEEL=(.42,.44,.47); DGRAY=(.2,.21,.23); LGRAY=(.72,.73,.75)
GLASS=(.55,.74,.86,.38); WHITE=(.92,.92,.9); RED=(.78,.1,.07); GREEN=(.13,.45,.16); BLUE=(.1,.32,.68)
YELLOW=(.96,.72,.05); ORANGE=(.95,.42,.04); TEAL=(.05,.45,.48)

def shade(c, k): return tuple(min(1.0, v*k) for v in c[:3])

def wheel(m, name, x, y, z, r, w, rim, tread=True, seg=28, lugs=18):
    m.part(name, (x, y, z))
    m.push((x, y, z), (0, 0, 90))
    h = w/2
    ri = r*.60
    o = -1 if x > 0 else 1        # зовнішній бік (локальна вісь Y після повороту дивиться в -X)
    def face(mat, prof, side, col, n):
        # профіль іде від краю до центру; для другого боку віддзеркалюємо і міняємо порядок, щоб нормалі були назовні
        p = [(a, b*h) for a, b in prof]
        if side < 0: p = [(a, -b) for a, b in p[::-1]]
        m.lathe(mat, p, col, n)
    # шина з округлими боковинами
    m.lathe("rubber", [(ri, -h*.82), (r*.80, -h), (r*.89, -h*.92), (r*.925, -h*.6), (r*.925, h*.6), (r*.89, h*.92), (r*.80, h), (ri, h*.82)], TYRE, seg)
    # об'ємний диск: бортик, глибока чаша, маточина
    face("paint", [(ri, .82), (ri*.95, .98), (ri*.86, .86), (ri*.78, .34), (ri*.52, .26), (ri*.36, .52), (0, .52)], o, rim, seg)
    face("paint", [(ri, .82), (ri*.9, .86), (ri*.7, .5), (0, .5)], -o, shade(rim, .65), 14)
    m.cyl("paint", (0, o*h*.62, 0), ri*.25, h*.26, shade(rim, .55), 12, bevel=.012)
    m.cyl("chrome", (0, o*h*.84, 0), ri*.12, h*.22, (.62,.63,.66), 10, bevel=.012)
    for i in range(8):            # болти маточини
        a = i*np.pi/4
        m.cyl("chrome", (np.cos(a)*ri*.34, o*h*.58, np.sin(a)*ri*.34), ri*.052, h*.16, (.78,.79,.8), 6)
    for i in range(5):            # отвори в диску
        a = i*2*np.pi/5 + .3
        m.cyl("matte", (np.cos(a)*ri*.65, o*h*.33, np.sin(a)*ri*.65), ri*.11, h*.09, BLACK, 8)
    # вентиль: несиметрична деталь, по якій видно обертання
    m.box("chrome", (ri*.80, o*h*.72, 0), (ri*.07, h*.3, ri*.07), (.9,.9,.92))
    if tread:       # ґрунтозачепи "ялинкою"
        for i in range(lugs):
            for side in (-1, 1):
                a = 360*(i + (0 if side < 0 else .5))/lugs
                m.push((0, 0, 0), (0, a, 0))
                m.box("rubber", (r*.943, side*h*.45, 0), (r*.114, h*.98, r*.105), (.12,.117,.112), r*.016, (side*34, 0, 0))
                m.pop()
    else:           # дорожня шина: поздовжні ребра
        for side in (-.38, .38):
            m.lathe("rubber", [(r*.92, h*(side-.17)), (r, h*(side-.13)), (r, h*(side+.13)), (r*.92, h*(side+.17))], (.115,.112,.11), seg)
    m.pop()
    m.part("body")

def lamp(m, x, y, z, r=.09, back=False):
    s = 1 if back else -1
    m.cyl("chrome", (x, y, z), r*1.25, .07, (.8,.8,.82), 14, (90, 0, 0), bevel=.015)
    m.cyl("lamp" if not back else "paint", (x, y, z + s*.04), r, .03, (1,.97,.85) if not back else (.85,.05,.02), 14, (90, 0, 0))

def mirror(m, x, y, z):
    s = np.sign(x)
    m.tube("paint", [(x, y, z), (x + s*.32, y + .08, z - .12), (x + s*.34, y - .22, z - .12)], .018, BLACK, 6)
    m.box("paint", (x + s*.36, y - .1, z - .12), (.14, .3, .06), BLACK, .025)
    m.box("chrome", (x + s*.36, y - .1, z - .085), (.11, .26, .01), (.6,.7,.8))

def cab(m, cx, y0, z0, z1, w, h, col, roofcol, tint=GLASS, interior=True):
    """скляна кабіна: z0 — перед, z1 — зад"""
    zm = (z0 + z1)/2; L = z1 - z0; hw = w/2; top = y0 + h
    inset = .08
    corners = [(-1, z0, 1), (1, z0, 1), (-1, z1, 0), (1, z1, 0)]
    for sx, z, front in corners:
        zt = z + (inset if front else -inset*.4)
        m.tube("paint", [(sx*hw, y0, z), (sx*(hw - inset), top, zt)], .055, col, 8)
    for y, zi, wi in ((y0, 0, 0), (top, 1, 1)):
        a = z0 + inset*wi; b = z1 - inset*.4*wi; xx = hw - inset*wi
        m.tube("paint", [(-xx, y, a), (xx, y, a), (xx, y, b), (-xx, y, b), (-xx, y, a)], .05, col, 8)
    m.tube("paint", [(-hw, y0, zm), (-(hw - inset), top, zm)], .03, BLACK, 6)
    m.tube("paint", [(hw, y0, zm), (hw - inset, top, zm)], .03, BLACK, 6)
    hi = hw - inset
    m.quad("glass", (-hw, y0, z0), (hw, y0, z0), (hi, top, z0 + inset), (-hi, top, z0 + inset), tint, [unit(vec(0, inset, -h))]*4)
    m.quad("glass", (-hw, y0, z1), (hw, y0, z1), (hi, top, z1 - inset*.4), (-hi, top, z1 - inset*.4), tint, [(0, 0, 1)]*4)
    for s in (-1, 1):
        m.quad("glass", (s*hw, y0, z0), (s*hw, y0, z1), (s*hi, top, z1 - inset*.4), (s*hi, top, z0 + inset), tint, [(s, .08, 0)]*4)
    m.box("paint", (0, top + .09, zm + .02), (w + .08, .17, L + .12), roofcol, .075)
    m.box("paint", (0, top + .185, zm + .1), (w - .4, .05, L - .45), shade(roofcol, .9), .02)
    for x in (-hw + .25, hw - .25):
        lamp(m, x, top + .07, z0 - .07, .055)
        lamp(m, x, top + .07, z1 + .09, .045, True)
    if interior:
        m.box("matte", (0, y0 + .32, z1 - .45), (.5, .14, .45), DGRAY, .05)
        m.box("matte", (0, y0 + .66, z1 - .23), (.5, .6, .14), DGRAY, .06)
        m.box("matte", (0, y0 + .16, z1 - .45), (.3, .22, .3), BLACK, .02)
        m.box("paint", (0, y0 + .3, z0 + .28), (w*.6, .55, .22), shade(DGRAY, 1.1), .06)
        m.tube("paint", [(0, y0 + .45, z0 + .4), (0, y0 + .72, z0 + .55)], .03, BLACK, 6)
        ang = np.linspace(0, 2*np.pi, 17)
        m.tube("paint", [(np.cos(a)*.19, y0 + .74 + np.sin(a)*.12, z0 + .57 + np.sin(a)*.14) for a in ang], .022, BLACK, 6, False)

def arc_fender(m, x, cy, cz, r, w, col, a0=20, a1=160, n=9):
    pts = []
    for i in range(n + 1):
        a = np.radians(a0 + (a1 - a0)*i/n)
        pts.append((cz + np.cos(a)*r, cy + np.sin(a)*r))
    for i in range(n):
        a = np.radians(a0 + (a1 - a0)*i/n); b = np.radians(a0 + (a1 - a0)*(i+1)/n)
        na = (0, np.sin(a), np.cos(a)); nb = (0, np.sin(b), np.cos(b))
        for dr, sg in ((.05, 1), (0, -1)):
            P = lambda t, xx: (xx, cy + np.sin(t)*(r + dr), cz + np.cos(t)*(r + dr))
            m.quad("paint", P(a, x - w/2), P(a, x + w/2), P(b, x + w/2), P(b, x - w/2), col if sg > 0 else shade(col, .5),
                   [tuple(sg*v for v in na), tuple(sg*v for v in na), tuple(sg*v for v in nb), tuple(sg*v for v in nb)])
    for s in (-1, 1):
        m.tube("paint", [(x + s*w/2, p[1] + .02, p[0]) for p in pts], .035, col, 6)

def tractor(body=BLUE, rimc=WHITE, roofc=WHITE, style="classic", rr=.88, fr=.50, wb=2.3, hoodL=1.55, hoodW=.82, exhaust=True):
    m = Model()
    zr = .75; zf = zr - wb
    tw = rr*.52; track = 1.02 if rr > .7 else .8
    # рама, двигун, міст
    m.box("paint", (0, fr + .14, (zr + zf)/2), (.46, .36, wb + .2), DGRAY, .06)
    m.cyl("paint", (0, rr, zr), .17, track*2 - tw*.5, DGRAY, 12, (0, 0, 90), bevel=.03)
    m.cyl("paint", (0, fr, zf), .09, track*1.7, DGRAY, 10, (0, 0, 90))
    m.box("paint", (0, fr + .42, zf + .75), (.55, .42, .75), shade(STEEL, .7), .07)
    for k in range(4):
        m.box("paint", (0, fr + .42, zf + .48 + k*.18), (.62, .3, .05), STEEL, .015)
    # капот
    y0 = fr + .55; y1 = max(y0 + .62, rr + .55)
    zh0 = zf - .38; zh1 = zh0 + hoodL
    slope = .14 if style == "modern" else .04
    prof = [(zh0 + .04, y0), (zh0, y0 + .12), (zh0 + .02, y1 - slope - .12), (zh0 + .14, y1 - slope), (zh0 + hoodL*.55, y1 - slope*.35), (zh1, y1), (zh1, y0)]
    m.extrude("paint", prof, hoodW, body, bevel=.07)
    # решітка
    gy = (y0 + y1 - slope)/2
    m.box("paint", (0, gy, zh0 - .005), (hoodW*.74, (y1 - y0)*.66, .04), BLACK, .012)
    for k in range(7):
        m.box("chrome", (0, gy - (y1 - y0)*.27 + k*(y1 - y0)*.09, zh0 - .03), (hoodW*.68, .018, .02), (.55,.57,.6))
    for x in (-hoodW*.29, hoodW*.29):
        lamp(m, x, y1 - slope - .14, zh0 - .01, .075)
    for s in (-1, 1):
        for k in range(5):
            m.box("paint", (s*hoodW/2, y0 + .24, zh0 + .35 + k*.13), (.03, .26, .05), BLACK, .008)
        m.box("paint", (s*(hoodW/2 + .004), y1 - .22, zh0 + hoodL*.55), (.012, .07, hoodL*.8), WHITE if body != WHITE else RED)
    m.box("paint", (0, y0 - .14, zh0 - .12), (hoodW + .1, .26, .2), DGRAY, .06)      # вантажі
    for k in range(5):
        m.box("paint", (-.3 + k*.15, y0 - .14, zh0 - .26), (.11, .34, .12), BLACK, .035)
    # кабіна / платформа
    deck = rr + .22
    zc0 = zh1 + .02; zc1 = zr + .62
    cw = 1.42 if rr > .7 else 1.15
    m.box("paint", (0, deck - .08, (zc0 + zc1)/2), (cw*.92, .12, zc1 - zc0 + .1), DGRAY, .03)
    m.box("paint", (0, deck + .16, zc0 + .04), (cw*.9, .4, .1), body, .03)
    if style != "open":
        cab(m, 0, deck + .34, zc0, zc1, cw, 1.42 if rr > .7 else 1.25, BLACK if style == "modern" else body, roofc)
        m.box("paint", (0, deck + .16, zc1 - .03), (cw, .42, .08), body, .03)
        for s in (-1, 1):
            m.box("paint", (s*cw/2, deck + .14, (zc0 + zc1)/2 + .05), (.05, .42, zc1 - zc0 - .2), body, .02)
            mirror(m, s*cw/2, deck + 1.5, zc0 + .1)
        topy = deck + .34 + (1.42 if rr > .7 else 1.25) + .2
        m.cyl("chrome", (cw*.3, topy + .08, zr + .2), .07, .06, (.7,.7,.72), 12)
        m.cyl("lamp", (cw*.3, topy + .17, zr + .2), .065, .12, (1,.55,.05), 12, bevel=.03)
    else:
        m.box("matte", (0, deck + .32, zr + .1), (.45, .12, .45), DGRAY, .05)
        m.box("matte", (0, deck + .62, zr + .34), (.45, .52, .12), DGRAY, .05)
        for s in (-1, 1):
            m.tube("paint", [(s*.45, deck, zr + .5), (s*.45, deck + 1.55, zr + .55), (s*.32, deck + 1.72, zr + .55), (0, deck + 1.72, zr + .55)], .045, BLACK, 8)
        m.tube("paint", [(0, deck, zc0 + .15), (0, deck + .55, zc0 + .35)], .035, BLACK, 6)
        ang = np.linspace(0, 2*np.pi, 17)
        m.tube("paint", [(np.cos(a)*.18, deck + .57 + np.sin(a)*.1, zc0 + .38 + np.sin(a)*.14) for a in ang], .022, BLACK, 6, False)
    # крила, сходи, бак
    for s in (-1, 1):
        arc_fender(m, s*(track - tw*.12), rr, zr, rr + .09, tw*.82, body, 8, 150)
        lamp(m, s*(track - .05), rr*2 + .02, zr + rr*.72, .055, True)
        for k in range(3):
            m.box("paint", (s*(cw/2 + .08), deck - .1 - k*.26, zc0 + .25), (.22, .045, .34), BLACK, .012)
        if style != "open":
            arc_fender(m, s*(track*.95), fr, zf, fr + .1, fr*.55, BLACK if style == "classic" else body, 35, 140, 6)
    m.cyl("paint", (-cw*.34, fr + .45, zc0 + .55), .25, .75, DGRAY, 14, (90, 0, 0), bevel=.07)
    if exhaust:
        ex = hoodW/2 - .06
        m.cyl("paint", (ex, y1 + .1, zh1 - .14), .1, .5, DGRAY, 12, bevel=.04)
        m.cyl("chrome", (ex, y1 + .7, zh1 - .14), .05, .8, (.35,.34,.33), 10)
        m.tube("chrome", [(ex, y1 + 1.08, zh1 - .14), (ex, y1 + 1.2, zh1 - .06)], .056, (.3,.3,.3), 10, False)
    # зчіпка
    for s in (-1, 1):
        m.tube("paint", [(s*.28, rr - .2, zr + .2), (s*.42, .55, zr + rr + .3)], .035, BLACK, 6)
    m.tube("paint", [(0, rr + .15, zr + .25), (0, .95, zr + rr + .25)], .03, STEEL, 6)
    m.box("paint", (0, .55, zr + rr + .1), (.2, .12, .5), DGRAY, .03)
    for s, n in ((-1, "l"), (1, "r")):
        wheel(m, "wheel_r" + n, s*track, rr, zr, rr, tw, rimc, lugs=18)
        wheel(m, "wheel_f" + n, s*track*.93, fr, zf, fr, fr*.62, rimc, lugs=14, seg=24)
    m.col.append([0, 1.2, -.2, track*2 + .4, 2.2, wb + 1.6])
    return m

def combine(body=RED, trim=WHITE, big=1.0, header=4.4):
    m = Model()
    R = .95*big; fr = .62*big
    W = 1.9*big
    prof = [(-.6, 1.25), (-.6, 2.55), (.1, 2.95), (2.6*big, 2.95), (3.1*big, 2.45), (3.2*big, 1.5), (2.4*big, 1.15), (.4, 1.1)]
    m.extrude("paint", prof, W, body, bevel=.12)
    for s in (-1, 1):
        m.box("paint", (s*(W/2 + .015), 2.35, 1.2*big), (.03, .16, 2.9*big), trim, .008)
        m.box("paint", (s*(W/2 + .02), 1.75, 2.0*big), (.04, .7, 1.1), shade(body, .72), .02)
        for k in range(7):
            m.box("paint", (s*(W/2 + .05), 1.75, 1.6*big + k*.14), (.02, .6, .05), BLACK, .006)
    # бункер зерна
    m.box("paint", (0, 3.08, 1.1*big), (W*.95, .3, 1.7*big), body, .08)
    m.box("thatch", (0, 3.22, 1.1*big), (W*.78, .08, 1.45*big), (1,.82,.45), .02)
    cab(m, 0, 1.95, -1.95, -.62, 1.5, 1.25, BLACK, trim)
    m.box("paint", (0, 1.82, -1.3), (1.62, .22, 1.45), body, .07)
    for s in (-1, 1):
        mirror(m, s*.76, 3.0, -1.8)
    for k in range(6):
        m.box("paint", (-1.05, .5 + k*.27, -1.0 - k*.02), (.42, .04, .2), BLACK, .01)
    m.tube("chrome", [(-1.28, .4, -1.15), (-1.28, 2.6, -1.2)], .025, STEEL, 6)
    # шнек вивантаження
    m.tube("paint", [(-W/2 + .1, 2.7, .7), (-W/2 - .25, 3.05, 1.0), (-W/2 - .35, 3.12, 3.6*big)], .14, trim, 10)
    m.tube("paint", [(-W/2 - .35, 3.12, 3.6*big), (-W/2 - .35, 2.85, 3.8*big)], .15, BLACK, 10)
    m.cyl("chrome", (W/2 - .25, 3.45, 2.3*big), .1, .75, (.3,.3,.3), 12)
    m.cyl("lamp", (.45, 3.5, -.9), .07, .12, (1,.55,.05), 10, bevel=.03)
    # похила камера та жатка
    m.box("paint", (0, 1.0, -1.55), (.9, .55, 1.6), shade(body, .8), .08, (22, 0, 0))
    hz = -2.75; hw = header/2
    m.box("paint", (0, .62, hz + .42), (header, .75, .1), body, .03)
    m.box("paint", (0, .24, hz), (header, .08, .85), STEEL, .025)
    for s in (-1, 1):
        m.extrude("paint", [(hz - .65, .2), (hz - .3, .75), (hz + .2, 1.05), (hz + .48, 1.02), (hz + .48, .2)], .09, body, (s*hw, 0, 0), bevel=.02)
    for i in range(int(header/.14)):
        m.tube("chrome", [(-hw + .1 + i*.14, .22, hz - .38), (-hw + .1 + i*.14, .2, hz - .56)], [.025, .004], (.75,.76,.78), 4)
    m.tube("paint", [(-hw + .1, .55, hz + .2), (hw - .1, .55, hz + .2)], .15, YELLOW, 12)
    for i in range(int(header/.22)):
        a = i*1.1
        m.box("paint", (-hw + .18 + i*.22, .55 + np.sin(a)*.18, hz + .2 + np.cos(a)*.18), (.16, .03, .12), STEEL, .008, (-np.degrees(a), 0, 0))
    # мотовило
    m.tube("paint", [(-hw, .98, hz - .25), (hw, .98, hz - .25)], .045, DGRAY, 8)
    for k in range(5):
        a = k*2*np.pi/5 + .3
        y = .98 + np.sin(a)*.36; z = hz - .25 + np.cos(a)*.36
        m.tube("paint", [(-hw + .12, y, z), (hw - .12, y, z)], .022, YELLOW, 6)
        for i in range(int(header/.22)):
            m.tube("chrome", [(-hw + .2 + i*.22, y, z), (-hw + .2 + i*.22, y - .2, z - .03)], .007, STEEL, 3, False)
        for x in (-hw + .12, 0, hw - .12):
            m.tube("paint", [(x, .98, hz - .25), (x, y, z)], .018, DGRAY, 4, False)
    for s in (-1, 1):
        m.tube("paint", [(s*(hw - .02), 1.02, hz + .4), (s*(hw - .02), .98, hz - .25)], .05, body, 6)
    m.cyl("paint", (0, R, 0), .2, 1.6, DGRAY, 12, (0, 0, 90))
    for s, n in ((-1, "l"), (1, "r")):
        wheel(m, "wheel_r" + n, s*(W/2 + .22), R, -.05, R, .55, trim, lugs=18)
        wheel(m, "wheel_f" + n, s*(W/2 + .02), fr, 2.55*big, fr, .34, trim, lugs=14, seg=22)
    lamp(m, -.7, 1.4, 3.22*big, .07, True); lamp(m, .7, 1.4, 3.22*big, .07, True)
    m.col.append([0, 1.6, .5, W + .9, 3.0, 5.2*big])
    return m

# ---------- причіпні знаряддя: точка зчіпки в (0, 0, 0), корпус тягнеться в +Z ----------
def drawbar(m, z=1.0, w=.7, col=DGRAY, y=.6):
    m.cyl("chrome", (0, y - .05, .02), .07, .16, STEEL, 10)
    for s in (-1, 1):
        m.tube("paint", [(0, y, .05), (s*w, y, z)], .06, col, 8)

def cultivator(w=3.2, rows=3, col=RED, roller=True):
    m = Model()
    drawbar(m, 1.0, .6, col)
    for r in range(rows):
        z = 1.1 + r*.55
        m.box("paint", (0, .68, z), (w, .11, .11), col, .025)
        for i in range(int(w/.42) - (r % 2)):
            x = -w/2 + .2 + i*.42 + (.21 if r % 2 else 0)
            m.tube("paint", [(x, .68, z), (x, .48, z + .12), (x, .26, z + .05), (x, .1, z - .12)], .028, DGRAY, 6)
            m.box("chrome", (x, .07, z - .15), (.14, .03, .2), STEEL, .01, (-18, 0, 0))
    ze = 1.1 + (rows - 1)*.55
    for x in (-w/2, -w/6, w/6, w/2):
        m.box("paint", (x, .68, (1.0 + ze)/2), (.1, .1, ze - .9), col, .025)
    if roller:
        for k in range(10):
            a = k*np.pi/5
            y = .28 + np.sin(a)*.24; z = ze + .55 + np.cos(a)*.24
            m.tube("chrome", [(-w/2 + .05, y, z), (w/2 - .05, y, z)], .016, STEEL, 5)
        for i in range(5):
            x = -w/2 + .05 + i*(w - .1)/4
            m.lathe("paint", [(0, -.02), (.26, -.02), (.26, .02), (0, .02)], DGRAY, 14, (x, .28, ze + .55), (0, 0, 90))
        for x in (-w/2, w/2):
            m.tube("paint", [(x, .68, ze), (x, .28, ze + .55)], .04, col, 6)
    for s, n in ((-1, "l"), (1, "r")):
        wheel(m, "wheel_" + n, s*(w/2 + .16), .34, 1.35, .34, .2, YELLOW, False, 20)
    m.col.append([0, .5, 1.8, w + .3, 1.0, 2.0])
    return m

def plough(n=4, col=BLUE):
    m = Model()
    drawbar(m, .8, .35, col)
    L = .72*n
    m.tube("paint", [(-.35, .95, .7), (.35 + n*.12, .95, .9 + L)], .1, col, 8)
    for i in range(n):
        t = (i + .4)/n
        x = -.3 + t*(.6 + n*.12); z = .8 + t*L
        m.tube("paint", [(x, .95, z), (x, .65, z - .02), (x + .05, .25, z - .12)], .05, col, 8)
        # полиця — вигнута поверхня
        prev = None
        for k in range(6):
            a = k/5
            zz = z - .4 + a*.75; xx = x + a*a*.45
            cur = ((xx, .04 + a*.08, zz), (xx + .03 + a*.18, .52 + a*.06, zz + .06))
            if prev:
                m.quad("chrome", prev[0], cur[0], cur[1], prev[1], (.55,.57,.62))
                m.quad("paint", (prev[0][0] - .02, prev[0][1], prev[0][2]), (cur[0][0] - .02, cur[0][1], cur[0][2]), (cur[1][0] - .02, cur[1][1], cur[1][2]), (prev[1][0] - .02, prev[1][1], prev[1][2]), col, [(-1, 0, 0)]*4)
            prev = cur
        m.lathe("chrome", [(0, -.01), (.2, -.012), (.2, .012), (0, .01)], (.5,.52,.56), 16, (x - .12, .22, z - .55), (0, 0, 90))
        m.tube("paint", [(x, .95, z - .3), (x - .12, .25, z - .55)], .025, DGRAY, 6)
    wheel(m, "wheel_r", .7 + n*.12, .38, .7 + L, .38, .24, YELLOW, False, 20)
    m.col.append([0, .5, .8 + L/2, 1.6 + n*.15, 1.0, L + .6])
    return m

def seeder(w=3.0, col=GREEN, hop=WHITE):
    m = Model()
    drawbar(m, 1.0, .5, col)
    m.box("paint", (0, .72, 1.1), (w, .12, .12), col, .03)
    m.box("paint", (0, .72, 1.75), (w, .12, .12), col, .03)
    for x in (-w/2, -w/4, 0, w/4, w/2):
        m.box("paint", (x, .72, 1.42), (.09, .09, .65), col, .02)
    m.extrude("paint", [(1.05, 1.05), (.92, 1.62), (1.0, 1.72), (1.85, 1.72), (1.92, 1.62), (1.78, 1.05)], w - .1, hop, bevel=.07)
    m.box("paint", (0, 1.75, 1.42), (w - .2, .08, .9), col, .03)
    for x in (-w/4, w/4):
        m.box("paint", (x, 1.82, 1.42), (w/2 - .35, .08, .6), shade(col, .8), .03)
    for i in range(int(w/.25)):
        x = -w/2 + .14 + i*.25
        m.tube("matte", [(x, 1.05, 1.4), (x, .7, 1.75), (x, .2, 2.02)], .024, BLACK, 5)
        m.lathe("chrome", [(0, -.008), (.17, -.01), (.17, .01), (0, .008)], (.6,.62,.66), 14, (x, .18, 2.05), (0, 8, 90))
        m.tube("paint", [(x, .72, 1.75), (x + .03, .2, 2.05)], .016, DGRAY, 4)
        if i % 2 == 0:
            m.lathe("rubber", [(.05, -.05), (.12, -.06), (.14, 0), (.12, .06), (.05, .05)], TYRE, 12, (x + .1, .14, 2.35), (0, 0, 90))
            m.tube("paint", [(x + .03, .3, 2.05), (x + .1, .14, 2.35)], .014, DGRAY, 4)
    for s, n in ((-1, "l"), (1, "r")):
        wheel(m, "wheel_" + n, s*(w/2 + .2), .48, 1.45, .48, .24, col, True, 22, 12)
        m.tube("chrome", [(s*w/2, .72, 1.1), (s*(w/2 + .35), 1.7, 1.0)], .025, STEEL, 6)
        m.lathe("chrome", [(0, -.008), (.14, -.008), (.14, .008), (0, .008)], STEEL, 12, (s*(w/2 + .35), 1.75, 1.0), (0, 0, 70*s))
    m.col.append([0, .9, 1.7, w + .6, 1.8, 1.8])
    return m

def trailer(L=3.8, w=2.2, col=GREEN, rim=RED, axles=1, side=.7, mat="paint", cargo=None, stakes=False):
    m = Model()
    z0 = 1.0; z1 = z0 + L; zm = (z0 + z1)/2
    drawbar(m, z0 + .2, w*.3, DGRAY, .75)
    for s in (-1, 1):
        m.box("paint", (s*w*.3, .78, zm), (.12, .18, L), DGRAY, .03)
    m.box("planks", (0, .95, zm), (w, .1, L), (.85,.72,.55), .02)
    if not stakes:
        for s in (-1, 1):
            m.box(mat, (s*(w/2 - .04), 1.0 + side/2, zm), (.08, side, L), col, .025)
            m.box("paint", (s*(w/2 - .03), 1.0 + side, zm), (.13, .08, L + .04), shade(col, .75), .025)
            for k in range(int(L/.75) + 1):
                z = z0 + .06 + k*(L - .12)/int(L/.75)
                m.box("paint", (s*(w/2 + .015), 1.0 + side/2, z), (.04, side, .09), shade(col, .75), .012)
        for z in (z0 + .04, z1 - .04):
            m.box(mat, (0, 1.0 + side/2, z), (w - .14, side, .08), col, .025)
    else:
        for s in (-1, 1):
            for k in range(5):
                m.box("paint", (s*(w/2 - .06), 1.55, z0 + .08 + k*(L - .16)/4), (.09, 1.1, .09), col, .02)
            for y in (1.35, 1.75, 2.05):
                m.box("paint", (s*(w/2 - .06), y, zm), (.05, .07, L), col, .012)
    if cargo == "grain":
        m.lathe("thatch", [(1.0, 0), (.7, .22), (0, .34)], (1,.82,.4), 4, (0, 1.0 + side - .12, zm), (0, 45, 0), False)
    if cargo == "bales":
        for i in range(int(L/1.3)):
            for s in (-1, 1):
                m.cyl("thatch", (s*w*.23, 1.55, z0 + .75 + i*1.3), .52, .95, (1,.92,.7), 16, (90, 0, 0), bevel=.12)
    for s in (-1, 1):
        lamp(m, s*(w/2 - .2), .8, z1 + .04, .055, True)
    r = .48
    zs = [zm + L*.12] if axles == 1 else [zm - .1, zm + .95]
    for a, z in enumerate(zs):
        m.tube("paint", [(-w/2, r, z), (w/2, r, z)], .07, DGRAY, 8)
        for s, n in ((-1, "l"), (1, "r")):
            wheel(m, "wheel_%d%s" % (a, n), s*(w/2 + .12), r, z, r, .3, rim, False, 24)
            arc_fender(m, s*(w/2 + .12), r, z, r + .06, .32, DGRAY, 30, 150, 6)
    m.tube("paint", [(0, .75, .55), (0, .1, .55)], .04, DGRAY, 6)
    m.col.append([0, 1.0, zm, w + .5, 2.0, L + .2])
    return m

def tank_trailer(col=WHITE, frame=BLUE, booms=False, r=.8, L=2.4):
    m = Model()
    drawbar(m, 1.1, .45, frame, .75)
    m.box("paint", (0, .72, 1.9), (1.2, .14, L), frame, .04)
    m.lathe("paint", [(0, -L/2), (r*.6, -L/2 + .04), (r*.95, -L/2 + .2), (r, -L/2 + .4), (r, L/2 - .4), (r*.95, L/2 - .2), (r*.6, L/2 - .04), (0, L/2)], col, 24, (0, .8 + r, 1.95), (90, 0, 0))
    for z in (1.4, 2.5):
        m.lathe("paint", [(r + .005, -.06), (r + .04, 0), (r + .005, .06)], frame, 24, (0, .8 + r, z), (90, 0, 0))
    m.cyl("paint", (0, .8 + r*2 + .04, 1.7), .2, .1, DGRAY, 14, bevel=.03)
    if booms:
        for s in (-1, 1):
            for y in (.85, 1.2):
                m.tube("paint", [(0, y, 3.3), (s*3.4, y, 3.3)], .03, frame, 6)
            for k in range(8):
                x = s*(.3 + k*.44)
                m.tube("paint", [(x, .85, 3.3), (x + s*.22, 1.2, 3.3)], .018, frame, 4)
                m.tube("chrome", [(x, .85, 3.3), (x, .62, 3.34)], .014, STEEL, 4)
        m.tube("paint", [(0, .72, 3.0), (0, 1.3, 3.3)], .06, frame, 8)
    else:
        m.tube("matte", [(.3, 1.0, 3.1), (.55, .7, 3.35), (.2, .55, 3.5)], .07, BLACK, 8)
        m.box("paint", (0, .55, 3.52), (.9, .1, .16), STEEL, .03)
    for s, n in ((-1, "l"), (1, "r")):
        wheel(m, "wheel_" + n, s*1.05, .58, 2.15, .58, .32, frame, True, 24, 14)
        m.tube("paint", [(s*.5, .72, 2.15), (s*1.0, .58, 2.15)], .06, DGRAY, 8)
    m.col.append([0, 1.3, 2.1, 2.5, 2.4, L + .8])
    return m

def baler(col=YELLOW):
    m = Model()
    drawbar(m, 1.0, .35, DGRAY, .7)
    prof = [(1.0, .75), (.95, 1.55), (1.45, 2.3), (2.2, 2.42), (2.9, 2.05), (3.1, 1.3), (2.75, .7), (1.6, .55)]
    m.extrude("paint", prof, 1.55, col, bevel=.14)
    for s in (-1, 1):
        m.cyl("paint", (s*.79, 1.45, 2.05), .6, .05, shade(col, .75), 20, (0, 0, 90), bevel=.012)
        m.cyl("paint", (s*.82, 1.45, 2.05), .14, .06, DGRAY, 12, (0, 0, 90))
    m.box("paint", (0, .42, 1.15), (1.6, .22, .5), DGRAY, .06)
    for i in range(16):
        m.tube("chrome", [(-.72 + i*.096, .42, .95), (-.72 + i*.096, .2, .85)], .008, STEEL, 3, False)
    for s, n in ((-1, "l"), (1, "r")):
        wheel(m, "wheel_" + n, s*1.02, .45, 2.0, .45, .36, RED, False, 22)
    m.col.append([0, 1.3, 2.0, 2.2, 2.4, 2.3])
    return m

def mower(col=ORANGE):
    m = Model()
    drawbar(m, .7, .3, col, .7)
    m.tube("paint", [(0, .7, .7), (0, .75, 1.3), (1.5, .72, 1.6)], .09, col, 8)
    m.extrude("paint", [(1.25, .28), (1.35, .55), (1.95, .55), (2.1, .28)], 2.7, col, (1.45, 0, 0), bevel=.06)
    for i in range(5):
        x = .35 + i*.55
        m.lathe("paint", [(0, 0), (.24, 0), (.2, .07), (0, .08)], DGRAY, 16, (x, .14, 1.68))
        for a in (0, 180):
            m.box("chrome", (x + np.cos(np.radians(a + i*35))*.27, .15, 1.68 + np.sin(np.radians(a + i*35))*.27), (.12, .012, .05), STEEL, 0, (0, -(a + i*35), 0))
    m.box("matte", (1.45, .34, 2.14), (2.7, .3, .04), BLACK, .01, (14, 0, 0))
    wheel(m, "wheel_l", -.55, .36, 1.1, .36, .22, WHITE, False, 18)
    m.col.append([1.0, .4, 1.6, 3.4, .8, 1.3])
    return m

def spreader(col=(.55,.25,.14)):
    m = trailer(3.4, 2.0, col, YELLOW, 1, .85)
    for i in range(3):
        x = -.6 + i*.6
        m.tube("paint", [(x, 1.0, 4.55), (x, 2.0, 4.55)], .08, DGRAY, 8)
        for k in range(6):
            a = k*1.9
            m.box("chrome", (x + np.cos(a)*.18, 1.1 + k*.16, 4.55 + np.sin(a)*.18), (.28, .03, .09), STEEL, .006, (0, -np.degrees(a), 0))
    m.lathe("matte", [(.95, 0), (.6, .3), (0, .45)], (.3,.2,.11), 4, (0, 1.65, 2.7), (0, 45, 0), False)
    return m

# ---------- автомобілі ----------
def car(kind, col):
    m = Model()
    r = .34; w = 1.72
    if kind == "sedan":
        low = [(-2.15, .42), (-2.18, .72), (-1.9, .9), (-.9, 1.0), (1.35, 1.04), (2.1, .98), (2.16, .55), (1.9, .34), (-1.9, .34)]
        top = [(-.95, .98), (-.35, 1.48), (.85, 1.5), (1.45, 1.03)]; wz = (-1.38, 1.35)
    elif kind == "hatch":
        low = [(-1.85, .42), (-1.88, .72), (-1.6, .92), (-.8, 1.0), (1.8, 1.05), (1.86, .5), (1.6, .34), (-1.6, .34)]
        top = [(-.85, .98), (-.25, 1.55), (1.4, 1.55), (1.82, 1.04)]; wz = (-1.18, 1.22)
    elif kind == "wagon":
        low = [(-2.1, .42), (-2.14, .74), (-1.85, .92), (-.95, 1.02), (2.15, 1.06), (2.18, .52), (1.9, .36), (-1.85, .36)]
        top = [(-1.0, 1.0), (-.4, 1.56), (1.9, 1.58), (2.14, 1.05)]; wz = (-1.35, 1.4)
    elif kind == "pickup":
        r = .42; w = 1.9
        low = [(-2.4, .55), (-2.42, .95), (-2.15, 1.15), (-1.15, 1.22), (.75, 1.22), (.78, .95), (2.35, .95), (2.4, .55), (-2.0, .48)]
        top = [(-1.2, 1.2), (-.7, 1.85), (.55, 1.87), (.72, 1.2)]; wz = (-1.55, 1.55)
    elif kind == "van":
        r = .38; w = 1.95
        low = [(-2.4, .5), (-2.42, .9), (-2.2, 1.15), (-1.55, 1.28), (2.4, 1.3), (2.42, .5), (-2.0, .42)]
        top = [(-1.65, 1.25), (-1.15, 2.2), (2.34, 2.24), (2.4, 1.28)]; wz = (-1.55, 1.5)
    m.extrude("paint", low, w, col, bevel=.11)
    # салон: стійки + скло + дах
    def W(y): return w/2 - .05 - max(0, y - top[0][1])*.22
    T = top
    for i in range(3):
        a, b = T[i], T[i+1]
        za, ya, zb, yb = a[0], a[1], b[0], b[1]
        wa, wb_ = W(ya), W(yb)
        if i != 1:
            n = unit(vec(0, abs(zb - za), -(yb - ya)))
            if n[1] < 0: n = -n
            m.quad("glass", (-wa, ya, za), (wa, ya, za), (wb_, yb, zb), (-wb_, yb, zb), (.28,.42,.55,.85), [n]*4)
            for s in (-1, 1):
                m.tube("paint", [(s*wa, ya, za), (s*wb_, yb, zb)], .045, col, 6)
    for s in (-1, 1):
        pts = [(s*W(y), y, z) for z, y in T]
        for i in (1, 2):
            m.tri("glass", [pts[0], pts[i], pts[i+1]], (.28,.42,.55,.85), [(s, .2, 0)]*3)
        m.tube("paint", [pts[1], pts[2]], .045, col, 6)
        zb = (T[1][0] + T[2][0])/2
        m.tube("paint", [(s*(W(T[0][1]) + .01), T[0][1], zb), (s*(W(T[1][1]) + .01), T[1][1], zb)], .04, BLACK, 6)
        m.box("paint", (s*(w/2 + .09), T[0][1] + .08, T[0][0] + .15), (.2, .13, .1), col, .04)
        m.box("chrome", (s*(w/2 + .005), .92, zb - .18), (.015, .035, .16), (.8,.8,.82))
        m.box("paint", (s*(w/2 + .002), .68, zb), (.006, .5, .012), BLACK)
        m.box("paint", (s*(w/2 - .01), .4, (wz[0] + wz[1])/2), (.06, .12, wz[1] - wz[0] - r*2), BLACK, .02)
    zr0, zr1 = T[1][0], T[2][0]
    m.box("paint", (0, T[1][1] + .02, (zr0 + zr1)/2), (W(T[1][1])*2 + .06, .09, zr1 - zr0 + .1), col, .04)
    if kind == "pickup":
        for s in (-1, 1):
            m.box("paint", (s*(w/2 - .07), 1.12, 1.57), (.12, .34, 1.55), col, .045)
        m.box("paint", (0, 1.12, 2.32), (w - .04, .34, .1), col, .035)
        m.box("matte", (0, .97, 1.55), (w - .25, .04, 1.45), DGRAY, .01)
    zf = low[0][0]; zb = max(p[0] for p in low)
    for s in (-1, 1):
        m.box("lamp", (s*(w/2 - .3), .72, zf - .02), (.34, .13, .08), (1,.97,.85), .035)
        m.box("paint", (s*(w/2 - .22), .84 if kind != "pickup" else .9, zb + .0), (.24, .16, .08), (.85,.05,.03), .03)
    m.box("paint", (0, .62, zf - .01), (.7, .2, .06), BLACK, .02)
    m.box("paint", (0, .44, zf + .02), (w + .02, .16, .18), DGRAY, .06)
    m.box("paint", (0, .46, zb - .02), (w + .02, .18, .18), DGRAY, .06)
    m.box("paint", (0, .62, zb + .05), (.5, .13, .02), WHITE, .008)
    for z in wz:
        for s, n in ((-1, "l"), (1, "r")):
            arc_fender(m, s*(w/2 - .03), r, z, r + .05, .14, BLACK, 5, 175, 8)
            wheel(m, "wheel_" + ("f" if z < 0 else "r") + n, s*(w/2 - .08), r, z, r, .24, LGRAY, False, 22)
    m.col.append([0, .9, 0, w + .1, 1.7, zb - zf])
    return m

def truck(col, box_col=None, bus=False):
    m = Model()
    if bus:
        prof = [(-3.6, .75), (-3.65, 1.5), (-3.45, 2.85), (-3.2, 3.0), (3.5, 3.0), (3.65, 2.8), (3.65, .75), (3.3, .55), (-3.3, .55)]
        m.extrude("paint", prof, 2.3, col, bevel=.18)
        for s in (-1, 1):
            for i in range(7):
                m.box("glass", (s*1.16, 2.12, -2.5 + i*.9), (.02, .85, .76), (.25,.38,.52,.9))
                m.box("paint", (s*1.155, 2.12, -2.5 + i*.9), (.014, .93, .84), BLACK)
            m.box("paint", (s*1.165, 1.35, 0), (.015, .2, 7.0), WHITE)
        m.box("glass", (0, 2.15, -3.6), (2.0, 1.15, .05), (.25,.38,.52,.9), 0, (-9, 0, 0))
        m.box("paint", (0, 2.85, -3.5), (1.4, .24, .05), BLACK, .02)
        zs = (-2.4, 2.3)
    else:
        prof = [(-3.3, .75), (-3.35, 1.55), (-3.15, 2.55), (-2.95, 2.7), (-1.75, 2.7), (-1.7, .75)]
        m.extrude("paint", prof, 2.25, col, bevel=.14)
        m.box("glass", (0, 2.1, -3.27), (1.95, .8, .05), (.25,.38,.52,.9), 0, (-11, 0, 0))
        for s in (-1, 1):
            m.box("glass", (s*1.13, 2.12, -2.5), (.02, .72, .9), (.25,.38,.52,.9))
            mirror(m, s*1.12, 2.45, -3.0)
        m.box("paint", (0, .8, .4), (1.2, .3, 6.2), DGRAY, .05)
        if box_col:
            m.box("metal", (0, 2.2, 1.0), (2.4, 2.3, 4.9), box_col, .09)
        else:
            for s in (-1, 1):
                m.box("planks", (s*1.14, 1.45, 1.0), (.1, .75, 4.9), (.8,.66,.48), .02)
            for z in (-1.42, 3.42):
                m.box("planks", (0, 1.45, z), (2.2, .75, .1), (.8,.66,.48), .02)
            m.box("planks", (0, 1.05, 1.0), (2.3, .1, 4.9), (.7,.58,.42), .02)
            m.lathe("thatch", [(1.45, 0), (1.0, .35), (0, .55)], (1,.85,.45), 4, (0, 1.4, 1.0), (0, 45, 0), False)
        zs = (-2.5, 1.9)
    zf = -3.66 if bus else -3.36
    for s in (-1, 1):
        m.box("lamp", (s*.75, 1.0, zf), (.32, .18, .08), (1,.97,.85), .04)
        m.box("paint", (s*.9, .95, 3.65), (.22, .16, .06), (.85,.05,.03), .02)
    m.box("paint", (0, .68, zf + .02), (2.32, .26, .2), DGRAY, .07)
    for z in zs:
        for s, n in ((-1, "l"), (1, "r")):
            arc_fender(m, s*1.1, .52, z, .6, .22, BLACK, 5, 175, 8)
            wheel(m, "wheel_" + ("f" if z < 0 else "r") + n, s*1.04, .52, z, .52, .38, LGRAY, False, 24)
    m.col.append([0, 1.6, 0, 2.4, 3.0, 7.2])
    return m

def all_vehicles():
    return {
        "tractor_start": tractor(GREEN, YELLOW, GREEN),
        "tractor_mini": tractor(ORANGE, DGRAY, ORANGE, "open", .64, .38, 1.7, 1.15, .62),
        "tractor_classic": tractor(BLUE, WHITE, WHITE, "classic", .86, .48, 2.3, 1.55, .80),
        "tractor_red": tractor(RED, WHITE, WHITE, "classic", .92, .52, 2.45, 1.7, .86),
        "tractor_modern": tractor((.12,.5,.14), YELLOW, WHITE, "modern", 1.0, .62, 2.7, 1.9, .95),
        "tractor_heavy": tractor(YELLOW, DGRAY, DGRAY, "modern", 1.05, .92, 3.0, 2.0, 1.1),
        "combine_compact": combine(GREEN, YELLOW, .88, 3.4),
        "combine_red": combine(RED, WHITE, 1.0, 4.4),
        "combine_big": combine(YELLOW, DGRAY, 1.14, 5.6),
        "cultivator_light": cultivator(2.2, 2, ORANGE, False),
        "cultivator_mid": cultivator(3.2, 3, RED),
        "cultivator_wide": cultivator(4.6, 3, BLUE),
        "plough_2": plough(2, RED), "plough_4": plough(4, BLUE), "plough_6": plough(6, GREEN),
        "seeder_small": seeder(2.2, RED, LGRAY), "seeder_mid": seeder(3.2, GREEN, WHITE), "seeder_wide": seeder(4.4, BLUE, YELLOW),
        "trailer_small": trailer(2.8, 1.9, BLUE, RED, 1, .55),
        "trailer_grain": trailer(4.2, 2.3, RED, DGRAY, 2, 1.1, "metal", "grain"),
        "trailer_bales": trailer(5.2, 2.4, GREEN, YELLOW, 2, .1, "paint", "bales", True),
        "sprayer": tank_trailer(YELLOW, GREEN, True, .7, 2.0),
        "tanker": tank_trailer((.8,.82,.84), RED, False, .85, 2.7),
        "baler": baler(), "mower": mower(), "spreader": spreader(),
        "car_sedan": car("sedan", (.72,.08,.08)), "car_hatch": car("hatch", (.1,.35,.7)), "car_wagon": car("wagon", (.78,.8,.82)),
        "car_pickup": car("pickup", (.9,.9,.88)), "car_van": car("van", (.95,.72,.1)),
        "car_old": car("sedan", (.35,.55,.5)),
        "car_truck": truck((.15,.4,.6), (.85,.86,.88)), "car_grain": truck((.75,.2,.12)), "car_bus": truck((.93,.66,.08), bus=True),
    }
