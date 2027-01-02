"""Cuts the outside copy of the hull away wherever a room is.

  python3 art/flagship/source/hull_clear.py [ship folder]

The hull was drawn with a hollow for the rooms that is lower than they are: flat plates ran through the launch bay stairs,
the concourse and the hangar door (seen in the game, Build 30). Every triangle of models/aboard_*.glb is clipped against
the box of each room model, and what lies inside is dropped. hull_aboard.py runs this at its end; running it twice does
no harm.
"""
import json, struct, sys
from pathlib import Path

AT = (0.0, 0.0, 0.0)        # where the hull's origin lies among the rooms: set from ship.txt by main()
OVER = 0.2                  # metres a room's box is widened, for plates that lie on a wall
NEAR = 0.002                # nearer a face of the box than this counts as on it, not in it
TYPES = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def load(path):
    data = path.read_bytes()
    n = struct.unpack("<I", data[12:16])[0]
    return json.loads(data[20:20 + n]), data[28 + n:]


def read(doc, blob, index):
    a = doc["accessors"][index]
    view = doc["bufferViews"][a["bufferView"]]
    form, wide = TYPES[a["componentType"]], WIDE[a["type"]]
    size = struct.calcsize(form) * wide
    at = view.get("byteOffset", 0) + a.get("byteOffset", 0)
    step = view.get("byteStride") or size
    return [struct.unpack_from(f"<{wide}{form}", blob, at + i * step) for i in range(a["count"])]


def place(p):
    """A point of a model (y up) where it stands among the rooms (z up)."""
    return (p[0], -p[2], p[1])


def room_boxes(models):
    boxes = []
    for path in sorted(models.glob("*.glb")):
        if path.name.startswith(("aboard_", "scene_")):
            continue
        doc, blob = load(path)
        points = []
        for mesh in doc["meshes"]:
            for prim in mesh["primitives"]:
                a = doc["accessors"][prim["attributes"]["POSITION"]]
                points += [place(a["min"]), place(a["max"])]
        boxes.append(([min(p[k] for p in points) - OVER for k in range(3)], [max(p[k] for p in points) + OVER for k in range(3)]))
    return boxes


def cut(poly, box):
    """The parts of a polygon outside the box. A corner is a list of numbers that begins with its place in the model."""
    low, high = box
    at = lambda v: (v[0] + AT[0], -v[2] + AT[1], v[1] + AT[2])
    places = [at(v) for v in poly]
    if any(max(p[k] for p in places) <= low[k] + NEAR or min(p[k] for p in places) >= high[k] - NEAR for k in range(3)):
        return [poly]
    out, rest = [], poly
    for k in range(3):
        for bound, side in ((low[k], 1.0), (high[k], -1.0)):
            deep = [side * (at(v)[k] - bound) for v in rest]   # over 0: on the box's side of this face
            inside, outside = [], []
            for i, v in enumerate(rest):
                j = (i + 1) % len(rest)
                a, b = deep[i], deep[j]
                if a > NEAR:
                    inside.append(v)
                else:
                    outside.append(v)
                if (a > NEAR) != (b > NEAR) and a != b:
                    t = min(max(a / (a - b), 0.0), 1.0)
                    m = [x + (y - x) * t for x, y in zip(v, rest[j])]
                    inside.append(m)
                    outside.append(m)
            if len(outside) >= 3:
                out.append(outside)
            if len(inside) < 3:
                return out
            rest = inside
    return out   # what is left is inside the box


def clear(path, boxes):
    doc, blob = load(path)
    views, accessors, body = [], [], bytearray()

    def add(rows, form, kind, target, bounds=False):
        raw = b"".join(struct.pack(f"<{len(r)}{form}", *r) for r in rows)
        views.append({"buffer": 0, "byteOffset": len(body), "byteLength": len(raw), "target": target})
        body.extend(raw + b"\0" * (-len(raw) % 4))
        a = {"bufferView": len(views) - 1, "componentType": {"f": 5126, "H": 5123, "I": 5125}[form], "count": len(rows), "type": kind}
        if bounds:
            a["min"] = [min(c) for c in zip(*rows)]
            a["max"] = [max(c) for c in zip(*rows)]
        accessors.append(a)
        return len(accessors) - 1

    cuts = 0
    for mesh in doc["meshes"]:
        prims = []
        for prim in mesh["primitives"]:
            names = list(prim["attributes"])
            names.sort(key=lambda n: n != "POSITION")
            data = [read(doc, blob, prim["attributes"][n]) for n in names]
            corners = [[x for column in data for x in column[i]] for i in range(len(data[0]))]
            widths = [len(column[0]) for column in data]
            index = [r[0] for r in read(doc, blob, prim["indices"])]
            kept = []
            for t in range(0, len(index), 3):
                ids = index[t:t + 3]
                polys = [[corners[i] for i in ids]]
                for box in boxes:
                    polys = [q for p in polys for q in cut(p, box)]
                if len(polys) == 1 and polys[0] == [corners[i] for i in ids]:
                    kept += ids
                    continue
                cuts += 1
                for poly in polys:
                    first = len(corners)
                    corners += poly
                    for i in range(1, len(poly) - 1):
                        kept += [first, first + i, first + i + 1]
            if not kept:
                continue
            used = {old: new for new, old in enumerate(sorted(set(kept)))}
            rows = [corners[old] for old in used]
            attributes, at = {}, 0
            for name, wide in zip(names, widths):
                part = [tuple(r[at:at + wide]) for r in rows]
                attributes[name] = add(part, "f", {2: "VEC2", 3: "VEC3", 4: "VEC4"}[wide], 34962, name == "POSITION")
                at += wide
            form = "H" if len(rows) < 65536 else "I"
            prims.append({**prim, "attributes": attributes, "indices": add([(used[i],) for i in kept], form, "SCALAR", 34963)})
        if not prims:
            raise SystemExit(f"{path.name}: {mesh.get('name')} lies wholly in the rooms")
        mesh["primitives"] = prims
    if not cuts:
        return 0
    doc["bufferViews"], doc["accessors"], doc["buffers"] = views, accessors, [{"byteLength": len(body)}]
    head = json.dumps(doc, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    tail = struct.pack("<I4s", len(body), b"BIN\0") + bytes(body)
    out = struct.pack("<I4s", len(head), b"JSON") + head + tail
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(out)) + out)
    return cuts


def placed(ship):
    """The hull's place among the room models: its "outside" line, which is in the world, less the ship's "origin"."""
    lines = [l.split() for l in (ship / "ship.txt").read_text().splitlines()]
    origin = next(w[1:4] for w in lines if w[:1] == ["origin"])
    outside = next(w[2:5] for w in lines if w[:1] == ["outside"] and "/aboard_" in w[1])
    return tuple(float(a) - float(b) for a, b in zip(outside, origin))


def main(ship):
    global AT
    AT = placed(ship)
    print("hull at", AT, "among the rooms")
    boxes = room_boxes(ship / "models")
    for path in sorted((ship / "models").glob("aboard_*.glb")):
        print(path.name, clear(path, boxes), "triangles cut,", path.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parents[3] / "ships/flagship"))
