#!/usr/bin/env python3
"""Fill light that needs no lamps: sheets a finger's width over every large face of every room, which a see-through shader
adds to the picture in the colour of what lies under them.

    python3 art/flagship/source/fill.py SOURCE        writes SOURCE/fill/<room>.obj, and fill.dxbc beside them
    python3 art/flagship/source/fill.py SOURCE hlsl   writes art/flagship/source/fill/fill.hlsl from SOURCE's textures

Run it before `ship.py art`, which takes SOURCE/fill along. Compile fill.hlsl (ps_5_0, entry main) after `hlsl`."""
import json, shutil, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent / "fill"
LEAST = 0.08          # square metres: smaller faces stay as they are, which keeps edges and bolts to see the shape by
OFF = 0.015           # metres off the face
OWN = ("lights",)     # materials that are lamps already
BRIDGE = 0.45         # the bridge was liked before: less there


def read(path):
    d = path.read_bytes()
    n = struct.unpack("<I", d[12:16])[0]
    j, blob = json.loads(d[20:20 + n]), d[28 + n:]

    def get(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        kind = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]]
        wide = {"VEC2": 2, "VEC3": 3, "SCALAR": 1}[a["type"]]
        start, size = v.get("byteOffset", 0) + a.get("byteOffset", 0), np.dtype(kind).itemsize * wide
        step = v.get("byteStride", size)
        raw = np.frombuffer(blob, np.uint8, step * (a["count"] - 1) + size, start)
        return raw[np.arange(a["count"])[:, None] * step + np.arange(size)].copy().view(kind).reshape(a["count"], wide)

    for mesh in j["meshes"][:1]:
        for p in mesh["primitives"]:
            at = get(p["attributes"]["POSITION"]).astype(np.float64)
            game = np.stack([at[:, 0], -at[:, 2], at[:, 1]], 1)      # glTF has Y up
            index = get(p["indices"]).ravel().astype(np.int64).reshape(-1, 3)
            uv = get(p["attributes"]["TEXCOORD_0"]).astype(np.float64) if "TEXCOORD_0" in p["attributes"] else np.zeros((len(at), 2))
            yield j["materials"][p["material"]]["name"], game[index], uv[index]


def linear(source, material):
    """The material's colour, small enough to be even over a panel, in linear light."""
    for folder in (source / "textures", source):
        f = folder / f"{material}_albedo.png"
        if f.is_file():
            a = np.asarray(Image.open(f).convert("RGB").resize((32, 32), Image.BOX), np.float64) / 255
            return a ** 2.2
    return np.full((32, 32, 3), 0.1)


def rooms(source):
    return sorted(p for p in source.glob("*.glb") if not p.stem.startswith("aboard"))


def colours(source):
    used = sorted({m for g in rooms(source) for m, _, _ in read(g)} - set(OWN))
    return used, {m: linear(source, m) for m in used}


def shade(normal, height):
    """How much of the room's light a face gets: floors most, ceilings least, walls less towards the floor."""
    x, y, z = normal.T
    s = np.where(z > 0.6, 1.0, np.where(z < -0.6, 0.55, 0.68 + 0.14 * np.abs(x)))
    return s[:, None] * np.where(np.abs(z)[:, None] > 0.6, 1.0, 0.72 + 0.28 * np.clip(height / 3.0, 0, 1))


def sheets(path, used, colour):
    """(points, uvs) of one room's sheets, three corners a face."""
    parts = [(m, T, U) for m, T, U in read(path) if m in used]
    floor = min(T[..., 2].min() for _, T, _ in parts)
    pts, uvs, seen = [], [], set()
    for m, T, U in parts:
        c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        size = np.linalg.norm(c, axis=1)
        keep = size / 2 > LEAST
        T, U, n = T[keep], U[keep], c[keep] / size[keep][:, None]
        new = []
        for i, t in enumerate(T):
            key = tuple(sorted(map(tuple, np.round(t, 2))))
            new.append(key not in seen)
            seen.add(key)
        T, U, n = T[new], U[new], n[new]
        if not len(T):
            continue
        a = colour[m]
        mean = a.reshape(-1, 3).mean(0) @ (0.2126, 0.7152, 0.0722)
        at = (np.mod(U, 1.0) * 31.999).astype(int)
        local = a[at[..., 1], at[..., 0]] @ (0.2126, 0.7152, 0.0722)
        level = (0.35 * mean + 0.06) * np.clip(local / max(mean, 1e-4), 0.6, 1.4)
        v = level * shade(n, T[..., 2] - floor) * (BRIDGE if path.stem == "bridge" else 1.0)
        kind = np.full(v.shape, used.index(m) + 0.5)
        pts.append(T + n[:, None, :] * OFF)
        uvs.append(np.stack([kind, v], 2))
    return np.concatenate(pts), np.concatenate(uvs)


def write(path, pts, uvs):
    p, pi = np.unique(np.round(pts.reshape(-1, 3), 3), axis=0, return_inverse=True)
    t, ti = np.unique(np.round(uvs.reshape(-1, 2), 3), axis=0, return_inverse=True)
    f = np.stack([pi.reshape(-1, 3) + 1, ti.reshape(-1, 3) + 1], 2).reshape(-1, 6)
    with open(path, "w") as o:
        o.write("".join("v %g %g %g\n" % tuple(v) for v in p))
        o.write("".join("vt %g %g\n" % tuple(v) for v in t))
        o.write("".join("f %d/%d %d/%d %d/%d\n" % tuple(r) for r in f))


def hlsl(source):
    used, colour = colours(source)
    rows = []
    for m in used:
        c = colour[m].reshape(-1, 3).mean(0)
        c = 0.5 + 0.5 * c / max(c @ (0.2126, 0.7152, 0.0722), 1e-4)        # half the material's tint, half white
        rows.append("    float3(%.3f, %.3f, %.3f), // %s" % (*c, m))
    (HERE / "fill.hlsl").write_text("""// Room light without lamps, written by fill.py: the whole part of u says which material lies under the sheet, v how much
// light its face gets.
#include "hellforge_shader_transparent.hlsli"

static const float3 kTint[%d] = {
%s
};

Out main(In i)
{
    float2 uv = hf_uv(i);
    uint kind = min((uint)max(uv.x, 0.0), %du);
    return hf_transparent(i, kTint[kind] * max(uv.y, 0.0) * 0.4, hf_opacity());
}
""" % (len(used), "\n".join(rows), len(used) - 1))
    (HERE / "materials.json").write_text(json.dumps(used) + "\n")
    print(len(used), "materials")


def main():
    source = Path(sys.argv[1])
    if sys.argv[2:] == ["hlsl"]:
        return hlsl(source)
    used = json.loads((HERE / "materials.json").read_text())
    known, colour = colours(source)
    if set(known) - set(used):
        sys.exit(f"NOT GOOD: fill.hlsl does not know {sorted(set(known) - set(used))}: run `fill.py SOURCE hlsl` and compile it")
    colour = {m: colour.get(m) for m in used}
    (source / "fill").mkdir(exist_ok=True)
    total = 0
    for g in rooms(source):
        pts, uvs = sheets(g, used, colour)
        write(source / "fill" / f"{g.stem}.obj", pts, uvs)
        total += len(pts)
    shutil.copy(HERE / "fill.dxbc", source / "fill")
    print(f"fill light: {total} faces in {len(rooms(source))} rooms")


if __name__ == "__main__":
    main()
