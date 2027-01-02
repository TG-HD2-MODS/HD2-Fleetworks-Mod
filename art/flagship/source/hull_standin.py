"""Makes a small copy of the Flagship's finished outside, the size of the game's hull by the ship area.

  python3 art/flagship/source/hull_standin.py <folder of the finished outside (final/2k)> [ship folder]

Writes models/hull_standin.glb and textures/hull_*.png and puts both in hellforge-data.json. Run it again after
"ship.py art", which makes that file and both folders anew. Needs numpy, scipy, Pillow and meshoptimizer, no Blender.

The ship is scaled evenly to 226 m over everything, antennas too, with its stern and its lowest point where the
game's hull (content/env_ship/hangar/se_destroyer_shiphub) has them. The game hangs its turrets and rocket launchers
on joints of that hull, so the same joints are here at the same places. They do not scale with the ship.

The rooms do not scale either and reach through so small a hull, so it is cut away around each of them.
"""
import ctypes, json, struct, sys
from pathlib import Path

import meshoptimizer as mo
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

SOURCE, SHIP = Path(sys.argv[1]), Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).parents[3] / "ships/flagship")
UNITS = {"hull": (0, 0, 0), "citadel": (0, 0, 0), "guns": (0, 0, 0), "systems": (0, 0, 0), "bow_gun": (0, 10, -900)}  # where each stands, glTF axes
LENGTH, STERN, BOTTOM = 226.0, 101.611, -13.524  # the game's hull, metres from its origin, glTF axes (bow to -Z)
LEVELS = [(44000, 0.3, 0.9, 1), (13000, 1.5, 2.5, 0.3), (4000, 3.0, 4.0, 0.1)]  # triangles, how far a surface may move, the smallest part kept (metres), share of the screen
SMALL = ("hull_lights", "hull_paint_yellow")  # lit windows and the letters of the name: smaller parts are kept, and closer to their shape
HULL_AT, MARGIN = np.array([0, 0, 20]), 0.5  # where the game puts the hull; how far it stays from a room
SPACE = "tg/flagship"
LARGE = ("hull_dark_albedo", "hull_light_albedo", "facade_albedo")  # 512 px, the others 256

