"""Closes the slits at the joints between the Flagship's rooms with thin boxes, seen but not walked into.

  python3 art/flagship/source/gapfill.py [ship folder]

Writes models/gapfill.glb and its line in hellforge-data.json; the line in ship.txt is `look tg/flagship/gapfill`. The
places are those gaps.py found in the room models (Build 32 showed space between the launch bay and the hangar), so
run gaps.py again when a room changes. Needs numpy only."""
import json
import struct
import sys
from pathlib import Path

import numpy as np

SHIP = Path(sys.argv[1] if len(sys.argv) > 1 else "ships/flagship")
SPACE = "tg/flagship"
MATERIAL = "wall_dark"
UV = 2.0  # metres of wall per repeat of the texture

# centre, full size; ship coordinates relative to the origin (x to starboard, y to the bow, z up)
BOXES = []


def wall_pair(x, y0, y1, z, wide, high, top, deep):
    """A doorway along y: a lining behind each side wall and one over the ceiling."""
    BOXES.append(((x, y0, z), (wide, 0.16, high)))
    BOXES.append(((x, y1, z), (wide, 0.16, high)))
    BOXES.append(((x, (y0 + y1) / 2, top), (wide, deep, 0.16)))


for x in (-13, 13):
    wall_pair(x, -28.265, -19.735, 3.1, 2.08, 6.44, 6.265, 8.62)
    wall_pair(x, -72.265, -63.735, 3.1, 2.08, 6.44, 6.265, 8.62)
for x in (-47, 47):
    wall_pair(x, -72.265, -63.735, 3.1, 2.08, 6.44, 6.265, 8.62)
wall_pair(-47, -28.265, -19.735, 3.1, 2.08, 6.44, 6.265, 8.62)
wall_pair(47, -28.265, -19.735, 2.6, 2.08, 5.44, 5.265, 8.62)
for x in (-21, 21):
    wall_pair(x, 0.535, 5.065, 2.3, 2.08, 4.84, 4.665, 4.62)
# the concourse's way into the launch bay and the launch bay's into the hangar run the other way
BOXES += [((-7.265, -91, 4.1), (0.16, 2.08, 8.44)), ((7.265, -91, 4.1), (0.16, 2.08, 8.44)), ((0, -91, 8.265), (14.62, 2.08, 0.16))]
BOXES += [((-8.265, -148, 0.6), (0.16, 4.08, 9.44)), ((8.265, -148, 0.6), (0.16, 4.08, 9.44)),
          ((0, -149.765, -4.0735), (16.62, 0.51, 0.153)), ((0, -146.235, -4.0735), (16.62, 0.51, 0.153)),
          ((0, -148, 5.265), (16.62, 4.08, 0.16))]


def main():
    positions, normals, uvs, indices = [], [], [], []
    for centre, size in BOXES:
        low, high = np.array(centre) - np.array(size) / 2, np.array(centre) + np.array(size) / 2
        for axis in range(3):
            for side in (0, 1):
                a, b = (axis + 1) % 3, (axis + 2) % 3
                corners = []
                for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = np.empty(3)
                    p[axis] = (high if side else low)[axis]
                    p[a], p[b] = (high if i else low)[a], (high if j else low)[b]
                    corners.append(p)
                if not side:
                    corners.reverse()
                n = np.zeros(3)
                n[axis] = 1 if side else -1
                first = len(positions)
                for p in corners:
                    positions.append((p[0], p[2], -p[1]))  # glTF is Y up
                    normals.append((n[0], n[2], -n[1]))
                    uvs.append((p[a] / UV, p[b] / UV))
                indices += [first, first + 1, first + 2, first, first + 2, first + 3]

    parts = [np.array(positions, "<f4"), np.array(normals, "<f4"), np.array(uvs, "<f4"), np.array(indices, "<u2")]
    binary, views = b"", []
    for part in parts:
        views.append({"buffer": 0, "byteOffset": len(binary), "byteLength": part.nbytes})
        binary += part.tobytes() + b"\0" * (-part.nbytes % 4)
    count = len(positions)
    model = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": "body", "mesh": 0}],
             "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
             "materials": [{"name": MATERIAL}], "buffers": [{"byteLength": len(binary)}], "bufferViews": views,
             "accessors": [
                 {"bufferView": 0, "componentType": 5126, "count": count, "type": "VEC3",
                  "min": parts[0].min(0).tolist(), "max": parts[0].max(0).tolist()},
                 {"bufferView": 1, "componentType": 5126, "count": count, "type": "VEC3"},
                 {"bufferView": 2, "componentType": 5126, "count": count, "type": "VEC2"},
                 {"bufferView": 3, "componentType": 5123, "count": len(indices), "type": "SCALAR"}]}
    text = json.dumps(model, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    (SHIP / "models" / "gapfill.glb").write_bytes(
        struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(binary)) + struct.pack("<I4s", len(text), b"JSON") + text
        + struct.pack("<I4s", len(binary), b"BIN\0") + binary)

    data = SHIP / "hellforge-data.json"
    lines = [l for l in data.read_text().splitlines() if f'"{SPACE}/gapfill"' not in l]
    (before,) = [i for i, l in enumerate(lines) if f'"{SPACE}/concourse"' in l and '"model"' in l]
    entry = {"model": "models/gapfill.glb", "name": f"{SPACE}/gapfill", "materials": {MATERIAL: f"{SPACE}/m_{MATERIAL}"}}
    indent = lines[before][:len(lines[before]) - len(lines[before].lstrip())]
    lines.insert(before, indent + json.dumps(entry) + ",")
    data.write_text("\n".join(lines) + "\n")
    json.loads(data.read_text())
    print("models/gapfill.glb:", len(BOXES), "boxes")


main()
