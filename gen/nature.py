# Дерева, кущі, трави та культури, персонаж
import numpy as np
from meshkit import Model, vec, unit

def crown(m, rg, leaf, center, radii, count, size, col=(1,1,1)):
    c = vec(*center); r = vec(*radii)
    for i in range(count):
        while True:
            p = rg.uniform(-1, 1, 3)
            d = np.linalg.norm(p)
            if .25 < d <= 1: break
        q = c + p*r
        shade = .58 + .42*np.clip((p[1] + 1)/2*.8 + d*.35, 0, 1)
        tint = rg.uniform(.9, 1.1)
        n = unit(p/r*r.mean() + vec(0, .45, 0))
        s = size*rg.uniform(.75, 1.2)
        m.card(leaf, q, s, s, tuple(min(1, v*shade*tint) for v in col), n, (rg.uniform(-55, 55), rg.uniform(0, 360), rg.uniform(-30, 30)))

def limb(m, bark, a, b, r0, r1, col):
    a, b = vec(*a), vec(*b)
    mid = (a + b)/2 + vec(0, .2, 0)
    m.tube(bark, [a, mid, b], [r0, (r0 + r1)/2, r1], col, 7, False)

def broadleaf(seed, leaf, bark="bark", h=7.0, rad=2.6, trunk=.28, col=(1,1,1), cards=110, fruit=False):
    rg = np.random.default_rng(seed)
    m = Model()
    th = h*.45
    m.tube(bark, [(0, 0, 0), (rg.uniform(-.1, .1), th*.55, rg.uniform(-.1, .1)), (rg.uniform(-.15, .15), th, rg.uniform(-.15, .15)), (0, h*.72, 0)], [trunk*1.25, trunk, trunk*.8, trunk*.35], (1,1,1), 9, False)
    centers = []
    n = 5
    for i in range(n):
        a = i*2*np.pi/n + rg.uniform(-.4, .4)
        end = (np.cos(a)*rad*.65, th + rg.uniform(.6, h*.35), np.sin(a)*rad*.65)
        limb(m, bark, (0, th*rg.uniform(.75, 1.0), 0), end, trunk*.45, trunk*.12, (1,1,1))
        centers.append(end)
    cy = h - rad*.95
    crown(m, rg, leaf, (0, cy + .1, 0), (rad, rad*.92, rad), cards, rad*.62, col)
    for c in centers:
        crown(m, rg, leaf, (c[0]*1.1, c[1] + .3, c[2]*1.1), (rad*.45, rad*.38, rad*.45), 9, rad*.52, col)
    m.col.append([0, 1.2, 0, trunk*2.2, 2.4, trunk*2.2])
    return m

def lod_tree(leaf, h, rad, trunk, col=(1,1,1), conic=False, bark="bark"):
    """спрощена версія для далеких ділянок"""
    rg = np.random.default_rng(5)
    m = Model()
    m.tube(bark, [(0, 0, 0), (0, h*.55, 0)], [trunk, trunk*.6], (1,1,1), 4, False)
    if conic:
        for k in range(4):
            t = k/4
            y = h*(.25 + .7*t); r = rad*(1 - t*.75)
            for a in (0, 60, 120):
                m.card(leaf, (0, y, 0), r*2.3, h*.36, tuple(v*(.7 + .3*t) for v in col), (0, .8, .6), (0, a + k*25, 0))
    else:
        cy = h - rad*.95
        for i, a in enumerate((0, 60, 120)):
            m.card(leaf, (0, cy, 0), rad*2.25, rad*2.0, tuple(v*(.8 + .07*i) for v in col), (.2, .85, .4), (0, a, 0))
        for i in range(5):
            a = i*1.26
            m.card(leaf, (np.cos(a)*rad*.45, cy + rg.uniform(-.2, .5), np.sin(a)*rad*.45), rad*1.2, rad*1.2, col, (np.cos(a)*.4, 1, np.sin(a)*.4), (-70, a*57, 0))
    return m