# The joints of the game's hull: name, parent, position, turn (x y z w), in the game's own axes (Z up, +Y to the bow).
JOINTS = [
    ("FbxAxisSystem_ConvertNode", None, (0, 0, 0), None),
    ("se_destroyer_shiphub", "FbxAxisSystem_ConvertNode", (0, 0, 0), None),
    ("shadow_mesh", "se_destroyer_shiphub", (0, 0, 0), None),
    ("g_se_destroyer_shiphub_shadow", "shadow_mesh", (0.022077637, 11.40874, 5.7836704), None),
    ("hub_join01tl67p3", "shadow_mesh", (0, 14.606461, -7.2211933), None),
    ("skeleton", "se_destroyer_shiphub", (0, 0, 0), None),
    ("root", "skeleton", (0, 0, 0), None),
    ("boss", "root", (0, 12.135593, 11.4289255), None),
    ("r_turret", "boss", (10.14397, 51.060345, -5.6564054), None),
    ("r_turret_yaw", "r_turret", (0, 0, -0.47026014), None),
    ("r_turret_pitch", "r_turret_yaw", (-1.2411242, -0.0040245056, -3.0662236), (0.30470863, 0.0016403758, 0.95243037, -0.005127337)),
    ("r_turret_barrel", "r_turret_pitch", (-4.8957148, 0.00047302246, 0.025627136), None),
    ("l_turret", "boss", (-10.14397, 51.060345, -5.6564054), None),
    ("l_turret_yaw", "l_turret", (0, 0, -0.47026014), None),
    ("l_turret_pitch", "l_turret_yaw", (1.2411242, -0.0040245056, -3.0662236), (-0.0016403758, -0.30470863, -0.005127337, 0.9524304)),
    ("l_turret_barrel", "l_turret_pitch", (-4.859761, 0, 0), None),
    ("r_rocket_launcher", "boss", (10.1439705, 36.7395, -5.656408), None),
    ("r_rocket_launcher_yaw", "r_rocket_launcher", (0, 0, -0.47025776), None),
    ("r_rocket_launcher_pitch", "r_rocket_launcher_yaw", (-0.89018345, 0, -3.1293046), (0.24213557, 0, 0.97024244, 0)),
    ("r_rocket_launcher_slide", "r_rocket_launcher_pitch", (0, 0, 0), None),
    ("l_rocket_launcher", "boss", (-10.1439705, 36.7395, -5.656408), None),
    ("l_rocket_launcher_yaw", "l_rocket_launcher", (0, 0, -0.47025776), None),
    ("l_rocket_launcher_pitch", "l_rocket_launcher_yaw", (0.89018345, 0, -3.1293046), (0, -0.24324693, 0, 0.9699644)),
    ("l_rocket_launcher_slide", "l_rocket_launcher_pitch", (0, 0, 0), None),
    ("navigation", "se_destroyer_shiphub", (0, 0, 0), None),
    ("collision", "se_destroyer_shiphub", (0, 0, 0), None),
    ("game_mesh", "se_destroyer_shiphub", (0, 0, 0), None),
    ("g_se_destroyer_lights", "game_mesh", (0, 0, 0), None),
    ("g_se_destroyer_shiphub_LOD2", "game_mesh", (0.022077637, 11.409433, 5.725728), None),
    ("g_se_destroyer_shiphub_LOD1", "game_mesh", (0.022077637, 11.409433, 5.725728), None),
    ("g_se_destroyer_shiphub", "game_mesh", (0.022077637, 11.40874, 5.725728), None),
    # These five have no name in the game's files; the names here hash to the same numbers.
    ("hub_join00awjuyk", "game_mesh", (-19.432, 2.385, 5.95), None),
    ("hub_join01st94ew", "game_mesh", (-19.432, 1.3, -5.092), None),
    ("hub_join00aquogj", "game_mesh", (19.432, 2.385, 5.95), None),
    ("hub_join05iza5bz", "game_mesh", (19.432, 1.3, -5.092), None),
    ("voice", None, (0, 14.24103, 4.87862), None),
]


def read(path):
    """{material: (corners as x y z, normal, uv; triangles)} of the finest level."""
    b = path.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    doc, data = json.loads(b[20:20 + n]), b[28 + n:]

    def array(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        kind, k = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]], {"VEC3": 3, "VEC2": 2, "SCALAR": 1}[a["type"]]
        return np.frombuffer(data, kind, a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)

    mesh = doc["meshes"][next(n["mesh"] for n in doc["nodes"] if n["name"] == "body")]
    for p in mesh["primitives"]:
        yield doc["materials"][p["material"]]["name"], np.hstack([array(p["attributes"][k]) for k in ("POSITION", "NORMAL", "TEXCOORD_0")]).astype(np.float64), array(p["indices"]).ravel().astype(np.uint32)


