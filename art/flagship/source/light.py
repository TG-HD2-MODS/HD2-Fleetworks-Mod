"""Light every room except the bridge about as well as the bridge, which is the light TG likes in the game.

Rewrites the lamp lines of ships/flagship/ship.txt. Run it after "ship.py art" (which writes its own lamp lines) and "ship.py fit".
The bridge's lamps, and those outside every room, stay as they are. Each other room gets an even grid of lamps at a height that
reaches its floor, each with its own reach and strength ("lamp x y z far bright", Shipyard Build 24 or later), worked out so the
light a body's height over the floor averages what the bridge has. The sum is the game's lamp as a point light that fades to
nothing at its reach; walls in the way are not counted.

    python3 light.py            rewrite ship.txt and print each room's light
    python3 light.py --report   only print
"""
import json, math, pathlib, sys
import numpy as np

SHIP = pathlib.Path(__file__).resolve().parents[3] / "ships" / "flagship"
GAME = (26.0, 6.0)        # the ship's "lamplight": reach and strength of a lamp that names none
MOST = 256                # the lamps Shipyard takes
HEIGHT = {"hangar": 10.0, "hellpod_bay": 8.0}   # over the floor; the others 7, or what the room lets
LEAST_LAMPS = 8
# one fore and one aft of each hanging Eagle, about 2 m above it (reach, strength)
EAGLES = [[x, y, 17.0, 14.0, 10.0] for x in (-14.0, -31.5, -49.0, -66.5) for y in (-215.0, -203.0, -167.0, -155.0)]
# daylight through the bridge's front windows: a row just inside them, low and high
WINDOWS = [[x, 34.5, z, 34.0, 1.0] for x in (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0) for z in (4.0, 10.0)]


def floor_points(r):
    x, y = np.meshgrid(np.arange(r["x0"] + 1, r["x1"], 1.0), np.arange(r["y0"] + 1, r["y1"], 1.0))
    return np.stack([x.ravel(), y.ravel(), np.full(x.size, r["floor"] + 1.0)], 1)


def light(lamps, points):
    """The light at each point from lamps given as [x, y, z, far, bright] rows."""
    out = np.zeros(len(points))
    for x, y, z, far, bright in lamps:
        d = np.sqrt((points[:, 0] - x) ** 2 + (points[:, 1] - y) ** 2 + (points[:, 2] - z) ** 2).clip(1)
        w = np.clip(1 - (d / far) ** 4, 0, 1) ** 2
        out += bright * w * (np.abs(z - points[:, 2]) / d * 0.5 + 0.5) / d ** 2
    return out


def inside(p, solids):
    for cx, cy, cz, hx, hy, hz, yaw in solids:
        a = math.radians(yaw)
        x, y = p[0] - cx, p[1] - cy
        if abs(x * math.cos(a) + y * math.sin(a)) < hx + 0.3 and abs(-x * math.sin(a) + y * math.cos(a)) < hy + 0.3 and abs(p[2] - cz) < hz + 0.3:
            return True
    return False


def grid(r, n, z, solids):
    w, d = r["x1"] - r["x0"], r["y1"] - r["y0"]
    nx = max(2, min(n // 2, round(math.sqrt(n * w / d))))
    ny = max(2, n // nx)
    out = []
    for i in range(nx):
        for j in range(ny):
            x, y = r["x0"] + (i + 0.5) * w / nx, r["y0"] + (j + 0.5) * d / ny
            for dx, dy in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5), (3, 0), (-3, 0), (0, 3), (0, -3)):
                if not inside((x + dx, y + dy, z), solids):
                    x, y = x + dx, y + dy
                    break
            out.append((x, y, z))
    return out, (w / nx + d / ny) / 2


def main():
    rooms = json.loads((SHIP / "layout.json").read_text())["rooms"]
    lines = (SHIP / "ship.txt").read_text().split("\n")
    old, solids = [], []
    for l in lines:
        w = l.split()
        if w and w[0] == "lamp":
            v = [float(x) for x in w[1:]]
            old.append(v + list(GAME)[len(v) - 3:])
        elif w and w[0] == "solid":
            v = [float(x) for x in w[1:]] + [0.0]
            solids.append(v[:7])
    room_of = lambda p: next((n for n, r in rooms.items() if r["x0"] <= p[0] <= r["x1"] and r["y0"] <= p[1] <= r["y1"]), None)
    keep = [l for l in old if room_of(l) in (None, "bridge") and l[:3] not in [w[:3] for w in WINDOWS]]
    target = light(keep, floor_points(rooms["bridge"])).mean()
    new = old
    if "--report" not in sys.argv:
        others = {n: r for n, r in rooms.items() if n != "bridge"}
        area = {n: (r["x1"] - r["x0"]) * (r["y1"] - r["y0"]) for n, r in others.items()}
        left = MOST - len(keep) - len(EAGLES) - len(WINDOWS) - LEAST_LAMPS * len(others)
        new = list(keep) + EAGLES + WINDOWS
        for n, r in others.items():
            count = LEAST_LAMPS + int(left * area[n] / sum(area.values()))
            z = r["floor"] + min(HEIGHT.get(n, 7.0), r["height"] - 2.0)
            spots, spacing = grid(r, count, z, solids)
            far = min(40.0, max(20.0, 2.2 * spacing))
            one = light([(x, y, z, far, 1.0) for x, y, z in spots], floor_points(r)).mean()
            new += [[x, y, z, far, min(40.0, target / one)] for x, y, z in spots]
        assert len(new) <= MOST
        text = [l for l in lines if not l.startswith("lamp ")]
        at = next(i for i, l in enumerate(lines) if l.startswith("lamp "))
        at = sum(1 for l in lines[:at] if not l.startswith("lamp "))
        num = lambda v: f"{v:.3f}".rstrip("0").rstrip(".")
        text[at:at] = ["lamp " + " ".join(num(v) for v in (l[:3] if l in keep else l)) for l in new]
        (SHIP / "ship.txt").write_text("\n".join(text))
    for n, r in rooms.items():
        e = light(new, floor_points(r))
        mine = [l for l in new if room_of(l) == n]
        print(f"{n:13s} lamps {len(mine):3d}  reach {max(l[3] for l in mine):4.0f}  strength {max(l[4] for l in mine):5.1f}  mean {e.mean():.3f}  darkest tenth {np.percentile(e, 10):.3f}")
    print(f"{len(new)} lamps; the bridge averages {target:.3f}")


if __name__ == "__main__":
    main()