def conifer(seed, h=9.0, rad=2.0, col=(1,1,1), pine=False):
    rg = np.random.default_rng(seed)
    m = Model()
    bk = (1,.72,.55) if pine else (.8,.7,.62)
    m.tube("bark", [(0, 0, 0), (0, h*.5, 0), (0, h*.96, 0)], [.26, .17, .03], bk, 8, False)
    start = .45 if pine else .14
    tiers = 8 if pine else 11
    for k in range(tiers):
        t = k/(tiers - 1)
        y = h*(start + (.93 - start)*t)
        r = rad*((1 - t*.55) if pine else (1 - t*.88)) + .2
        nb = 7
        for i in range(nb):
            a = 360*i/nb + k*37 + rg.uniform(-12, 12)
            sh = .55 + .45*t
            m.push((0, y + rg.uniform(-.15, .15), 0), (0, a, 0))
            m.card("leaf_pine", (0, -.12 if pine else -.2, r*.55), r*1.0, r*1.15, tuple(v*sh for v in col), (0, 1, .5) , (-78 if pine else -68, 0, 0))
            m.pop()
        m.card("leaf_pine", (0, y + .2, 0), r*1.1, r*1.1, tuple(v*(.65 + .35*t) for v in col), (0, 1, 0), (-90, k*40, 0))
    m.card("leaf_pine", (0, h*.97, 0), .7, 1.1, col, (0, .6, 1))
    m.card("leaf_pine", (0, h*.97, 0), .7, 1.1, col, (1, .6, 0), (0, 90, 0))
    m.col.append([0, 1.2, 0, .55, 2.4, .55])
    return m

def poplar(seed):
    rg = np.random.default_rng(seed)
    m = Model()
    m.tube("bark", [(0, 0, 0), (0, 5, 0), (0, 9.5, 0)], [.3, .18, .04], (.9,.86,.8), 8, False)
    crown(m, rg, "leaf_birch", (0, 6.2, 0), (1.2, 4.6, 1.2), 170, 1.25, (.72,.86,.66))
    m.col.append([0, 1.2, 0, .6, 2.4, .6])
    return m

def willow(seed):
    rg = np.random.default_rng(seed)
    m = broadleaf(seed, "leaf_willow", h=6.0, rad=2.7, trunk=.36, cards=90)
    for i in range(46):
        a = rg.uniform(0, 6.283); r = rg.uniform(1.6, 2.9)
        for k in range(3):
            m.card("leaf_willow", (np.cos(a)*r, 3.9 - k*.75 - rg.uniform(0, .5), np.sin(a)*r), .65, .95, (.9 - k*.07,)*3, (np.cos(a), .8, np.sin(a)), (0, -np.degrees(a) + 90, 0))
    return m

def bush(seed, col, leaf="leaf_apple" , h=1.3):
    rg = np.random.default_rng(seed)
    m = Model()
    crown(m, rg, leaf, (0, h*.48, 0), (h*.65, h*.52, h*.65), 34, h*.6, col)
    return m

def tuft(mat, n, w, h, spread, seed, col=(1,1,1)):
    rg = np.random.default_rng(seed)
    m = Model()
    for i in range(n):
        x, z = rg.uniform(-spread, spread, 2)
        a = rg.uniform(0, 180)
        k = rg.uniform(.75, 1.15)
        for da in (0, 90):
            m.card(mat, (x, h*k/2 - .02, z), w*k, h*k, col, (rg.uniform(-.2, .2), 1, rg.uniform(-.2, .2)), (0, a + da, 0))
    return m

def corn(seed=1):
    rg = np.random.default_rng(seed)
    m = Model()
    for j in range(3):
        x = (j - 1)*.55; h = rg.uniform(1.5, 1.85)
        m.tube("matte", [(x, 0, 0), (x + rg.uniform(-.04, .04), h, 0)], [.028, .014], (.42,.55,.18), 4, False)
        for k in range(6):
            a = k*2.4 + j
            y = .3 + k*h*.13
            p = vec(x, y, 0); d = vec(np.cos(a), 0, np.sin(a)); s = vec(-d[2], 0, d[0])*.07
            mid = p + d*.3 + vec(0, .22, 0); end = p + d*.6 + vec(0, .02, 0)
            col = (.3 + .04*k, .52 + .02*k, .12)
            for side in (1,):
                m.quad("card_blade", p - s*.4, p + s*.4, mid + s, mid - s, col, [(0, 1, 0)]*4, [(.45, .9), (.55, .9), (.55, .7), (.45, .7)])
                m.tri("card_blade", [mid - s, mid + s, end], col, [(0, 1, 0)]*3, [(.45, .7), (.55, .7), (.5, .6)])
        m.cyl("matte", (x + .06, h*.55, 0), .045, .24, (.86,.72,.22), 6, (0, 0, -18), top=.015)
        m.tube("matte", [(x, h, 0), (x, h + .22, 0)], .012, (.78,.68,.36), 3, False)
    return m