def direction(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smallest_and_largest(part, n, values):
    """Of each part, from a value for each corner of its triangles."""
    low, high = np.full((n, values.shape[1]), np.inf), np.full((n, values.shape[1]), -np.inf)
    np.minimum.at(low, part, values)
    np.maximum.at(high, part, values)
    return low, high


class Surface:
    """One material's triangles over shared points, so that they can be thinned: in the file every face has corners of its own."""

    def __init__(self, corners, tris):
        self.points, same = np.unique(np.round(corners[:, :3], 4), axis=0, return_inverse=True)
        t = same.ravel()[tris].reshape(-1, 3)
        whole = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])
        self.tris, self.uv, n = t[whole], corners[tris, 6:8].reshape(-1, 3, 2)[whole], len(self.points)
        t = self.tris
        self.normal = self.normals(t)
        _, part = connected_components(coo_matrix((np.ones(2 * len(t)), (t[:, :2].T.ravel(), t[:, 1:].T.ravel())), (n, n)), directed=False)
        self.part = part[t[:, 0]]
        low, high = smallest_and_largest(part[t.ravel()], n, self.points[t.ravel()])
        self.size = np.linalg.norm(high[self.part] - low[self.part], axis=1)
        self.uv_low, self.uv_high = smallest_and_largest(part[t.ravel()], n, self.uv.reshape(-1, 2))

    def normals(self, t):
        a, b, c = (self.points[t[:, k]] for k in range(3))
        return direction(np.cross(b - a, c - a))

    def thin(self, kept, error, share):
        """Fewer triangles out of the kept ones; no surface moves farther than `error` metres. Returns corners and triangles for the file."""
        size, source = ctypes.c_size_t, self.tris[kept].ravel().astype(np.uint32)  # the package hands plain numbers on with the wrong width, and a float not at all
        out = np.zeros(len(source), np.uint32)
        n = mo.simplify(out, source, np.ascontiguousarray(self.points, np.float32), index_count=size(len(source)), vertex_count=size(len(self.points)), vertex_positions_stride=size(12),
                        target_index_count=size(max(36, int(len(source) * share) // 3 * 3)), target_error=ctypes.c_float(error), options=ctypes.c_uint(mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE))
        t = out[:n].reshape(-1, 3).astype(int)
        return self.dress(t, self.origin(t, kept))

    def origin(self, t, kept):
        """For each new triangle, the old one it lies on: one that has a corner of it and faces the same way."""
        normal, t0 = self.normals(t), self.tris[kept]
        order = np.argsort(t0.ravel(), kind="stable")
        owner, first = kept[order // 3], np.searchsorted(t0.ravel()[order], np.arange(len(self.points) + 1))
        best, score = np.full(len(t), kept[0]), np.full(len(t), -np.inf)
        for k in range(3):
            many = first[t[:, k] + 1] - first[t[:, k]]
            for i in range(many.max()):
                here = np.flatnonzero(many > i)
                old = owner[first[t[here, k]] + i]
                good = (normal[here] * self.normal[old]).sum(1)
                better = good > score[here] + 1e-6
                best[here[better]], score[here[better]] = old[better], good[better]
        return best

    def dress(self, t, old):
        """Texture as on the old triangle, kept inside what its part used; normals rounded over edges of less than 35 degrees."""
        p, q = self.points[t], self.points[self.tris[old]]
        e1, e2, d = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0], p - q[:, :1]
        a, b, c = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
        x, y = (d * e1[:, None]).sum(2), (d * e2[:, None]).sum(2)
        under = np.maximum(a * c - b * b, 1e-12)[:, None]
        u, v = (c[:, None] * x - b[:, None] * y) / under, (a[:, None] * y - b[:, None] * x) / under
        w = self.uv[old]
        uv = w[:, :1] + u[..., None] * (w[:, 1:2] - w[:, :1]) + v[..., None] * (w[:, 2:3] - w[:, :1])
        uv = np.clip(uv, self.uv_low[self.part[old]][:, None], self.uv_high[self.part[old]][:, None])
        face = self.normals(t)
        a, b = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
        area = np.linalg.norm(np.cross(a, b), axis=1)
        at = t.ravel()
        order = np.argsort(at, kind="stable")
        first = np.searchsorted(at[order], np.arange(len(self.points) + 1))
        mine, total = np.repeat(face, 3, 0), np.zeros((len(at), 3))
        many = first[at + 1] - first[at]
        for i in range(many.max()):
            here = np.flatnonzero(many > i)
            other = order[first[at[here]] + i] // 3
            near = (mine[here] * face[other]).sum(1) > np.cos(np.radians(35))
            total[here[near]] += face[other[near]] * area[other[near], None]
        # rounded to 2 mm and the like, so that corners are shared and the zip is smaller
        rows = np.hstack([np.round(p.reshape(-1, 3) * 512) / 512, np.round(direction(total) * 128) / 128, np.round(uv.reshape(-1, 2) * 1024) / 1024])
        rows, index = np.unique(rows, axis=0, return_inverse=True)
        return rows, index.ravel()


def rooms():
    """The box around each room with the margin, as seen from the hull, glTF axes."""
    x, y, z = next([float(v) for v in l.split()[1:4]] for l in (SHIP / "ship.txt").read_text().splitlines() if l.startswith("origin ")) - HULL_AT
    for path in sorted((SHIP / "models").glob("*.glb")):
        if path.name != "hull_standin.glb":
            at = np.vstack([c[:, :3] for _, c, _ in read(path)]) + (x, z, -y)
            yield at.min(0) - MARGIN, at.max(0) + MARGIN


def outside(shape, low, high):
    """What is left of a flat shape (its corners in a row) outside a box: itself, or the pieces around the box."""
    pieces, inside = [], shape
    for axis in range(3):
        for way, edge in ((1, low[axis]), (-1, -high[axis])):
            far = inside[:, axis] * way - edge  # above 0: on the box's side
            if (far <= 0).all():
                return [shape]
            if (far >= 0).all():
                continue
            on, off = [], []
            for i, j in zip(range(len(inside)), [*range(1, len(inside)), 0]):
                (on if far[i] >= 0 else off).append(inside[i])
                if far[i] == 0:
                    off.append(inside[i])
                if far[i] * far[j] < 0:
                    cut = inside[i] + (inside[j] - inside[i]) * far[i] / (far[i] - far[j])
                    on.append(cut)
                    off.append(cut)
            pieces.append(np.array(off))
            inside = np.array(on)
    return pieces


def clear(corners, index, boxes):
    """Cuts the boxes out of a surface."""
    t = corners[index].reshape(-1, 3, 8)
    for low, high in boxes:
        near = ((t[:, :, :3].max(1) > low) & (t[:, :, :3].min(1) < high)).all(1)
        new = [np.stack([p[0], p[k], p[k + 1]]) for tri in t[near] for p in outside(tri, low, high) for k in range(1, len(p) - 1)]
        t = np.concatenate([t[~near], np.array(new).reshape(-1, 3, 8)])
    t = t[np.linalg.norm(np.cross(t[:, 1, :3] - t[:, 0, :3], t[:, 2, :3] - t[:, 0, :3]), axis=1) > 1e-5]
    rows, index = np.unique(np.round(t.reshape(-1, 8) * 4096) / 4096, axis=0, return_inverse=True)
    return rows, index.ravel()


def level(whole, count, error, least):
    kept = {m: np.flatnonzero(s.size >= least * (.4 if m in SMALL else 1)) for m, s in whole.items()}
    share = count / sum(map(len, kept.values()))
    made = {m: clear(*whole[m].thin(k, error * (.1 if m in SMALL else 1), share), BOXES) for m, k in kept.items() if len(k)}
    return {m: (c, t) for m, (c, t) in made.items() if len(t)}


def write(path, levels):
    blob, views, accessors = bytearray(), [], []

    def add(a, target, kind, component, bounds=False):
        blob.extend(b"\0" * (-len(blob) % 4))
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target})
        blob.extend(a.tobytes())
        accessors.append({"bufferView": len(views) - 1, "componentType": component, "count": len(a), "type": kind})
        if bounds:
            accessors[-1] |= {"min": a.min(0).tolist(), "max": a.max(0).tolist()}
        return len(accessors) - 1

    names = sorted({m for l in levels for m in l})
    meshes, nodes = [], []
    for i, parts in enumerate(levels):
        prims = []
        for m, (c, t) in parts.items():
            wide = len(c) > 65535
            prims.append({"attributes": {"POSITION": add(c[:, :3].astype("<f4"), 34962, "VEC3", 5126, True), "NORMAL": add(c[:, 3:6].astype("<f4"), 34962, "VEC3", 5126),
                                         "TEXCOORD_0": add(c[:, 6:8].astype("<f4"), 34962, "VEC2", 5126)},
                          "indices": add(t.astype("<u4" if wide else "<u2"), 34963, "SCALAR", 5125 if wide else 5123), "material": names.index(m)})
        nodes.append({"name": f"body_lod{i}" if i else "body", "mesh": i})
        meshes.append({"primitives": prims})
    roots, at = list(range(len(nodes))), {}
    for name, parent, (x, y, z), turn in JOINTS:  # HellForge turns (x, y, z) to (x, -z, y), so this turns them the other way
        at[name] = len(nodes)
        nodes.append({"name": name})
        if any((x, y, z)):
            nodes[-1]["translation"] = [x, z, -y]
        if turn:
            nodes[-1]["rotation"] = [turn[0], turn[2], -turn[1], turn[3]]
        (nodes[at[parent]].setdefault("children", []) if parent else roots).append(at[name])
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": roots}], "nodes": nodes, "meshes": meshes, "materials": [{"name": m} for m in names],
           "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    blob.extend(b"\0" * (-len(blob) % 4))
    path.write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(blob)) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(blob), 0x004E4942) + blob)
    return names


