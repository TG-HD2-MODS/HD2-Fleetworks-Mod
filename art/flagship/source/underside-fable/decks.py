"""The flagship's rooms, finished. Same plan, solids, stations and lamps as the mockups in ../interior.py; new shapes."""
import json, math, random, sys
import fit
from fit import *
from layout import ROOMS, DOORS, STATIONS, HELLPODS, PARKING

R2 = random.Random(4)
MESH, SOLID, LAMPS = {}, {}, []
EXTRA = {k: Mesh(90 + i) for i, k in enumerate(("people", "hellpods", "aircraft"))}      # for pictures only, not part of the rooms
WARM, COOL = (1, .78, .52), (.80, .89, 1)
PI = math.pi


def solid(room, lo, hi, pitch=0, name=""):
    lo, hi = list(lo), list(hi)
    if hi[2] - lo[2] < .5: lo[2] = hi[2] - .5
    for a in (0, 1):
        if hi[a] - lo[a] < .5: c = (lo[a] + hi[a]) / 2; lo[a], hi[a] = c - .25, c + .25
    SOLID.setdefault(room, []).append({"name": name, "center": [round((a + b) / 2, 3) for a, b in zip(lo, hi)], "half": [round((b - a) / 2, 3) for a, b in zip(lo, hi)], "yaw": 0, "pitch": round(pitch, 3)})


def lamp(loc, size, watts, color=COOL, aimdir=(0, 0, -1), size_y=None): LAMPS.append({"at": loc, "size": size, "size_y": size_y or size, "watts": watts, "color": color, "aim": aimdir})


_people = {}
def person(x, y, z, yaw=0, crew=False, into=None):
    k = (crew, into is not None)
    if k not in _people: _people[k] = soldier(crew, True)
    (into or EXTRA["people"]).add(_people[k], (x, y, z), yaw)


def frame(m, d):
    """The bulkhead between two rooms: a deep collar with cut corners, parked door leaves, lit jambs, sign and keypad."""
    a, b, x, y, z, w, h, along = d; t = (3.4 if abs(x) > 40 else 2.4) / 2 + .35; f = Mesh(17); H = h; c = .55
    out = [(-w / 2 - .9, 0), (-w / 2 - .9, H + .35), (-w / 2 - .35, H + .9), (w / 2 + .35, H + .9), (w / 2 + .9, H + .35), (w / 2 + .9, 0)]; inn = [(-w / 2, 0), (-w / 2, H - c), (-w / 2 + c, H), (w / 2 - c, H), (w / 2, H - c), (w / 2, 0)]
    def arch(o, i, y0, y1, mat):
        for k in range(5): q = [o[k], o[k + 1], i[k + 1], i[k]]; f.extrude(q, y0, y1, mat, axis="y")
    grow = lambda k: [(p * (1 + k / (w / 2)), q + (k if q else 0)) for p, q in inn]
    for s in (-1, 1):
        ys = sorted((s * t, s * (t - .3))); arch(out, grow(.16), *ys, "gunmetal"); ys = sorted((s * (t - .3), s * (t - .42))); arch(grow(.86), grow(.02), *ys, "plate"); ys = sorted((s * (t - .42), s * .34)); arch(grow(.86), grow(.2), *ys, "charcoal"); ys = sorted((s * .34, s * .20)); arch(grow(.86), grow(.02), *ys, "gunmetal")
        for g in (-1, 1):
            f.box((g * (w / 2 + .06), s * .10, .02), (.24, .15, H - c - .05), "yellow"); r, u = V(-s, 0, 0), Z
            decal(f, "a_hazard", (g * (w / 2 + .53), s * t, 1.0), r, u, .62, .62); decal(f, "a_hazard", (g * (w / 2 + .53), s * t, 1.62), r, u, .62, .62); bolts(f, [(g * (w / 2 + q), s * t, zz) for q in (.26, .8) for zz in (.3, 2.3, 3.4, H - .3)], (0, s, 0), .035, .025)
            f.box((g * (w / 2 + .13), s * (t * .55 + .1), .5), (.04, .16, H - 1.4), "lamp", tint=1)
        px = -s * (w / 2 + .55); f.box((px, s * (t + .04), 1.25), (.3, .09, .44), "black", ch=.02); screen(f, (px, s * (t + .085), 1.55), V(-s, 0, 0), Z, .22, .16, "list", 5); [f.box((px - .07 + i * .07, s * (t + .09), 1.30 + j * .05), (.045, .016, .032), "linen") for i in range(3) for j in range(3)]
        other = b if s * (1 if along == "x" else 1) * 0 else None
        sw = min(w * .62, 4.2); f.box((0, s * (t + .06), H + .22), (sw + .16, .14, sw / 4 + .12), "black", ch=.03); f.sign = getattr(f, "sign", []) + [(s, sw)]
        for g in (-1, 1): f.box((g * (sw / 2 + .45), s * (t + .05), H + .42), (.26, .14, .26), "black", ch=.03); decal(f, "amber", (g * (sw / 2 + .45), s * (t + .122), H + .55), V(-s, 0, 0), Z, .18, .18)
    f.box((0, 0, -.3), (w + .5, 2 * t, .3), "floor"); [f.box((0, s * (t - .12), 0), (w, .2, .012), "steel") for s in (-1, 1)]; f.box((0, 0, 0), (w, .36, .014), "rubber")
    # which side leads where: the sign names the room behind the door
    side = {}
    for n in (a, b):
        r = ROOMS[n]; mid = (r[2] + r[3]) / 2 - y if along == "x" else (r[0] + r[1]) / 2 - x; side[1 if mid > 0 else -1] = n
    for s, sw in f.sign:
        world = s if along == "x" else -s; k = list(ROOMS).index(side[-world]); decal(f, f"a_sign{k}", (0, s * (t + .13), H + .28 + sw / 8), V(-s, 0, 0), Z, sw, sw / 4)
    m.add(f, (x, y, z), 0 if along == "x" else PI / 2); lamp((x, y, z + h - .1), 1.5, 60)


def wall(m, room, side, at, a0, a1, z, h, doors, low, kinds, step=4.0):
    ax = side[0]; inward = 1 if side[1] == "0" else -1; yaw = {"x0": -PI / 2, "x1": PI / 2, "y0": 0, "y1": PI}[side]; pos = lambda a: (at, a, z) if ax == "x" else (a, at, z)
    def s_box(p0, p1, z0, z1, nm): lo, hi = sorted((at, at - inward * 1.0)); solid(room, (lo, p0, z0) if ax == "x" else (p0, lo, z0), (hi, p1, z1) if ax == "x" else (p1, hi, z1), name=nm)
    def back(p0, p1, z0, z1): r = Mesh(1); L = (p1 - p0) / 2; r.quad([(L, 0, z0), (-L, 0, z0), (-L, 0, z1), (L, 0, z1)], "charcoal", tint=1); m.add(r, pos((p0 + p1) / 2), yaw)
    cuts = sorted((c - w / 2, c + w / 2, hh) for c, w, hh in doors); spans = []; p = a0
    for c0, c1, hh in cuts: s_box(p, c0, z, z + h, "wall"); s_box(c0, c1, z + hh, z + h, "over door"); spans += [(p, c0, 0), (c0, c1, hh)]; p = c1
    s_box(p, a1, z, z + h, "wall"); spans.append((p, a1, 0)); last = None
    for p0, p1, base in spans:
        back(p0, p1, base, h)
        if not base: p0, p1 = p0 + (0 if p0 == a0 else .95), p1 - (0 if p1 == a1 else .95)      # the door's collar takes the rest
        n = max(1, round((p1 - p0) / step)); L = (p1 - p0) / n
        for i in range(n):
            c = p0 + (i + .5) * L
            if not base:
                k = R2.choice([q for q in kinds if q != last] or kinds); last = k; m.add(bay(L, h, k, R2.randrange(10 ** 6), low), pos(c), yaw)
            elif h - base > 1.6:
                b = Mesh(3); z0 = base + 1.0; W = L - .5; zz = z0
                while zz < min(h, max(low, 3)) - .5 or zz == z0: top = min(zz + 2.2, h - .12); plate(b, -W / 2, W / 2, zz, top - .06, 0, .13, "gunmetal", cut=.14); zz = top; 
                m.add(b, pos(c), yaw)
        for i in range(n + 1):
            if base: continue      # nothing stands in a doorway
            m.add(rib(h, i, i % 2 == 0), pos(min(max(p0 + i * L, p0 + .28), p1 - .28)), yaw)


def shell(room, beams=6.0, bars=True, skip=(), watts=1.0, glass=None, kinds=KINDS, tile=2.0):
    x0, x1, y0, y1, z, h = ROOMS[room]; m = MESH[room] = Mesh(len(MESH) + 20); W = x1 - x0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; zt = z + h
    solid(room, (x0 - 1, y0 - 1, z - 1), (x1 + 1, y1 + 1, z), name="floor"); solid(room, (x0 - 1, y0 - 1, zt), (x1 + 1, y1 + 1, zt + 1), name="ceiling")
    F = FLOORS[room] = {"z": z, "rect": (x0 - .02, x1 + .02, y0 - .02, y1 + .02), "paint": [], "holes": []}
    if glass:        # a glass strip in the floor, as tile numbers of the mockup's grid
        nx, ny = round(W / tile), round((y1 - y0) / tile); tx, ty = W / nx, (y1 - y0) / ny; i0, i1, j0, j1 = glass; a, b, e, f = x0 + i0 * tx, x0 + i1 * tx, y0 + j0 * ty, y0 + j1 * ty; F["holes"].append(sbox(a, e, b, f))
        m.quad([(b, f, z - .03), (a, f, z - .03), (a, e, z - .03), (b, e, z - .03)], "g_glass", tint=1); n = max(1, round((f - e) / 2.4))
        for x in (a, b): m.box((x, (e + f) / 2, z - .6), (.3, f - e + .3, .61), "gunmetal"); s = 1 if x == a else -1; decal(m, "lamp", (x - s * .02, (e + f) / 2, z + .010), X, Y, .07, f - e, .002)
        for y in (e, f): m.box((cx if abs((a + b) / 2 - cx) < .1 else (a + b) / 2, y, z - .6), (b - a + .3, .3, .61), "gunmetal")
        for j in range(1, n): m.box(((a + b) / 2, e + j * (f - e) / n, z - .55), (b - a, .16, .54), "gunmetal")
        m.box(((a + b) / 2, (e + f) / 2, z - .5), (.16, f - e, .49), "gunmetal")
    door = {"x0": [], "x1": [], "y0": [], "y1": []}
    for a, b, dx, dy, dz, w, hh, along in DOORS:
        if room not in (a, b): continue
        if along == "x": door["y0" if abs(dy - y0) < 3 else "y1"].append((dx, w, hh + dz - z))
        else: door["x0" if abs(dx - x0) < 4 else "x1"].append((dy, w, hh + dz - z))
    q = min(5.2, h * .36, W * .16); low = h - q - 1.05
    for k, (at, p0, p1) in {"x0": (x0, y0, y1), "x1": (x1, y0, y1), "y0": (y0, x0, x1), "y1": (y1, x0, x1)}.items():
        if k not in skip: wall(m, room, k, at, p0, p1, z, h, door[k], low if k[0] == "x" else h, kinds)
    # roof
    m.quad([(x0, y1, zt), (x1, y1, zt), (x1, y0, zt), (x0, y0, zt)], "charcoal", tint=.8); n = max(2, round((y1 - y0) / beams)); D = (y1 - y0) / n
    for i in range(n + 1): truss(m, x0 + .1, x1 - .1, min(max(y0 + i * D, y0 + .3), y1 - .3), zt)
    for i in range(n):       # coffers between the beams
        ya, yb = y0 + i * D + .3, y0 + (i + 1) * D - .3; k = max(2, round((W - 2 * q) / 4)); w = (W - 2 * q) / k
        for j in range(k): p = Mesh(i * 9 + j); plate(p, -w / 2 + .05, w / 2 - .05, -(yb - ya) / 2, (yb - ya) / 2, 0, .10, "gunmetal" if (i + j) % 5 else "plate", False, cut=.25); v = len(m.v); m.v += [(x0 + q + (j + .5) * w + a, (ya + yb) / 2 + c, zt - b) for a, b, c in p.v]; m.f += [[v + e for e in f] for f in p.f]; m.m += p.m; m.t += p.t
    for s, xw in ((1, x0), (-1, x1)):      # services along both sides, over the braces
        duct(m, (xw + s * (q + 1.7), y0 + .1, zt - .5), (xw + s * (q + 1.7), y1 - .1, zt - .5), .26) if W > 20 else None
        for i, r in enumerate((.07, .05, .05)): m.cyl((xw + s * (q + 1.15 - i * .16), y0 + .1, zt - 1.0 - r), (xw + s * (q + 1.15 - i * .16), y1 - .1, zt - 1.0 - r), r, mat=("steel", "red", "rubber")[i], n=8, caps=False)
        a = brace(q, 3)
        for i in range(n + 1): y = min(max(y0 + i * D, y0 + .45), y1 - .45); m.add(a, (xw, y, zt), 0 if s > 0 else PI)
        for i in range(n): cushions(m, xw, s, max(y0 + i * D, y0) + .5, min(y0 + (i + 1) * D, y1) - .5, zt, q)
    if bars:
        k = max(1, round(W / 14))
        for i in range(n):
            y = y0 + (i + .5) * D
            for j in range(k): x = x0 + (j + .5) * W / k; fixture(m, (x, y, zt - .72), W / k * .5); lamp((x, y, zt - .75), W / k * .46, 26 * h * watts * 1.25, COOL if room in ("bridge", "engineering") else (1, .87, .7), size_y=.6)
    return m, m, (x0, x1, y0, y1, z, h)


def table_ring(m, c, r, h, screen_=True):
    """A round command table: panelled drum, padded rim, glass top."""
    x, y, z = c; n = 12; m.cyl((x, y, z), (x, y, z + .14), r * .82, r * .82, "black", 32); m.cyl((x, y, z + .14), (x, y, z + h * .82), r * .74, r * .80, "charcoal", 24)
    for i in range(n):
        a = 2 * PI * i / n; p = Mesh(i); w = 2 * PI * r * .77 / n; plate(p, -w / 2 + .03, w / 2 - .03, .18, h * .78, 0, .1, "plate" if i % 4 == 1 else "gunmetal"); (louvre(p, -w * .3, w * .3, .26, h * .5, .12, 4, deep=.04) if i % 3 == 0 else None); m.add(p, (x + r * .75 * math.cos(a), y + r * .75 * math.sin(a), z), a - PI / 2)
    m.cyl((x, y, z + h * .8), (x, y, z + h * .92), r * .82, r, "gunmetal", 40); m.tube((x, y, z + h * .92), (x, y, z + h), r, r * .87, "gunmetal", 40); m.tube((x, y, z + h * .94), (x, y, z + h * .97), r * 1.012, r * .97, "yellow", 40); m.cyl((x, y, z + h * .9), (x, y, z + h * .955), r * .88, mat="visor", n=40)


