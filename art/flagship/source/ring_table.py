"""Turns the bridge's own war table into a ring around the game's war table, which stays in the middle of it.

  python3 art/flagship/source/ring_table.py [ship folder]

Changes models/bridge.glb, glow/bridge.obj and the table's lines in ship.txt. Needs numpy only, no Blender. Run it
again whenever the bridge has been exported anew; a table that is a ring already is left alone.

Rim, drum and foot keep their own width and only move inwards, so they look as they did; the flat tops and
bottoms, which were whole discs, get a hole. The step in the floor around the table becomes the ring's plinth.
"""
import json, struct, sys
from pathlib import Path

import numpy as np

CX, CY = 0.0, 15.0       # middle of the table, ship coordinates
HOLE = 1.32              # radius of the hole; its straight edges stay outside 1.3
OUTER, TOP = 2.1, 0.75   # nothing of the ring is farther out or higher: well under the game's map, at 1.24
TALL = 0.645             # the old table is 1.158 high with its lit labels
PANEL = 2.80             # the old panels' distance from the middle
OLD_REACH = 5.3          # the old table with its step in the floor
STEP = ([4.78, 4.92, 5.09, 5.20], [1.86, 1.96, 2.03, 2.09])  # the floor step and its light: old radius, new radius


def new_radius(r, z):
    return np.where(r > 4.5, np.interp(r, *STEP),           # floor step
           np.where(z > 1.0, r - 1.6,                       # rim
           np.where(r > 2.95, r - np.where(z < 0.5, 1.17, 1.19),   # foot, underside of the rim
                    np.interp(r, [2.66, 2.89], [1.66, 1.72]))))    # drum


def polar(p):
    x, y = p[:, 0] - CX, p[:, 1] - CY
    return np.hypot(x, y), np.arctan2(y, x)


def squeeze(p):
    r, a = polar(p)
    n = new_radius(r, p[:, 2])
    return np.c_[CX + n * np.cos(a), CY + n * np.sin(a), p[:, 2] * TALL]


def panels(p, rows, r, a, phase):
    """The twelve flat panels on the drum, with their bolts and slats: narrower, still flat, just clear of the drum."""
    c = phase + np.round((a[rows] - phase) / (np.pi / 6)) * np.pi / 6
    out, side = r[rows] * np.cos(a[rows] - c), r[rows] * np.sin(a[rows] - c)
    out, side = out - PANEL + 1.735, side * 1.735 / PANEL
    p[rows, 0] = CX + out * np.cos(c) - side * np.sin(c)
    p[rows, 1] = CY + out * np.sin(c) + side * np.cos(c)


def pieces(p, tri):
    """A number for every vertex, the same for all that hang together."""
    _, w = np.unique(p.round(4), axis=0, return_inverse=True)
    w = w.ravel()
    label, f = np.arange(w.max() + 1), w[tri]
    while True:
        q, low = label.copy(), label[f].min(1)
        for k in range(3):
            np.minimum.at(q, f[:, k], low)
        q = q[q]
        if (q == label).all():
            return label[w]
        label = q


def of_table(p, tri):
    """Which vertices belong to the old table, and the piece of each vertex."""
    part, (r, _) = pieces(p, tri), polar(p)
    n = part.max() + 1
    near, far, low, high = np.full(n, 1e9), np.zeros(n), np.full(n, 1e9), np.full(n, -1e9)
    np.minimum.at(near, part, r); np.maximum.at(far, part, r)
    np.minimum.at(low, part, p[:, 2]); np.maximum.at(high, part, p[:, 2])
    return ((near > 2.5) & (far < OLD_REACH) & (low > -0.005) & (high > 0.05) & (high < 1.3))[part], part


def move_whole(p, rows, angle):
    """Labels are moved, not squeezed, so that they can still be read."""
    p[rows, 0] -= 1.6 * np.cos(angle)
    p[rows, 1] -= 1.6 * np.sin(angle)
    p[rows, 2] *= TALL


def middle(a):
    return np.angle(np.exp(1j * a).mean())


def annulus(p, uv, rim, up):
    """A flat ring from the (already moved) rim to the hole. uv: the old disc's own mapping, by metres from the middle."""
    r, a = polar(p[rim])
    order = np.argsort(a)
    a, r, z = a[order], r.mean(), p[rim, 2].mean()
    keep = np.r_[True, np.diff(a) > 1e-3]
    a = a[keep]
    k = len(a)
    at = lambda q: np.c_[CX + q * np.cos(a), CY + q * np.sin(a), np.full(k, z)]
    pts = np.r_[at(r), at(HOLE)]
    i = np.arange(k); j = (i + 1) % k
    tri = np.r_[np.c_[i, j, k + j], np.c_[i, k + j, k + i]]   # clockwise from above
    if up:
        tri = tri[:, ::-1]
    flat = np.c_[pts[:, 0] - CX, pts[:, 1] - CY, np.ones(2 * k)]
    return pts, np.tile([0, 0, 1.0 if up else -1.0], (2 * k, 1)), flat @ uv, tri