def material(name):
    """hull_dark stays hull_dark, steel becomes hull_steel: the rooms have a steel of their own."""
    return name if name.startswith("hull_") else f"hull_{name}"


def spec(names):
    """Puts the materials and the model into hellforge-data.json, in place of any from an earlier run."""
    file = SHIP / "hellforge-data.json"
    res = []
    for m in names:
        for kind, form in (("albedo", "bc1"), ("mra", "bc1"), ("normal", "bc5")):
            res.append({"texture": f"textures/{m}_{kind}.png", "name": f"{SPACE}/{m}_{kind}", "format": form})
        res.append({"type": "material", "copy": "0xCCCD68522D7E714E", "name": f"{SPACE}/m_{m}",
                    "textures": {"0xAC652E43": f"{SPACE}/{m}_albedo", "0x756F6FA6": f"{SPACE}/{m}_mra", "0xCAED6CD6": f"{SPACE}/{m}_normal"}})
    res.append({"model": "models/hull_standin.glb", "name": f"{SPACE}/hull_standin", "lods": [l[3] for l in LEVELS], "materials": {m: f"{SPACE}/m_{m}" for m in names}})
    old = [l for l in file.read_text().splitlines() if f'"{SPACE}/hull_' not in l and f'"{SPACE}/m_hull_' not in l]
    end = old.index("    ] }")
    old[end - 1] = old[end - 1].rstrip(",") + ","
    old[end:end] = [f"        {json.dumps(r)}," for r in res[:-1]] + [f"        {json.dumps(res[-1])}"]
    json.loads("\n".join(old))
    file.write_text("\n".join(old) + "\n")