def bridge():
    m, c, (x0, x1, y0, y1, z, h) = shell("bridge", skip=("y1",), watts=.4, glass=(6, 14, 9, 11), kinds=["screen", "breaker", "plates", "screen", "vent", "pipes"])
    solid("bridge", (x0, y1, z), (x1, y1 + 1, z + h), name="window")
    # the forward window: deep mullions, a sill full of instruments, a header with screens
    m.extrude([(y1 - .55, z), (y1 - .3, z + .2), (y1 - .3, z + .95), (y1 - .1, z + 1.3), (y1 + 1.2, z + 1.3), (y1 + 1.2, z)], x0, x1, "gunmetal", axis="x")
    for i in range(16): x = x0 + (i + .5) * 2.5; k = Mesh(i); plate(k, -1.16, 1.16, .24, .9, 0, .05, "plate" if i % 5 == 2 else "gunmetal"); (louvre(k, -.7, .7, .36, .74, .08, 5) if i % 2 else screen(k, (0, .05, .57), -X, Z, .9, .42)); m.add(k, (x, y1 - .3, z), PI)
    m.extrude([(y1 - .5, z + h), (y1 - .5, z + 12.0), (y1 - .1, z + 11.6), (y1 + 1.2, z + 11.6), (y1 + 1.2, z + h)], x0, x1, "gunmetal", axis="x")
    for i in range(8): monitor(m, (-17.5 + i * 5, y1 - .5, z + 12.85), X, Z, 3.6, 1.2, None, 70 + i)
    for i in range(9):
        x = -20 + i * 5; w = .5 if i % 4 else 1.0; m.extrude([(x - w / 2, y1 + 1.0), (x - w / 2, y1 + .1), (x - w * .3, y1 - .25), (x + w * .3, y1 - .25), (x + w / 2, y1 + .1), (x + w / 2, y1 + 1.0)], z + 1.25, z + 11.7, "gunmetal", axis="z"); decal(m, "window", (x, y1 - .25, z + 6.4), X, Z, .06, 9); m.box((x, y1 - .1, z + 1.3), (w + .3, .5, .5), "gunmetal", ch=.08); m.box((x, y1 - .1, z + 11.1), (w + .3, .5, .5), "gunmetal", ch=.08)
    for zz in (4.6, 8.2): m.box((0, y1 + .45, z + zz), (40, .3, .16), "gunmetal")
    m.quad([(-20, y1 + .6, z + 1.3), (20, y1 + .6, z + 1.3), (20, y1 + .6, z + 11.6), (-20, y1 + .6, z + 11.6)], "g_glass", tint=1)
    # captain's walk
    solid("bridge", (-7, 23, z), (7, 34, z + .5), name="walk"); solid("bridge", (-6, 24.1, z + .5), (6, 33.5, z + 1), name="walk top")
    for (cy, sx, sy, zz, hh) in ((28.5, 14, 11, 0, .5), (28.8, 12, 9.4, .5, .5)):
        m.box((0, cy, z + zz), (sx, sy, hh), "floor", ch=.03); f = cy - sy / 2; decal(m, "lamp", (0, f, z + zz + hh * .62), X, Z, sx - .4, .05, .006); decal(m, "yellow", (0, cy - sy / 2 + .16, z + zz + hh), X, Y, sx - .1, .12, .004)
        for s in (-1, 1):
            for i in range(int(sy // 1.6)): k = Mesh(i); plate(k, -.72, .72, .06, hh - .08, 0, .03); m.add(k, (s * sx / 2, f + .9 + i * 1.6, z + zz), -s * PI / 2)
    for s in (-1, 1): rail(m, (s * 5.9, 24.4), (s * 5.9, 33.3), z + 1); console(m, s * 3.4, 32.4, z + 1, PI, 2.8, seed=5 + s)
    rail(m, (-5.9, 33.3), (5.9, 33.3), z + 1); m.cyl((0, 29, z + 1), (0, 29, z + 1.3), .85, .7, "gunmetal", 8); chair(m, 0, 29, z + 1.3, PI)
    for s in (-1, 1): m.box((s * .75, 28.7, z + 1.3), (.12, .12, .62), "gunmetal"); k = Mesh(8); screen(k, (0, 0, 0), X, V(0, .8, .6), .42, .3, "ship"); m.add(k, (s * .75, 28.7, z + 1.98)); m.box((s * .75, 28.7, z + 1.88), (.46, .28, .05), "black")
    # galactic war table
    tx, ty, _ = STATIONS["war_table"]; m.cyl((tx, ty, z), (tx, ty, z + .16), 5.2, 5.1, "floor", 48); halo(m, (tx, ty, z + .16), 4.78, 4.92)
    table_ring(m, (tx, ty, z + .16), 3.62, .98)   # its top is left dark: the game's galactic map lies there
    for i in range(12): a = i * PI / 6 + PI / 12; k = Mesh(i); screen(k, (0, 0, 0), -X, V(0, -1, 0), .62, .26, ("list", "graph", "target")[i % 3], i); m.add(k, (tx + 3.36 * math.cos(a), ty + 3.36 * math.sin(a), z + 1.142), a - PI / 2)
    # nothing stands over it: the game's own hologram of the planet and its galactic map do
    solid("bridge", (tx - 3.2, ty - 3.2, z), (tx + 3.2, ty + 3.2, z + 1.1), name="war table")
    lamp((tx, ty, z + 4.4), 2, 260, (.35, .7, 1)); lamp((tx, ty, z + h - 1.8), 8, 500)
    m.tube((tx, ty, z + h - 1.75), (tx, ty, z + h - 1.0), 6, 5.0, "gunmetal", 40); flat(m, ring(5.2, 5.75, 48), (tx, ty, z + h - 1.75), X, -Y, "lamp"); [m.box((tx + 6.02 * math.cos(a), ty + 6.02 * math.sin(a), z + h - 1.7), (.16, .5, .65), "plate", yaw=a) for a in np.arange(0, 6.28, PI / 8)]; m.cyl((tx, ty, z + h - 2.1), (tx, ty, z + h - .9), .7, 1.5, "black", 16); flat(m, Point(0, 0).buffer(.55, 6), (tx, ty, z + h - 2.1), X, -Y, "holo")
    for a in np.arange(0, 6.28, PI / 3): m.cyl((tx + 1.1 * math.cos(a), ty + 1.1 * math.sin(a), z + h - 1.3), (tx + 5.1 * math.cos(a), ty + 5.1 * math.sin(a), z + h - 1.35), .08, mat="gunmetal", n=8, caps=False)
    # crew stations, three rows a side, each a step higher
    for s in (-1, 1):
        for k in range(3):
            x = s * (9.6 + k * 3.3); zz = z + .35 * k
            if k: a0, a1 = sorted((x - s * .65, x + s * 2.65)); m.box(((a0 + a1) / 2, 17.4, z), (3.3, 23.2, .35 * k), "floor", ch=.02); solid("bridge", (a0, 5.8, z), (a1, 29, zz), name="tier"); decal(m, "lamp", (x - s * .65, 17.4, zz - .1), V(0, -s, 0) * 1, Z, 23, .045, .006); decal(m, "yellow", (x - s * .57, 17.4, zz), X, Y, .1, 23.1)
            for j in range(6):
                y = 7 + j * 4; console(m, x, y, zz, -s * PI / 2, 3.1); chair(m, x + s * 1.35, y, zz, -s * PI / 2)
                if R2.random() < .5: person(x + s * 1.0, y, zz, -s * PI / 2, True)
    carpet(m, 0, 1, 9.6, 3.4, z)
    for s in (-1, 1): banner(m, s * 19.2, 2.8, z + 12.2, 6.4, 3, -s)
    for i in range(4): person(*[(-2.2, 9.4), (1.6, 9.0), (4.6, 12.0), (0, 30.8)][i], z + (1 if i == 3 else 0), [PI, PI, PI * .8, PI][i])


def bench_seat(m, x, y, z, L, axis="y"):
    k = Mesh(2); [k.box((0, e * L * .36, 0), (.6, .16, .36), "gunmetal", ch=.03) for e in (-1, 0, 1)]; k.box((0, 0, .36), (.92, L, .07), "gunmetal", ch=.02); n = round(L / 1.1); [k.box((0, -L / 2 + (i + .5) * L / n, .43), (.86, L / n - .04, .13), "leather") for i in range(n)]; m.add(k, (x, y, z), 0 if axis == "y" else PI / 2)


def concourse():
    m, c, (x0, x1, y0, y1, z, h) = shell("concourse", watts=.55, kinds=["poster", "plates", "poster", "screen", "plates", "vent", "lockers"])
    carpet(m, 0, -38, -13.5, 4.2, z); carpet(m, 0, -88, -54, 4.2, z); lamp((0, -7.5, z + .2), 4, 120, (1, .95, .85), (0, 0, 1))
    hazard("concourse", -4.9, 4.9, -12.3, -2.7)      # round the seal, which reads right for whoever comes from the bridge
    m.tube((0, -7.5, z - .02), (0, -7.5, z + .02), 3.55, 3.2, "brass", 56); flat(m, ring(3.2, 3.62, 56).difference(ring(3.24, 3.5, 56)), (0, -7.5, z + .02), X, Y, "lamp"); a = ART["a_seal"]; n = 56; m.uvq = getattr(m, "uvq", {}); pts = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * PI, n + 1)[:-1]]; m.uvq[len(m.f)] = [(a[0] + 256 - 249 * p, a[1] + 256 + 249 * q) for p, q in pts]; m.poly([(3.22 * p, -7.5 + 3.22 * q, z + .012) for p, q in pts], [tuple(range(n))], "a_seal", tint=1)
    for s in (-1, 1):       # balconies on columns
        solid("concourse", (min(s * 8.4, s * 12), -90, z + 8), (max(s * 8.4, s * 12), 0, z + 8.5), name="balcony")
        m.box((s * 10.2, -45, z + 8.38), (3.6, 90, .12), "floor"); m.box((s * 10.2, -45, z + 8.02), (3.4, 90, .36), "charcoal"); m.extrude([(s * 8.36, z + 7.86), (s * 8.36, z + 8.62), (s * 8.5, z + 8.62), (s * 8.62, z + 8.5), (s * 8.62, z + 7.86)], -90, 0, "gunmetal", axis="y"); decal(m, "yellow", (s * 8.36, -45, z + 8.26), V(0, s, 0) * -1, Z, 90, .16, .005); m.box((s * 9.25, -45, z + 7.86), (.5, 89, .14), "gunmetal"); decal(m, "lamp", (s * 9.25, -45, z + 7.86), X, -Y, .26, 88, .006); rail(m, (s * 8.5, -89.5), (s * 8.5, -.5), z + 8.6)
        for y in np.arange(-88, 0, 2.0): m.box((s * 10.6, y, z + 7.8), (2.5, .16, .24), "gunmetal")
        for y in range(-84, 0, 12):
            if min(abs(y + 24), abs(y + 68)) < 5.2: continue
            k = Mesh(y); k.box((0, 0, 0), (1.4, 1.8, .55), "gunmetal", ch=.12); k.box((0, 0, .55), (1.0, 1.35, 7.4), "charcoal"); [k.box((0, e * .56, .55), (1.12, .3, 7.4), "gunmetal", ch=.0) for e in (-1, 1)]; [k.box((0, 0, zz), (1.2, 1.5, .16), "gunmetal", ch=.03) for zz in (2.4, 4.6, 6.6)]; k.box((0, 0, 7.4), (1.5, 1.9, .5), "gunmetal", ch=0)
            decal(k, "lamp", (-s * .50, 0, 1.75), V(0, s, 0) * -1, Z, .3, 1.1, .02); decal(k, "lamp", (-s * .50, 0, 3.58), V(0, s, 0) * -1, Z, .3, 1.7, .02); decal(k, "lamp", (-s * .50, 0, 5.7), V(0, s, 0) * -1, Z, .3, 1.5, .02)
            m.add(k, (s * 8.9, y, z)); solid("concourse", (s * 8.9 - .55, y - .75, z), (s * 8.9 + .55, y + .75, z + 8), name="column")
            banner(m, s * 8.15, y + 6, z + 7.8, 4.6, 2.2, -s, "a_banner" if (y // 12) % 2 else "a_flag") if min(abs(y + 30), abs(y + 74)) > 5 else None
            lamp((s * 9.6, y + 6, z + 7.8), .5, 130, WARM, size_y=8)
        for y in range(-86, 0, 7): m.box((s * 11.75, y, z + 9.4), (.3, 4.4, 3.0), "gunmetal", ch=.06); decal(m, "window", (s * 11.6, y - 1.02, z + 10.9), V(0, -s, 0), Z, 1.9, 2.5, .005); decal(m, "window", (s * 11.6, y + 1.02, z + 10.9), V(0, -s, 0), Z, 1.9, 2.5, .005); [m.box((s * 11.57, y - 2 + i * .66, z + 9.6), (.05, .04, 2.6), "gunmetal") for i in range(7)]
        floor_line("concourse", s * 4.6, -89.6, s * 4.6, -.4, .2); m.box((s * 4.2, -45, z - .01), (.2, 89, .02), "steel"); decal(m, "lamp", (s * 4.2, -45, z + .01), X, Y, .11, 88.6, .003)
    # monument: a hologram of the flagship over a stone plinth
    y = -46; solid("concourse", (-3, y - 6, z), (3, y + 6, z + 1.3), name="monument"); m.box((0, y, z), (6, 12, .3), "black", ch=.06); m.box((0, y, z + .3), (5.3, 11.2, .16), "white", ch=.03); m.box((0, y, z + .46), (4.5, 10.2, .74), "white", ch=.03); m.box((0, y, z + 1.2), (4.8, 10.6, .1), "white", ch=.03); m.box((0, y, z + 1.14), (4.66, 10.4, .06), "brass")
    for s in (-1, 1): decal(m, "a_seal", (0, y + s * 5.1, z + .83), V(-s, 0, 0), Z, .62, .62, .006); [decal(m, "brass", (s * 2.25, y - 3.4 + i * 2.26, z + .84), V(0, s, 0), Z, 1.7, .38, .006) for i in range(4)]; [flat(m, letters(t, .2), (s * 2.25, y - 3.4 + i * 2.26 if s > 0 else y + 3.4 - i * 2.26, z + .84), V(0, s, 0), Z, "black", .010) for i, t in enumerate(("SES SUPER EARTH", "FLAGSHIP", "FOR LIBERTY", "3600 M"))]
    screen(m, (0, y, z + 1.3), X, Y, 4.2, 9.8, "map", 4, "g_dim"); m.quad([(2.1, y + 4.9, z + 1.32), (-2.1, y + 4.9, z + 1.32), (-2.1, y - 4.9, z + 1.32), (2.1, y - 4.9, z + 1.32)], "g_scr", tint=1); ship_hologram(m, 0, y, z + 3.2, 9.6); lamp((0, y, z + 3), 2, 160, (.35, .7, 1))
    for yy in (-14, -34, -58, -78):
        for s in (-1, 1): bench_seat(m, s * 6.6, yy, z, 3.4); m.cyl((s * 6.6, yy + 2.3, z), (s * 6.6, yy + 2.3, z + .8), .24, .27, "gunmetal", 16); m.tube((s * 6.6, yy + 2.3, z + .74), (s * 6.6, yy + 2.3, z + .82), .29, .2, "yellow", 16)
    for px, py, a, cr in ((-2, -12, 0, 0), (1.2, -16, .4, 0), (5, -30, 1.6, 1), (-5, -36, -1.4, 1), (3, -60, 0, 0), (-3.4, -64, 3, 0), (-1, -74, .1, 1), (6, -52, 2, 1)): person(px, py, z, a, bool(cr))


def ship_hologram(m, x, y, z, L):
    """This ship, drawn in light: outline, ribs and the bow gun. Bow at +Y."""
    k = L / 2; p = [(.16, -1), (.24, -.82), (.25, -.3), (.16, .35), (.12, 1), (.05, 1), (.045, .55)]; top = lambda t: .055 + .05 * max(0, 1 - abs(t + .3) * 1.4); wire = lambda a, b, mt="g_holo", t=.010: m.cyl((x + a[0] * k, y + a[1] * k, z + a[2] * k), (x + b[0] * k, y + b[1] * k, z + b[2] * k), t, mat=mt, n=3, caps=False)
    for s in (-1, 1):
        for a, b in zip(p, p[1:]): wire((s * a[0], a[1], 0), (s * b[0], b[1], 0), t=.014); wire((s * a[0] * .6, a[1], top(a[1])), (s * b[0] * .6, b[1], top(b[1]))); wire((s * a[0] * .5, a[1], -.07), (s * b[0] * .5, b[1], -.07))
        for a in p: wire((s * a[0], a[1], 0), (s * a[0] * .6, a[1], top(a[1])), "g_dim"); wire((s * a[0], a[1], 0), (s * a[0] * .5, a[1], -.07), "g_dim")
        for t in np.linspace(-.9, .3, 13): w = np.interp(t, [-1, -.82, -.3, .35], [.16, .24, .25, .16]); wire((s * w, t, 0), (s * w * .6, t, top(t)), "g_dim"); wire((s * w * .6, t, top(t)), (0, t, top(t) + .01), "g_dim")
        for v, u in (([(s * q[0], q[1], 0) for q in p] + [(0, .5, 0), (0, -1, 0)], 1),): m.poly([(x + a * k, y + b * k, z + c_ * k) for a, b, c_ in v], [tuple(range(len(v)))], "g_scr", tint=1)
    for a, b, h0, h1 in ((-.75, -.35, -.07, -.2), (-.68, -.42, -.2, -.26)):
        q = [(-.09, a), (.09, a), (.09, b), (-.09, b)]; [wire((u, v, h0), (u, v, h1)) for u, v in q]; [wire((q[i][0], q[i][1], h1), (q[(i + 1) % 4][0], q[(i + 1) % 4][1], h1)) for i in range(4)]
    wire((0, .45, .03), (0, .98, .05), "g_amber", .03); [m.cyl((x + u * k, y - 1.0 * k, z), (x + u * k, y - 1.04 * k, z), .045 * k, .03 * k, "g_amber", 10) for u in (-.12, 0, .12)]


def rack(m, x, y, z, face, n=4, w=3.4, big=1.0):
    """An open gun rack against a wall: posts, cradles, a lit hood. Guns lie along Y. face = the side along X it opens to."""
    for e in (-1, 1): m.box((x - face * .2, y + e * w / 2, z), (.5, .1, 3.9), "gunmetal", ch=.02)
    m.box((x - face * .42, y, z + .5), (.05, w, 3.3), "charcoal"); m.box((x - face * .12, y, z), (.66, w + .1, .5), "gunmetal", ch=.03); decal(m, "yellow", (x + face * .21, y, z + .42), V(0, face, 0), Z, w, .05); m.extrude([(x - face * .45, z + 3.8), (x + face * .25, z + 3.8), (x + face * .25, z + 3.9), (x - face * .1, z + 4.2), (x - face * .45, z + 4.2)], y - w / 2, y + w / 2, "gunmetal", axis="y"); decal(m, "lamp", (x - face * .05, y, z + 3.8), X, -Y, .2, w - .3, .006)
    for k in range(n):
        zz = z + .82 + k * .75; m.box((x - face * .32, y, zz - .22), (.06, w, .07), "steel")
        for q in range(2):
            yy = y - .8 + q * 1.75 - .1; rifle(m, x - face * .1, yy, zz, 1, 1.0, (k + q) % 3)
            for e in (-.12, .3): m.box((x - face * .2, yy + e, zz - .12), (.3, .05, .06), "black"); m.box((x - face * .06, yy + e, zz - .08), (.04, .05, .11), "black")
        [m.box((x + face * .0, y - w / 2 + .12, zz), (.04, .02, .03), "g_green")]


def workbench(m, x, y, z, L, W, axis="x"):
    k = Mesh(31); k.box((0, 0, .9), (L, W, .07), "steel", ch=.012); k.box((0, 0, .84), (L - .1, W - .1, .07), "gunmetal"); n = max(2, round(L / 1.1)); [k.box((e * (L / 2 - .1), f * (W / 2 - .1), 0), (.12, .12, .85), "gunmetal") for e in (-1, 1) for f in (-1, 1)]; k.box((0, 0, .12), (L - .25, W - .2, .04), "gunmetal")
    for i in range(n // 2 + 1): cx = -L / 2 + .7 + i * 1.05; [k.box((cx, f * (W / 2 - .27), .26 + j * .29), (.95, .45, .27), "red" if j == 1 else "gunmetal", ch=.012) or k.box((cx, f * (W / 2 - .03), .43 + j * .29), (.4, .03, .025), "steel") for j in range(2) for f in (-1, 1)]
    decal(k, "rubber", (-L * .12, 0, .97), X, Y, L * .5, W * .7, .004); k.box((L * .4, W * .25, .97), (.2, .22, .18), "blue", ch=.02); k.box((L * .4, W * .25, 1.05), (.3, .08, .08), "steel"); m.add(k, (x, y, z), 0 if axis == "x" else PI / 2)


def armory():
    m, c, (x0, x1, y0, y1, z, h) = shell("armory", watts=.85, kinds=["lockers", "plates", "lockers", "breaker", "poster", "plates"])
    for y in (-38, -34, -14, -10): rack(m, x0 + 1.05, y, z, 1); lamp((x0 + 1.6, y, z + 4), 1, 34, COOL, (-.3, 0, -1), 3)
    for i in range(7):       # suits of armor in lit bays
        x = -43 + i * 4.3
        for y, a in ((y1 - 1.6, 0), (y0 + 1.6, PI)):
            k = Mesh(i); k.cyl((0, 0, 0), (0, 0, .3), 1.05, 1.0, "gunmetal", 24); k.tube((0, 0, .27), (0, 0, .33), 1.02, .8, "black", 24); halo(k, (0, 0, .33), .84, .94, n=32); k.cyl((0, 0, .28), (0, 0, .34), .8, mat="floor", n=24)
            k.box((0, .85, .3), (2.0, .2, 3.1), "charcoal"); [k.box((e * 1.05, .72, .0), (.14, .5, 3.6), "gunmetal", ch=.03) for e in (-1, 1)]; k.extrude([(-.05, 3.4), (.95, 3.4), (.95, 3.75), (.2, 3.75), (-.05, 3.6)], -1.12, 1.12, "gunmetal", axis="x"); decal(k, "lamp", (0, .25, 3.4), X, -Y, 1.6, .22, .006); [k.box((-.75 + j * .5, .74, .5), (.42, .05, 2.7), "padding") for j in range(4)]; decal(k, "a_star" if i % 2 else "a_seal", (0, -.05, 3.58), X, Z, .28, .28, .006); person(0, 0, .34, 0, False, k)
            m.add(k, (x, y, z), a); lamp((x, y - (.6 if a == 0 else -.6), z + 3.6), .6, 28, WARM)
    ax, ay, _ = STATIONS["armory"]; m.cyl((ax, ay, z), (ax, ay, z + .12), 3.4, 3.34, "floor", 48); halo(m, (ax, ay, z + .12), 3.1, 3.2); t = Mesh(4)
    t.box((0, 0, .12), (1.4, 3.4, .12), "black"); t.loft([[(e * .62, f * 1.6, .24) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(e * .74, f * 1.74, .92) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(e * .8, f * 1.8, .98) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(e * .8, f * 1.8, 1.08) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], "gunmetal")
    for e in (-1, 1):
        decal(t, "yellow", (e * .8, 0, 1.03), V(0, e, 0), Z, 3.5, .05)
        for i in range(3): k = Mesh(i); plate(k, -.5, .5, .0, .52, 0, .05, "plate" if i == 1 else "gunmetal"); t.add(k, (e * .66, -1.1 + i * 1.1, .32), -e * PI / 2)
    screen(t, (0, 0, 1.08), Y, -X, 3.3, 1.3, "target", 8); g = Mesh(1); rifle(g, 0, -.15, 0, 1, 1.9, 1); g.m = [IDX["g_dim"] for q in g.m]; t.add(g, (0, 0, 1.75)); m.add(t, (ax, ay, z)); solid("armory", (ax - .8, ay - 1.8, z), (ax + .8, ay + 1.8, z + 1.1), name="armory terminal")
    for bx in (-22, -38):
        for by in (-15.5, -32.5): workbench(m, bx, by, z, 4.4, 1.5); g = Mesh(1); rifle(g, 0, 0, 0, 1); m.add(g, (bx - .4, by, z + 1.02), PI / 2); crate(m, bx + 1.4, by - .2, z + .97, (.8, .6, .4)); crate(m, bx - 1.65, by, z + .97, (.6, .5, .3), .3); solid("armory", (bx - 2.2, by - .75, z), (bx + 2.2, by + .75, z + 1), name="bench")
    hazard("armory", -34.4, -25.6, -28.4, -19.6, .22); person(-26.4, -24, z, PI / 2 * 3); person(-22, -17.2, z, PI, True)


def engineering():
    m, c, (x0, x1, y0, y1, z, h) = shell("engineering", watts=.35, kinds=["pipes", "breaker", "pipes", "vent", "screen", "plates"]); x, y = 32, -27; solid("engineering", (x - 4.4, y - 4.4, z), (x + 4.4, y + 4.4, z + h), name="reactor")
    m.cyl((x, y, z), (x, y, z + .4), 7, 6.9, "floor", 48); m.cyl((x, y, z + .4), (x, y, z + .9), 4.8, 4.8, "black", 40); m.cyl((x, y, z + .9), (x, y, z + 2.0), 4.6, 3.5, "gunmetal", 32); m.tube((x, y, z + 1.9), (x, y, z + 2.2), 3.6, 2.2, "plate", 32); m.cyl((x, y, z + h - 2.4), (x, y, z + h), 3.4, 4.8, "gunmetal", 32); m.tube((x, y, z + h - 2.6), (x, y, z + h - 2.3), 3.5, 2.2, "plate", 32); hz = ring(4.95, 5.35, 60); flat(m, unary_union([g for g in [hz.intersection(Polygon([(0, 0), (9 * math.cos(a), 9 * math.sin(a)), (9 * math.cos(a + .13), 9 * math.sin(a + .13))])) for a in np.arange(0, 6.28, .26)]]), (x, y, z + .4), X, Y, "deck_yellow")
    m.cyl((x, y, z + 2.1), (x, y, z + h - 2.4), 1.42, mat="visor", n=24, caps=False); m.cyl((x, y, z + 2.1), (x, y, z + h - 2.4), 1.5, mat="g_plasma", n=32, caps=False)
    for k in range(5):       # magnet rings round the core, on four stays
        zz = z + 2.75 + k * 1.9; m.tube((x, y, zz), (x, y, zz + .8), 2.9, 2.05, "plate" if k % 2 else "gunmetal", 32); m.tube((x, y, zz + .28), (x, y, zz + .52), 3.02, 2.8, "black", 32)
        for j in range(16): a = j * PI / 8; m.box((x + 3.0 * math.cos(a), y + 3.0 * math.sin(a), zz + .16), (.18, .5, .48), "gunmetal", yaw=a, ch=.03) if j % 2 else m.box((x + 3.02 * math.cos(a), y + 3.02 * math.sin(a), zz + .33), (.06, .3, .14), "g_amber" if j % 4 else "g_holo", yaw=a)
        [m.cyl((x + 2.5 * math.cos(a), y + 2.5 * math.sin(a), zz + .8), (x + 2.5 * math.cos(a), y + 2.5 * math.sin(a), zz + 1.9 if k < 4 else z + h - 2.5), .11, mat="steel", n=8) for a in np.arange(.2, 6.28, PI / 4)]
    for k in range(8):
        a = k * PI / 4 + .39; px, py = x + 3.75 * math.cos(a), y + 3.75 * math.sin(a); pipe(m, (px, py, z + 1.4), (px, py, z + h - 1.6), .2, "steel" if k % 2 else "olive", 1.6); m.box((px, py, z + .9), (.7, .7, .55), "gunmetal", ch=.06, yaw=a)
        rail(m, (x + 6.5 * math.cos(a), y + 6.5 * math.sin(a)), (x + 6.5 * math.cos(a + PI / 4), y + 6.5 * math.sin(a + PI / 4)), z + .4) if k != 2 else None
        if k in (0, 4, 6): b = a + PI / 8; k2 = Mesh(k); monitor(k2, (0, 0, 1.35), -X, Z, .8, .5, None, k); k2.box((0, -.05, 0), (.12, .1, 1.1), "gunmetal"); m.add(k2, (x + 6.2 * math.cos(b), y + 6.2 * math.sin(b), z + .4), b - PI / 2)
    for zz in (4, 8, 11): lamp((x - 3.4, y + 3.4, z + zz), 1.5, 330, (.45, .72, 1), (-1, 1, 0)); lamp((x - 3.4, y - 3.4, z + zz), 1.5, 330, (.45, .72, 1), (-1, -1, 0))
    for k in range(5):       # mains from the starboard wall to the reactor's head
        zz = z + 6 + k * 1.2; r = .32 + .06 * (k % 2); pipe(m, (x1 - 1.2, y0 + .1, zz), (x1 - 1.2, y1 - .1, zz), r, ("steel", "olive", "gunmetal", "steel", "yellow")[k], 3, 14); yy = y - 5 + k * 2.4; pipe(m, (x1 - 1.2, yy, zz), (x + 3.4, y - 1.8 + k * .8, zz), .22, "steel", 2.4, 12); m.box((x1 - 1.2, yy, zz - .5), (1.0, .7, 1.0), "gunmetal", ch=.1); [m.box((x1 - .5, yq, zz - r - .2), (1.4, .14, .14), "gunmetal") for yq in np.arange(y0 + 2, y1, 5)]
    sx, sy, _ = STATIONS["ship_management"]; m.box((sx, sy, z), (9, 3.2, .25), "floor", ch=.03); decal(m, "lamp", (sx, sy + 1.6, z + .13), -X, Z, 8.8, .04, .006); decal(m, "yellow", (sx, sy + 1.5, z + .25), X, Y, 8.9, .1); console(m, sx, sy, z + .25, 0, 4.6, seed=11); [console(m, sx + s * 3.6, sy + .5, z + .25, -s * .5, 2.4, seed=12 + s) for s in (-1, 1)]; solid("engineering", (sx - 4.5, sy - .6, z), (sx + 4.5, sy + .6, z + 1.4), name="ship management")
    m.box((sx, y1 - .55, z + 2.5), (9.2, .3, 4.4), "gunmetal", ch=.08); monitor(m, (sx, y1 - .7, z + 4.7), X, Z, 8.6, 3.8, "ship", 3); [m.box((sx + s * 4.8, y1 - .5, z + 2.3), (.3, .5, 4.8), "gunmetal", ch=.05) for s in (-1, 1)]
    person(sx, sy + 1.3, z + .25, 0); person(24, -20, z, 2, True); person(38, -17.5, z, 1, True); hazard("engineering", 24.6, 39.4, -34.4, -19.6, .3)


def bunk(m, x, y, z, s):
    """Three berths in one frame; heads toward the wall (s = +1 when the wall is at +Y)."""
    k = Mesh(5)
    for e in (-1, 1): [k.box((e * 1.12, f * 1.48, 0), (.09, .09, 4.35), "gunmetal") for f in (-1, 1)]; [k.box((e * 1.12, 0, zz), (.06, 2.9, .06), "gunmetal") for zz in (.36, 1.81, 3.26, 4.25)]
    for j in range(3):
        zz = .4 + j * 1.45; k.box((0, 0, zz), (2.16, 2.94, .1), "gunmetal", ch=.02); k.box((0, 0, zz + .1), (1.96, 2.74, .17), "linen"); k.box((0, -.42, zz + .13), (2.0, 1.92, .17), "cloth" if j != 1 else "canvas"); k.box((0, .56, zz + .15), (2.0, .3, .165), "linen"); k.box((0, 1.02, zz + .26), (1.1, .5, .14), "linen"); k.cyl((-1.06, -1.0, zz + .5), (-1.06, .5, zz + .5), .018, mat="steel", n=6); [k.cyl((-1.06, f, zz + .1), (-1.06, f, zz + .5), .014, mat="steel", n=6) for f in (-1, .5)]
        k.box((0, 1.44, zz + .98), (.9, .07, .1), "gunmetal"); k.box((0, 1.40, zz + .985), (.7, .02, .05), "window" if j != 1 else "amber"); decal(k, "a_label%d" % (4 if j else 1), (.7, -1.47, zz + .05), X, Z, .09, .09, .004)
        k.box((.6 * (-1) ** j, -1.32, zz - .30 if j else .02), (.7, .38, .27), "canvas", ch=.03) if j == 0 else None
    for q in range(8): k.cyl((.55, -1.52, .35 + q * .45), (1.05, -1.52, .35 + q * .45), .016, mat="steel", n=6)
    [k.box((a, -1.52, .1), (.035, .035, 3.75), "steel") for a in (.55, 1.05)]; m.add(k, (x, y, z), 0 if s > 0 else PI)


def barracks():
    m, c, (x0, x1, y0, y1, z, h) = shell("barracks", watts=.6, kinds=["lockers", "poster", "lockers", "plates", "hose"])
    for i in range(8):
        x = -44 + i * 3.6
        for y in (y1 - 1.9, y0 + 1.9):
            s = 1 if y > -60 else -1; bunk(m, x, y, z, s); solid("barracks", (x - 1.2, y - 1.5, z), (x + 1.2, y + 1.5, z + 4.2), name="bunks"); crate(m, x + 1.75 * 0 - .2, y - s * 1.95, z, (1.3, .55, .5), 0, "olive") if i % 2 else None
    for i in range(4):       # mess tables, laid
        x = -40 + i * 5.6; solid("barracks", (x - 1.6, -72.5, z), (x + 1.6, -63.5, z + .8), name="table"); m.box((x, -68, z + .71), (1.7, 9, .06), "steel", ch=.015); m.box((x, -68, z + .64), (1.5, 8.8, .08), "gunmetal")
        for yy in (-71.5, -68, -64.5): m.box((x, yy, z), (.9, .5, .04), "gunmetal", ch=.01); m.box((x, yy, z), (.16, .16, .66), "gunmetal"); m.box((x, yy, z + .16), (2.8, .08, .1), "gunmetal")
        for s in (-1, 1): m.box((x + s * 1.4, -68, z + .40), (.46, 9, .05), "gunmetal", ch=.01); [m.box((x + s * 1.4, -72.45 + (q + .5) * 1.0 + .05, z + .45), (.42, .92, .05), "leather") for q in range(9)]; [m.box((x + s * 1.4, yy, z), (.1, .3, .42), "gunmetal") for yy in (-71.5, -68, -64.5)]
        for k in range(7):
            tx, ty = x + (-.42 if k % 2 else .42) + R2.uniform(-.05, .05), -72 + k * 1.3; m.box((tx, ty, z + .77), (.44, .34, .022), "white" if k % 3 else "olive", ch=.006); m.box((tx - .1, ty, z + .792), (.16, .24, .035), "canvas", ch=.01); m.box((tx + .1, ty + .05, z + .792), (.13, .13, .03), "red" if k % 2 else "linen", ch=.01); m.cyl((tx + .1, ty + .28, z + .77), (tx + .1, ty + .28, z + .88), .042, .046, "white", 12); m.box((tx + .165, ty + .28, z + .795), (.03, .012, .06), "white")
        for yy in (-70, -66): m.box((x, yy, z + .77), (.16, .16, .16), "brass", ch=.02)
    mm = Mesh(1); mm.box((0, .1, 6.9), (10.4, .5, 2.7), "gunmetal", ch=.06); monitor(mm, (0, .35, 8.25), -X, Z, 9.6, 2.1, "=DEMOCRACY NEVER SLEEPS", 3); m.add(mm, (x0 + .35, -68, z), -PI / 2); lamp((-30, -68, z + 5), 8, 260, WARM)
    for px, py, a, cr in ((-37, -66, -1.57, 1), (-31, -70, 1.57, 1), (-20, -64, .5, 0), (-26, -58, 3, 0)): person(px, py, z, a, bool(cr))


def trophy(m, x, y, z, k):
    """Six things worth showing."""
    if k == 0:       # an automaton's head
        g = Mesh(1); g.cyl((0, 0, 0), (0, 0, .35), .22, .28, "steel", 12); [g.cyl((.16 * math.cos(a), .16 * math.sin(a), .1), (.2 * math.cos(a), .2 * math.sin(a), .5), .035, mat="black", n=8) for a in np.arange(0, 6.2, 1.05)]; g.loft([[(a * .42, b, .4) for a, b in ((-1, .4), (1, .4), (.8, -.42), (-.8, -.42))], [(a * .5, b, .72) for a, b in ((-1, .45), (1, .45), (.8, -.5), (-.8, -.5))], [(a * .46, b, 1.12) for a, b in ((-1, .42), (1, .42), (.8, -.4), (-.8, -.4))], [(a * .3, b, 1.25) for a, b in ((-1, .3), (1, .3), (.8, -.25), (-.8, -.25))]], "gunmetal"); g.box((0, -.42, .84), (.66, .14, .16), "black"); [decal(g, "g_red", (e * .17, -.492, .92), X, Z, .13, .09, .004) for e in (-1, 1)]; [g.box((-.24 + i * .12, -.47, .5), (.07, .07, .2), "steel") for i in range(5)]; m.add(g, (x, y, z + .95), .3)
    elif k == 1:     # a bug's claw, mounted
        for s in (-1, 1): p = [(s * (.1 + .42 * math.sin(t)), 0, 1.05 + t * .85, .2 * (1 - t / 2.6) + .02) for t in np.linspace(0, 2.4, 9)]; m.loft([[(x + a + r * math.cos(q), y + b + r * .7 * math.sin(q), z + c_) for q in np.linspace(0, 6.28, 9)[:-1]] for a, b, c_, r in p], "canvas"); [m.cyl((x + a, y, z + c_), (x + a - s * .16, y - .05, z + c_ + .08), .04, .004, "linen", 6) for a, b, c_, r in p[2:8]]
        m.cyl((x, y, z + .9), (x, y, z + 1.15), .34, .26, "black", 16)
    elif k == 2: holo_globe(m, x, y, z + 2.4, .85, .7)
    elif k == 3:     # the super credit cup
        for (z0, r0), (z1, r1) in zip([(1.0, .34), (1.08, .34), (1.12, .12), (1.7, .08), (1.8, .16), (2.0, .4), (2.5, .5)], [(1.08, .34), (1.12, .12), (1.7, .08), (1.8, .16), (2.0, .4), (2.5, .5), (2.62, .54)]): m.cyl((x, y, z + z0), (x, y, z + z1), r0, r1, "brass", 24)
        for s in (-1, 1): [m.cyl((x + s * (.48 + .2 * math.sin(a)), y, z + 2.25 + .2 * math.cos(a)), (x + s * (.48 + .2 * math.sin(a + .4)), y, z + 2.25 + .2 * math.cos(a + .4)), .035, mat="brass", n=6) for a in np.arange(0, 3.1, .4)]
        flat(m, star(.45), (x, y, z + 2.95), X, Z, "brass", .03); flat(m, star(.45), (x, y, z + 2.95), -X, Z, "brass", .03)
    elif k == 4: g = Mesh(2); rifle(g, 0, -.1, 0, 1, 1.5, 1); m.add(g, (x, y, z + 2.1), .6); [m.cyl((x + q * math.sin(-.6), y + q * math.cos(.6), z + .9), (x + q * math.sin(-.6), y + q * math.cos(.6), z + 2.08), .03, mat="brass", n=8) for q in (-.4, .4)]
    else: g = Mesh(3); person(0, 0, 0, 0, False, g); m.add(g, (x, y, z + .95))


def trophy_hall():
    m, c, (x0, x1, y0, y1, z, h) = shell("trophy_hall", watts=.4, kinds=["poster", "plates", "plates", "poster", "vent"])
    for i in range(3):
        for j in range(3):
            x, y = 20 + i * 10, -77.5 + j * 9.5; m.cyl((x, y, z), (x, y, z + .18), 1.75, 1.7, "black", 8); m.cyl((x, y, z + .18), (x, y, z + .82), 1.52, 1.45, "white", 8); m.cyl((x, y, z + .82), (x, y, z + .92), 1.6, 1.5, "white", 8); m.tube((x, y, z + .70), (x, y, z + .78), 1.53, 1.3, "brass", 8); halo(m, (x, y, z + .92), 1.18, 1.27, n=32); solid("trophy_hall", (x - 1.4, y - 1.4, z), (x + 1.4, y + 1.4, z + 4), name="display")
            m.cyl((x, y, z + .92), (x, y, z + 3.8), 1.3, mat="g_glass", n=28, caps=False); m.cyl((x, y, z + 3.8), (x, y, z + 3.95), 1.38, 1.38, "gunmetal", 28); m.cyl((x, y, z + 3.95), (x, y, z + 4.08), 1.38, 1.1, "gunmetal", 28); m.cyl((x, y, z + 4.05), (x, y, z + h - 1), .05, mat="steel", n=8); flat(m, ring(.5, .95, 24), (x, y, z + 3.8), X, -Y, "lamp"); [m.cyl((x + 1.3 * math.cos(a), y + 1.3 * math.sin(a), z + .92), (x + 1.3 * math.cos(a), y + 1.3 * math.sin(a), z + 3.8), .03, mat="brass", n=6) for a in np.arange(PI / 8, 6.2, PI / 2)]
            decal(m, "brass", (x, y - 1.40, z + .46), X, V(0, .06, 1), .9, .28, .014); flat(m, letters(("AUTOMATON", "TERMINID", "VICTORY", "GOLD CUP", "SERVICE", "HELLDIVER")[(i + j * 3) % 6], .11), (x, y - 1.40, z + .46), X, V(0, .06, 1), "black", .02); trophy(m, x, y, z, (i + j * 3) % 6); lamp((x, y, z + 3.7), .8, 42, WARM)
    for y in (-80, -75, -61, -56): banner(m, x1 - 1, y, z + 8.2, 5.5, 2.6, -1, "a_banner" if y in (-80, -56) else "a_flag")
    carpet(m, 25, -83, -53, 2.6, z); carpet(m, 35, -83, -53, 2.6, z)
    for px, py, a in ((26, -66, 1), (34, -74, -2)): person(px, py, z, a)


def cradle():
    """The launch hatch a pod stands on: a collar in the deck, clamps and a lit iris."""
    p = Mesh(8); p.tube((0, 0, -.3), (0, 0, .10), 2.95, 2.7, "gunmetal", 40); p.tube((0, 0, -.3), (0, 0, .06), 2.72, 1.95, "floor", 40); p.tube((0, 0, -.4), (0, 0, .10), 1.98, 1.72, "steel", 40)
    s = ring(2.06, 2.62, 64); flat(p, unary_union([s.intersection(Polygon([(0, 0), (6 * math.cos(a), 6 * math.sin(a)), (6 * math.cos(a + .13), 6 * math.sin(a + .13))])) for a in np.arange(0, 6.28, PI / 12)]), (0, 0, .06), X, Y, "deck_yellow", .005)
    for k in range(8):       # iris blades
        a = k * PI / 4; b = a + PI / 4; p.poly([(1.74 * math.cos(a), 1.74 * math.sin(a), -.1), (1.74 * math.cos(b), 1.74 * math.sin(b), -.1), (.3 * math.cos(b + .9), .3 * math.sin(b + .9), -.05), (.3 * math.cos(a + .9), .3 * math.sin(a + .9), -.05)], [(0, 1, 2, 3)], "gunmetal" if k % 2 else "plate")
    halo(p, (0, 0, .10), 1.78, 1.9, "g_amber", 48)
    for k in range(4): a = k * PI / 2 + PI / 4; g = Mesh(k); g.box((0, 0, 0), (.62, .56, .34), "gunmetal", ch=.06); g.loft([[(-.3 + e, f * .16, .3) for e, f in ((0, -1), (.4, -1), (.4, 1), (0, 1))], [(-.75 + e, f * .13, .72) for e, f in ((0, -1), (.28, -1), (.28, 1), (0, 1))]], "yellow"); g.cyl((.25, 0, .3), (-.3, 0, .6), .05, mat="steel", n=8); p.add(g, (2.35 * math.cos(a), 2.35 * math.sin(a), .06), a)
    return p


def gantry(s, n):
    """The arm that holds one pod: a mast with rails, a carriage, hoses and its number. The pod stands at 0, 0; the mast at s * 4.2."""
    m = Mesh(n); x = s * 4.2; f = x - s * .75
    m.box((x, 0, 0), (1.9, 2.6, .5), "gunmetal", ch=.1); m.box((x + s * .1, 0, .5), (1.2, 1.5, 14.4), "charcoal"); [m.box((x, e * .86, .5), (1.45, .4, 14.4), "gunmetal", ch=0) for e in (-1, 1)]; [m.box((x + s * .05, 0, zz), (1.5, 2.25, .22), "gunmetal", ch=.03) for zz in (2.9, 4.7, 9.4, 11.6, 13.6)]
    [m.box((f, e * .45, .6), (.16, .14, 12.6), "steel") for e in (-1, 1)]; [m.box((f + s * .06, 0, .9 + i * .5), (.06, .72, .06), "steel") for i in range(24)]
    m.box((f - s * .16, 0, 5.0), (.4, 1.6, 1.5), "gunmetal", ch=.06); [m.cyl((f - s * .1, e * .7, zz), (f - s * .1, e * .95, zz), .16, mat="steel", n=12) for e in (-1, 1) for zz in (5.25, 6.2)]
    for e in (-1, 1): m.extrude([(f - s * .3, 5.2), (f - s * .3, 6.2), (s * .5, 5.95), (s * .5, 5.45)], e * .28 - .07 if e > 0 else -.35, .35 if e > 0 else -.21, "plate", axis="y"); 
    [m.box((s * (.9 + i * .75), 0, 5.5), (.1, .56, .36), "gunmetal") for i in range(4)]; m.cyl((f - s * .3, 0, 4.9), (s * 1.2, 0, 5.5), .09, mat="steel", n=10)
    m.cyl((0, 0, 4.45), (0, 0, 4.75), .72, .72, "yellow", 24); m.cyl((0, 0, 4.75), (0, 0, 5.1), .62, .5, "gunmetal", 24); m.cyl((0, 0, 5.1), (0, 0, 6.2), .3, mat="steel", n=16); m.box((0, 0, 5.35), (1.1, .84, .7), "gunmetal", ch=.08); decal(m, "a_hazard", (0, -.42, 5.7), X, Z, .8, .3); decal(m, "a_hazard", (0, .42, 5.7), -X, Z, .8, .3)
    for e in (-1, 1):
        pts = [(f - s * .1, e * .6, 7.2), (f - s * .9, e * .55, 6.9), (s * 1.2, e * .4, 6.75), (s * .4, e * .3, 6.3), (s * .3, e * .3, 6.0)]; [m.cyl(a, b, .055, mat="rubber", n=8) for a, b in zip(pts, pts[1:])]
    k = Mesh(1); k.box((0, .1, 1.35), (1.5, .24, 1.7), "gunmetal", ch=.05); monitor(k, (0, .22, 2.45), -X, Z, 1.2, .7, "list", n); [k.box((-.5 + i * .2, .24, 1.55), (.1, .05, .1), ("red", "yellow", "black", "black", "black", "white")[i]) for i in range(6)]; decal(k, "a_label1", (.42, .22, 1.85), -X, Z, .24, .24); [k.cyl((e * .5, .1, .5), (e * .5, .1, 1.35), .05, mat="rubber", n=8) for e in (-1, 1)]; m.add(k, (f, 0, 0), s * PI / 2)
    m.box((f - s * .02, 0, 7.4), (.12, 1.7, 1.7), "gunmetal", ch=.03); flat(m, letters(str(n), 1.5), (f - s * .08, 0, 8.25), V(0, -s, 0), Z, "yellow", .006); m.box((f - s * .1, 0, 9.3), (.3, 1.4, .24), "black", ch=.03); decal(m, "amber", (f - s * .25, 0, 9.42), V(0, -s, 0), Z, 1.2, .14, .004)
    return m


def hellpod():
    """Stand-in drop pod for the pictures, nose down."""
    p = Mesh(9); p.cyl((0, 0, .15), (0, 0, 1.0), .35, 1.0, "black", 24); p.cyl((0, 0, 1.0), (0, 0, 1.35), 1.0, 1.12, "steel", 24); p.cyl((0, 0, 1.35), (0, 0, 3.7), 1.12, 1.12, "gunmetal", 24); p.tube((0, 0, 1.6), (0, 0, 1.85), 1.13, 1.0, "yellow", 24); p.cyl((0, 0, 3.7), (0, 0, 4.2), 1.12, .72, "plate", 24); p.cyl((0, 0, 4.2), (0, 0, 4.45), .5, mat="steel", n=16)
    for k in range(4): a = k * PI / 2 + PI / 4; ca, sa = math.cos(a), math.sin(a); p.box((1.2 * ca, 1.2 * sa, 1.4), (.34, .3, 2.5), "plate", ch=.05, yaw=a); p.box((1.42 * ca, 1.42 * sa, 3.0), (.46, .08, 1.0), "gunmetal", yaw=a, taper=(.4, 1))
    p.box((0, -1.03, 1.95), (1.1, .24, 1.7), "black", ch=.04); p.box((0, -1.1, 2.05), (.9, .14, 1.45), "padding"); decal(p, "lamp", (0, -1.16, 3.4), X, Z, .8, .08); [decal(p, "a_star", (0, 1.13, 2.7), -X, Z, .6, .6, .004)]
    return p


def hellpod_bay():
    m, c, (x0, x1, y0, y1, z, h) = shell("hellpod_bay", watts=.4, tile=2.4, glass=(10, 13, 2, 16), kinds=["pipes", "breaker", "vent", "plates", "hose", "screen"]); n = 16
    for i in range(n):       # stairs down from the concourse, with lit nosings
        zz = z + 4 - i * .25; y = y1 - (i + .5) * .5; m.quad([(7, y + .25, zz), (-7, y + .25, zz), (-7, y - .25, zz), (7, y - .25, zz)], "floor", tint=1); m.quad([(-7, y - .25, zz - .25), (7, y - .25, zz - .25), (7, y - .25, zz), (-7, y - .25, zz)], "gunmetal", tint=1); m.box((0, y - .22, zz - .035), (13.9, .07, .04), "steel"); decal(m, "yellow", (0, y - .16, zz), X, Y, 13.8, .06, .008); decal(m, "lamp", (0, y - .25, zz - .09), X, Z, 13.4, .03, .006) if i % 2 == 0 else None
    for x in (-2.4, 2.4): [m.cyl((x, y1 - .3 - q * 2.45, z + 3.85 - q * 1.22), (x, y1 - .3 - q * 2.45, z + 4.95 - q * 1.22), .035, mat="steel", n=8) for q in range(4)]; m.cyl((x, y1 - .3, z + 4.95), (x, y1 - 7.65, z + 1.28), .04, mat="yellow", n=8)
    ang = math.degrees(math.atan2(4, 8)); SOLID["hellpod_bay"].append({"name": "stairs", "center": [0, y1 - 4, z + 1.73], "half": [4.6, 7, .25], "yaw": 90, "pitch": round(ang, 3)})
    for i in range(7): solid("hellpod_bay", (-7, y1 - i - 1, z - .5), (7, y1 - i if i else y1 + 1, z + 4 - (i + 1) * .5 - .3), name="under the stairs")
    for s in (-1, 1): m.extrude([(y1, z), (y1 - 8.2, z), (y1 - 8.2, z + .7), (y1, z + 5)], *sorted((s * 7, s * 7.5)), "gunmetal", axis="x"); m.extrude([(y1, z + 5), (y1 - 8.2, z + .7), (y1 - 8.2, z + .86), (y1, z + 5.16)], *sorted((s * 6.96, s * 7.54)), "yellow", axis="x"); solid("hellpod_bay", (min(s * 7, s * 7.5), y1 - 8.2, z), (max(s * 7, s * 7.5), y1, z + 4.5), name="stair side"); [decal(m, "a_label%d" % (i * 2), (s * 7.5, y1 - 1.2 - i * 1.6, z + 1.4), V(0, s, 0), Z, .5, .5) for i in range(3)]
    pod, hatch = hellpod(), cradle()
    for i, (px, py, pz) in enumerate(HELLPODS):
        s = 1 if px > 0 else -1; FLOORS["hellpod_bay"]["holes"].append(Point(px, py).buffer(2.8, 10)); m.add(hatch, (px, py, pz)); EXTRA["hellpods"].add(pod, (px, py, pz), (-PI / 2 if s < 0 else PI / 2) + PI); solid("standins", (px - 1.2, py - 1.2, pz), (px + 1.2, py + 1.2, pz + 4.4), name=f"hellpod {i + 1}")
        m.add(gantry(s, i + 1), (px, py, pz)); m.cyl((px, py, z + 7.0), (px, py, z + h - 1), .07, mat="steel", n=8); m.box((px, py, z + 6.2), (.7, .5, .9), "yellow", ch=.08); lamp((px - s * 1.5, py, pz + 9.5), 1.6, 210, COOL); lamp((px, py, pz + .1), 1.4, 25, WARM, (0, 0, 1)); floor_line("hellpod_bay", px - s * 4.3, py - 3.2, px - s * 4.3, py + 3.2, .24); [floor_line("hellpod_bay", px - s * 4.3, py + e * 3.1, px - s * 3.4, py + e * 3.1, .24) for e in (-1, 1)]; paint("hellpod_bay", shapely.affinity.translate(shapely.affinity.rotate(letters(str(i + 1), 1.5), 90 * -s, origin=(0, 0)), px - s * 5.3, py))
    for s in (-1, 1): m.box((s * 11, -122, z + h - 3.2), (1.0, 46, .16), "gunmetal"); m.box((s * 11, -122, z + h - 3.1), (.3, 46, .8), "gunmetal"); m.box((s * 11, -122, z + h - 2.3), (1.0, 46, .16), "gunmetal"); [decal(m, "a_hazard", (s * 11 - e * .5, y, z + h - 3.12), V(0, -e, 0), Z, 1.2, .14, .004) for e in (-1, 1) for y in range(-143, -98, 6)]; floor_line("hellpod_bay", s * 4.05, -142, s * 4.05, -101, .16)
    for s in (-1, 1):        # side galleries
        solid("hellpod_bay", (min(s * 23.4, s * 28), -146, z + 8.9), (max(s * 23.4, s * 28), -92, z + 9.4), name="gallery"); m.box((s * 25.7, -119, z + 9.26), (4.6, 54, .14), "floor"); m.box((s * 25.7, -119, z + 9.0), (4.4, 54, .28), "charcoal"); m.box((s * 23.45, -119, z + 8.92), (.16, 54, .56), "gunmetal"); decal(m, "yellow", (s * 23.37, -119, z + 9.2), V(0, -s, 0), Z, 53, .16, .005); rail(m, (s * 23.5, -145.4), (s * 23.5, -92.6), z + 9.4); [m.box((s * 25.7, y, z + 8.7), (4.4, .2, .3), "gunmetal") for y in np.arange(-145, -92, 3)]
        for y in range(-142, -96, 8): k = Mesh(y); k.box((0, .16, 1.0), (4.8, .34, 2.6), "gunmetal", ch=.05); monitor(k, (0, .33, 2.3), -X, Z, 4.3, 2.1, None, y + s * 7); m.add(k, (s * 27.85, y, z + 9.4), s * PI / 2); crate(m, s * 25.8, y + 4, z, yaw=R2.uniform(-.2, .2)); crate(m, s * 25.8, y + 4, z + .92, (1.2, .9, .7), R2.uniform(-.3, .3), "gunmetal")
    lx, ly, _ = STATIONS["stratagem_loadout"]; m.cyl((lx, ly, z), (lx, ly, z + .1), 1.7, 1.66, "floor", 40); halo(m, (lx, ly, z + .1), 1.48, 1.56); table_ring(m, (lx, ly, z + .1), 1.02, .98); disc(m, (lx, ly, z + 1.02), .88, "g_scr", 32, .012); [flat(m, ring(r, r + .018, 40), (lx, ly, z + 1.035), X, Y, "g_holo") for r in (.3, .58, .84)]; [flat(m, star(.13) if a < 1 else sbox(-.1, -.1, .1, .1), (lx + .45 * math.cos(a), ly + .45 * math.sin(a), z + 1.04), X, Y, "g_amber") for a in np.arange(0, 6.2, PI / 3)]; solid("hellpod_bay", (lx - .8, ly - .8, z), (lx + .8, ly + .8, z + 1.1), name="loadout")
    for px, py, a in ((-7.0, -110, -1.57), (7.0, -119, 1.57), (-6.6, -128, -1.57), (1.2, -106, .4), (6.2, -137, 1.57)): person(px, py, z, a)
    for px, py, a in ((-15.5, -123, 1), (15.6, -114.5, 4)): person(px, py, z, a, True)


PADS = {"PELICAN": (23, -181), "EAGLE 1": (-23, -181), "BUZZARD": (-23, -239), "ARRIVALS": (23, -239), "EAGLE 2": (-58, -181), "BUZZARD 2": (-58, -239), "BAY 7": (58, -181), "BAY 8": (58, -239)}


def hangar():
    m, c, (x0, x1, y0, y1, z, h) = shell("hangar", beams=10, skip=("y0",), watts=1.0, kinds=["pipes", "vent", "breaker", "plates", "plates", "hose", "lockers"]); room = "hangar"
    solid(room, (x0, y0 - 1, z), (x1, y0, z + h), name="force field")
    for s in (-1, 1):        # the open stern: a heavy portal round a force field
        m.extrude([(s * 80, y0 - 1.5), (s * 74.8, y0 - 1.5), (s * 74.4, y0 - .9), (s * 74.4, y0 + .9), (s * 75, y0 + 1.5), (s * 80, y0 + 1.5)], z, z + h, "gunmetal", axis="z")
        for k in range(8): p = Mesh(k); plate(p, -2.3, 2.3, .15, 2.95, 0, .18, "plate" if k % 3 == 1 else "gunmetal", cut=.3); (decal(p, "a_hazard", (-1.1, .18, 1.5), -X, Z, 2.1, 2.1), decal(p, "a_hazard", (1.1, .18, 1.5), -X, Z, 2.1, 2.1)) if k < 2 else None; m.add(p, (s * 77.5, y0 + 1.5, z + .3 + k * 3.1)); m.box((s * 74.32, y0, z + 1.2 + k * 2.75), (.24, 1.1, 2.2), "black", ch=.05); m.box((s * 74.2, y0, z + 1.4 + k * 2.75), (.04, .5, 1.8), "holo")
    m.extrude([(y0 - 1.5, z + h - 4.6), (y0 - .9, z + h - 5), (y0 + .9, z + h - 5), (y0 + 1.5, z + h - 4.4), (y0 + 1.5, z + h), (y0 - 1.5, z + h)], -75.5, 75.5, "gunmetal", axis="x"); [m.box((-72 + i * 6, y0, z + h - 5.12), (5, .9, .16), "black", ch=.03) or m.box((-72 + i * 6, y0, z + h - 5.14), (4.4, .5, .03), "holo") for i in range(25)]
    for i in range(38): p = Mesh(i); plate(p, -1.9, 1.9, 0, 1.5, 0, .14, "gunmetal", cut=.2); m.add(p, (-74 + i * 4, y0 + 1.5, z + h - 4.1)); decal(m, "a_hazard", (-75 + i * 2, y0 + 1.5, z + h - 2.3), -X, Z, 2, .6, .01); decal(m, "a_hazard", (1 + i * 2, y0 + 1.5, z + h - 2.3), -X, Z, 2, .6, .01)
    m.quad([(74.2, y0, z), (-74.2, y0, z), (-74.2, y0, z + h - 5), (74.2, y0, z + h - 5)], "g_field", tint=1)
    for name, (px, py) in PADS.items():        # landing spots: painted, with lights sunk in the deck
        o = lambda r0, r1, k=96: ring(r0, r1, k, (px, py)); paint(room, o(15.1, 15.6)); paint(room, o(13.2, 13.34).difference(unary_union([Polygon([(px, py), (px + 30 * math.cos(a), py + 30 * math.sin(a)), (px + 30 * math.cos(a + .12), py + 30 * math.sin(a + .12))]) for a in np.arange(0, 6.28, PI / 12)])), "deck_white"); f = 1 if py > -200 else -1
        for e in (-1, 1): paint(room, sbox(px + e * 1.2 - .2, py - 9, px + e * 1.2 + .2, py + 9)); paint(room, sbox(px + e * 3.9 - 2.5, py - .2, px + e * 3.9 + 2.5, py + .2))
        paint(room, shapely.affinity.translate(shapely.affinity.rotate(letters(name, 2.6), 180, origin=(0, 0)), px, py + 11.4), "deck_white")
        for k in range(16): a = k * PI / 8; m.cyl((px + 16.3 * math.cos(a), py + 16.3 * math.sin(a), z), (px + 16.3 * math.cos(a), py + 16.3 * math.sin(a), z + .05), .3, .24, "gunmetal", 12); disc(m, (px + 16.3 * math.cos(a), py + 16.3 * math.sin(a), z + .05), .17, "amber" if k % 2 else "window", 12, .004)
        for a in (.785, 2.356, 3.927, 5.498): m.box((px + 7 * math.cos(a), py + 7 * math.sin(a), z - .01), (.7, .7, .04), "steel", ch=.01, yaw=a)
        k = Mesh(1); k.box((0, 0, 0), (1.6, .7, .9), "yellow", ch=.08); k.box((0, 0, .2), (1.64, .5, .5), "black"); monitor(k, (0, .35, 1.25), -X, Z, .7, .4, "list", 4); lamp((px, py, z + h - 3), 9, 2600)
    for craft, name, L, W, H in ((None, "PELICAN", 12, 9.5, 7.5), (None, "EAGLE 1", 10.5, 7.6, 6.2), (None, "BUZZARD", 9.5, 11, 6.2)): px, py = PADS[name]; solid("standins", (px - W * .45, py - L, z), (px + W * .45, py + L, z + H * .7), name=name.title())
    for s in (-1, 1): floor_line(room, s * 4.5, -284, s * 4.5, -151, .35); m.box((s * 5.1, -217.5, z - .012), (.26, 133, .024), "steel"); decal(m, "lamp", (s * 5.1, -217.5, z + .012), X, Y, .1, 132.6, .003); m.box((s * 75, -217.5, z + h - 5), (1.0, 133, .2), "gunmetal"); m.box((s * 75, -217.5, z + h - 4.8), (.3, 133, 1.1), "gunmetal"); m.box((s * 75, -217.5, z + h - 3.7), (1.0, 133, .2), "gunmetal"); [m.box((s * 75, y, z + h - 3.5), (.4, .4, 2.6), "gunmetal") for y in range(-280, -150, 10)]
    floor_line(room, 0, -281, 0, -152, .4, "deck_white", 2)
    for y, x in ((-197, 12), (-222, -14), (-268, 40)):     # bridge cranes
        for e in (-1, 1): m.box((0, y + e * .9, z + h - 6.2), (150, .5, 1.3), "yellow", ch=0); [m.box((q, y + e * .9, z + h - 6.3), (.12, .62, 1.5), "gunmetal") for q in range(-72, 76, 8)]
        [m.box((s * 74.6, y, z + h - 5.0), (1.4, 3.4, .7), "gunmetal", ch=.08) for s in (-1, 1)]; m.box((x, y, z + h - 5.0), (3.2, 3.0, .5), "gunmetal", ch=.05); m.box((x, y, z + h - 7.6), (2.2, 1.1, 1.5), "gunmetal", ch=.1); m.cyl((x - .8, y, z + h - 7.2), (x + .8, y, z + h - 7.2), .5, mat="steel", n=16); [m.cyl((x + e * .3, y, z + h - 13), (x + e * .3, y, z + h - 7.6), .05, mat="steel", n=6) for e in (-1, 1)]; m.box((x, y, z + h - 13.7), (1.1, .5, .9), "yellow", ch=.1); hook = [(x + .34 * math.cos(a), y, z + h - 14.3 + .34 * math.sin(a)) for a in np.linspace(2.4, 6.3, 9)]; [m.cyl(p, q, .09, mat="steel", n=8) for p, q in zip(hook, hook[1:])]; m.cyl((x, y, z + h - 14.0), (x, y, z + h - 13.6), .09, mat="steel", n=8); decal(m, "a_hazard", (x, y - .25, z + h - 13.2), X, Z, .9, .5, .004)
    for s in (-1, 1):
        for yy in (-160, -200, -222, -262, -278):
            for k in range(5): crate(m, s * (77.4 - (k % 2) * 2), yy + (k // 2) * 1.7 - 2, z + (.92 if k == 4 else 0), yaw=R2.uniform(-.08, .08), mat=R2.choice(["olive", "gunmetal", "olive"]))
        for y in (-172, -190, -231, -250):
            tank(m, (s * 77, y - 3.4, z + 1.7), (s * 77, y + 3.4, z + 1.7), 1.42, "white" if y % 4 else "olive"); [m.box((s * 77, y + e * 1.9, z), (2.4, .5, .9), "gunmetal", ch=.06) for e in (-1, 1)]; m.box((s * 77, y, z), (1.4, 5, .2), "gunmetal"); pipe(m, (s * 78.2, y, z + 1.2), (s * 79.8, y, z + 1.2), .12); m.cyl((s * 77, y, z + 3.05), (s * 77, y, z + 3.3), .3, mat="gunmetal", n=16); decal(m, "a_label0", (s * 75.62, y + 1.2, z + 1.75), V(0, -s, 0), Z, .6, .6, .03); solid(room, (s * 77 - 1.5, y - 3.5, z), (s * 77 + 1.5, y + 3.5, z + 3.1), name="fuel tank")
        m.box((s * 76.5, -217.5, z + 12.26), (7, 133, .14), "floor"); m.box((s * 76.5, -217.5, z + 12.0), (6.8, 133, .26), "charcoal"); m.box((s * 73.1, -217.5, z + 11.9), (.18, 133, .6), "gunmetal"); decal(m, "yellow", (s * 73.01, -217.5, z + 12.2), V(0, -s, 0), Z, 132, .18, .006); rail(m, (s * 73.3, -283), (s * 73.3, -152), z + 12.4); [m.extrude([(s * 80, z + 9.6), (s * 80, z + 12), (s * 74, z + 12), (s * 74, z + 11.7)], y - .16, y + .16, "gunmetal", axis="y") for y in range(-279, -150, 6)]; [decal(m, "lamp", (s * 74.6, y, z + 12.0), X, -Y, .3, 3.6, .01) for y in range(-276, -150, 6)]
    for px, py, a, cr in ((14, -170, 1, 1), (31.5, -190, 4, 1), (-14, -174, 5, 1), (-12.6, -238, 1.5, 1), (0, -160, 0, 0), (2, -163, .3, 0), (-1.8, -166, 0, 0), (1, -200, 3, 1)): person(px, py, z, a, bool(cr))


def shell_round(m, a, b, r, mat="olive"):
    """An artillery round from its base at a to its nose at b: brass case, bands, painted tip."""
    a, b = V(*a), V(*b); L = np.linalg.norm(b - a); d = (b - a) / L; P = lambda t: a + d * L * t; m.cyl(P(0), P(.02), r * 1.06, mat="brass", n=20); m.cyl(P(.02), P(.30), r * .98, mat="brass", n=20, caps=False); m.cyl(P(.30), P(.33), r * 1.02, mat="steel", n=20); m.cyl(P(.33), P(.62), r, mat=mat, n=20, caps=False); m.cyl(P(.62), P(.66), r * 1.005, mat="yellow", n=20, caps=False)
    pr = [(.66, 1), (.78, .88), (.88, .64), (.95, .38), (1, .1)]; [m.cyl(P(t0), P(t1), r * k0, r * k1, mat, 20, caps=i == 3) for i, ((t0, k0), (t1, k1)) in enumerate(zip(pr, pr[1:]))]


def breech(n):
    """One 380 mm gun's rear end, pointing along +X; its middle line 3 m up, the hull wall at x = 8."""
    m = Mesh(n); at = lambda x, y, z: (x, y, 3 + z)
    m.box((1.5, 0, 0), (9, 7, .22), "floor"); m.box((1.5, 0, .22), (8.2, 5.6, .28), "gunmetal", ch=.05)
    for e in (-1, 1):        # cradle walls with trunnions
        m.extrude([(-2.6, .5), (5.6, .5), (5.6, 2.2), (3.4, 3.9), (.2, 3.9), (-1.0, 2.6), (-2.6, 1.9)], *sorted((e * 2.05, e * 2.45)), "gunmetal", axis="y"); m.cyl((1.7, e * 2.4, 3), (1.7, e * 2.75, 3), .75, .7, "steel", 24); m.cyl((1.7, e * 2.7, 3), (1.7, e * 2.85, 3), .42, mat="gunmetal", n=8); bolts(m, [(1.7 + .6 * math.cos(a), e * 2.72, 3 + .6 * math.sin(a)) for a in np.arange(0, 6.2, PI / 4)], (0, e, 0), .05, .04)
        k = Mesh(e + 3); [plate(k, -2.2 + i * 1.5, -.85 + i * 1.5, .75, 1.75, 0, .08, "plate" if i == 1 else "gunmetal") for i in range(4)]; m.add(k, (1.4, e * 2.45, 0), 0 if e > 0 else PI)
        m.cyl(at(-1.6, e * 1.5, 1.35), at(5, e * 1.5, 1.35), .30, mat="gunmetal", n=16); m.cyl(at(5, e * 1.5, 1.35), at(7.6, e * 1.5, 1.35), .17, mat="steel", n=14); m.tube(at(-1.7, e * 1.5, 1.35), at(-1.4, e * 1.5, 1.35), .36, .2, "black", 16); m.cyl(at(-1.0, e * 1.5, -1.3), at(6.8, e * 1.5, -1.3), .2, mat="steel", n=12)
    m.loft([[at(x, a * w, b * w) for a, b in ((-1, -.55), (-.55, -1), (.55, -1), (1, -.55), (1, .55), (.55, 1), (-.55, 1), (-1, .55))] for x, w in ((-2.0, 1.45), (-1.7, 1.75), (.9, 1.75), (1.2, 1.55))], "gunmetal"); [m.tube(at(x, 0, 0), at(x + .22, 0, 0), 1.92, 1.6, "plate", 32) for x in (-1.5, .4)]; m.tube(at(-.8, 0, 0), at(-.45, 0, 0), 1.86, 1.6, "yellow", 32)
    m.tube(at(-2.6, 0, 0), at(-2.0, 0, 0), 1.42, .62, "steel", 32); m.cyl(at(-2.05, 0, 0), at(-2.02, 0, 0), .64, mat="black", n=24)      # the open bore
    g = Mesh(2); g.cyl((0, 0, 0), (.42, 0, 0), 1.0, 1.0, "steel", 28); g.cyl((.42, 0, 0), (.7, 0, 0), .8, .62, "steel", 28); [g.box((.5, .72 * math.cos(a), .72 * math.sin(a) - .08), (.22, .26, .16), "gunmetal") for a in np.arange(0, 6.2, PI / 4)]; g.cyl((-.2, 0, 0), (0, 0, 0), .3, .4, "gunmetal", 16); valve_ = [g.cyl((-.16, 0, 0), (-.16, .75 * math.cos(a), .75 * math.sin(a)), .035, mat="steel", n=8) for a in (0, 2.1, 4.2)]; m.add(g, at(-2.9, 2.0, 0), PI / 2 + .2); m.box(at(-2.55, 1.35, -.5), (.4, .5, 1.0), "gunmetal", ch=.05)
    m.cyl(at(1.2, 0, 0), at(4.4, 0, 0), 1.35, 1.25, "steel", 32); m.tube(at(4.2, 0, 0), at(4.6, 0, 0), 1.5, 1.2, "gunmetal", 32); m.cyl(at(4.6, 0, 0), at(9.2, 0, 0), 1.12, 1.05, "steel", 32); m.tube(at(6.9, 0, 0), at(7.5, 0, 0), 2.35, 1.15, "gunmetal", 40); m.tube(at(6.6, 0, 0), at(6.95, 0, 0), 1.9, 1.15, "padding", 40); bolts(m, [at(6.9, 2.12 * math.cos(a), 2.12 * math.sin(a)) for a in np.arange(0, 6.2, PI / 10)], (-1, 0, 0), .07, .06)
    # loading tray with a round on it, and the gunner's panel
    m.box((-5.6, 0, 0), (4.8, 1.5, .16), "gunmetal", ch=.02); [m.box((x, 0, .16), (.24, 1.0, .8 + .0), "gunmetal") for x in (-7.2, -5.6, -4.0)]; m.extrude([(-.62, 1.32), (-.5, .92), (.5, .92), (.62, 1.32), (.54, 1.34), (.42, 1.0), (-.42, 1.0), (-.54, 1.34)], -7.8, -3.3, "steel", axis="x"); shell_round(m, (-7.6, 0, 1.44), (-3.9, 0, 1.44), .42); [m.cyl((x, -.5, .86), (x, .5, .86), .07, mat="rubber", n=10) for x in np.arange(-7.6, -3.4, .5)]
    k = Mesh(6); k.box((0, 0, 0), (.5, .4, 1.0), "gunmetal", ch=.04); k.box((0, 0, 1.0), (.8, .5, .12), "gunmetal"); monitor(k, (0, .1, 1.5), -X, Z, .72, .5, "target", n); [k.box((-.25 + i * .12, .16, 1.12), (.06, .06, .05), ("red", "yellow", "white", "black", "black")[i]) for i in range(5)]; m.add(k, (-2.6, -3.0, 0), PI / 2)
    return m


def gun_deck(room, s):
    m, c, (x0, x1, y0, y1, z, h) = shell(room, watts=.55, beams=8, kinds=["plates", "breaker", "pipes", "plates", "hose", "vent"]); out = x1 if s > 0 else x0; inn = x0 if s > 0 else x1
    for i in range(5):
        y = -250 + i * 20; gx = out - s * 8; m.add(breech(i + 1), (gx, y, z), 0 if s > 0 else PI); solid(room, (min(gx - s * 2.7, out), y - 3.5, z), (max(gx - s * 2.7, out), y + 3.5, z + 4.8), name=f"gun {i + 1}")
        b = Mesh(4); b.box((0, .3, 5.2), (4.2, .3, 1.7), "gunmetal", ch=.05); flat(b, letters(f"380-{i + 1}", 1.15), (0, .45, 6.05), -X, Z, "yellow", .006); m.add(b, (out, y + 5.4, z), s * PI / 2); lamp((gx - s * 3, y, z + 7), 2, 330, WARM)
        if i < 4:            # ready rounds, standing in a rack
            k = Mesh(5); k.box((0, 0, 0), (1.4, 3.6, .16), "gunmetal", ch=.03); [[k.box((e * .62, 0, zz), (.06, 3.5, .1), "steel") for e in (-1, 1)] for zz in (.7, 1.7)]; [k.box((e * .62, f * 1.72, 0), (.09, .09, 1.85), "gunmetal") for e in (-1, 1) for f in (-1, 1)]; [shell_round(k, (0, q * 1.05, .16), (0, q * 1.05, 2.9), .42, "olive" if q else "red") for q in (-1, 0, 1)]; m.add(k, (out - s * 1.6, y + 10, z))
        floor_line(room, gx - s * 8.3, y - 3.9, gx - s * 8.3, y + 3.9, .2); [floor_line(room, gx - s * 8.3, y + e * 3.85, gx - s * 3, y + e * 3.85, .2) for e in (-1, 1)]; person(gx - s * 4.4, y + 2.4, z, s * 1.57 * (1 if i % 2 else -1), True)
    floor_line(room, inn + s * 2.2, y0 + 1, inn + s * 2.2, y1 - 1, .2)
    m.box((out - s * 12.8, (y0 + y1) / 2, z + h - 1.5), (.5, y1 - y0 - 1, .14), "gunmetal"); m.box((out - s * 12.8, (y0 + y1) / 2, z + h - 1.4), (.14, y1 - y0 - 1, .5), "gunmetal")
    for i in range(5): y = -250 + i * 20; m.box((out - s * 12.8, y + 3, z + h - 2.1), (.8, 1.1, .6), "yellow", ch=.06); m.cyl((out - s * 12.8, y + 3, z + h - 5), (out - s * 12.8, y + 3, z + h - 2.1), .035, mat="steel", n=6); m.box((out - s * 12.8, y + 3, z + h - 5.4), (.3, .9, .4), "yellow", ch=.05); [m.cyl((out - s * 12.8, y + 3 + e * .35, z + h - 5.4), (out - s * 12.8, y + 3 + e * .5, z + h - 6.0), .05, mat="steel", n=6) for e in (-1, 1)]


def briefing():
    m, c, (x0, x1, y0, y1, z, h) = shell("briefing", watts=.55, kinds=["poster", "plates", "screen", "plates", "poster", "vent"]); k = Mesh(1); k.box((0, .3, 1.8), (31, .5, 8.4), "gunmetal", ch=.1); monitor(k, (0, .55, 6.0), -X, Z, 18, 7.2, "map", 21)
    for q in (-1, 1): [monitor(k, (q * 12, .55, 3.4 + j * 2.55), -X, Z, 5, 2.2, ("graph", "planet", "list", "target", "wave", "ship")[j + (3 if q > 0 else 0)], 30 + j + q) for j in range(3)]; k.box((q * 15.7, .4, 1.6), (.5, .8, 8.9), "gunmetal", ch=.08)
    k.box((0, .45, 10.2), (31.6, .9, .4), "gunmetal", ch=.08); m.add(k, (-42, y1 - .45, z), PI)
    m.box((-42, 30.5, z), (22, 6, .5), "floor", ch=.03); solid("briefing", (-53, 27.5, z), (-31, 33.5, z + .5), name="stage"); decal(m, "lamp", (-42, 27.5, z + .34), X, Z, 21.4, .05, .006); decal(m, "yellow", (-42, 27.66, z + .5), X, Y, 21.8, .12)
    m.loft([[(-49 + a * .5, 30 + b, z + .5) for a, b in ((-1, -.3), (1, -.3), (1, .3), (-1, .3))], [(-49 + a * .66, 30 + b, z + 1.5) for a, b in ((-1, -.4), (1, -.4), (1, .4), (-1, .4))], [(-49 + a * .66, 30 + b, z + (1.6 if b < 0 else 1.75)) for a, b in ((-1, -.4), (1, -.4), (1, .4), (-1, .4))]], "white"); decal(m, "a_seal", (-49, 29.655, z + 1.05), X, V(0, -.1, 1), .62, .62, .006); person(-49, 31, z + .5, 0, True); solid("briefing", (-49.7, 29.6, z), (-48.3, 30.4, z + 1.7), name="lectern"); [m.cyl((-49 + e * .2, 30.1, z + 1.7), (-49 + e * .12, 29.9, z + 2.1), .012, mat="black", n=6) for e in (-1, 1)]
    table_ring(m, (-42, 20, z), 2.6, .96); disc(m, (-42, 20, z + .92), 2.24, "g_scr", 40, .008); solid("briefing", (-44.3, 17.7, z), (-39.7, 22.3, z + 1), name="map table"); rg = random.Random(5)
    for i in range(34): a, q = rg.uniform(0, 6.28), rg.uniform(.2, 1.95); w = rg.uniform(.1, .24); m.box((-42 + q * math.cos(a), 20 + q * math.sin(a), z + .94), (w, w, rg.uniform(.08, .7)), "g_holo" if i % 6 else "g_amber")
    [flat(m, ring(r, r + .025, 48), (-42, 20, z + .95), X, Y, "g_holo") for r in (1.0, 2.1)]; lamp((-42, 20, z + 2.4), 2, 160, (.35, .7, 1)); lamp((-42, y1 - 2, z + 6), 12, 420, (.45, .72, 1), (0, -1, -.2), 5)
    for k in range(4):
        y = 12.5 - k * 3.6; zz = z + .3 * k
        for q in (-1, 1):
            if q > 0 and k > 1: continue
            cx = -42 + q * 7.6
            if k: m.box((cx, y - .6, z), (12.4, 3.6, .3 * k), "floor", ch=.02); solid("briefing", (cx - 6.2, y - 2.4, z), (cx + 6.2, y + 1.2, zz), name="step"); decal(m, "lamp", (cx, y + 1.2, zz - .1), -X, Z, 12.2, .035, .006); decal(m, "yellow", (cx, y + 1.1, zz), X, Y, 12.3, .08)
            m.box((cx, y, zz), (11.4, .7, .1), "black"); [m.box((cx - 5.2 + i * 2.6, y - .05, zz), (.12, .74, .42), "gunmetal", ch=.02) for i in range(5)]
            for i in range(10): sx = cx - 5.13 + i * 1.14; m.box((sx, y, zz + .38), (1.06, .82, .15), "leather"); m.loft([[(sx + a * .52, y - .40 + b, zz + .55) for a, b in ((-1, 0), (1, 0), (1, .1), (-1, .1))], [(sx + a * .50, y - .56 + b, zz + 1.12) for a, b in ((-1, 0), (1, 0), (1, .1), (-1, .1))]], "leather")
            m.box((cx, y - .58, zz + .3), (11.5, .06, .74), "gunmetal", ch=.01)
            for j in range(5):
                if R2.random() < .4: person(cx - 4.6 + j * 2.3, y + .8, zz, PI)
    carpet(m, -42, 0, 16.6, 2.4, z)
    for q in (-1, 1): banner(m, (x0 + .8) if q < 0 else (x1 - .8), 24, z + 8.4, 6, 2.8, -q, "a_flag" if q < 0 else "a_banner")


def war_council():
    m, c, (x0, x1, y0, y1, z, h) = shell("war_council", watts=.75, kinds=["plates", "poster", "plates", "vent"]); cx = 42; carpet(m, cx, -1, 26.8, 9, z)
    m.box((cx, 14, z + .02), (1.7, 12.6, .1), "black"); [m.box((cx, y, z + .1), (1.5, 1.4, .62), "gunmetal", ch=.06) for y in (9, 14, 19)]; oct_ = lambda w, l, e: [(cx - w + e, 14 - l), (cx + w - e, 14 - l), (cx + w, 14 - l + e), (cx + w, 14 + l - e), (cx + w - e, 14 + l), (cx - w + e, 14 + l), (cx - w, 14 + l - e), (cx - w, 14 - l + e)]; m.extrude(oct_(2.0, 7.3, .7), z + .70, z + .80, "gunmetal", axis="z"); m.extrude(oct_(2.2, 7.5, .8), z + .80, z + .92, "black", axis="z"); m.extrude(oct_(2.23, 7.53, .8), z + .835, z + .875, "brass", axis="z"); solid("war_council", (cx - 2.2, 6.5, z), (cx + 2.2, 21.5, z + .95), name="council table"); screen(m, (cx, 14, z + .92), Y, -X, 12.6, 2.2, "map", 9)
    for j in range(6):
        for q in (-1, 1): y = 7.8 + j * 2.5; chair(m, cx + q * 3, y, z + .022, -q * PI / 2); m.box((cx + q * 1.75, y, z + .92), (.4, .5, .012), "leather"); m.box((cx + q * 1.75, y - .05, z + .932), (.24, .32, .012), "linen"); decal(m, "a_label1", (cx + q * 1.75, y - .05, z + .944), V(0, q, 0), V(-q, 0, 0), .26, .2, .002); m.cyl((cx + q * 1.6, y + .36, z + .92), (cx + q * 1.6, y + .36, z + 1.02), .04, .044, "white", 12); person(cx + q * 4.2, y, z, -q * PI / 2, True) if R2.random() < .35 else None
    for y in (9.5, 14, 18.5): holo_globe(m, cx, y, z + 2.6, 1.0 if y != 14 else 1.35, .7); lamp((cx, y, z + 2.6), 1, 80, (.35, .7, 1)); m.cyl((cx, y, z + .92), (cx, y, z + 1.0), .3, .26, "gunmetal", 20); flat(m, ring(.05, .2, 24), (cx, y, z + 1.0), X, Y, "holo"); m.cyl((cx, y, z + 1.0), (cx, y, z + 1.6), .18, .7, "g_dim", 24, caps=False)
    for e in (-1, 1): m.box((cx + e * 2.3, 29.1, z), (1.3, 1.7, 1.0), "gunmetal", ch=.04); [m.box((cx + e * 2.3, 29.97, z + .12 + i * .29), (1.1, .04, .25), "black", ch=.01) or m.box((cx + e * 2.3, 30.0, z + .24 + i * .29), (.36, .03, .03), "brass") for i in range(3)]
    m.box((cx, 28.35, z + .1), (4, .1, .9), "gunmetal"); m.box((cx, 29, z + 1.0), (6.3, 2.3, .06), "black", ch=.015); m.box((cx, 29, z + 1.06), (6.2, 2.2, .04), "leather"); decal(m, "a_seal", (cx, 28.3, z + .58), X, Z, .74, .74, .006); [decal(m, "brass", (cx + e * 1.25, 28.3, z + .58), X, Z, 1.4, .05, .006) for e in (-1, 1)]; monitor(m, (cx - 1.7, 29.2, z + 1.52), -X, Z, .9, .52, "list", 3); m.box((cx - 1.7, 29.12, z + 1.1), (.3, .22, .16), "black"); [m.box((cx + 1.5, 29, z + 1.1 + i * .05), (.34, .46, .045), ("red", "blue", "olive")[i], yaw=.2 * i) for i in range(3)]; m.cyl((cx + 2.5, 28.7, z + 1.1), (cx + 2.5, 28.7, z + 1.14), .12, mat="brass", n=16); m.cyl((cx + 2.5, 28.7, z + 1.14), (cx + 2.5, 28.7, z + 1.5), .012, mat="brass", n=8); m.box((cx + 2.5, 28.76, z + 1.36), (.02, .3, .2), "cloth"); chair(m, cx, 31, z, 0); solid("war_council", (cx - 3.1, 27.9, z), (cx + 3.1, 30.1, z + 1.1), name="desk"); person(cx, 32.2, z, 0, True)
    k = Mesh(3); k.cyl((0, .3, 6.4), (0, .62, 6.4), 3.45, 3.45, "gunmetal", 48); k.tube((0, .58, 6.4), (0, .74, 6.4), 3.42, 3.05, "brass", 48); a = ART["a_seal"]; k.uvq = {}; pts = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * PI, 49)[:-1]]; k.uvq[len(k.f)] = [(a[0] + 256 - 249 * p, a[1] + 256 - 249 * q) for p, q in pts[::-1]]; k.poly([(3.08 * p, .64, 6.4 + 3.08 * q) for p, q in pts[::-1]], [tuple(range(48))], "a_seal", tint=1); m.add(k, (cx, y1, z), PI); lamp((cx, y1 - 5, z + 9), 2, 300, WARM, (0, 1, -.5))
    for q in (-1, 1):
        for y in (10, 18, 26):
            banner(m, cx + q * 19.2, y, z + 8.2, 6.0, 2.8, -q, "a_banner" if y != 18 else "a_flag"); px = cx + q * 17; m.box((px, y + 4, z), (1.6, 1.6, .16), "black", ch=.02); m.box((px, y + 4, z + .16), (1.24, 1.24, .84), "white", ch=.0); m.box((px, y + 4, z + 1.0), (1.5, 1.5, .12), "white", ch=.03); decal(m, "brass", (px - q * .62, y + 4, z + .58), V(0, -q, 0), Z, .8, .24, .006); solid("war_council", (px - .8, y + 3.2, z), (px + .8, y + 4.8, z + 2.6), name="bust"); b = soldier(False, False, y); f = [i for i, fc in enumerate(b.f) if min(b.v[j][2] for j in fc) > 1.14]; g = Mesh(1); g.v, g.f, g.m, g.t = b.v, [b.f[i] for i in f], [IDX["brass"]] * len(f), [1] * len(f); m.add(g, (px, y + 4, z + 1.12 - 1.16 * 1.45 + .12), -q * PI / 2, scale=1.45); m.cyl((px, y + 4, z + 1.12), (px, y + 4, z + 1.36), .36, .26, "black", 16)


def firing_range():
    m, c, (x0, x1, y0, y1, z, h) = shell("firing_range", watts=1.1, kinds=["plates", "vent", "plates", "breaker", "plates"]); room = "firing_range"; floor_line(room, -62, -39, -62, -9, .4)
    for i in range(6):
        y = -39 + i * 6; m.box((-65.5, y, z), (6, .22, 2.6), "gunmetal", ch=.0); [m.box((-67.6 + j * 2.1, y, z + .3), (1.9, .32, 1.05), "padding") or m.box((-67.6 + j * 2.1, y, z + 1.42), (1.9, .32, 1.0), "padding") for j in range(3)]; m.box((-65.5, y, z + 2.6), (6.1, .34, .1), "yellow", ch=.02); m.box((-62.5, y, z), (.2, .4, 2.6), "gunmetal", ch=.03); solid(room, (-68.5, y - .25, z), (-62.5, y + .25, z + 2.7), name="lane wall")
        if i < 5: floor_line(room, -94, y + 0, -69, y + 0, .1, "deck_white")
    for i in range(5):
        y = -36 + i * 6; m.box((-68, y, z), (.8, 5.5, .12), "black"); m.box((-68, y, z + .12), (.8, 5.5, .8), "gunmetal", ch=.0); m.box((-68, y, z + .92), (1, 5.7, .07), "steel", ch=.015); k = Mesh(i); [plate(k, -2.6 + j * 1.75, -.95 + j * 1.75, .2, .82, 0, .05, "plate" if j == 1 else "gunmetal") for j in range(3)]; m.add(k, (-67.6, y, z), -PI / 2); decal(m, "rubber", (-68, y - .6, z + .99), X, Y, .8, 2.2, .004); rifle(m, -68, y - .6, z + 1.03, 1); crate(m, -68, y + 1.7, z + .99, (.6, .5, .35)); solid(room, (-68.5, y - 2.8, z), (-67.5, y + 2.8, z + 1), name="counter")
        m.box((-68.6, y, z + 4.2), (.26, 2.2, 1.8), "gunmetal", ch=.04); flat(m, letters(str(i + 1), 1.5), (-68.47, y - .6, z + 5.1), Y, Z, "yellow", .006); screen(m, (-68.47, y + .45, z + 5.1), Y, Z, .9, 1.3, "list", 50 + i); [m.box((-68.6, y + e * .8, z + 6), (.08, .08, h - 6.9), "steel") for e in (-1, 1)]; [m.cyl((-95, y + e * .8, z + h - 1.5), (-69, y + e * .8, z + h - 1.5), .04, mat="steel", n=6) for e in (-1, 1)]
        for k, tx in enumerate((-76 - i % 2 * 3, -86, -92)):
            ty = y + (-1.6, 1.4, 0)[k]; m.box((tx, ty, z), (.8, .8, .08), "gunmetal", ch=.02); m.cyl((tx, ty, z + .08), (tx, ty, z + 1.0), .045, mat="steel", n=8); m.box((tx - .03, ty, z + .7), (.03, .5, .06), "steel")
            if (i + k) % 2: s = unary_union([sbox(-.38, -.1, .38, .55), sbox(-.55, .1, -.42, .6), sbox(.42, .1, .55, .6), sbox(-.2, .6, .2, 1.0), sbox(-.3, -.55, -.08, -.1), sbox(.08, -.55, .3, -.1)]); face = "red"
            else: s = unary_union([shapely.affinity.scale(Point(0, .25).buffer(.5, 5), 1, .8), sbox(-.12, .5, .12, .9)] + [bar((e * .3, .2), (e * .8, .2 + q * .45), .08) for e in (-1, 1) for q in (-1, .1, 1)]); face = "olive"
            flat(m, s, (tx, ty, z + 1.5), Y, Z, face, .012); flat(m, s, (tx, ty, z + 1.5), -Y, Z, "black", .012); [flat(m, ring(r, r + .035, 24, (0, .25)), (tx, ty, z + 1.5), Y, Z, "linen", .018) for r in (.08, .2, .32)]
        lamp((-86, y, z + 8), 2, 150, WARM); person(-66.4, y - .4, z, -PI / 2) if i in (1, 2, 4) else None
    m.box((x0 + .7, -24, z), (1.0, 31, 5.2), "gunmetal", ch=.1); [m.box((x0 + 1.75, -38.4 + a * 2.06, z + .15 + b * 1.0), (1.0, 1.98, .94), "rubber" if (a + b) % 2 else "canvas") for a in range(15) for b in range(5)]; solid(room, (x0, -39.5, z), (x0 + 2.5, -8.5, z + 5), name="bullet trap")
    for y in (-36, -32, -16, -12): rack(m, x1 - .9, y, z, -1, 3, 3.0); solid(room, (x1 - 1.7, y - 1.5, z), (x1, y + 1.5, z + 2.6), name="rack")
    person(-53, -28, z, 1.2, True); crate(m, -54, -37.6, z, (2, 1.3, 1)); crate(m, -56.6, -37.6, z, (2, 1.3, 1)); crate(m, -55.2, -37.6, z + 1.02, (1.8, 1.2, .9), .1, "gunmetal")


def cryo_tube():
    m = Mesh(77); m.cyl((0, 0, 0), (0, 0, .14), 1.02, 1.0, "black", 24); m.cyl((0, 0, .14), (0, 0, .5), .96, .92, "white", 24); m.tube((0, 0, .46), (0, 0, .56), .95, .80, "gunmetal", 28); halo(m, (0, 0, .56), .82, .9, "g_holo", 28); m.cyl((0, 0, .5), (0, 0, .54), .78, mat="gunmetal", n=24); person(0, .05, .54, 0, False, m)
    n = 18; pts = [(.82 * math.cos(a), .82 * math.sin(a)) for a in np.linspace(-PI * 1.18, PI * .18, n)]; [m.quad([(*p, .56), (*q, .56), (*q, 2.95), (*p, 2.95)], "g_glass", tint=1) for p, q in zip(pts, pts[1:])]; m.box((0, .78, .5), (1.2, .34, 2.6), "white", ch=0); [m.box((e * .66, .62, .5), (.12, .36, 2.5), "gunmetal", ch=.02) for e in (-1, 1)]; [m.cyl((-.3 + i * .2, .56, .7), (-.3 + i * .2, .56, 2.8), .03, mat="steel", n=8) for i in range(4)]
    m.cyl((0, 0, 2.95), (0, 0, 3.4), .92, .92, "white", 24); m.cyl((0, 0, 3.4), (0, 0, 3.7), .92, .66, "white", 24); m.tube((0, 0, 3.0), (0, 0, 3.08), .945, .8, "yellow", 24); flat(m, ring(.3, .7, 24), (0, 0, 2.95), X, -Y, "holo"); [m.cyl((e * .4, .7, 3.4), (e * .4, .7, 5.0), .09, mat="steel" if e > 0 else "olive", n=10) for e in (-1, 1)]; m.box((0, .95, 0), (1.3, .5, 3.6), "gunmetal", ch=.05)
    k = Mesh(1); k.box((0, 0, .85), (.42, .2, .5), "gunmetal", ch=.03); screen(k, (0, -.1, 1.12), X, Z, .34, .26, "wave", 6); m.add(k, (.84, -.52, 0), .6); decal(m, "a_label4", (0, -.92, 3.2), X, Z, .26, .26, .012); return m


def cryo_bay():
    m, c, (x0, x1, y0, y1, z, h) = shell("cryo_bay", watts=.3, kinds=["plates", "breaker", "plates", "pipes"]); tube = cryo_tube()
    for i in range(13):
        x = -90 + i * 3
        for y, a in ((y1 - 1.7, 0), (y0 + 1.7, PI)): m.add(tube, (x, y, z), a); solid("cryo_bay", (x - 1, y - 1.2, z), (x + 1, y + 1.2, z + 3.7), name="cryo tube")
    for x in range(-88, -52, 7):
        for q in (-1, 1): lamp((x, -68 + q * 11, z + 4.6), 4, 95, (.45, .75, 1), (0, q, -.8), .6)
    for i in range(5):       # medical beds
        x = -86 + i * 7; solid("cryo_bay", (x - .7, -69.5, z), (x + .7, -66.5, z + .8), name="bed"); m.box((x, -68, z), (.9, 1.7, .1), "gunmetal", ch=.02); m.box((x, -68, z + .1), (.5, 1.1, .4), "white", ch=.03); m.box((x, -68, z + .5), (1.24, 2.9, .1), "white", ch=.02); m.box((x, -68.35, z + .6), (1.12, 2.1, .15), "leather"); m.loft([[(x + a * .56, -67.28 + b, z + .6 + c_) for a, b, c_ in ((-1, 0, 0), (1, 0, 0), (1, 0, .15), (-1, 0, .15))], [(x + a * .56, -66.62 + b, z + .85 + c_) for a, b, c_ in ((-1, 0, 0), (1, 0, 0), (1, 0, .15), (-1, 0, .15))]], "leather"); m.box((x, -66.8, z + .93), (.7, .34, .11), "linen"); m.box((x, -68.9, z + .73), (1.14, 1.1, .06), "cloth")
        for e in (-1, 1): m.cyl((x + e * .68, -68.6, z + .92), (x + e * .68, -67.4, z + .92), .018, mat="steel", n=6); [m.cyl((x + e * .68, yy, z + .55), (x + e * .68, yy, z + .92), .014, mat="steel", n=6) for yy in (-68.6, -67.4)]
        k = Mesh(i); k.box((0, 0, .1), (.7, .6, .95), "white", ch=.03); [k.box((0, -.31, .2 + j * .27), (.6, .03, .23), "white", ch=.01) or k.box((0, -.335, .33 + j * .27), (.22, .02, .025), "steel") for j in range(3)]; [k.cyl((e * .25, f * .2, 0), (e * .25, f * .2, .1), .05, mat="rubber", n=8) for e in (-1, 1) for f in (-1, 1)]; k.box((0, .1, 1.05), (.08, .08, .3), "gunmetal"); monitor(k, (0, .02, 1.62), X, Z, .8, .55, "wave", 60 + i); k.box((0, .08, 1.36), (.8, .08, .52), "gunmetal"); m.add(k, (x + 1.5, -66.9, z)); m.cyl((x - 1.1, -66.8, z), (x - 1.1, -66.8, z + 2.1), .02, mat="steel", n=6); m.box((x - 1.1, -66.8, z + 1.7), (.16, .08, .28), "red", ch=.02); m.cyl((x - 1.1, -66.8, z), (x - 1.1, -66.8, z + .04), .26, mat="gunmetal", n=12)
        m.cyl((x, -68, z + 3.2), (x, -68, z + h - .9), .06, mat="steel", n=10); m.cyl((x, -68, z + h - 1.3), (x, -68, z + h - 1.0), .3, .4, "white", 20); m.cyl((x, -68, z + 3.05), (x, -68, z + 3.25), .8, .5, "white", 32); flat(m, Point(0, 0).buffer(.2, 5).union(unary_union([Point(.48 * math.cos(a), .48 * math.sin(a)).buffer(.17, 4) for a in np.arange(0, 6.2, PI / 3)])), (x, -68, z + 3.05), X, -Y, "lamp"); lamp((x, -68, z + 3), 1, 60, COOL)
    for q in (-1, 1): floor_line("cryo_bay", -89, -68 + q * 6, -51, -68 + q * 6, .16)
    for i in range(5): x = -86 + i * 7; paint("cryo_bay", unary_union([sbox(x - .3, -72.6, x + .3, -70.8), sbox(x - .9, -72.0, x + .9, -71.4)]), "deck_white")
    k = Mesh(1); k.box((0, .15, 1.8), (9.4, .5, 5.2), "gunmetal", ch=.08); monitor(k, (0, .4, 4.4), -X, Z, 8.6, 4.4, "wave", 8); m.add(k, (x0 + .35, -68, z), -PI / 2)
    for px, py, a in ((-83, -68.4, 1.57), (-62, -64.4, 0), (-76.4, -71, 2.6)): person(px, py, z, a, True)


def robot_arm():
    """A yellow assembly robot reaching toward -X, -Y."""
    m = Mesh(3); m.cyl((0, 0, 0), (0, 0, .18), .5, .48, "gunmetal", 20); m.cyl((0, 0, .18), (0, 0, .7), .34, .28, "yellow", 20); m.box((0, 0, .7), (.5, .56, .4), "yellow", ch=.08); m.cyl((0, -.36, .92), (0, .36, .92), .2, mat="gunmetal", n=16)
    def limb(a, b, w0, w1): a, b = V(*a), V(*b); d = b - a; d /= np.linalg.norm(d); s = np.cross(d, V(0, 1, 0) if abs(d[1]) < .9 else X); s /= np.linalg.norm(s); t = np.cross(d, s); m.loft([[tuple(p + s * u * w + t * v * w * .7) for u, v in ((-1, -.6), (-.6, -1), (.6, -1), (1, -.6), (1, .6), (.6, 1), (-.6, 1), (-1, .6))] for p, w in ((a, w0), (b, w1))], "yellow")
    e = (-.3, 0, 3.3); w = (-1.5, -.9, 3.9); limb((0, 0, .95), e, .2, .15); m.cyl((e[0], -.3, e[2]), (e[0], .3, e[2]), .2, mat="gunmetal", n=16); limb(e, w, .15, .1); m.cyl((w[0], w[1] - .14, w[2]), (w[0], w[1] + .14, w[2]), .13, mat="gunmetal", n=14); m.cyl(w, (w[0] - .1, w[1] - .05, w[2] - .45), .08, .07, "steel", 12); [m.box((w[0] - .1 + q * .08, w[1] - .05, w[2] - .68), (.035, .08, .26), "gunmetal") for q in (-1, 1)]; pts = [(.1, .22, 1.0), (0, .3, 2.0), (-.2, .28, 3.2), (-.9, -.2, 3.8), (-1.4, -.75, 4.0)]; [m.cyl(a, b, .028, mat="rubber", n=6) for a, b in zip(pts, pts[1:])]; decal(m, "a_hazard", (0, -.28, .9), X, Z, .44, .16); return m


def workshop():
    m, c, (x0, x1, y0, y1, z, h) = shell("workshop", watts=.95, kinds=["breaker", "lockers", "plates", "pipes", "hose", "lockers"]); stands = [(58, -16), (70, -16), (82, -16), (58, -32), (70, -32), (82, -32)]; arm = robot_arm()
    for i, (x, y) in enumerate(stands):
        m.box((x, y, z), (7, 6.4, .3), "floor", ch=.03); rim = sbox(-3.4, -3.1, 3.4, 3.1).difference(sbox(-3.06, -2.76, 3.06, 2.76)); flat(m, stripes(rim), (x, y, z + .3), X, Y, "deck_yellow", .004); solid("workshop", (x - 3.5, y - 3.2, z), (x + 3.5, y + 3.2, z + .3), name="stand"); lamp((x, y, z + 7.5), 1.6, 190, WARM); k = z + .3; g = Mesh(i)
        if i in (0, 5):      # sentry gun
            for a in (0, 2.1, 4.2): p = V(1.35 * math.cos(a), 1.35 * math.sin(a), .06); g.cyl((0, 0, 1.15), p, .07, .055, "gunmetal", 10); g.cyl(p - V(0, 0, .06), p + V(0, 0, .02), .2, .16, "gunmetal", 12); g.cyl((0, 0, .75), p * .5 + V(0, 0, .3), .035, mat="steel", n=8)
            g.cyl((0, 0, .95), (0, 0, 1.3), .32, .38, "gunmetal", 20); g.tube((0, 0, 1.3), (0, 0, 1.42), .46, .2, "steel", 24); [g.box((e * .52, 0, 1.4), (.12, .6, .75), "gunmetal", ch=.03) for e in (-1, 1)]; g.loft([[(a * .36, b, c_) for a, c_ in ((-1, 1.55), (1, 1.55), (1, 2.15), (.7, 2.3), (-.7, 2.3), (-1, 2.15))] for b in (-.7, .75)], "plate"); g.box((0, -.35, 2.3), (.3, .5, .16), "yellow", ch=.03); g.box((0, -.72, 2.05), (.28, .08, .14), "black"); decal(g, "g_red", (0, -.76, 2.12), X, Z, .1, .06, .004)
            for e in (-1, 1): g.cyl((e * .17, -.7, 1.85), (e * .17, -1.2, 1.85), .085, mat="gunmetal", n=14); g.cyl((e * .17, -1.2, 1.85), (e * .17, -2.35, 1.85), .045, mat="steel", n=12); g.tube((e * .17, -2.55, 1.85), (e * .17, -2.3, 1.85), .075, .045, "black", 12)
            g.box((.74, .05, 1.5), (.36, .75, .62), "olive", ch=.04); g.extrude([(.56, 1.95), (.72, 2.12), (.72, 2.2), (.4, 2.12), (.3, 1.95)], -.12, .12, "black", axis="y"); top = 2.6
        elif i == 1:         # a mech on its stand, one arm off
            for q in (-1, 1):
                lx = q * .85; g.loft([[(lx + a * .42, b, 0) for a, b in ((-1, .6), (1, .6), (1, -.95), (-1, -.95))], [(lx + a * .42, b, .18) for a, b in ((-1, .6), (1, .6), (1, -.95), (-1, -.95))], [(lx + a * .3, b, .4) for a, b in ((-1, .4), (1, .4), (1, -.4), (-1, -.4))]], "gunmetal"); g.cyl((lx, 0, .4), (lx, .45, 1.45), .17, .2, "steel", 14); g.loft([[(lx + a * .3, b, .5) for a, b in ((-1, -.05), (1, -.05), (.8, -.34), (-.8, -.34))], [(lx + a * .34, b + .3, 1.5) for a, b in ((-1, -.05), (1, -.05), (.8, -.4), (-.8, -.4))]], "olive"); g.cyl((lx - .32, .45, 1.5), (lx + .32, .45, 1.5), .3, mat="gunmetal", n=18); g.loft([[(lx + a * .26, .45 + b, 1.5) for a, b in ((-1, .24), (1, .24), (1, -.24), (-1, -.24))], [(lx * .9 + a * .32, .05 + b, 2.5) for a, b in ((-1, .3), (1, .3), (1, -.3), (-1, -.3))]], "olive"); g.cyl((lx * .3, .05, 2.6), (lx * 1.35, .05, 2.6), .28, mat="gunmetal", n=18); g.cyl((lx + q * .2, .5, .6), (lx + q * .2, .2, 2.2), .06, mat="steel", n=8)
            g.box((0, .05, 2.4), (.8, .8, .45), "gunmetal", ch=.06); g.loft([[(a * 1.0, b, 2.75) for a, b in ((-1, .8), (1, .8), (.8, -.9), (-.8, -.9))], [(a * 1.18, b, 3.4) for a, b in ((-1, .95), (1, .95), (.8, -1.1), (-.8, -1.1))], [(a * 1.1, b, 4.2) for a, b in ((-1, .9), (1, .9), (.75, -.85), (-.75, -.85))], [(a * .8, b, 4.5) for a, b in ((-1, .7), (1, .7), (.7, -.4), (-.7, -.4))]], "olive"); g.loft([[(a * .52, b, c_) for a, b, c_ in ((-1, -1.02, 3.5), (1, -1.02, 3.5), (1, -.95, 4.1), (-1, -.95, 4.1))], [(a * .46, b, c_) for a, b, c_ in ((-1, -1.14, 3.55), (1, -1.14, 3.55), (1, -1.02, 4.02), (-1, -1.02, 4.02))]], "visor"); [g.box((e * .8, -.98, 2.95), (.24, .2, .2), "black", ch=.03) or decal(g, "lamp", (e * .8, -1.08, 3.05), X, Z, .17, .12, .004) for e in (-1, 1)]; [g.box((e * .5, 1.0, 2.9), (.5, .5, 1.2), "gunmetal", ch=.08) or g.cyl((e * .5, 1.1, 4.1), (e * .5, 1.25, 4.6), .11, .13, "black", 12) for e in (-1, 1)]; decal(g, "a_star", (0, -.97, 3.12), X, Z, .34, .34, .02)
            g.cyl((1.1, 0, 3.7), (1.5, 0, 3.7), .3, mat="gunmetal", n=16); g.box((1.75, -.1, 3.2), (.6, 1.3, .9), "plate", ch=.08); [g.cyl((1.75 + .15 * math.cos(a), -.7, 3.6 + .15 * math.sin(a)), (1.75 + .15 * math.cos(a), -2.5, 3.6 + .15 * math.sin(a)), .05, mat="steel", n=8) for a in np.arange(0, 6.2, PI / 3)]; [g.cyl((1.75, yy, 3.6), (1.75, yy - .07, 3.6), .23, mat="black", n=16) for yy in (-1.2, -1.8, -2.4)]; g.cyl((-1.05, 0, 3.7), (-1.25, 0, 3.7), .3, mat="steel", n=16); [g.cyl((-1.25, .1 * q, 3.7), (-1.5, .14 * q, 3.4), .025, mat=("red", "yellow", "rubber")[q + 1], n=6) for q in (-1, 0, 1)]
            g.box((-2.4, -.6, 0), (1.1, 1.5, .12), "gunmetal"); [g.box((-2.4, -.6 + e * .5, .12), (.8, .12, .5), "gunmetal") for e in (-1, 1)]; g.box((-2.4, -.6, .6), (.6, 1.5, .7), "plate", ch=.08); g.cyl((-2.4, -1.35, .95), (-2.4, -2.4, .95), .16, .13, "steel", 14); g.tube((-2.4, -2.7, .95), (-2.4, -2.35, .95), .22, .12, "black", 14); top = 4.6
        elif i == 2:         # mortar sentry
            g.cyl((0, 0, 0), (0, 0, .22), 1.25, 1.2, "gunmetal", 24); g.tube((0, 0, .22), (0, 0, .34), 1.0, .6, "steel", 24); g.box((0, .2, .34), (1.7, 1.2, .5), "gunmetal", ch=.06); [g.box((e * .82, .15, .8), (.14, .9, 1.0), "plate", ch=.03) for e in (-1, 1)]
            for q in (-1, 1): a, b = V(q * .36, .45, .75), V(q * .36, -.85, 2.7); d = (b - a) / np.linalg.norm(b - a); g.cyl(a, b, .25, .23, "gunmetal", 20); g.tube(b - d * .1, b + d * .16, .29, .2, "steel", 20); [g.tube(a + d * t, a + d * (t + .12), .29, .2, "yellow" if t > 1 else "black", 20) for t in (.5, .9, 1.4)]; g.cyl(b + d * .02, b + d * .03, .2, mat="black", n=16)
            [shell_round(g, (-1.9 + j * .34, .9, 0), (-1.9 + j * .34, .9, .8), .13) for j in range(3)]; g.box((0, .9, .75), (.9, .3, .5), "olive", ch=.05); top = 2.8
        elif i == 3:         # an orbital shell on its cradle
            shell_round(g, (-2.7, 0, 1.4), (2.8, 0, 1.4), .85); [g.extrude([(-1.0, 0), (1.0, 0), (1.0, .5), (.86, .95), (.6, .72), (0, .58), (-.6, .72), (-.86, .95), (-1.0, .5)], q - .2, q + .2, "gunmetal", axis="x") for q in (-1.7, .7)]; g.box((-.5, 0, 0), (3.4, .5, .16), "gunmetal"); decal(g, "a_label0", (-.4, -.86, 1.4), X, Z, .5, .5, .02); top = 2.4
        else:                # a supply pod, opened
            g.cyl((0, 0, 0), (0, 0, .3), 1.15, 1.0, "gunmetal", 8); g.cyl((0, 0, .3), (0, 0, 2.6), .5, mat="gunmetal", n=16); g.cyl((0, 0, 2.6), (0, 0, 2.95), .85, .55, "gunmetal", 8); g.cyl((0, 0, 2.95), (0, 0, 3.1), .3, mat="g_holo", n=12)
            for n, a in enumerate((0, 1.57, 3.14, 4.71)): p = Mesh(n); p.box((.72, 0, .45), (.5, .95, .08), "gunmetal"); crate(p, .78, 0, .53, (.5, .8, .62), 0, "olive"); crate(p, .78, 0, 1.25, (.45, .7, .5), 0, "gunmetal"); p.box((.72, 0, 1.15), (.5, .95, .06), "gunmetal"); p.loft([[(1.0, b, 2.55) for b in (-.5, .5)] + [(1.06, b, 2.6) for b in (.5, -.5)], [(1.75, b, 1.75) for b in (-.5, .5)] + [(1.82, b, 1.8) for b in (.5, -.5)]], "yellow" if n % 2 else "olive"); g.add(p, (0, 0, 0), a)
            top = 3.1
        m.add(g, (x, y, k)); solid("workshop", (x - 1.6, y - 1.4, k), (x + 1.6, y + 1.4, k + top), name="exhibit"); s = 1 if y > -24 else -1; a_ = Mesh(1); a_.add(arm); a_.v = [(p[0], p[1] * s, p[2]) for p in a_.v]; a_.f = [f[::-1] for f in a_.f] if s < 0 else a_.f; m.add(a_, (x + 2.9, y + s * 2.5, k)); q = Mesh(7); q.box((0, 0, 0), (.12, .12, 1.0), "gunmetal"); q.box((0, 0, 1.0), (.8, .3, .1), "gunmetal"); monitor(q, (0, .1, 1.38), -X, Z, .74, .5, None, 80 + i); m.add(q, (x - 2.9, y - s * 2.6, k), 0 if s < 0 else PI)
    for y in (-14, -34): workbench(m, x1 - 1.4, y, z, 8, 1.8, "y"); [crate(m, x1 - 1.3, y - 3 + k * 1.7, z + .97, (.7, .8, .5), R2.uniform(-.3, .3), R2.choice(("olive", "gunmetal"))) for k in range(4)]; solid("workshop", (x1 - 2.3, y - 4, z), (x1, y + 4, z + 1.1), name="bench")
    for q in (-1, 1): m.box((70, -24 + q * 8, z + h - 2.3), (42, .7, .12), "yellow"); m.box((70, -24 + q * 8, z + h - 2.2), (42, .2, .7), "yellow"); m.box((70, -24 + q * 8, z + h - 1.5), (42, .7, .12), "yellow"); hx = 64 + q * 6; m.box((hx, -24 + q * 8, z + h - 3.0), (1.1, .8, .7), "gunmetal", ch=.06); m.cyl((hx, -24 + q * 8, z + h - 5.0), (hx, -24 + q * 8, z + h - 3), .03, mat="steel", n=6); m.box((hx, -24 + q * 8, z + h - 5.4), (.4, .24, .45), "yellow", ch=.05)
    floor_line("workshop", 50, -21, 90, -21, .16); floor_line("workshop", 50, -27, 90, -27, .16)
    for px, py, a in ((64, -21, 0), (76, -26, 3), (87, -24, 1.57)): person(px, py, z, a, True)


def broadcast():
    m, c, (x0, x1, y0, y1, z, h) = shell("broadcast", watts=.3, kinds=["plates", "poster", "breaker", "plates", "vent"]); m.box((85, -68, z), (12, 22, .6), "floor", ch=.03); solid("broadcast", (79, -79, z), (91, -57, z + .6), name="stage"); decal(m, "lamp", (79, -68, z + .42), V(0, -1, 0), Z, 21.6, .05, .006); decal(m, "yellow", (79.16, -68, z + .6), X, Y, .12, 21.8); m.box((85.2, -68, z + .6), (11.2, 21, .022), "carpet", tint=1); m.box((78.2, -68, z), (1.6, 6, .3), "floor", ch=.03); decal(m, "yellow", (77.5, -68, z + .3), X, Y, .1, 5.9); solid("broadcast", (77.4, -71, z), (79, -65, z + .3), name="stage step"); k = Mesh(1)
    k.box((0, .55, .6), (20.6, .4, 10.6), "gunmetal", ch=.1); [k.loft([[(-9.8 + i * .7 + a * .33, .78 + .16 * b, zz) for a, b in ((-1, 0), (1, 0), (.6, 1), (-.6, 1))] for zz in (.7, 10.9)], "cloth") for i in range(29)]; k.cyl((0, .8, 6.2), (0, 1.12, 6.2), 3.35, 3.3, "gunmetal", 48); k.tube((0, 1.1, 6.2), (0, 1.24, 6.2), 3.3, 3.0, "brass", 48); a = ART["a_seal"]; pts = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * PI, 49)[:-1]]; k.uvq = {len(k.f): [(a[0] + 256 - 249 * p, a[1] + 256 - 249 * q) for p, q in pts[::-1]]}; k.poly([(3.02 * p, 1.14, 6.2 + 3.02 * q) for p, q in pts[::-1]], [tuple(range(48))], "a_seal", tint=1)
    for q in (-1, 1): k.box((q * 7.0, .95, 1.3), (4.8, .3, 6.5), "gunmetal", ch=.05); monitor(k, (q * 7.0, 1.1, 4.55), -X, Z, 4.3, 6.0, "planet" if q > 0 else "target", 5 + q); k.cyl((q * 4, 4.6, .6), (q * 4, 4.6, .68), .3, mat="brass", n=16); k.cyl((q * 4, 4.6, .6), (q * 4, 4.6, 4.4), .035, mat="brass", n=8); k.cyl((q * 4, 4.6, 4.4), (q * 4, 4.6, 4.6), .08, .01, "brass", 10)
    m.add(k, (x1, -68, z), PI / 2)
    for q in (-1, 1): banner(m, x1 - 1.4, -68 + q * 11.9, z + 10.0, 8, 3, -1); banner(m, 87.4, -68 + q * 3.4, z + 4.25, 2.6, 1.3, -1, "a_flag")
    m.loft([[(83.5 + a, -68 + b * .7, z + .62) for a, b in ((-.3, -1), (.3, -1), (.3, 1), (-.3, 1))], [(83.5 + a, -68 + b * .95, z + 1.65) for a, b in ((-.42, -1), (.42, -1), (.42, 1), (-.42, 1))], [(83.5 + a, -68 + b * .95, z + (1.78 if a < 0 else 1.92)) for a, b in ((-.42, -1), (.42, -1), (.42, 1), (-.42, 1))]], "white"); decal(m, "a_seal", (83.14, -68, z + 1.2), V(0, -1, 0), V(-.12, 0, 1), .78, .78, .006); [m.cyl((83.6, -68 + e * .25, z + 1.8), (83.35, -68 + e * .1, z + 2.25), .012, mat="black", n=6) or m.cyl((83.35, -68 + e * .1, z + 2.22), (83.31, -68 + e * .09, z + 2.32), .03, mat="black", n=8) for e in (-1, 1)]; person(84.6, -68, z + .62, -PI / 2); solid("broadcast", (83, -69, z + .6), (84, -67, z + 1.8), name="lectern")
    for x, y, a in ((71, -74, -.35), (69, -68, 0), (71, -62, .35)):      # studio cameras on pedestals
        k = Mesh(5); k.cyl((0, 0, .12), (0, 0, .3), .5, .3, "gunmetal", 3 * 6); [k.cyl((.42 * math.cos(t), .42 * math.sin(t), .08), (.52 * math.cos(t), .52 * math.sin(t), .08), .09, mat="rubber", n=12) for t in (0, 2.1, 4.2)]; k.cyl((0, 0, .3), (0, 0, 1.2), .11, .09, "steel", 14); k.box((0, 0, 1.2), (.4, .3, .14), "gunmetal", ch=.03); k.box((-.05, 0, 1.34), (1.0, .38, .46), "gunmetal", ch=.05); k.box((-.1, 0, 1.8), (.6, .1, .08), "black"); k.box((.05, .24, 1.42), (.6, .1, .3), "plate", ch=.02); [k.cyl((.45 + i * .16, 0, 1.57), (.6 + i * .16, 0, 1.57), .17 + .03 * i, mat="black" if i % 2 else "gunmetal", n=20) for i in range(4)]; k.cyl((1.09, 0, 1.57), (1.10, 0, 1.57), .22, mat="visor", n=20); [k.box((1.0, 0, 1.76), (.36, .5, .02), "black")]; k.box((.1, 0, 1.88), (.12, .1, .1), "black"); decal(k, "g_red", (.16, 0, 1.93), V(0, 1, 0), Z, .07, .07, .004); g = Mesh(2); monitor(g, (0, .0, 0), -X, Z, .46, .3, "=ON AIR", 3); k.add(g, (-.66, 0, 1.72), PI / 2); [k.cyl((-.5, e * .15, 1.4), (-.95, e * .3, 1.15), .018, mat="steel", n=6) for e in (-1, 1)]
        m.add(k, (x, y, z), -a); person(x - 1.5, y, z, PI / 2, True); solid("broadcast", (x - .7, y - .5, z), (x + .8, y + .5, z + 2), name="camera")
    for q in (-1, 1):
        lamp((74, -68 + q * 9, z + 8.6), 1.4, 520, WARM, (1, -q * .75, -.55))
        for j in range(3):   # stage lights on the truss
            g = Mesh(j); g.cyl((0, 0, 0), (.55, 0, 0), .22, .26, "gunmetal", 20); g.tube((.5, 0, 0), (.62, 0, 0), .31, .24, "black", 20); g.poly([(.56, .24 * math.cos(t), .24 * math.sin(t)) for t in np.linspace(0, 6.28, 17)[:-1]], [tuple(range(16))], "lamp", tint=1); [g.quad([(.62, e * .28, -.2), (.62, e * .28, .2), (.9, e * .42, .26), (.9, e * .42, -.26)], "black") for e in (-1, 1)]; g.box((.2, 0, .24), (.06, .5, .2), "gunmetal"); dip = [(p[0] * .87 + p[2] * .5, p[1], p[2] * .87 - p[0] * .5) for p in g.v]; g.v = dip; m.add(g, (74, -68 + q * (6 + j * 2.6), z + h - 3.0), -q * .5)
        for j in range(4): console(m, 53 + j * 3.4, -68 + q * 12.4, z, 0 if q < 0 else PI, 3, seed=90 + j + q); chair(m, 53 + j * 3.4, -68 + q * 11, z, 0 if q < 0 else PI)
        solid("broadcast", (51.4, -68 + q * 12.4 - .5, z), (64.8, -68 + q * 12.4 + .5, z + 1.8), name="edit desk"); g = Mesh(1); g.box((0, .15, 2.7), (15.4, .4, 2.3), "gunmetal", ch=.06); [monitor(g, (-6 + j * 3, .35, 3.85), -X, Z, 2.7, 1.7, None, 100 + j + 7 * q) for j in range(5)]; m.add(g, (58, -68 + q * 15.6, z), 0 if q < 0 else PI)
    for e in (-1, 1): m.box((74 + e * .3, -68, z + h - 2.4), (.1, 28, .1), "steel"); m.box((74 + e * .3, -68, z + h - 1.8), (.1, 28, .1), "steel")
    [m.cyl((74 + (-1) ** i * .3, -82 + i * 1.0, z + h - 2.3), (74 - (-1) ** i * .3, -81 + i * 1.0, z + h - 1.75), .03, mat="steel", n=6, caps=False) for i in range(28)]; m.box((74, -68, z + h - 3.4), (.5, 2.4, .8), "black", ch=.05); decal(m, "a_dark", (73.75, -68, z + h - 3.0), V(0, -1, 0), Z, 2.2, .66, .004); flat(m, letters("ON AIR", .5), (73.75, -68, z + h - 3.0), V(0, -1, 0), Z, "g_red", .012); decal(m, "a_dark", (74.25, -68, z + h - 3.0), V(0, 1, 0), Z, 2.2, .66, .004); flat(m, letters("ON AIR", .5), (74.25, -68, z + h - 3.0), V(0, 1, 0), Z, "g_red", .012)


def block(room, x, y, z, w, d, h, name, yaw=0):
    """A solid for a prop, standing on z. Kept apart from the plan's own solids."""
    SOLID[room].append({"name": name, "center": [round(x, 3), round(y, 3), round(z + h / 2, 3)], "half": [round(max(w, .5) / 2, 3), round(max(d, .5) / 2, 3), round(max(h, .5) / 2, 3)], "yaw": round(yaw, 3), "pitch": 0})


def props():
    """Furniture that was only a picture before: consoles, racks, benches, masts and crates."""
    z = {k: r[4] for k, r in ROOMS.items()}
    for s in (-1, 1):
        for k in range(3): [block("bridge", s * (9.6 + k * 3.3), 7 + j * 4, z["bridge"], 1.1, 3.1, 1.15 + .35 * k, "console") for j in range(6)]
        block("bridge", s * 3.4, 32.4, z["bridge"], 2.8, 1.0, 2.1, "console"); [block("concourse", s * 6.6, y, z["concourse"], .92, 3.4, .55, "bench") for y in (-14, -34, -58, -78)]; block("engineering", STATIONS["ship_management"][0] + s * 3.6, STATIONS["ship_management"][1] + .5, z["engineering"], 1.4, 1.0, 1.3, "console")
        for yy in (-160, -200, -222, -262, -278): block("hangar", s * 76.2, yy - .3, z["hangar"], 4.2, 5.0, 1.8, "crates")
        for y in range(-142, -96, 8): block("hellpod_bay", s * 25.8, y + 4, z["hellpod_bay"], 1.7, 1.4, 1.6, "crates")
    for y in (-38, -34, -14, -10): block("armory", ROOMS["armory"][0] + .95, y, z["armory"], 1.0, 3.5, 4.2, "gun rack")
    for i in range(7): [block("armory", -43 + i * 4.3, y, z["armory"], 2.2, 2.1, 3.7, "armor stand") for y in (ROOMS["armory"][3] - 1.5, ROOMS["armory"][2] + 1.5)]
    for k in range(8):
        a = k * PI / 4 + .39 + PI / 8
        if k != 2: block("engineering", 32 + 6.0 * math.cos(a), -27 + 6.0 * math.sin(a), z["engineering"], .5, 4.9, 1.5, "railing", math.degrees(a))
    for px, py, pz in HELLPODS: s = 1 if px > 0 else -1; block("hellpod_bay", px + s * 4.2, py, pz, 1.9, 2.6, 15, "gantry")
    for room, s in ():
        out = ROOMS[room][1 if s > 0 else 0]
        for i in range(5): y = -250 + i * 20; block(room, out - s * 13.6, y, z[room], 4.8, 1.5, 1.9, "loading tray"); (block(room, out - s * 1.6, y + 10, z[room], 1.4, 3.6, 3.0, "ready rounds") if i < 4 else None)
    for k in range(4):
        for q in (-1, 1):
            if q < 0 or k < 2: block("briefing", -42 + q * 7.6, 12.45 - k * 3.6, z["briefing"], 11.6, .9, 1.1 + .3 * k, "bench")
    block("firing_range", -55.2, -37.6, z["firing_range"], 5.0, 1.4, 1.9, "crates")
    for i in range(5): block("cryo_bay", -86 + i * 7 + 1.5, -66.9, z["cryo_bay"], .8, .7, 1.9, "cart")
    for i, (x, y) in enumerate([(58, -16), (70, -16), (82, -16), (58, -32), (70, -32), (82, -32)]): block("workshop", x + 2.9, y + (2.5 if y > -24 else -2.5), z["workshop"], 1.0, 1.0, 3.5, "robot arm")


def doorways():
    for d in DOORS:
        frame(MESH[d[1]], d); a = d; w = a[5]; solid(a[1], *(((a[2] - w / 2, a[3] - 2, a[4] - 1), (a[2] + w / 2, a[3] + 2, a[4])) if a[7] == "x" else ((a[2] - 2, a[3] - w / 2, a[4] - 1), (a[2] + 2, a[3] + w / 2, a[4]))), name="doorway floor")
        for q in (-1, 1): solid(a[1], *(((a[2] + q * (w / 2 + .5) - .5, a[3] - 2, a[4]), (a[2] + q * (w / 2 + .5) + .5, a[3] + 2, a[4] + a[6])) if a[7] == "x" else ((a[2] - 2, a[3] + q * (w / 2 + .5) - .5, a[4]), (a[2] + 2, a[3] + q * (w / 2 + .5) + .5, a[4] + a[6]))), name="doorway side")


BUILD = {"bridge": bridge, "concourse": concourse, "armory": armory, "engineering": engineering, "barracks": barracks, "trophy_hall": trophy_hall, "hellpod_bay": hellpod_bay, "hangar": hangar,
         "briefing": briefing, "war_council": war_council, "firing_range": firing_range, "cryo_bay": cryo_bay, "workshop": workshop, "broadcast": broadcast}


BIG_ROOMS = {"hangar", "concourse", "hellpod_bay", "cryo_bay"}      # they get by with less in the small parts


SEED_OF = {k: i for i, k in enumerate("bridge concourse armory engineering barracks trophy_hall hellpod_bay hangar gun_deck_port gun_deck_starboard briefing war_council firing_range cryo_bay workshop broadcast".split())}


def build():
    """Every room, always the same: each starts its own row of random numbers."""
    for k, f in BUILD.items(): i = SEED_OF[k]; R2.seed(100 + i); R.seed(500 + i); fit.PLAIN = k in BIG_ROOMS; f()      # each room keeps the numbers it had before the gun decks went, so the unchanged rooms come out the same
    fit.PLAIN = False; doorways(); props()
    for k, m in MESH.items(): floor_mesh(m, k)
    return MESH