def sunflower(seed=2):
    rg = np.random.default_rng(seed)
    m = Model()
    for j in range(3):
        x = (j - 1)*.6 + rg.uniform(-.1, .1); z = rg.uniform(-.2, .2); h = rg.uniform(1.2, 1.55)
        m.tube("matte", [(x, 0, z), (x, h*.6, z), (x, h, z + .06)], [.026, .02, .015], (.36,.5,.16), 4, False)
        m.card("card_sunhead", (x, h + .03, z + .11), .42, .42, (1,1,1), (0, 1, .6), (-28, rg.uniform(-20, 20), 0))
        for k in range(4):
            a = k*1.9 + j
            m.card("leaf_apple", (x + np.cos(a)*.18, .35 + k*.22, z + np.sin(a)*.18), .34, .34, (.8,.95,.6), (np.cos(a)*.4, 1, np.sin(a)*.4), (-62, -np.degrees(a) + 90, 0))
    return m

def cabbage(seed=3):
    rg = np.random.default_rng(seed)
    m = Model()
    for j in range(3):
        x = (j - 1)*.62
        m.lathe("matte", [(0, 0), (.15, .03), (.18, .13), (.12, .24), (0, .27)], (.5,.68,.34), 9, (x, .02, 0))
        for k in range(6):
            a = k*1.05 + j
            m.card("leaf_apple", (x + np.cos(a)*.17, .08, np.sin(a)*.17), .34, .34, (.66,.92,.72), (np.cos(a)*.3, 1, np.sin(a)*.3), (-72, -np.degrees(a) + 90, 0))
    return m

def rock(seed, s):
    rg = np.random.default_rng(seed)
    m = Model()
    pr = [(0, -.1), (.8, 0), (1.0, .35), (.7, .75), (.25, .95), (0, 1.0)]
    m.lathe("stone", [(r*s*rg.uniform(.8, 1.15), y*s*.62) for r, y in pr], (.85,.84,.8), 8, smooth=False)
    return m

def person():
    m = Model()
    skin = (.86,.64,.48); shirt = (.75,.16,.14); denim = (.16,.27,.46); boot = (.17,.11,.07); straw = (1,.86,.5)
    m.lathe("matte", [(0, .86), (.17, .88), (.19, 1.0), (.165, 1.08), (.215, 1.3), (.22, 1.42), (.13, 1.5), (.06, 1.52), (0, 1.52)], shirt, 14)
    m.lathe("matte", [(0, .83), (.175, .86), (.185, .98), (.17, 1.07), (0, 1.07)], denim, 14)
    m.box("matte", (0, 1.19, -.175), (.24, .26, .05), denim, .02)
    for s in (-1, 1):
        m.tube("matte", [(s*.1, 1.3, -.19), (s*.13, 1.47, -.09), (s*.1, 1.4, .17), (0, 1.05, .18)], .022, denim, 5)
    m.cyl("matte", (0, 1.54, 0), .058, .09, skin, 10)
    m.lathe("matte", [(0, -.145), (.09, -.12), (.13, -.05), (.14, .03), (.11, .11), (.05, .14), (0, .145)], skin, 16, (0, 1.69, 0))
    m.box("matte", (0, 1.67, -.14), (.035, .06, .04), skin, .016)
    for s in (-1, 1):
        m.box("matte", (s*.05, 1.71, -.132), (.028, .022, .012), (.1,.07,.05), .006)
    m.lathe("matte", [(.13, -.05), (.148, .03), (.13, .09), (0, .1)], (.3,.18,.08), 14, (0, 1.7, .018))
    m.lathe("thatch", [(0, .005), (.3, 0), (.31, .02), (.16, .035), (.145, .13), (.09, .17), (0, .175)], straw, 18, (0, 1.775, 0), (5, 0, 0))
    m.lathe("matte", [(.162, .035), (.152, .075)], (.5,.1,.08), 18, (0, 1.775, 0), (5, 0, 0))
    for name, x, col in (("leg_l", -.1, denim), ("leg_r", .1, denim)):
        m.part(name, (x, .92, 0))
        m.tube("matte", [(x, .95, 0), (x, .52, -.01), (x, .16, 0)], [.098, .074, .062], col, 10)
        m.box("matte", (x, .085, -.04), (.14, .17, .27), boot, .05)
        m.box("matte", (x, .02, -.045), (.15, .04, .29), (.06,.05,.04), .012)
    for name, s in (("arm_l", -1), ("arm_r", 1)):
        x = s*.26
        m.part(name, (x, 1.42, 0))
        m.tube("matte", [(s*.19, 1.43, 0), (x, 1.36, 0), (s*.29, 1.15, .005)], [.07, .066, .052], shirt, 9)
        m.tube("matte", [(s*.29, 1.16, .005), (s*.305, .91, -.02)], [.044, .033], skin, 8)
        m.lathe("matte", [(0, -.06), (.035, -.04), (.04, .01), (.028, .045), (0, .05)], skin, 8, (s*.308, .85, -.025))
    m.part("body")
    return m