def inner_wall(height, k=64):
    """Closes the hole's side. The drum's material repeats every 4.4 m; twice around."""
    a = np.arange(k + 1) * 2 * np.pi / k
    ring = np.c_[np.cos(a), np.sin(a)]
    low = np.c_[CX + HOLE * ring[:, 0], CY + HOLE * ring[:, 1], np.zeros(k + 1)]
    i = np.arange(k); n = k + 1
    tri = np.r_[np.c_[i, n + i, n + i + 1], np.c_[i, n + i + 1, i + 1]]   # seen from the middle
    u = a / np.pi
    return np.r_[low, low + (0, 0, height)], np.tile(np.c_[-ring, np.zeros(n)], (2, 1)), np.r_[np.c_[u, np.zeros(n)], np.c_[u, np.full(n, height * 0.225)]], tri


def bridge_model(path):
    b = path.read_bytes()
    size = struct.unpack("<I", b[12:16])[0]
    doc, body = json.loads(b[20:20 + size]), b[28 + size:]
    kinds, wide = {5126: "<f4", 5123: "<u2", 5125: "<u4"}, {"SCALAR": 1, "VEC2": 2, "VEC3": 3}

    def read(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        return np.frombuffer(body, kinds[a["componentType"]], a["count"] * wide[a["type"]], v["byteOffset"] + a.get("byteOffset", 0)).reshape(a["count"], -1).copy()

    data, labels, changed, phase = {}, [], 0, None
    for prim in doc["meshes"][0]["primitives"]:
        ids = [prim["attributes"][k] for k in ("POSITION", "NORMAL", "TEXCOORD_0")] + [prim["indices"]]
        raw, nrm, uv, tri = (read(i) for i in ids)
        name = doc["materials"][prim["material"]]["name"]
        tri = tri.reshape(-1, 3).astype(np.int64)
        p = np.c_[raw[:, 0], -raw[:, 2], raw[:, 1]].astype(float)
        mine, part = of_table(p, tri)
        if mine.any():
            changed += 1
            old, (r, a) = p.copy(), polar(p)
            p[mine] = squeeze(old[mine])
            # the underside of the rim is steeper now
            slope = np.zeros(len(p), bool)
            steep = (nrm[:, 1] < -0.3) & (np.hypot(nrm[:, 0], nrm[:, 2]) > 0.05) & (old[:, 2] > 0.9)
            slope[mine & steep] = True
            n = np.array([0.118 * TALL, -(2.02 - 1.78)]); n /= np.linalg.norm(n)
            nrm[slope] = np.c_[n[0] * np.cos(a[slope]), np.full(slope.sum(), n[1]), -n[0] * np.sin(a[slope])]
            if phase is None:   # wall_dark comes first and has nine of the twelve panels
                own = [u for u in np.unique(part[mine]) if (part == u).sum() in (40, 164)]
                phase = np.angle(np.mean([np.exp(12j * middle(a[part == u])) for u in own])) / 12
            if name in ("wall_dark", "wall_light", "steel", "gear"):
                panels(p, np.flatnonzero(mine & (r > 2.79) & (r < 2.91) & (old[:, 2] > 0.33) & (old[:, 2] < 0.94)), r, a, phase)
            if name == "art":
                p[mine] = old[mine]
                for u in np.unique(part[mine]):
                    rows = np.flatnonzero(part == u)
                    labels.append(middle(a[rows]))
                    move_whole(p, rows, labels[-1])
            # whole discs: every triangle whose corners all lie on one rim
            z = old[tri][:, :, 2]
            disc = mine[tri].all(1) & (np.ptp(r[tri], axis=1) < 0.006) & (np.ptp(z, axis=1) < 1e-3)
            more, base = [], len(p)
            for level in np.unique(z[disc].mean(1).round(2)):
                rows = np.unique(tri[disc & (abs(z.mean(1) - level) < 0.006)])
                flat = np.c_[old[rows, 0] - CX, old[rows, 1] - CY, np.ones(len(rows))]
                fit = np.linalg.lstsq(flat, uv[rows], rcond=None)[0]
                more.append(annulus(p, fit, rows, nrm[rows, 1].mean() > 0))
                if name == "machinery" and len(more) == 1:
                    more.append(inner_wall(1.096 * TALL))
            tri = tri[~disc]
            for pts, up, tex, t in more:
                p, uv, tri = np.r_[p, pts], np.r_[uv, tex], np.r_[tri, t + base]
                nrm = np.r_[nrm, np.c_[up[:, 0], up[:, 2], -up[:, 1]]]
                base += len(pts)
            used = np.unique(tri)   # the discs' own corners are not needed any more
            at = np.zeros(len(p), np.int64); at[used] = np.arange(len(used))
            p, nrm, uv, tri = p[used], nrm[used], uv[used], at[tri]
            raw = np.c_[p[:, 0], p[:, 2], -p[:, 1]]
        for i, v in zip(ids, (raw, nrm, uv, tri.reshape(-1, 1))):
            acc = doc["accessors"][i]
            if i == ids[3]:
                acc["componentType"] = 5125 if len(raw) > 65535 else 5123
            v = np.asarray(v).astype(kinds[acc["componentType"]])
            acc["count"] = len(v)
            if "min" in acc:
                acc["min"], acc["max"] = v.min(0).tolist(), v.max(0).tolist()
            data[acc["bufferView"]] = v.tobytes()
    if not changed:
        return None
    out = b""
    for i, v in enumerate(doc["bufferViews"]):
        out += bytes(-len(out) % 4)
        v["byteOffset"], v["byteLength"] = len(out), len(data[i])
        out += data[i]
    out += bytes(-len(out) % 4)
    doc["buffers"][0]["byteLength"] = len(out)
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(out)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(out), b"BIN\0") + out)
    return labels