BOXES = list(rooms())
whole = {}
for unit, place in UNITS.items():
    for m, c, t in read(SOURCE / "models" / f"flagship_{unit}.glb"):
        c[:, :3] += place
        whole.setdefault(material(m), []).append((c, t))
for m, parts in whole.items():
    first = np.cumsum([0] + [len(c) for c, _ in parts])
    whole[m] = np.vstack([c for c, _ in parts]), np.concatenate([t + f for (_, t), f in zip(parts, first)]).astype(np.uint32)
low, high = (f([f(c[:, :3], 0) for c, _ in whole.values()], 0) for f in (np.min, np.max))
scale = LENGTH / (high[2] - low[2])
move = np.array([0, BOTTOM - low[1] * scale, STERN - high[2] * scale])
for c, _ in whole.values():
    c[:, :3] = c[:, :3] * scale + move
whole = {m: Surface(c, t) for m, (c, t) in whole.items()}
print(f"scale {scale:.5f}, from {low * scale + move} to {high * scale + move}, size {(high - low) * scale}")

levels = []
for count, error, least, _ in LEVELS:
    levels.append(level(whole, count, error, least))
    print(f"level {len(levels) - 1}: {sum(len(t) for _, t in levels[-1].values()) // 3} triangles, {sum(len(c) for c, _ in levels[-1].values())} corners")
names = write(SHIP / "models/hull_standin.glb", levels)
for m in names:
    for kind in ("albedo", "mra", "normal"):
        source = next(p for p in (SOURCE / f"textures/{n}_{kind}.png" for n in (m, m.removeprefix("hull_"))) if p.is_file())
        side = 512 if f"{m}_{kind}" in LARGE or f"{m.removeprefix('hull_')}_{kind}" in LARGE else 256
        Image.open(source).convert("RGB").resize((side, side), Image.LANCZOS).save(SHIP / f"textures/{m}_{kind}.png", optimize=True)
spec(names)
size = (SHIP / "models/hull_standin.glb").stat().st_size + sum((SHIP / f"textures/{m}_{k}.png").stat().st_size for m in names for k in ("albedo", "mra", "normal"))
print(f"{size / 1e6:.1f} MB with its textures")