def all_nature():
    out = {}
    trees = {
        "tree_oak": (broadleaf(1, "leaf_oak", h=8.0, rad=3.1, trunk=.36, cards=130), lod_tree("leaf_oak", 8.0, 3.1, .36)),
        "tree_oak2": (broadleaf(7, "leaf_oak", h=6.4, rad=2.4, trunk=.26, col=(.86,.94,.8), cards=90), lod_tree("leaf_oak", 6.4, 2.4, .26, (.86,.94,.8))),
        "tree_birch": (broadleaf(2, "leaf_birch", "birch", 8.2, 2.0, .2, (1,1,.9), 85), lod_tree("leaf_birch", 8.2, 2.0, .2, bark="birch")),
        "tree_apple": (broadleaf(3, "leaf_apple", h=4.0, rad=1.8, trunk=.17, cards=70), lod_tree("leaf_apple", 4.0, 1.8, .17)),
        "tree_linden": (broadleaf(4, "leaf_oak", h=7.2, rad=2.8, trunk=.3, col=(1,1,.72), cards=115), lod_tree("leaf_oak", 7.2, 2.8, .3, (1,1,.72))),
        "tree_pine": (conifer(5, 10.0, 2.2, (1,1,.95), True), lod_tree("leaf_pine", 10.0, 1.9, .26, conic=True)),
        "tree_spruce": (conifer(6, 9.0, 2.1, (.86,.96,.9)), lod_tree("leaf_pine", 9.0, 2.0, .26, (.86,.96,.9), True)),
        "tree_poplar": (poplar(8), None),
        "tree_willow": (willow(9), lod_tree("leaf_willow", 6.0, 2.9, .36)),
    }
    pl = Model(); rg = np.random.default_rng(3)
    pl.tube("bark", [(0, 0, 0), (0, 4, 0)], [.28, .14], (.9,.86,.8), 4, False)
    for k in range(5):
        for a in (0, 90):
            pl.card("leaf_birch", (0, 2.8 + k*1.55, 0), 2.6 - k*.28, 2.3, (.6 + k*.04, .76 + k*.04, .55), (.3, .8, .5), (0, a + k*30, 0))
    trees["tree_poplar"] = (trees["tree_poplar"][0], pl)
    for k, (a, b) in trees.items():
        out[k] = a; out[k + "_lod"] = b
    out["bush_green"] = bush(11, (.86,1,.8), "leaf_oak")
    out["bush_berry"] = bush(12, (1,1,1), "leaf_apple", 1.0)
    out["bush_dark"] = bush(13, (.7,.85,.66), "leaf_oak", 1.7)
    out["card_grass"] = tuft("card_tuft", 5, .65, .42, .55, 1)
    out["card_flowers"] = tuft("card_flowers", 4, .55, .46, .45, 2)
    out["card_reeds"] = tuft("card_reeds", 6, .8, 1.35, .7, 3)
    out["crop_wheat"] = tuft("card_wheat", 7, .85, .85, .8, 4)
    out["crop_young"] = tuft("card_tuft", 6, .4, .28, .75, 5, (.8,1,.7))
    out["crop_corn"] = corn(); out["crop_sunflower"] = sunflower(); out["crop_cabbage"] = cabbage()
    out["rock_1"] = rock(1, .7); out["rock_2"] = rock(2, 1.3)
    out["person"] = person()
    return out
