"""Puts the light copy of the Flagship's finished outside into the ship, full size, to be seen from aboard.

  python3 art/flagship/source/hull_aboard.py <folder with aboard_*.glb and textures/> [ship folder]

Writes models/aboard_*.glb and textures/hull_*.png, their lines in hellforge-data.json and the "outside" lines of
ship.txt. Run it again after "ship.py art", which makes those files and folders anew.
"""
import json, shutil, struct, sys
from pathlib import Path

SOURCE, SHIP = Path(sys.argv[1]), Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).parents[3] / "ships/flagship")
UNITS = ("hull", "citadel", "guns", "systems", "bow_gun")
AT = "0 1137.5 423.6"   # where the design's origin lies in the world, for the ship's "origin 0 0.5 19.6"
SPACE = "tg/flagship"
LODS = [1, 0.3, 0.1]    # share of the screen from which each level of detail is drawn

res, seen = [], set()
for unit in UNITS:
    source = SOURCE / f"aboard_{unit}.glb"
    b = source.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    doc = json.loads(b[20:20 + n])
    for node in doc["nodes"]:   # Blender ends a name it has seen before with .001, and the framework asks for "body"
        node["name"] = node["name"].split(".")[0]
    head = json.dumps(doc, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    out = struct.pack("<I4s", len(head), b"JSON") + head + b[20 + n:]
    (SHIP / "models" / source.name).write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(out)) + out)
    names = [m["name"] for m in doc["materials"]]
    for m in names:
        if m in seen:
            continue
        seen.add(m)
        for kind, form in (("albedo", "bc1"), ("mra", "bc1"), ("normal", "bc5")):
            shutil.copy(SOURCE / f"textures/{m}_{kind}.png", SHIP / "textures")
            res.append({"texture": f"textures/{m}_{kind}.png", "name": f"{SPACE}/{m}_{kind}", "format": form})
        res.append({"type": "material", "copy": "0xCCCD68522D7E714E", "name": f"{SPACE}/m_{m}",
                    "textures": {"0xAC652E43": f"{SPACE}/{m}_albedo", "0x756F6FA6": f"{SPACE}/{m}_mra", "0xCAED6CD6": f"{SPACE}/{m}_normal"}})
    res.append({"model": f"models/aboard_{unit}.glb", "name": f"{SPACE}/aboard_{unit}", "lods": LODS, "materials": {m: f"{SPACE}/m_{m}" for m in names}})

data = SHIP / "hellforge-data.json"
old = [l for l in data.read_text().splitlines() if not any(k in l for k in (f'"{SPACE}/hull_', f'"{SPACE}/m_hull_', f'"{SPACE}/aboard_'))]
end = old.index("    ] }")
old[end - 1] = old[end - 1].rstrip(",") + ","
old[end:end] = [f"        {json.dumps(r)}," for r in res[:-1]] + [f"        {json.dumps(res[-1])}"]
json.loads("\n".join(old))
data.write_text("\n".join(old) + "\n")

text = SHIP / "ship.txt"
lines = text.read_text().splitlines()
at = next(i for i, l in enumerate(lines) if l.startswith("outside "))
rest = [l for l in lines if not l.startswith("outside ")]
rest[at:at] = [f"outside {SPACE}/aboard_{u} {AT}" for u in UNITS]
text.write_text("\n".join(rest) + "\n")
print(len(UNITS), "units,", len(seen), "materials")
import hull_clear
hull_clear.main(SHIP)
