"""Puts the Flagship's stand-in for the game's ship in the pod launch scene into the ship.

  python3 art/flagship/source/scene_hulls.py <folder with se_destroyer_spacebattle.glb> [ship folder]

Writes models/scene_launch.glb and its line in hellforge-data.json. The textures and materials are the ones of the hull
seen from aboard (hull_aboard.py), so run that first. The line in ship.txt is `scene se_destroyer_spacebattle
tg/flagship/scene_launch`. The jump scene's unit has joints known only by hash, so it is not put in yet."""
import json
import struct
import sys
from pathlib import Path

SOURCE = Path(sys.argv[1])
SHIP = Path(sys.argv[2] if len(sys.argv) > 2 else "ships/flagship")
SPACE = "tg/flagship"

raw = (SOURCE / "se_destroyer_spacebattle.glb").read_bytes()
size = struct.unpack("<I", raw[12:16])[0]
model = json.loads(raw[20:20 + size])
rest = raw[20 + size:]

# one material per kind of paint (the export has a copy for each level of detail), and no textures inside
kinds = [m["name"].split(".")[0] for m in model["materials"]]
names = list(dict.fromkeys(kinds))
for mesh in model["meshes"]:
    for part in mesh["primitives"]:
        part["material"] = names.index(kinds[part["material"]])
model["materials"] = [{"name": n} for n in names]
for key in ("textures", "images", "samplers"):
    model.pop(key, None)
for node in model["nodes"]:
    if "mesh" in node:  # body, body_lod1, body_lod2
        node["name"] = node["name"].replace("g_flagship", "body").replace("_LOD", "_lod")

# HellForge adds the root joint itself, so the export's own two top nodes go; the turn the root carried moves to its children
nodes = model["nodes"]
top = model["scenes"][0]["nodes"]
(wrapper,) = top
(root,) = [c for c in nodes[wrapper]["children"] if nodes[c].get("name") == "StingrayEntityRoot"]
for child in nodes[root].get("children", []):
    assert "rotation" not in nodes[child] or nodes[child]["rotation"] == [0, 0, 0, 1]
    assert "matrix" not in nodes[child] and not any(nodes[child].get("translation", []))
    nodes[child]["rotation"] = nodes[root]["rotation"]
roots = nodes[root].get("children", []) + [c for c in nodes[wrapper]["children"] if c != root]
kept = [i for i in range(len(nodes)) if i not in (wrapper, root)]
number = {old: new for new, old in enumerate(kept)}
model["nodes"] = [nodes[i] for i in kept]
for node in model["nodes"]:
    if "children" in node:
        node["children"] = [number[c] for c in node["children"]]
model["scenes"][0]["nodes"] = [number[i] for i in roots]

text = json.dumps(model, separators=(",", ":")).encode()
text += b" " * (-len(text) % 4)
out = struct.pack("<4sII", b"glTF", 2, 20 + len(text) + len(rest)) + struct.pack("<I4s", len(text), b"JSON") + text + rest
(SHIP / "models" / "scene_launch.glb").write_bytes(out)

data = SHIP / "hellforge-data.json"
lines = [l for l in data.read_text().splitlines() if f'"{SPACE}/scene_launch"' not in l]
last = max(i for i, l in enumerate(lines) if f'"{SPACE}/aboard_' in l)
entry = {"model": "models/scene_launch.glb", "name": f"{SPACE}/scene_launch", "lods": [1, 0.3, 0.1],
         "materials": {n: f"{SPACE}/m_{n}" for n in names}, "physics": "0x0C6567F9E37920E1"}
indent = lines[last][:len(lines[last]) - len(lines[last].lstrip())]
lines[last] = lines[last].rstrip(",") + ","
if not lines[last + 1].lstrip().startswith("]"):
    entry_end = ","
else:
    entry_end = ""
lines.insert(last + 1, indent + json.dumps(entry) + entry_end)
data.write_text("\n".join(lines) + "\n")
json.loads(data.read_text())
print("models/scene_launch.glb", len(out), "bytes;", len(names), "materials")
