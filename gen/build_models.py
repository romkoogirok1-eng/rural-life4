import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gdbin
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "models")
os.makedirs(OUT, exist_ok=True)

def emit(models, ao=True):
    info = {}
    for name, m in models.items():
        if ao and not name.startswith(("tree_", "crop_", "card_", "bush_", "person")):
            m.bake_ao()
        d = m.data()
        gdbin.save(f"{OUT}/{name}.bin", d)
        info[name] = (m.tri_count(), d["lo"], d["hi"])
    return info

if __name__ == "__main__":
    t = time.time(); info = {}
    mods = sys.argv[1:] or ["buildings", "vehicles", "nature"]
    for mod in mods:
        M = __import__(mod)
        fn = {"buildings": "all_buildings", "vehicles": "all_vehicles", "nature": "all_nature"}[mod]
        info.update(emit(getattr(M, fn)()))
    for k, (n, lo, hi) in info.items():
        print(f"{k}:{n} {hi[0]-lo[0]:.1f}x{hi[1]-lo[1]:.1f}x{hi[2]-lo[2]:.1f}", end="; ")
    print("\nsec", round(time.time() - t), "models", len(info))
