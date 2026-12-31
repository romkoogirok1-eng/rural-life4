# Кодування у формат Godot 3 var2bytes (швидке завантаження мешів без імпорту)
import struct, numpy as np

class Bytes:
    def __init__(s, a): s.a = np.asarray(a, np.uint8).reshape(-1)
class Floats:      # PoolRealArray
    def __init__(s, a): s.a = np.asarray(a, "<f4").reshape(-1)
class Ints:        # PoolIntArray
    def __init__(s, a): s.a = np.asarray(a, "<i4").reshape(-1)
class V2:
    def __init__(s, a): s.a = np.asarray(a, "<f4").reshape(-1, 2)
class V3:
    def __init__(s, a): s.a = np.asarray(a, "<f4").reshape(-1, 3)
class C4:
    def __init__(s, a): s.a = np.asarray(a, "<f4").reshape(-1, 4)

def enc(v, out):
    h = lambda t: out.append(struct.pack("<i", t))
    if v is None: h(0)
    elif isinstance(v, (bool, np.bool_)): h(1); out.append(struct.pack("<i", int(v)))
    elif isinstance(v, (int, np.integer)): h(2); out.append(struct.pack("<i", int(v)))
    elif isinstance(v, (float, np.floating)): h(3); out.append(struct.pack("<f", float(v)))
    elif isinstance(v, str):
        b = v.encode(); h(4); out.append(struct.pack("<i", len(b)) + b + b"\0" * ((4 - len(b) % 4) % 4))
    elif isinstance(v, dict):
        h(18); out.append(struct.pack("<i", len(v)))
        for k, x in v.items(): enc(k, out); enc(x, out)
    elif isinstance(v, (list, tuple)):
        h(19); out.append(struct.pack("<i", len(v)))
        for x in v: enc(x, out)
    else:
        if isinstance(v, Bytes):
            h(20); out.append(struct.pack("<i", len(v.a))); out.append(v.a.tobytes() + b"\0" * ((4 - len(v.a) % 4) % 4)); return
        t = {Ints: 21, Floats: 22, V2: 24, V3: 25, C4: 26}[type(v)]
        h(t); a = v.a
        if a.dtype.kind == "f":   # точність 1 мм: файли значно краще стискаються
            a = (np.round(a * 1024.0) / 1024.0).astype("<f4")
        out.append(struct.pack("<i", len(v.a))); out.append(a.tobytes())

def save(path, v):
    out = []; enc(v, out)
    with open(path, "wb") as f: f.write(b"".join(out))
