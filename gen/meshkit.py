# Маленький "мінімоделер": фаски, лофти, тіла обертання, запікання AO у вершини
import numpy as np
from gdbin import V2, V3, C4, Floats

# масштаб UV (повторень на метр) для текстурованих матеріалів
UVS = {"plaster": .45, "brick": .5, "planks": .55, "logs": .42, "tiles": .55, "metal": .7,
       "thatch": .5, "stone": .6, "bark": .9, "birch": .8}
NOAO = ("leaf_", "glass", "lamp", "card_")

def vec(*a): return np.array(a, float)
def unit(a):
    n = np.linalg.norm(a)
    return a / n if n > 1e-9 else a

def rot(rx=0, ry=0, rz=0):
    rx, ry, rz = np.radians([rx, ry, rz])
    X = np.array([[1, 0, 0], [0, np.cos(rx), -np.sin(rx)], [0, np.sin(rx), np.cos(rx)]])
    Y = np.array([[np.cos(ry), 0, np.sin(ry)], [0, 1, 0], [-np.sin(ry), 0, np.cos(ry)]])
    Z = np.array([[np.cos(rz), -np.sin(rz), 0], [np.sin(rz), np.cos(rz), 0], [0, 0, 1]])
    return Y @ X @ Z

class Model:
    def __init__(s):
        s.parts = {}; s.cur = None; s.part("body")
        s.col = []          # коробки колізій [cx,cy,cz,sx,sy,sz]
        s.stack = [(np.eye(3), np.zeros(3))]

    def part(s, name, pos=(0, 0, 0)):
        if name not in s.parts:
            s.parts[name] = {"pos": vec(*pos), "surf": {}}
        s.cur = s.parts[name]
        return s

    # локальна система координат
    def push(s, pos=(0, 0, 0), r=(0, 0, 0)):
        R, t = s.stack[-1]
        s.stack.append((R @ rot(*r), t + R @ vec(*pos)))
    def pop(s): s.stack.pop()

    def tri(s, mat, pts, col, nrm=None, uv=None):
        R, t = s.stack[-1]
        P = np.array(pts, float) @ R.T + t
        if nrm is None:
            n = unit(np.cross(P[1] - P[0], P[2] - P[0]))
            N = np.array([n] * 3)
        else:
            N = np.array(nrm, float) @ R.T
        f = unit(np.cross(P[1] - P[0], P[2] - P[0]))
        if np.dot(f, N.sum(0)) < 0:      # вирівняти обхід назовні
            P = P[[0, 2, 1]]; N = N[[0, 2, 1]]
            if uv is not None: uv = [uv[0], uv[2], uv[1]]
            f = -f
        if np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) < 1e-7:
            return
        if uv is None:
            k = UVS.get(mat, 1.0); a = np.abs(f)
            if a[1] > 0.93: u, v = P[:, 0], P[:, 2]
            else:
                h = unit(vec(f[2], 0, -f[0]))        # горизонталь уздовж грані
                vd = unit(np.cross(f, h))
                if vd[1] > 0: vd = -vd
                u, v = P @ h, P @ vd
            uv = np.stack([u * k, v * k], 1)
        surf = s.cur["surf"].setdefault(mat, {"v": [], "n": [], "uv": [], "c": []})
        surf["v"] += list(P - s.cur["pos"]); surf["n"] += list(N); surf["uv"] += list(np.array(uv, float))
        c = tuple(col) if len(col) == 4 else tuple(col) + (1.0,)
        surf["c"] += [c] * 3

    def quad(s, mat, a, b, c, d, col, nrm=None, uv=None):
        s.tri(mat, [a, b, c], col, None if nrm is None else [nrm[0], nrm[1], nrm[2]], None if uv is None else [uv[0], uv[1], uv[2]])
        s.tri(mat, [a, c, d], col, None if nrm is None else [nrm[0], nrm[2], nrm[3]], None if uv is None else [uv[0], uv[2], uv[3]])

    def face(s, mat, o, u, v, col, n=None, sub=0.0):
        """прямокутник o..o+u+v, поділений на сітку (для AO)"""
        o, u, v = vec(*o), vec(*u), vec(*v)
        if n is None: n = unit(np.cross(u, v))
        nu = max(1, int(np.ceil(np.linalg.norm(u) / sub - 1e-6))) if sub else 1
        nv = max(1, int(np.ceil(np.linalg.norm(v) / sub - 1e-6))) if sub else 1
        for i in range(nu):
            for j in range(nv):
                p = lambda a, b: o + u * a / nu + v * b / nv
                s.quad(mat, p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1), col, [n] * 4)

    def box(s, mat, c, size, col, bevel=0.0, r=(0, 0, 0), sub=0.0, bottom=True):
        h = vec(*size) / 2
        b = min(bevel, h.min() * 0.9)
        s.push(c, r)
        ax = np.eye(3)
        def pt(sg, main):   # вершина кута sg на грані з віссю main
            p = sg * (h - b); p[main] = sg[main] * h[main]; return p
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            for sk in (-1, 1):
                if not bottom and k == 1 and sk < 0: continue
                o = np.zeros(3); o[k] = sk * h[k]; o[i] = -(h[i] - b); o[j] = -(h[j] - b)
                s.face(mat, o, ax[i] * 2 * (h[i] - b), ax[j] * 2 * (h[j] - b), col, ax[k] * sk, sub)
        if b > 0:
            for k in range(3):       # ребра вздовж осі k
                i, j = (k + 1) % 3, (k + 2) % 3
                for si in (-1, 1):
                    for sj in (-1, 1):
                        a = np.zeros(3); a[i] = si; a[j] = sj; a[k] = -1
                        d = a.copy(); d[k] = 1
                        ni, nj = ax[i] * si, ax[j] * sj
                        s.quad(mat, pt(a, i), pt(d, i), pt(d, j), pt(a, j), col, [ni, ni, nj, nj])
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        g = vec(sx, sy, sz)
                        s.tri(mat, [pt(g, 0), pt(g, 1), pt(g, 2)], col, [ax[0] * sx, ax[1] * sy, ax[2] * sz])
        s.pop()

    def lathe(s, mat, profile, col, seg=24, pos=(0, 0, 0), r=(0, 0, 0), smooth=True, arc=360.0, cols=None):
        """тіло обертання навколо Y; profile = [(радіус, y), ...]"""
        s.push(pos, r)
        pr = np.array(profile, float)
        en = []
        for k in range(len(pr) - 1):
            d = pr[k + 1] - pr[k]
            en.append(unit(vec(d[1], -d[0])))
        def pn(k, e):  # нормаль у вершині профілю
            o = e - 1 if k == e else e + 1
            if smooth and 0 <= o < len(en) and np.dot(en[o], en[e]) > 0.72:
                return unit(en[o] + en[e])
            return en[e]
        sgn = 1
        for k in range(len(pr) - 1):
            cc = col if cols is None else cols[k]
            for i in range(seg):
                a0, a1 = np.radians(arc) * i / seg, np.radians(arc) * (i + 1) / seg
                P = lambda j, a: vec(pr[j, 0] * np.cos(a), pr[j, 1], pr[j, 0] * np.sin(a))
                Nn = lambda j, a: vec(pn(j, k)[0] * np.cos(a), pn(j, k)[1], pn(j, k)[0] * np.sin(a))
                s.quad(mat, P(k, a0), P(k, a1), P(k + 1, a1), P(k + 1, a0), cc, [Nn(k, a0), Nn(k, a1), Nn(k + 1, a1), Nn(k + 1, a0)])
        s.pop()

    def cyl(s, mat, c, rad, height, col, seg=16, r=(0, 0, 0), top=None, bevel=0.0):
        t = rad if top is None else top
        h = height / 2
        b = min(bevel, rad * .5, h * .8)
        if b > 0:
            pr = [(0, -h), (rad - b, -h), (rad, -h + b), (t, h - b), (t - b, h), (0, h)]
        else:
            pr = [(0, -h), (rad, -h), (t, h), (0, h)]
        s.lathe(mat, pr, col, seg, c, r)

    def tube(s, mat, pts, radius, col, seg=8, caps=True):
        pts = [vec(*p) for p in pts]
        rad = radius if isinstance(radius, (list, tuple)) else [radius] * len(pts)
        rings = []
        ref = vec(0, 1, 0)
        for i, p in enumerate(pts):
            d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            a = np.cross(d, ref)
            if np.linalg.norm(a) < 0.1: a = np.cross(d, vec(1, 0, 0))
            a = unit(a); b = np.cross(d, a); ref = np.cross(a, d)
            ang = np.arange(seg) / seg * 2 * np.pi
            nr = [a * np.cos(t) + b * np.sin(t) for t in ang]
            rings.append([(p + n * rad[i], n) for n in nr])
        for i in range(len(rings) - 1):
            for k in range(seg):
                q = [rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]]
                s.quad(mat, *[x[0] for x in q], col, [x[1] for x in q])
        if caps:
            for i, o in ((0, 1), (-1, -2)):
                n = unit(pts[i] - pts[o])
                for k in range(seg):
                    s.tri(mat, [pts[i], rings[i][k][0], rings[i][(k + 1) % seg][0]], col, [n] * 3)

    def extrude(s, mat, poly, width, col, pos=(0, 0, 0), r=(0, 0, 0), bevel=0.0, taper=None, sidemat=None, sidecol=None):
        """профіль у площині (z,y), видавлений по X на width; taper(y)->множник ширини"""
        s.push(pos, r)
        P = np.array(poly, float)
        area = sum(P[i - 1, 0] * P[i, 1] - P[i, 0] * P[i - 1, 1] for i in range(len(P)))
        if area < 0: P = P[::-1]
        n = len(P)
        en = [unit(vec((P[(i + 1) % n] - P[i])[1], -(P[(i + 1) % n] - P[i])[0])) for i in range(n)]
        inner = []
        for i in range(n):
            a, b = en[i - 1], en[i]
            m = (a + b) / (1 + np.dot(a, b) + 1e-6)
            inner.append(P[i] - m * bevel)
        inner = np.array(inner)
        W = lambda y: width / 2 * (taper(y) if taper else 1.0)
        V = lambda x, q: vec(x, q[1], q[0])
        for i in range(n):
            j = (i + 1) % n
            nn = vec(0, en[i][1], en[i][0])
            a, b = P[i], P[j]
            s.quad(sidemat or mat, V(-W(a[1]) + bevel, a), V(W(a[1]) - bevel, a), V(W(b[1]) - bevel, b), V(-W(b[1]) + bevel, b), sidecol or col, [nn] * 4)
            if bevel > 0:
                for sx in (-1, 1):
                    xn = vec(sx, 0, 0)
                    s.quad(mat, V(sx * (W(a[1]) - bevel), a), V(sx * (W(b[1]) - bevel), b), V(sx * W(inner[j][1]), inner[j]), V(sx * W(inner[i][1]), inner[i]), col, [nn, nn, xn, xn])
        # бокові кришки (тріангуляція "вухами")
        idx = list(range(n)); tris = []
        cr = lambda a, b, c: (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
        guard = 0
        while len(idx) > 2 and guard < 2000:
            guard += 1
            for k in range(len(idx)):
                a, b, c = idx[k-1], idx[k], idx[(k+1) % len(idx)]
                if cr(inner[a], inner[b], inner[c]) <= 1e-9: continue
                if any(cr(inner[a], inner[b], inner[p]) >= 0 and cr(inner[b], inner[c], inner[p]) >= 0 and cr(inner[c], inner[a], inner[p]) >= 0 for p in idx if p not in (a, b, c)): continue
                tris.append((a, b, c)); idx.pop(k); break
            else:
                break
        for sx in (-1, 1):
            for t in tris:
                pts = [V(sx * W(inner[i][1]), inner[i]) for i in t]
                s.tri(mat, pts, col, [vec(sx, 0, 0)] * 3)
        s.pop()

    def card(s, mat, c, w, h, col, nrm, r=(0, 0, 0)):
        """картка листя/трави, нормаль задається явно (м'яке освітлення крони)"""
        s.push(c, r)
        a, b, cc, d = vec(-w/2, -h/2, 0), vec(w/2, -h/2, 0), vec(w/2, h/2, 0), vec(-w/2, h/2, 0)
        R = s.stack[-1][0]
        n = R.T @ unit(vec(*nrm))
        uv = [(0, 1), (1, 1), (1, 0), (0, 0)]
        for t in ((0, 1, 2), (0, 2, 3)):
            P = [(a, b, cc, d)[i] for i in t]
            U = [uv[i] for i in t]
            surf_before = len(s.cur["surf"].get(mat, {}).get("v", []))
            s.tri(mat, P, col, [n] * 3, U)
        s.pop()

    # ---- AO та запис ----
    def bake_ao(s, strength=0.75, ground=True):
        tris = []
        for p in s.parts.values():
            for m, f in p["surf"].items():
                if m.startswith(NOAO): continue
                tris.append(np.array(f["v"]).reshape(-1, 3, 3) + p["pos"])
        if not tris: return
        T = np.concatenate(tris)
        lo = T.reshape(-1, 3).min(0) - 1.5; hi = T.reshape(-1, 3).max(0) + 1.5
        vox = max(0.07, float((hi - lo).max()) / 150)
        dim = np.ceil((hi - lo) / vox).astype(int) + 1
        occ = np.zeros(dim, bool)
        area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
        cnt = np.minimum((area / (vox * vox) * 3).astype(int) + 3, 4000)
        rg = np.random.default_rng(1)
        ids = np.repeat(np.arange(len(T)), cnt)
        r1 = np.sqrt(rg.random(len(ids))); r2 = rg.random(len(ids))
        pts = T[ids, 0] * (1 - r1)[:, None] + T[ids, 1] * (r1 * (1 - r2))[:, None] + T[ids, 2] * (r1 * r2)[:, None]
        q = ((pts - lo) / vox).astype(int)
        occ[q[:, 0], q[:, 1], q[:, 2]] = True
        k = 40
        i = np.arange(k) + .5
        phi = np.arccos(1 - 2 * i / k); th = np.pi * (1 + 5 ** .5) * i
        dirs = np.stack([np.sin(phi) * np.cos(th), np.cos(phi), np.sin(phi) * np.sin(th)], 1)
        dist = np.array([2.2, 3.5, 5.0, 7.0, 10.0]) * vox
        for p in s.parts.values():
            for m, f in p["surf"].items():
                if m.startswith(NOAO): continue
                V = np.array(f["v"]) + p["pos"]; N = np.array(f["n"])
                key = np.round(np.hstack([V, N]) * 200).astype(int)
                _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
                inv = inv.reshape(-1)
                v, n = V[first], N[first]
                weight = np.clip(n @ dirs.T, 0, 1)
                hitw = np.zeros_like(weight)
                for d_i, d in enumerate(dist[::-1]):
                    w = 1.0 - (len(dist) - 1 - d_i) * 0.16
                    sp = v[:, None, :] + n[:, None, :] * (1.6 * vox) + dirs[None, :, :] * d
                    qq = np.clip(((sp - lo) / vox).astype(int), 0, dim - 1)
                    h = occ[qq[..., 0], qq[..., 1], qq[..., 2]]
                    if ground: h = h | (sp[..., 1] < -0.02)
                    hitw = np.where(h, w, hitw)
                ao = 1 - strength * (hitw * weight).sum(1) / (weight.sum(1) + 1e-9)
                if ground:
                    ao *= 0.82 + 0.18 * np.clip(v[:, 1] / 0.9, 0, 1)
                ao = np.clip(ao, 0.35, 1.0)[inv]
                C = np.array(f["c"]); C[:, :3] *= ao[:, None]; f["c"] = list(C)

    def tri_count(s):
        return sum(len(f["v"]) // 3 for p in s.parts.values() for f in p["surf"].values())

    def data(s):
        TEX = set(UVS)
        parts = []
        V_all = []
        for name, p in s.parts.items():
            surfs = []
            for m, f in p["surf"].items():
                V = np.array(f["v"]); N = np.array(f["n"]); UV = np.array(f["uv"])
                V_all.append(V + p["pos"])
                # дотичні для normal map
                E1 = V[1::3] - V[0::3]; E2 = V[2::3] - V[0::3]
                d1 = UV[1::3] - UV[0::3]; d2 = UV[2::3] - UV[0::3]
                det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
                det = np.where(np.abs(det) < 1e-9, 1e-9, det)
                Tg = (E1 * d2[:, 1:2] - E2 * d1[:, 1:2]) / det[:, None]
                Bt = (E2 * d1[:, 0:1] - E1 * d2[:, 0:1]) / det[:, None]
                Tg = np.repeat(Tg, 3, 0); Bt = np.repeat(Bt, 3, 0)
                Tg = Tg - N * (N * Tg).sum(1)[:, None]
                ln = np.linalg.norm(Tg, axis=1)
                bad = ln < 1e-6
                Tg[bad] = np.cross(N[bad], [0.3, 0.5, 0.8]); ln = np.linalg.norm(Tg, axis=1)
                Tg /= ln[:, None] + 1e-12
                w = np.where((np.cross(N, Tg) * Bt).sum(1) < 0, 1.0, -1.0)
                # Godot: лицьова сторона — за годинниковою стрілкою
                o = np.arange(len(V)).reshape(-1, 3)[:, [0, 2, 1]].reshape(-1)
                surfs.append({"m": m, "v": V3(V[o]), "n": V3(N[o]), **({"t": Floats(np.hstack([Tg, w[:, None]])[o])} if m in TEX else {}),
                              "c": C4(np.array(f["c"])[o]), "u": V2(UV[o])})
            parts.append({"name": name, "pos": [float(x) for x in p["pos"]], "surf": surfs})
        A = np.concatenate(V_all)
        return {"parts": parts, "lo": [float(x) for x in A.min(0)], "hi": [float(x) for x in A.max(0)],
                "col": [[float(x) for x in c] for c in s.col]}