def bridge_glow(path, labels):
    lines = path.read_text().split("\n")
    rows = [i for i, l in enumerate(lines) if l.startswith("v ")]
    p = np.array([lines[i].split()[1:4] for i in rows], float)
    faces = [(i, [[int(x) for x in c.split("/")] for c in lines[i].split()[1:]]) for i in range(len(lines)) if lines[i].startswith("f ")]
    tri = np.array([[f[0][0], f[k][0], f[k + 1][0]] for _, f in faces for k in range(1, len(f) - 1)]) - 1
    mine, part = of_table(p, tri)
    used = np.zeros(len(p), bool); used[tri] = True
    r, a = polar(p)
    loose = ~used & (r < OLD_REACH) & (p[:, 2] > 0) & (p[:, 2] < 1.3)   # left over from the table's old flat map, in no face
    mine &= used
    if not mine.any():
        return False
    old = p.copy()
    p[mine] = squeeze(old[mine])
    for u in np.unique(part[mine & (r < 4)]):
        q = np.flatnonzero(part == u)
        off = [abs(np.angle(np.exp(1j * (middle(a[q]) - l)))) for l in labels]
        if min(off) < 0.12:
            p[q] = old[q]
            move_whole(p, q, labels[int(np.argmin(off))])
    at = np.cumsum(~loose)
    for k, i in enumerate(rows):
        lines[i] = None if loose[k] else "v " + " ".join(f"{v:.5f}".rstrip("0").rstrip(".") for v in p[k]) if mine[k] else lines[i]
    for i, f in faces:
        lines[i] = "f " + " ".join("/".join(str(v) for v in [at[c[0] - 1]] + c[1:]) for c in f)
    path.write_text("\n".join(l for l in lines if l is not None))
    return True


def ship_lines(path):
    """Eight long boxes through the middle, each turned 22.5 degrees on: a solid with sixteen sides."""
    half = 2.05
    boxes = [f"solid {CX:g} {CY:g} {TOP / 2:g} {half:g} 0.41 {TOP / 2:g}" + (f" {k * 22.5:g} 0" if k else "") for k in range(8)]
    out, done = [], False
    for l in path.read_text().split("\n"):
        w = l.split()
        if w[:1] == ["table"]:
            l = "table 1.8 1.16"
        elif l.startswith("# The war table on the bridge is the ship's own"):
            l = "# The war table on the bridge is the game's, with a ring of the ship's own around it: 1.3 to 2.1 m from the middle, 0.75 m high."
        elif l.startswith("# Work branch:"):
            l = l.replace(" The table's size is not settled.", "")
        elif w[:1] == ["solid"]:
            x, y, z, hx, hy, hz = map(float, w[1:7])
            if np.hypot(x - CX, y - CY) < 4 and z == hz == TOP / 2:
                if not done:
                    out += boxes
                done = True
                continue
        out.append(l)
    path.write_text("\n".join(out))


def main():
    ship = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3] / "ships" / "flagship"
    labels = bridge_model(ship / "models" / "bridge.glb")
    if labels is None:
        # a ring already: its labels tell where the glow's letters belong if only the glow is new
        labels = [k * np.pi / 6 for k in range(12)]
        print("bridge.glb: a ring already")
    print("glow/bridge.obj:", "changed" if bridge_glow(ship / "glow" / "bridge.obj", labels) else "a ring already")
    ship_lines(ship / "ship.txt")


if __name__ == "__main__":
    main()
