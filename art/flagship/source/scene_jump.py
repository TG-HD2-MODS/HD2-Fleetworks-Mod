"""Puts the Flagship's stand-in for the animated ship of the jump and launch shots into the ship.

  python3 art/flagship/source/scene_jump.py <cutscene_destroyer.json> <cutscene_destroyer-game.json> [ship folder]

The game plays its own animations on that ship, so the stand-in needs every joint of the game's unit under the same name
and rest pose. The first file is filediver's export (which joint hangs on which), the second the output of
`HellForge.Cli unit-joints --unit content/cutscenes/cutscene_destroyer/cutscene_destroyer` (the rest poses, as the game
has them). Neither is kept in the repository. The hull is the one of models/scene_launch.glb, so run scene_hulls.py first.
Writes models/scene_jump.glb and its line in hellforge-data.json. The line in ship.txt is `scene cutscene_destroyer
tg/flagship/scene_jump`."""
import json
import struct
import sys
from pathlib import Path

import numpy as np

FILEDIVER = json.loads(Path(sys.argv[1]).read_text())
GAME = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig"))
SHIP = Path(sys.argv[3] if len(sys.argv) > 3 else "ships/flagship")
SPACE = "tg/flagship"
UNIT = "content/cutscenes/cutscene_destroyer/cutscene_destroyer"
MOVED = (0.0, 28.0, 46.1)


def thin(name):
    """The engine's short name hash: the top half of MurmurHash64A."""
    m, mask, data = 0xC6A4A7935BD1E995, (1 << 64) - 1, name.encode()
    h = (len(data) * m) & mask
    whole = len(data) - len(data) % 8
    for i in range(0, whole, 8):
        x = (int.from_bytes(data[i:i + 8], "little") * m) & mask
        x ^= x >> 47
        h = ((h ^ ((x * m) & mask)) * m) & mask
    if data[whole:]:
        h = ((h ^ int.from_bytes(data[whole:], "little")) * m) & mask
    h ^= h >> 47
    h = (h * m) & mask
    return (h ^ (h >> 47)) >> 32


# Joints whose names nobody knows: any name with the same hash is the same joint to the game.
FOUND = """j_35zh21 j_cvkxn1 j_2jfnh3 j_vtfvk3 j_7dd479 j_wre0p9 j_4k5lbc j_46wwae j_z9933f j_ilcs2g j_qeishg j_351fxg
j_kv9m8h j_y9t2ci j_ububoi j_ttxwaj j_y5qabk j_2kk7kk j_1ujxym j_x0mddn j_m34jsn j_lzazfo j_m63mos j_cefmos
j_ig6gex j_fydc701 j_uloqe11 j_27f3651 j_qix6e91 j_75ljh91 j_nndzab1 j_ueslgc1 j_n0l29h1 j_n1unbh1 j_as9s4k1 j_0u8cmk1
j_euuf7o1 j_wgnn6q1 j_jy3fnv1 j_so7unz1 j_3398e32 j_s51du52 j_h0o9qg2 j_hlsv7j2 j_rse43p2 j_mnawur2 j_nqsvys2 j_qe9n723
j_isnrxa3 j_5y18hh3 j_7rjr0k3 j_jcicj54 j_6en2037 j_1oxl5bc"""


def matrix(t, q, s):
    x, y, z, w = q
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    out = np.eye(4)
    out[:3, :3] = r * s
    out[:3, 3] = t
    return out


def quaternion(r):
    """(x, y, z, w) of a rotation matrix."""
    w = max(0.0, 1 + r[0, 0] + r[1, 1] + r[2, 2]) ** 0.5 / 2
    x = max(0.0, 1 + r[0, 0] - r[1, 1] - r[2, 2]) ** 0.5 / 2
    y = max(0.0, 1 - r[0, 0] + r[1, 1] - r[2, 2]) ** 0.5 / 2
    z = max(0.0, 1 - r[0, 0] - r[1, 1] + r[2, 2]) ** 0.5 / 2
    biggest = max((w, 0), (x, 1), (y, 2), (z, 3))[1]
    if biggest == 0:
        x, y, z = (r[2, 1] - r[1, 2]) / (4 * w), (r[0, 2] - r[2, 0]) / (4 * w), (r[1, 0] - r[0, 1]) / (4 * w)
    elif biggest == 1:
        w, y, z = (r[2, 1] - r[1, 2]) / (4 * x), (r[0, 1] + r[1, 0]) / (4 * x), (r[0, 2] + r[2, 0]) / (4 * x)
    elif biggest == 2:
        w, x, z = (r[0, 2] - r[2, 0]) / (4 * y), (r[0, 1] + r[1, 0]) / (4 * y), (r[1, 2] + r[2, 1]) / (4 * y)
    else:
        w, x, y = (r[1, 0] - r[0, 1]) / (4 * z), (r[0, 2] + r[2, 0]) / (4 * z), (r[1, 2] + r[2, 1]) / (4 * z)
    return [float(x), float(y), float(z), float(w)]


def game_pose(joint):
    """unit-joints' pose (Z-up, as in the game) as the glTF numbers HellForge turns back into it: (x, y, z) -> (x, z, -y)."""
    def triple(v):
        return [v["x"], v["y"], v["z"]] if isinstance(v, dict) else list(v)
    p, s = triple(joint["position"]), triple(joint["scale"])
    q = joint["rotation"]
    q = [q["x"], q["y"], q["z"], q["w"]] if isinstance(q, dict) else list(q)
    return [p[0], p[2], -p[1]], [q[0], q[2], -q[1], q[3]], [s[0], s[2], s[1]]


def main():
    listed = GAME if isinstance(GAME, list) else next(v for v in GAME.values() if isinstance(v, list))
    rest = {int(j["hash"], 16): j for j in listed}
    by = {n["index"]: n for n in FILEDIVER}

    def short(name):
        """The hash a filediver name stands for: it writes one it has no name for as 0x... or Bone_..."""
        tail = name[2:] if name.startswith("0x") else name[5:] if name.startswith("Bone_") else ""
        return int(tail, 16) if len(tail) == 8 and all(c in "0123456789abcdef" for c in tail) else thin(name)

    def triples(joint):
        return list(joint["position"]) + list(joint["rotation"])

    # filediver also lists meshes and skins under a joint's name: the joint is the one that stands where the game's does
    # (its own root carries the turn to Y-up, which the game's does not have)
    chosen = {}
    for n in FILEDIVER:
        h = short(n["name"])
        if h not in rest or h in chosen:
            continue
        same = max(abs(a - b) for a, b in zip(triples(rest[h]), n["translation"] + n["rotation"])) < 1e-3
        if same or n["name"] == "StingrayEntityRoot":
            chosen[h] = n["index"]
    assert len(chosen) == len(rest), f"{len(rest) - len(chosen)} of the game's joints are not in filediver's export"
    (root,) = [h for h, i in chosen.items() if by[i]["name"] == "StingrayEntityRoot"]
    del chosen[root]  # HellForge adds the root itself
    kept = [by[i] for i in sorted(chosen.values())]
    number = {n["index"]: k for k, n in enumerate(kept)}
    parent = {}
    for n in kept:
        above = n["parent"]
        while above in by and above not in number:
            above = by[above]["parent"]
        parent[n["index"]] = above if above in number else None

    raw = (SHIP / "models" / "scene_launch.glb").read_bytes()
    size = struct.unpack("<I", raw[12:16])[0]
    hull = json.loads(raw[20:20 + size])
    binary = raw[20 + size:]

    found = {thin(n): n for n in FOUND.split()}
    nodes, searched = [], 0
    for n in kept:
        h = short(n["name"])
        joint = rest[h]
        name = next((x for x in (joint.get("name"), n["name"]) if x and thin(x) == h), None)
        if name is None:
            name, searched = found[h], searched + 1
        node = {"name": name}
        node["translation"], node["rotation"], node["scale"] = game_pose(joint)
        children = [number[c["index"]] for c in kept if parent[c["index"]] == n["index"]]
        if children:
            node["children"] = children
        nodes.append(node)
    assert len({n["name"] for n in nodes}) == len(nodes), "two joints have one name"

    def world(i):
        local = matrix(nodes[i].get("translation", [0, 0, 0]), nodes[i].get("rotation", [0, 0, 0, 1]), nodes[i].get("scale", [1, 1, 1]))
        above = [k for k, n in enumerate(nodes) if i in n.get("children", [])]
        return world(above[0]) @ local if above else local

    # The hull hangs on cog001_jnt: the game's cannons, hellpod latches and thrusters hang under it, so the shots' animations
    # carry them all together. (g_cutscene_destroyer, used before, is only where the meshes are listed: it never moves, and
    # the ship flew away without its hull.) The game's ship in this unit has its bow at glTF +Z, the other way round from
    # se_destroyer_spacebattle, which scene_launch's hull was matched to: so the hull is turned half round. The hellpod
    # latches are moved by the clips themselves and cannot be moved from here, so MOVED puts the command deck's pod bay on
    # them, its underside just above. That leaves the engines well ahead of the unit's thruster joints.
    (holder,) = [i for i, n in enumerate(nodes) if n["name"] == "cog001_jnt"]
    moved = np.diag([-1.0, 1.0, -1.0, 1.0])
    moved[:3, 3] = MOVED
    back = np.linalg.inv(world(holder)) @ moved
    scale = np.linalg.norm(back[:3, :3], axis=0)
    assert np.allclose(scale, 1, atol=1e-3), "the holding joint is scaled"
    turn, at = quaternion(back[:3, :3]), [float(v) for v in back[:3, 3]]
    for body in [n for n in hull["nodes"] if "mesh" in n]:
        assert body["name"] not in {n["name"] for n in nodes}
        nodes[holder].setdefault("children", []).append(len(nodes))
        nodes.append({"name": body["name"], "mesh": body["mesh"], "translation": at, "rotation": turn})

    hull["nodes"] = nodes
    hull["scenes"] = [{"nodes": [i for i in range(len(nodes)) if not any(i in n.get("children", []) for n in nodes)]}]
    text = json.dumps(hull, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    out = struct.pack("<4sII", b"glTF", 2, 20 + len(text) + len(binary)) + struct.pack("<I4s", len(text), b"JSON") + text + binary
    (SHIP / "models" / "scene_jump.glb").write_bytes(out)

    data = SHIP / "hellforge-data.json"
    lines = [l for l in data.read_text().splitlines() if f'"{SPACE}/scene_jump"' not in l]
    (after,) = [i for i, l in enumerate(lines) if f'"{SPACE}/scene_launch"' in l]
    launch = json.loads(lines[after].strip().rstrip(","))
    entry = {"model": "models/scene_jump.glb", "name": f"{SPACE}/scene_jump", "lods": [1, 0.3, 0.1],
             "animationsFrom": UNIT, "materials": launch["materials"]}
    indent = lines[after][:len(lines[after]) - len(lines[after].lstrip())]
    end = "," if lines[after].rstrip().endswith(",") else ""
    lines[after] = lines[after].rstrip(",") + ","
    lines.insert(after + 1, indent + json.dumps(entry) + end)
    data.write_text("\n".join(lines) + "\n")
    json.loads(data.read_text())
    print("models/scene_jump.glb", len(out), "bytes;", len(kept), "joints,", searched, "of them by a found name")


main()
