"""The flagship's outside: 3,600 m long, bow along +Y, meters, Z up.

A broad armored stern with six small and three large engines, and a front in the style of the game's Super Destroyer: two
canted beams that end in a fork around the bow gun. The command citadel and the lit decks hang upside down under the hull,
so the bridge looks down at the planet and the hellpods drop straight out.
"""
import math, random, sys
from kit import *
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
from paint import Region, rect, ring

casemate = None      # the detailed 380 mm gun; finish.py puts it in
from superdestroyer import JOIN, R, PIVOT, BEAM, slope, strip, clutter, face, beams, spine, bow_mount, bow_gun, turret, flip, destroyer

GRIME.update(size=260, flow=(1, .16, 1), amount=0)
for k, c in dict(gunmetal="3B4148", plate="6E757C", charcoal="1C1F23", steel="8E9296", yellow="F2C200").items(): MATS[k] = (c, *MATS[k][1:])   # the ship's own cool steel
Y0, Y1 = -1700, JOIN                                                     # JOIN: where the armor beams take over from the hull
PLAN = [(-1700, 430), (-1560, 560), (-1050, 590), (-700, 552), (-350, 480), (-50, 424), (140, 401), (JOIN, 395)]  # y, half width
RIDGE = [(-1700, 150), (-1100, 175), (0, 146), (JOIN, 140)]
KEEL = [(-1700, -150), (-1000, -210), (0, -178), (JOIN, -170)]
EDGE = [(-1700, 26), (JOIN, 24)]                                          # half height of the side trench
MELT = (-640, 150)                                                       # over this stretch the lens-shaped hull turns into the beams' outline
FRONT_TOP = [(0, 136), (96, 136), (152, 118), (212, 128), (395, -70)]     # the beams' and spine's outline: x, z
PLATED = 1604                                                            # the same plating runs from the stern to here
CHANNEL = 40                                                             # forward of this the middle is open, with the spine inside
WELLS = (-560, -170)                                                     # where the hellpod wells are, along the hull


def interp(tab, y):
    if y <= tab[0][0]: return tab[0][1]
    for (a, p), (b, q) in zip(tab, tab[1:]):
        if y <= b: return p + (q - p) * (y - a) / (b - a)
    return tab[-1][1]


def smooth(tab, y):
    """Like interp, but the curve has no corners."""
    if y <= tab[0][0] or y >= tab[-1][0]: return interp(tab, y)
    d = [(q - p) / (b - a) for (a, p), (b, q) in zip(tab, tab[1:])]
    m = [d[0]] + [0 if u * v <= 0 else 2 * u * v / (u + v) for u, v in zip(d, d[1:])] + [0]
    for i, ((a, p), (b, q)) in enumerate(zip(tab, tab[1:])):
        if y <= b:
            h = b - a; t = (y - a) / h
            return p * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h * t * (1 - t) ** 2 + q * t * t * (3 - 2 * t) - m[i + 1] * h * t * t * (1 - t)


def melt(y):
    """0 on the stern's shape, 1 on the beams' shape."""
    t = min(1, max(0, (y - MELT[0]) / (MELT[1] - MELT[0]))); return t * t * (3 - 2 * t)


half = lambda y: interp(PLAN, y) if y < -1050 else smooth(PLAN[2:], y)
rim = lambda y: (interp(EDGE, y) * (1 - melt(y)) - 70 * melt(y), -interp(EDGE, y) * (1 - melt(y)) - 116 * melt(y))   # top and bottom of the side trench
trench = lambda y: 16 * (1 - melt(y))                                                                              # its depth
CREASE = 212 / 395


def deck(x, y):
    """Height of the upper armor at (x, y): steep shoulder, then a gentle roof."""
    w, r, e, t = half(y), interp(RIDGE, y), interp(EDGE, y), melt(y)
    u = min(1, abs(x) / w)
    return (e + (r - e) * (1 - u) ** .8) * (1 - t) + interp(FRONT_TOP, u * 395) * t


def belly(x, y):
    w, k, e, t = half(y), interp(KEEL, y), interp(EDGE, y), melt(y)
    u = min(1, abs(x) / w)
    return (-e + (k + e) * (1 - u) ** .62) * (1 - t) - 116 * t


def section(y, k=1.0, kz=1.0):
    """The hull's outline at y, all the way around."""
    us = (-1, -.7, -.4, 0, .4, .7, 1); w = half(y)
    return [(u * w * k, y, deck(u * w, y) * kz) for u in us] + [(u * w * k, y, belly(u * w, y) * kz) for u in us[::-1]]


def hull():
    m = Mesh(3); n0 = 76
    ys = [Y0 + (Y1 - Y0) * i / n0 for i in range(n0 + 1)]
    us = [0, .12, .25, 152 / 395, .46, CREASE, .64, .76, .88, 1]
    for sgn in (-1, 1):
        for up in (deck, belly):
            vs = [(sgn * half(y) * u, y, up(half(y) * u, y)) for y in ys for u in us]; n = len(us)
            m.poly(vs, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n0) for j in range(n - 1) if up is belly or j > 2 or ys[i] < CHANNEL], "charcoal", tint=1.0)
        for a, b in zip(ys, ys[1:]):   # recessed side trench, shallower and lower toward the bow
            wa, wb = half(a) - trench(a), half(b) - trench(b); (ta, ba), (tb, bb) = rim(a), rim(b); k = trench(a) / 4
            m.quad([(sgn * wa, a, ba - k), (sgn * wb, b, bb - k), (sgn * wb, b, tb + k), (sgn * wa, a, ta + k)], "charcoal")
        inner = [y for y in ys if y >= CHANNEL - 25]
        for a, b in zip(inner, inner[1:]): m.quad([(sgn * half(y) * 152 / 395, y, z) for y, z in ((a, -20), (b, -20), (b, deck(half(b) * 152 / 395, b)), (a, deck(half(a) * 152 / 395, a)))], "charcoal")
    m.quad(section(Y0), "charcoal")
    y = next(y for y in ys if y >= CHANNEL); w = half(y) * 152 / 395   # bulkhead where the middle opens up
    m.quad([(-w, y, -20)] + [(u * w, y, deck(u * w, y)) for u in (-1, -.6, 0, .6, 1)] + [(w, y, -20)], "gunmetal")
    chin = lambda y, z, x: [(-x, y, z), (x, y, z), (x, y, 0), (-x, y, 0)]   # the belly rises between the beams instead of stopping short
    m.loft([chin(Y1 - 30, -115, 310), chin(Y1, -115, 310), chin(Y1 + 110, -96, 306), chin(Y1 + 260, -40, 300)], "gunmetal")
    for x in range(-260, 261, 40):
        if abs(x) > 90: m.box((x, Y1 + 70, -106), (22, 90, 12), "charcoal", ch=2, tint=1.4)
    return m


# ---- what stands where, so nothing cuts through anything else --------------------------------------------------------------
class Ground:
    """One side of the hull seen from above: equipment claims its spot first, then the armor plates are cut to fit round it."""
    def __init__(self, up, sg): self.up, self.sg, self.taken, self.clean, self.gap = up, sg, [], [], []

    def claim(self, shape, gap=1.6, force=False):
        """Takes a spot; False if something else already stands there."""
        if not force and any(shape.distance(t) < 3 for t in self.taken): return False
        self.taken.append(shape); self.gap.append(shape.buffer(gap, join_style="mitre")); self._u = None; return True

    def cuts(self, shape):
        if self._u is None: self._u = shapely.STRtree(self.gap)
        return [self.gap[i] for i in self._u.query(shape, predicate="intersects")]
    _u = None

    def free(self, shape): return not any(shape.intersects(t) for t in self.taken)

    def z(self, x, y, h=0.0): return self.up(abs(x), y) + self.sg * h

    def slab(self, m, shape, lift, mat, ch=1.6, **kw):
        """A plate of any outline that follows the hull."""
        for g in getattr(shape, "geoms", [shape]):
            if g.geom_type != "Polygon" or g.area < 30: continue
            g = shapely.geometry.polygon.orient(g.simplify(.25)); q = np.array(g.exterior.coords)[:-1]; n = len(q); a, b = q - np.roll(q, 1, 0), np.roll(q, -1, 0) - q
            a /= np.linalg.norm(a, axis=1)[:, None]; b /= np.linalg.norm(b, axis=1)[:, None]; na, nb = np.stack([-a[:, 1], a[:, 0]], 1), np.stack([-b[:, 1], b[:, 0]], 1); d = na + nb; d /= np.maximum((1 + (na * nb).sum(1)), .35)[:, None]; r = q + d * ch
            if not Polygon(r).is_valid or Polygon(r).area < 12: r = q + d * .1
            lo = [(x, y, self.z(x, y, -1)) for x, y in q]; hi = [(x, y, self.z(x, y, lift)) for x, y in r]; m.poly(lo + hi, [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, **kw)

    def skirt(self, m, x, y, r_out, r_in, top, mat="gunmetal", lift=5, n=48):
        """A sloped armor collar from the hull up to a round foundation."""
        t = [2 * math.pi * i / n for i in range(n)]; at = lambda r, h: [(x + r * math.cos(a), y + r * math.sin(a), h if isinstance(h, float) else self.z(x + r * math.cos(a), y + r * math.sin(a), h[0])) for a in t]
        m.loft([at(r_out, (-2,)), at(r_out - 1, (lift,)), at(r_out - (r_out - r_in) * .35, (lift + 1,)), at(r_in, float(top))], mat, close=False); k = 16
        for i in range(k): a = 2 * math.pi * (i + .5) / k; q = r_out - (r_out - r_in) * .18; X, Y = x + q * math.cos(a), y + q * math.sin(a); z = self.z(X, Y, lift + .3); m.cyl((X, Y, z), (X, Y, z + self.sg * 1.3), 1.7, 1.5, "steel", 8)


TOP, UNDER = Ground(deck, 1), Ground(belly, -1)
SIEGE = [(sg * x, y, 4.4) for sg in (-1, 1) for x, y in ((277, -880), (250, -470))]                 # siege turrets on the hull: x, y, size
MEDIUM = [(sg * (half(y) - 82), y, 1.8) for sg in (-1, 1) for y in (-1380, -1080, -680)]
HANGARS = [(sg * 270, y) for sg in (-1, 1) for y in (-1180, -760)]
CORNER = (470, Y0 + 60, 90, 170)                                                                    # the stern's armored corners
PLACED = {}
ASSEMBLY = []      # which faces of the gun mesh belong to which turret, for final/clash.py


def survey():
    """Hands out the spots, most important first."""
    for G in (TOP, UNDER): G.taken, G.gap, G.clean, G._u = [], [], [], None
    PLACED.clear(); put = lambda kind, G, shape, item, gap=1.6: PLACED.setdefault(kind, []).append(item) if G.claim(shape, gap) else None
    for x, y, k in SIEGE: put("siege", TOP, Point(x, y).buffer(19.5 * k + 16, 16), (x, y, k))
    for x, y, k in MEDIUM: put("medium", TOP, Point(x, y).buffer(17.2 * k + 17, 16), (x, y, k))
    for sg in (-1, 1): TOP.claim(rect(sg * CORNER[0], CORNER[1] - 20, CORNER[2] + 2, CORNER[3] + 40 + 2), force=True); UNDER.claim(rect(sg * CORNER[0], CORNER[1] - 20, CORNER[2] + 2, CORNER[3] + 40 + 2), force=True)
    TOP.claim(Polygon([(q * half(y) * 152 / 395, y) for q in (-1, 1) for y in ((CHANNEL, 150, JOIN, 1800) if q < 0 else (1800, JOIN, 150, CHANNEL))]), .8, True); UNDER.claim(rect(0, 1000, 662, 2 * (1000 - JOIN)), .8, True)      # the open middle: no plate reaches over its edge
    TOP.claim(rect(0, (Y0 - 20) / 2, 124, -20 - Y0), force=True)        # the machinery ridge
    for x, y in HANGARS: UNDER.claim(rect(x, y, 204, 304), force=True)
    for sg in (-1, 1):
        UNDER.claim(rect(sg * 280, -1500, 26, 232), force=True)          # the fins' roots
        for y in range(-1480, -120, 170): put("vent", TOP, rect(sg * 96, y, 34, 52), (sg * 96, y))
        for y in (-1395, -1055, -885, -545, -375): put("beacon", TOP, rect(sg * 84, y, 26, 18), (sg * 84, y))
        for y, u in ((-1500, .36), (-1190, .4), (-640, .3), (-250, .34)): x = half(y) * u; put("dome", TOP, Point(sg * x, y).buffer(28, 12), (sg * x, y))
        for y, u, r in ((-1300, .36, 26), (-720, .28, 20), (-160, .36, 17)): x = half(y) * u; put("dish", TOP, Point(sg * x, y).buffer(r * .62 + 5, 12), (sg * x, y, r))
        for y in (-1430, -1000, -330, -60): x = half(y) * .55; put("radiator", TOP, rect(sg * x, y, 74, 98), (sg * x, y))
        for i, y in enumerate(range(-1560, 1500, 130)):
            x = half(y) * .84 if y < -200 else None
            if y > 300: x = 198
            if x and not (y > 300 and 1480 < y < 1600): put("pd", TOP, Point(sg * x, y + 20 * sg).buffer(14.5 if y > 300 else 17, 12), (sg * x, y + 20 * sg, 1.75 if y > 300 else 2.1))
        for y in range(-1540, 90, 64):                                  # pipe trench along the shoulder
            line = [(sg * half(q) * .72, q) for q in (y, y + 32, y + 64)]; s = LineString(line).buffer(7, cap_style="flat")
            if all(s.distance(t) >= 3 for t in TOP.taken): PLACED.setdefault("pipe", []).append(line)
    for l in PLACED.get("pipe", []): TOP.claim(LineString(l).buffer(7, cap_style="flat"), .6, force=True)
    print("placed", {k: len(v) for k, v in PLACED.items()})


def stripe_line(y): return .60 + (CREASE + .012 - .60) * min(1, max(0, (y + 900) / 800))


def markings(m):
    """All the paint on the hull itself: broken shoulder stripes, the line along the beams' edge, the ship's name and its speed lines."""
    blocked = unary_union([t.buffer(4) for t in TOP.taken])
    for sg in (-1, 1):
        parts = []
        for y in list(range(-1350, -200, 150)) + [-150]:
            end = y + 105 if y < -150 else JOIN + .5; ys = np.linspace(y, end, max(3, int((end - y) / 20))); w = lambda q: .035 - .017 * melt(q)
            parts.append(Polygon([(sg * half(q) * stripe_line(q), q + 6) for q in ys] + [(sg * half(q) * (stripe_line(q) + w(q)), q - 6 if q < JOIN - 1 else q) for q in ys[::-1]]).buffer(0))
        shape = unary_union(parts).difference(blocked); shape = unary_union([g for g in getattr(shape, "geoms", [shape]) if g.area > 500]); m.paint.append(Region(shape, depth=(-60, 320))); TOP.clean.append(shape.buffer(4))
        a, b = np.array((sg * BEAM[1][0], 0, BEAM[1][1]), float), np.array((sg * BEAM[2][0], 0, BEAM[2][1]), float); L = np.linalg.norm(b - a); down = (b - a) / L; along = np.array((0, sg, 0.0)); up = -down; mid = (a + b) / 2
        flat = lambda shp: Region(shp, o=mid + np.array((0, 690, 0)), U=along, V=up, depth=(-14, 24), facing=.2)      # u reads the way the letters run, v is up the slope
        line = lambda y0, y1, v0, v1, cut=0: Polygon([(sg * (y - 690), L / 2 - v) for y, v in ((y0, v1), (y1 + cut, v1), (y1, v0), (y0, v0))]).buffer(0)
        shapes = [line(JOIN - 2, 1560, 3, 9.5, 5)] + [line(1190 + i * 26, end, .30 * L + i * 25, .30 * L + 15 + i * 25, 11) for i, end in enumerate((1585, 1500, 1415))] + [shapely.affinity.translate(letters("SES SUPER EARTH", 104), 0, L * .05)]
        for k, shp in enumerate(shapes): m.paint.append(flat(shp))
        for i, (c, d) in enumerate(((205, 1175), (1180, 1600))): TOP.clean.append(Polygon([(sg * (212 + 183 * v), y) for y, v in ((c, .2), (d, .2), (d, .68), (c, .68))]))


def letters(body, size):
    """Text as flat outlines, middle at 0, 0."""
    t = text("letters", body, size, (0, 0, 0), (0, 0, 0)); v = [tuple(p.co)[:2] for p in t.data.vertices]; s = unary_union([Polygon([v[i] for i in p.vertices]).buffer(.02) for p in t.data.polygons]).simplify(.12); bpy.data.objects.remove(t); return s


def plates(m):
    """Armor plates with gaps, laid in rows that follow the hull's outline, top and bottom, cut to fit whatever stands on the hull. Ports and hatches sit on a plate, never across a gap."""
    for G in (TOP, UNDER):
        up, sgnz = G.up, G.sg; clean = unary_union(G.clean) if G.clean else Polygon(); shapely.prepare(clean)
        y = Y0 + 6
        while y < PLATED - 14:
            ly = R.choice([34, 46, 60, 78]); ly = min(ly, PLATED - y); ym = y + ly / 2; t = melt(ym)
            for sgn in (-1, 1):
                x = 2
                while x < half(ym) - 8:
                    lx = min(R.choice([26, 38, 54, 70]) * (1 - .3 * t * (x > CREASE * half(ym) - 5 or sgnz < 0)), half(ym + ly / 2) - 3 - x); fold = CREASE * half(ym)
                    if sgnz > 0 and melt(ym) > .3 and x < fold < x + lx: lx = fold - x + .1 if fold - x > 8 else lx   # a joint runs along the beams' edge
                    if half(ym) - x - lx < 12: lx = half(ym + ly / 2) - 3 - x
                    if lx < 7: break
                    if (R.random() > .035 or clean.intersects(rect(sgn * (x + lx / 2), ym, lx, ly))) and not (sgnz < 0 and x + lx < 150 * city_w(ym)) and not (sgnz > 0 and x + lx < (62 if ym < CHANNEL - 40 else 160)) and not (sgnz < 0 and ym > Y1 and x + lx < 300): lay(m, G, clean, sgn, x + 1.2, x + lx - 1.2, y + 1.2, y + ly - 1.2, ym)
                    x += lx
            y += ly


def lay(m, G, clean, sgn, a, b, c, d, ym):
    """One plate with what is mounted on it."""
    lift = R.choice([2.5, 3, 4, 4, 6, 8]); edge = b > half(ym) - 45 and ym < -200 * R.random() - 100; mat = "plate" if (edge or R.random() < .2) else "gunmetal"; full = rect(sgn * (a + b) / 2, (c + d) / 2, b - a, d - c); full = full if min(half(c), half(d)) - 1.5 > b else full.intersection(Polygon([(q * (half(y) - 1.5), y) for q in (-1, 1) for y in np.linspace(c, d, 5)[::q]])); cut = G.cuts(full); s = full.difference(unary_union(cut)) if cut else full
    parts = [g for g in getattr(s, "geoms", [s]) if g.geom_type == "Polygon" and g.area > 60 and not g.buffer(-2.6).is_empty]
    for g in parts: G.slab(m, g, lift, mat, jitter=.17)
    for g in parts:
        room = g.buffer(-3.2); used = []; z = lambda x, y, h=0: G.z(x, y, lift + h)
        if room.is_empty: continue
        if G.sg > 0 and -760 < ym < 1580:                     # lit ports, flush in a dark frame
            for u, step, p in ((.62, 13, .3), (.925, 9, .36), (.945, 9, .36)):
                if u == .62 and ym > 250: continue
                for y in range(int(c) // step * step + step, int(d), step):
                    L, wide = R.choice((3, 3, 6)), 2.6; x = sgn * half(y) * u; f = rect(x, y, wide + 1.4, L + 1.4)
                    if R.random() > p * min(1, (y + 760) / 900) or not room.contains(f) or clean.intersects(f) or any(f.intersects(q) for q in used): continue
                    used.append(f.buffer(.6)); m.poly([(x + i * (wide / 2 + .7), y + j * (L / 2 + .7), z(x + i * (wide / 2 + .7), y + j * (L / 2 + .7), h)) for h in (-.6, .5) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "charcoal")
                    m.quad([(x + i * wide / 2, y + j * L / 2, z(x + i * wide / 2, y + j * L / 2, .7)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "window")
        if R.random() < .6:                                   # hatches, vents and small housings
            x0, y0, x1, y1 = room.bounds; big = .925 * half(ym) > b > .8 * half(ym) and ym < 1500
            for _ in range(R.randint(1, 4)):
                w, l, h = R.uniform(3, 9), R.uniform(3, 13), R.uniform(1.6, 5)
                if big and R.random() < .5: w, l, h = R.uniform(5, 10), R.uniform(8, 30), R.uniform(3, 6)
                f = rect(R.uniform(x0, x1), R.uniform(y0, y1), w, l); q = f.centroid
                if not room.contains(f) or clean.intersects(f) or any(f.intersects(k) for k in used): continue
                used.append(f.buffer(1.2)); base = G.z(q.x, q.y); m.box((q.x, q.y, base + G.sg * lift - (h if G.sg < 0 else .6)), (w, l, h + .6), R.choice(["gunmetal", "gunmetal", "charcoal", "steel", "plate"]), ch=.6 if G.sg > 0 else 0, tilt=lambda X, Y: G.z(X, Y) - base)


def city_w(y):
    """How wide the city on the spine is at y, 0..1 (times 150 m)."""
    return interp([(-1600, .55), (-1300, 1.0), (-700, .95), (0, .62), (520, .34), (700, .18), (701, 0)], y) if -1610 < y < 700 else 0


def windows(m, c, s, yaw=0, dens=.5, step=5.0):
    """Rows of lit windows on the four walls of a tower."""
    for k in range(4):
        L = s[0] if k % 2 == 0 else s[1]; D = (s[1] if k % 2 == 0 else s[0]) / 2 + .25
        ang = k * math.pi / 2; ca, sa = math.cos(ang), math.sin(ang)
        rows = int((s[2] - 5) / step)
        for r in range(rows):
            if R.random() > dens: continue
            z = c[2] + 4 + r * step; a = -L / 2 + 2
            while a < L / 2 - 3:
                w = R.choice([1.5, 2.5, 4, 7])
                if a + w > L / 2 - 2: break
                if R.random() < .55:
                    p = [(a, -D, z), (a + w, -D, z), (a + w, -D, z + 1.5), (a, -D, z + 1.5)]
                    m.quad([(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca, zz) for x, y, zz in p], "amber" if R.random() < .06 else "window")
                a += w + R.choice([1.2, 2, 5])


def tower(m, x, y, z, sx, sy, h):
    mat = R.choice(["gunmetal", "gunmetal", "plate"])
    m.box((x, y, z - 14), (sx, sy, h * .6 + 14), mat, ch=2)
    windows(m, (x, y, z), (sx, sy, h * .6))
    if h > 24:
        kx, ky = R.uniform(.55, .85), R.uniform(.55, .85); z2 = z + h * .6
        ox, oy = R.uniform(-.5, .5) * (1 - kx) * sx * .8, R.uniform(-.5, .5) * (1 - ky) * sy * .8
        m.box((x + ox, y + oy, z2), (sx * kx, sy * ky, h * .4), R.choice(["gunmetal", "plate", "charcoal"]), ch=1.5)
        windows(m, (x + ox, y + oy, z2), (sx * kx, sy * ky, h * .4))
        if R.random() < .35: m.box((x + ox, y + oy, z + h), (sx * .2, sy * .2, R.uniform(8, 34)), "steel", taper=(.3, .3))
        if R.random() < .16: m.paint.append(Region(rect(x + ox, y + oy, sx * kx + 1, sy * ky + 1), U=(0, 0, 1), V=(1, 0, 0), N=(0, 1, 0), band=(z + h - 7, z + h - 4.4)))
    elif R.random() < .6:
        m.box((x, y, z + h * .6), (sx * .4, sy * .4, 4), "charcoal", ch=.8)


def city(m):
    """Lit decks and quarters either side of a central avenue, built upright and hung under the hull by hang()."""
    y = -1590
    while y < -40:
        w = 150 * city_w(y); step = R.choice([22, 28, 36])
        x = 13 if y < WELLS[0] - 40 or y > WELLS[1] else 92    # the hellpod wells stay clear
        while x < w - 8:
            sx = min(R.choice([16, 22, 30, 38]), w - x)
            u = x / 150
            peak = interp([(-1600, 40), (-1250, 95), (-600, 80), (0, 50), (690, 16)], y)
            for sg in (-1, 1):
                if R.random() < .95:
                    h = peak * (1 - .7 * u) * R.uniform(.45, 1.15) + 8
                    if -1100 < y < -860 and x < 125: h *= .3   # nothing blocks the bridge's view
                    if y < -1075: h = min(h, 62)          # and nothing touches the command deck
                    tower(m, sg * (x + sx / 2), y + step / 2, -belly(x + sx / 2, y) - 2, sx - 4, step - 4, h)
            x += sx
        y += step
    # the avenue between the towers: light strips and cross bridges
    for y in range(-1010, -600, 14):
        z = -belly(0, y) + 1.5
        for sg in (-1, 1): m.box((sg * 9.5, y, z), (1, 9, .8), "window")
        if R.random() < .13: m.box((0, y, z + R.uniform(18, 34)), (30, 6, 5), "plate", ch=1)
    # terrace wall that frames the city
    for y in range(-1600, -40, 20):
        for sg in (-1, 1):
            x = 150 * city_w(y) + 3
            m.box((sg * x, y + 10, -belly(x, y) - 8), (9, 19, 19), "plate", ch=2, yaw=sg * -.07)
            m.quad([(sg * (x + 5.2), y + 3, -belly(x, y) + 4), (sg * (x + 5.2), y + 16, -belly(x, y) + 4), (sg * (x + 5.2), y + 16, -belly(x, y) + 5.6), (sg * (x + 5.2), y + 3, -belly(x, y) + 5.6)], "window")


DECKS = [(-1088, 56), (-1120, 104), (-1150, 114), (-1385, 114), (-1428, 106), (-1442, 94)]   # y, half width of the command deck: sized to the rooms inside it
ROOMS = (-1137.0, 404.0)      # rooms to hull, as built here (upright): y + this, and the rooms' floor stands at this height; it hangs at z = -404
ZD = (360.0, 420.0)           # the deck, from the face toward the hull to its keel


def outline(k, z, dy=0.0):
    """The command deck's outline, drawn in by k meters."""
    n = len(DECKS); s = [(w - k, y + (-k * .6 if i == 0 else k * .6 if i == n - 1 else 0) + dy, z) for i, (y, w) in enumerate(DECKS)]
    return s + [(-x, y, zz) for x, y, zz in s[::-1]]


def keep(m):
    """The command deck: a compact armored deck that holds every room of the interior, on a stepped neck under the stern. The bridge's glass is its nose,
    the hangar opens through its stern and the hellpods drop from wells in its keel. Built upright, hung upside down."""
    dw = lambda y: interp(DECKS, y) if False else interp([(b, a) for b, a in DECKS[::-1]], y)
    y, z = -1290, -belly(0, -1290) - 14; za, zb = ZD; H = za + 2 - z
    for (sx, sy, mat), h in zip(((188, 330, "gunmetal"), (156, 290, "plate"), (128, 250, "gunmetal")), (H * .40, H * .31, H * .29)):      # the neck
        m.box((0, y, z), (sx, sy, h + 2), mat, ch=6, taper=(.94, .97)); windows(m, (0, y, z + 6), (sx * .985, sy * .985, h - 14), dens=.8, step=6)
        for sg in (-1, 1):
            for k in range(8): m.box((sg * sx * .49, y - sy * .42 + k * sy * .12, z), (10, 14, h * .92), "charcoal", ch=2, taper=(.6, .9), shift=(-sg * 2, 0))
        z += h
    # the deck: a shoulder toward the hull, an armored belt, a glazed gallery all the way round, and the keel
    m.loft([outline(18, za), outline(5, za + 8), outline(0, za + 13)], "gunmetal"); m.loft([outline(0, za + 13), outline(0, za + 31), outline(2.5, za + 33)], "plate")
    m.loft([outline(5, za + 32), outline(5, za + 43)], "charcoal"); m.loft([outline(2.5, za + 42), outline(0, za + 44), outline(0, za + 50), outline(6, za + 54), outline(22, zb)], "gunmetal")
    m.paint.append(Region(rect(0, -1265, 260, 380), U=(0, 0, 1), V=(1, 0, 0), N=(0, 1, 0), band=(za + 21, za + 24.5)))      # one painted line round the belt
    edge = outline(4.4, 0)
    for i, (a, b) in enumerate(zip(edge, edge[1:] + edge[:1])):      # gallery windows; the nose is the bridge and gets its own glass
        a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); n = int(L / 7.5)
        if abs(a[1] - DECKS[0][0]) < 3 and abs(b[1] - DECKS[0][0]) < 3: continue
        stern = abs(a[1] - b[1]) < 3
        for j in range(n):
            if stern and abs((a + (b - a) * (j + .5) / n)[0]) < 84: continue      # the hangar's mouth
            if R.random() < .3: continue
            p, q = a + (b - a) * (j + .12) / n, a + (b - a) * (j + .88) / n; m.quad([(p[0], p[1], za + 34), (q[0], q[1], za + 34), (q[0], q[1], za + 41), (p[0], p[1], za + 41)], "window")
    # the bridge: slanted glass across the whole nose, looking ahead and down at the planet, between armored posts, under a brow
    y0, w = DECKS[0]; fl = ROOMS[1]; n = 11; step = (2 * w - 14) / n
    m.box((0, y0 - 2, fl - 17.5), (2 * w - 4, 14, 3.2), "gunmetal", ch=1.2); m.box((0, y0 - 1, fl + 1.2), (2 * w - 6, 10, 2.6), "gunmetal", ch=1)
    for k in range(n):
        x0 = -w + 7 + k * step; m.quad([(x0 + .6, y0 + 7.6, fl - 14), (x0 + step - .6, y0 + 7.6, fl - 14), (x0 + step - .6, y0 + 1.0, fl + 1), (x0 + .6, y0 + 1.0, fl + 1)], "bridgeglass")
    for k in range(n + 1):
        x0 = -w + 7 + k * step; m.loft([[(x0 - .6, y0 + 8.4, fl - 14.6), (x0 + .6, y0 + 8.4, fl - 14.6), (x0 + .6, y0 + 1.6, fl + 1.4), (x0 - .6, y0 + 1.6, fl + 1.4)], [(x0 - .6, y0 + 4, fl - 14.6), (x0 + .6, y0 + 4, fl - 14.6), (x0 + .6, y0 - 2, fl + 1.4), (x0 - .6, y0 - 2, fl + 1.4)]], "charcoal")
    for sg in (-1, 1): m.box((sg * (w + 16), y0 - 14, za + 30), (10, 16, 18), "gunmetal", ch=2.5, taper=(.7, .8)); m.box((sg * (w + 16), y0 - 14, za + 48), (4, 4, 3), "amber")
    # the hangar's mouth in the stern: a heavy frame, the field inside it, hazard bars painted at its corners
    ys = DECKS[-1][0]; hz = fl - 10      # middle height of the hangar: its floor is 4 m under the rooms' floor, its ceiling 24 m over it
    for dz in (-14.5, 14.5): m.box((0, ys - 1.5, hz + dz - 1.5), (156, 7, 3), "gunmetal", ch=.8)
    for dx in (-76.5, 76.5): m.box((dx, ys - 1.5, hz - 14), (3, 7, 28), "gunmetal", ch=.8)
    m.quad([(-75, ys - .6, hz - 13), (75, ys - .6, hz - 13), (75, ys - .6, hz + 13), (-75, ys - .6, hz + 13)], "forcefield"); m.box((0, ys - 9, hz + 13), (136, 18, 1.6), "charcoal", ch=.5)      # a landing lip
    for sg in (-1, 1): m.box((sg * 64, ys - 17.5, hz + 12.6), (1.2, 1.2, 1.2), "lamp")
    bars = unary_union([Polygon([(q, -30), (q + 2.4, -30), (q + 2.4 + 60, 30), (q + 60, 30)]) for q in range(-200, 200, 5)])
    rim_ = rect(0, hz, 168, 40).difference(rect(0, hz, 154, 27)).intersection(shapely.affinity.translate(bars, 0, hz)).intersection(unary_union([rect(i * 80, hz + j * 16, 12, 10) for i in (-1, 1) for j in (-1, 1)]))
    m.paint.append(Region(rim_, o=(0, ys, 0), U=(1, 0, 0), V=(0, 0, 1), N=(0, -1, 0), depth=(-10, 10), facing=.5))
    # the keel, the face the planet sees: armor plates either side of a clear middle lane, the hellpod wells, the bridge's floor glass, a glazed spine under the concourse
    z = zb
    for py in range(-1430, -1110, 40):
        wd = min(dw(py + 4), dw(py + 36)) - 26; px = 30
        while px < wd - 6:
            lx = min(R.choice([22, 30, 42]), wd - px)
            for sg in (-1, 1): m.box((sg * (px + lx / 2), py + 20, z - 3), (lx - 2, 38, R.choice([5, 6, 7.5])), "plate" if R.random() < .2 else "gunmetal", ch=1.2, jitter=.17)
            px += lx
    wy = ROOMS[0] - 119      # under the middle of the hellpod bay
    m.box((0, wy, z - 2), (50, 62, 6.5), "gunmetal", ch=1.5)
    for i in range(4):
        for sg in (-1, 1):
            c = (sg * 11.5, wy + (i - 1.5) * 13.5); m.tube((*c, z + 3), (*c, z + 6.2), 5.6, 4.2, "plate", 20); m.cyl((*c, z + 4.2), (*c, z + 4.6), 4.2, 4.2, "amber", 20); m.cyl((*c, z + 4.4), (*c, z + 6.6), 2.0, .6, "charcoal", 10)
            m.paint.append(Region(ring(4.6, 5.5, [(a, a + 60) for a in range(15, 360, 90)], (c[0], c[1]), 40), depth=(z + 4, z + 8), facing=.5))
    m.box((0, -1185, z - 2), (40, 110, 9), "gunmetal", ch=3); m.box((0, -1185, z + 6.6), (14, 96, .8), "bridgeglass")
    for k in range(6): m.box((0, -1228 + k * 17, z + 5.6), (20, 2.2, 2.6), "charcoal")
    m.box((0, -1117, z - 2), (30, 14, 4.5), "gunmetal", ch=1.2); m.box((0, -1117, z + 2.2), (16, 4, .6), "bridgeglass")
    m.box((0, -1340, z - 2), (56, 150, 7), "gunmetal", ch=2.5)
    for sg in (-1, 1): m.box((sg * 21, -1340, z + 4.6), (3, 130, .8), "lamp"); m.paint.append(Region(rect(sg * 12, -1340, 2.6, 136), depth=(z + 3, z + 7)))
    # toward the hull, either side of the neck: quarters with lit windows, and two masts
    for cy, sx, sy, h in ((-1185, 40, 90, 16), (-1345, 34, 110, 14)):
        for sg in (-1, 1): m.box((sg * 88, cy, za - h), (sx, sy, h + 4), "gunmetal", ch=0, taper=(1, 1)); windows(m, (sg * 88, cy, za - h), (sx * .99, sy * .99, h), dens=.9)
    for sg in (-1, 1): m.cyl((sg * 96, -1410, za + 2), (sg * 96, -1410, za - 46), 1.6, .6, "steel", 8); m.box((sg * 110, -1265, za + 50), (5, 5, 4), "red")
    z = -belly(0, -1345) - 14 + 52 + 50 + 54 + 76      # the fins stay where they were
    for sg in (-1, 1):   # fins, hung from the hull with open space between them and the slab
        x = sg * 280; y = -1480
        m.extrude([(y - 130, z - 330), (y + 90, z - 330), (y + 34, z + 20), (y - 52, z + 116), (y - 96, z + 116)], x - 9, x + 9, "gunmetal")
        for q in (-1, 1): f = [(x + q * 9, y - 126, z - 328), (x + q * 9, y + 84, z - 328), (x + q * 9, y + 31, z + 17), (x + q * 9, y - 99, z + 17)]; face(m, f if q > 0 else [f[k] for k in (1, 0, 3, 2)], 8, 62, thick=4); f = [(x + q * 9, y - 96, z + 21), (x + q * 9, y + 28, z + 21), (x + q * 9, y - 53, z + 113), (x + q * 9, y - 94, z + 113)]; face(m, f if q > 0 else [f[k] for k in (1, 0, 3, 2)], 3, 50, thick=4)
        m.paint.append(Region(Polygon([(y - 140, z + 76), (y + 10, z + 60), (y + 10, z + 74), (y - 140, z + 90)]).union(Polygon([(y - 140, z + 97), (y + 10, z + 81), (y + 10, z + 130), (y - 140, z + 130)])), o=(x, 0, 0), U=(0, 1, 0), V=(0, 0, 1), N=(-sg, 0, 0), depth=(-20, 20), facing=.5)); m.paint.append(Region(m.paint[-1].shape, o=(x, 0, 0), U=(0, 1, 0), V=(0, 0, 1), N=(sg, 0, 0), depth=(-20, 20), facing=.5))
        m.box((x, y - 76, z + 114), (5, 5, 6), "amber")


def flanks(m): markings(m)


def stern(m):
    y = Y0
    spots = [(0, 20, 88), (-215, 0, 74), (215, 0, 74)]
    for x, z, r in spots:
        m.tube((x, y + 30, z), (x, y - 70, z), r, r * .82, "gunmetal", 32); m.tube((x, y - 58, z), (x, y - 82, z), r * 1.07, r * .84, "plate", 32)
        m.cyl((x, y - 22, z), (x, y - 24, z), r * .82, r * .82, "engine", 32); m.tube((x, y - 40, z), (x, y - 44, z), r * .85, r * .5, "charcoal", 32)
        m.tube((x, y - 73, z), (x, y - 77, z), r * 1.09, r, "yellow", 32)
        for k in range(12):
            a = k * math.pi / 6; m.cyl((x + r * 1.02 * math.cos(a), y + 5, z + r * 1.02 * math.sin(a)), (x + r * 1.05 * math.cos(a), y - 74, z + r * 1.05 * math.sin(a)), 4, 4, "charcoal", 6)
    for x, z in ((-108, -82), (108, -82), (-345, -2), (345, -2), (-108, 98), (108, 98)):
        m.tube((x, y + 20, z), (x, y - 44, z), 27, 21, "plate", 20); m.cyl((x, y - 14, z), (x, y - 16, z), 21, 21, "engine", 20)
    for sg in (-1, 1):   # stern shoulders
        m.box((sg * 470, y + 60, -34), (90, 170, 74), "gunmetal", ch=8); m.box((sg * 470, y + 60, 38), (60, 130, 16), "plate", ch=4)


def topside(m):
    """The back of the ship: a low machinery ridge, signal masts and beacons between the siege guns."""
    for y in range(-1590, -20, 60):
        z = deck(30, y) - 6
        m.box((0, y + 30, z), (118, 56, 16), "gunmetal", ch=4)
        for sg in (-1, 1): m.box((sg * 60, y + 30, z), (5, 50, 20), "charcoal", tint=1.5); m.box((sg * 63, y + 30, z + 9), (1.4, 30, 1.8), "window")
        clutter(m, -44, 44, y + 6, y + 54, z + 16, 7, 26, 20, [rect(0, q, 64, 88) for q in (-1450, -1240, -1000, -620)])
    for y, h in ((-1450, 190), (-1240, 250), (-1000, 150), (-620, 130)): z = deck(0, y); m.box((0, y, z), (60, 84, 44), "plate", ch=8); m.box((0, y + 42.5, z + 26), (44, 1.5, 6), "window"); m.cyl((0, y, z + 40), (0, y, z + 40 + h), 4, 1.4, "steel", 8); m.box((0, y, z + 38 + h), (7, 7, 7), "lamp")
    for x, y in PLACED["beacon"]: z = TOP.z(x, y); TOP.slab(m, rect(x, y, 26, 18), 5, "gunmetal", jitter=.1); m.box((x, y, z + 2), (18, 10, 7), "charcoal", ch=1.5); m.box((x, y, z + 9), (12, 6, 4), "red", tint=1)


def underside(m):
    """The eight hellpod wells in their clear lane, and four hangar bays."""
    ym = (WELLS[0] + WELLS[1]) / 2; z = belly(50, ym)
    m.box((0, ym, z - 26), (176, WELLS[1] - WELLS[0], 40), "gunmetal", ch=0)
    for sg in (-1, 1):
        m.box((sg * 5, ym, z - 27), (3, 370, 2), "lamp"); m.paint.append(Region(rect(sg * 85.6, -ym, 3.2, WELLS[1] - WELLS[0] - 12), V=(0, -1, 0), depth=(-z, 40 - z)))
        for i in range(4):
            y = ym + (i - 1.5) * 94; x = 46
            m.tube((sg * x, y, z - 22), (sg * x, y, z - 40), 38, 28, "plate", 28); m.cyl((sg * x, y, z - 30), (sg * x, y, z - 27), 28, 28, "amber", 28); m.paint.append(Region(ring(30.5, 35.5, [(a, a + 62) for a in range(14, 360, 90)], (sg * x, -y), 60), V=(0, -1, 0), depth=(20 - z, 60 - z), facing=.5))
            for k in range(8): a = k * math.pi / 4 + .25; m.cyl((sg * x + 36.6 * math.cos(a), y + 36.6 * math.sin(a), z - 39.5), (sg * x + 36.6 * math.cos(a), y + 36.6 * math.sin(a), z - 40.8), .9, .8, "steel", 6)
            m.cyl((sg * x, y, z - 30), (sg * x, y, z - 44), 11, 12, "steel", 12); m.cyl((sg * x, y, z - 44), (sg * x, y, z - 60), 12, 3, "charcoal", 12)   # the pod, nose down
        for y in (-1180, -760):
            x = 270; zz = belly(x, y)
            m.box((sg * x, y, zz - 34), (170, 270, 44), "gunmetal", ch=0, taper=(1.15, 1.08)); m.box((sg * x, y, zz - 35.5), (136, 228, 2), "forcefield")
            for dy in (-122, 122): m.box((sg * x, y + dy, zz - 38), (150, 9, 5), "gunmetal", ch=0)
            for dx in (-74, 74): m.box((sg * x + dx, y, zz - 38), (7, 235, 5), "gunmetal", ch=0)
            bars = unary_union([Polygon([(q, -160), (q + 9, -160), (q + 9 + 320, 160), (q + 320, 160)]) for q in range(-480, 480, 18)]); rim_ = rect(0, 0, 150, 253).difference(rect(0, 0, 141, 235)); rim_ = rim_.intersection(bars).intersection(unary_union([rect(i * 75, j * 126, 76, 110) for i in (-1, 1) for j in (-1, 1)]))
            m.paint.append(Region(shapely.affinity.translate(rim_, sg * x, -y), V=(0, -1, 0), depth=(-zz + 34, -zz + 42), facing=.5))      # hazard bars at the corners of each hangar mouth


def drum(m, x, y, z0, z1, r, k, up=1):
    """The round foundation under a turret, with painted arcs on its top."""
    m.cyl((x, y, z0), (x, y, z1), r * 1.04, r, "gunmetal", 40); t = z1 * up
    m.paint.append(Region(ring(16.6 * k, r - .35 * k, [(a, a + 38) for a in range(26, 386, 90)], (x, y * up), 72), V=(0, up, 0), depth=(t - 2, t + 2), facing=.6))
    for i in range(20): a = 2 * math.pi * (i + .5) / 20; q = r * 1.03; m.box((x + q * math.cos(a), y + q * math.sin(a), min(z0, z1) + abs(z1 - z0) * .25), (.9 * k, 2.6 * k, abs(z1 - z0) * .5), "charcoal", yaw=a)


def guns(m):
    big, t, n = turret(barrels=2), turret(), 0; ASSEMBLY.clear()
    for x, y, k in SIEGE:             # siege turrets on top: the guns behind the heavier orbitals
        z = deck(x, y) ; hi = max(deck(abs(x + 80 * math.cos(a)), y + 80 * math.sin(a)) for a in np.linspace(0, 6.28, 24)); z = max(z + 12, hi + 6); drum(m, x, y, z - 60, z, 18.6 * k, k); TOP.skirt(m, x, y, 19.5 * k + 15, 18.6 * k, z - 7); ASSEMBLY.append(('siege', len(m.f))); m.add(big, (x, y, z + 2), yaw=math.pi / 2 - math.copysign(.5, x), scale=k); n += 1
    for y in (140, 500):      # far enough apart that the rear gun's barrels end behind the front one
        k = 4.3; z = 136; drum(m, 0, y, z - 30, z + 14, 18.4 * k, k); r = 18.4 * k; ang = np.linspace(0, 2 * math.pi, 49)[:-1]; at = lambda q, h: [(q * math.cos(a), y + q * math.sin(a), h) for a in ang]
        m.loft([at(r + 13, z - 2), at(r + 12, z + 5), at(r + 8, z + 6), at(r, z + 11)], "gunmetal", close=False); ASSEMBLY.append(('spine', len(m.f))); m.add(big, (0, y, z + 16), yaw=math.pi / 2, scale=k); n += 1
    low = flip(turret(barrels=2, pitch=38)); k = 3.7   # the prongs' six orbital cannons, underneath and aimed down at the planet
    for sg in (-1, 1):
        for y in (1060, 1290, 1520):
            x = 338; f = lambda x0, x1, l, c, z: [(sg * p, y + q, z) for p, q in ((x0 + c, -l), (x1 - c, -l), (x1, -l + c), (x1, l - c), (x1 - c, l), (x0 + c, l), (x0, l - c), (x0, -l + c))]
            m.loft([f(300, 397, 104, 10, -100), f(300, 399, 104, 10, -118), f(262, 414, 88, 22, -138), f(264, 412, 86, 22, -146)], "gunmetal"); [m.box((sg * x + dx, y + dy, -148), (10, 26, 6), "charcoal") for dx in (-44, 44) for dy in (-70, 70)]
            for q in range(-3, 4): m.box((sg * 398.5, y + q * 24, -116), (3, 8, 14), "charcoal")
            drum(m, sg * x, y, -140, -160, 18 * k, k, -1); ASSEMBLY.append(('prong', len(m.f))); m.add(low, (sg * x, y, -162), yaw=math.pi / 2 - sg * .1, scale=k); n += 1
    for x, y, k in MEDIUM:            # three medium turrets on each shoulder
        z = max(deck(abs(x), y) + 10, max(deck(abs(x) + 28 * c, y) for c in (-1, 1)) + 4); drum(m, x, y, z - 40, z, 17.2 * k, k); TOP.skirt(m, x, y, 17.2 * k + 16, 17.2 * k, z - 4, n=40); ASSEMBLY.append(('medium', len(m.f))); m.add(t, (x, y, z + 1), yaw=math.pi / 2 - math.copysign(.9, x), scale=k); n += 1
    gun = casemate()
    for sg in (-1, 1):
        for i in range(5): ASSEMBLY.append(('casemate', len(m.f))); m.add(gun, (sg * 395, 330 + i * 150, -93), yaw=0 if sg > 0 else math.pi, scale=1.9); n += 1      # the 380 mm guns under the armor beams
        for y in range(-1540, 1640, 12):   # in the side trench: lit ports, and struts between them
            x = half(y) - trench(y); (hi, lo) = rim(y); e = (hi - lo) / 2; mid = (hi + lo) / 2
            if min(abs(y - (330 + i * 150)) for i in range(5)) < 38: continue
            if R.random() < .2: m.box((sg * (x - 3 * melt(y) + 2), y, mid - e * .8), (10, 7, e * 1.6), "gunmetal", ch=2)
            elif R.random() < .75: h, l = mid + R.choice([-.6, -.15, .35]) * e, R.choice([2.4, 5, 8]); m.box((sg * (x + .4), y, h - .7), (1.6, l + 1.4, 3.4), "charcoal"); m.box((sg * (x + .6), y, h), (1.8, l, 2), "window")
    under = flip(turret(barrels=3))
    for x, y in ((-54, 440), (54, 440), (-54, 580), (54, 580)): drum(m, x, y, -108, -123, 17.2 * 1.6, 1.6, -1); ASSEMBLY.append(('belly', len(m.f))); m.add(under, (x, y, -124), yaw=math.pi / 2, scale=1.6); n += 1
    print("guns", n)


def objects():
    survey(); m = hull(); flanks(m); plates(m); beams(m, True); spine(m, True)
    below = Mesh(21); city(below); keep(below); below = flip(below)
    g = Mesh(9); guns(g); bow_mount(g); s = Mesh(10); topside(s); stern(s); underside(s)
    return [m.object("flagship_hull"), below.object("flagship_citadel"), g.object("flagship_guns"), s.object("flagship_systems")]


def gun_object(angle=0):
    """The bow gun as its own object, turning about PIVOT; angle in degrees, up is positive."""
    from mathutils import Matrix
    o = bow_gun().object("bow_gun"); o.data.transform(Matrix.Translation([-c for c in PIVOT])); o.location = PIVOT; o.rotation_euler = (math.radians(angle), 0, 0)
    return o


def space(planet=True):
    s = bpy.context.scene; w = bpy.data.worlds.new("W"); s.world = w; w.use_nodes = True; nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    tc = nt.nodes.new("ShaderNodeTexCoord"); no = nt.nodes.new("ShaderNodeTexVoronoi"); no.inputs["Scale"].default_value = 160
    ra = nt.nodes.new("ShaderNodeValToRGB"); ra.color_ramp.elements[0].color = (1, 1, 1, 1); ra.color_ramp.elements[1].color = (0, 0, 0, 1); ra.color_ramp.elements[1].position = .075
    ne = nt.nodes.new("ShaderNodeTexNoise"); ne.inputs["Scale"].default_value = 2.2; ne.inputs["Detail"].default_value = 8
    r2 = nt.nodes.new("ShaderNodeValToRGB"); r2.color_ramp.elements[0].position = .42; r2.color_ramp.elements[0].color = (.0015, .002, .004, 1); r2.color_ramp.elements[1].position = .8; r2.color_ramp.elements[1].color = (.03, .045, .08, 1)
    ad = nt.nodes.new("ShaderNodeMix"); ad.data_type = "RGBA"; ad.blend_type = "ADD"; ad.inputs[0].default_value = .8
    L = nt.links.new
    L(tc.outputs["Generated"], no.inputs["Vector"]); L(no.outputs["Distance"], ra.inputs[0]); L(tc.outputs["Generated"], ne.inputs["Vector"]); L(ne.outputs[0], r2.inputs[0])
    L(r2.outputs[0], ad.inputs[6]); L(ra.outputs[0], ad.inputs[7]); L(ad.outputs[2], bg.inputs[0])
    if planet:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=42000, location=(-9000, 16000, -46500)); p = bpy.context.object
        for f in p.data.polygons: f.use_smooth = True
        m = bpy.data.materials.new("planet"); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .8
        tc = nt.nodes.new("ShaderNodeTexCoord"); a = nt.nodes.new("ShaderNodeTexNoise"); a.inputs["Scale"].default_value = 5; a.inputs["Detail"].default_value = 14; a.inputs["Distortion"].default_value = .6
        cr = nt.nodes.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; e[0].position = .38; e[0].color = (.012, .035, .06, 1); e[1].position = .68; e[1].color = (.5, .52, .54, 1)
        k = e.new(.5); k.color = (.055, .075, .06, 1); k = e.new(.56); k.color = (.16, .13, .09, 1)
        nt.links.new(tc.outputs["Generated"], a.inputs["Vector"]); nt.links.new(a.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .22; mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = .5
        nt.links.new(lw.outputs["Facing"], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs["Emission Strength"]); b.inputs["Emission Color"].default_value = (.12, .3, .7, 1)
        p.data.materials.append(m)
    light("SUN", (0, 0, 0), 9, (1, .95, .88), .01, target=(-.75, -.45, -.6))
    light("SUN", (0, 0, 0), 2.2, (.55, .7, 1), .3, target=(.6, -.5, .35))
    light("SUN", (0, 0, 0), 1.6, (.6, .75, 1), .5, target=(.1, .8, -.6))
    light("SUN", (0, 0, 0), 1.3, (.5, .68, 1), .6, target=(-.3, -.2, .9))


if __name__ == "__main__":
    reset(); obs = objects(); gun = gun_object()
    print("polys", sum(len(o.data.polygons) for o in obs))
    out = sys.argv[1]; which = sys.argv[2].split(","); q = float(sys.argv[3]); smp = int(sys.argv[4])
    if "glb" in which:
        export(out + "/flagship-outside.glb", obs); r = gun.location.copy(); gun.location = (0, 0, 0); bpy.context.view_layer.update(); export(out + "/flagship-bow-gun.glb", [gun]); gun.location = r
    space()
    for o in bpy.data.objects:   # the planet must not shade the light that comes off it
        if o.type == "MESH" and max(o.dimensions) > 5000: o.visible_shadow = False
    light("SUN", (0, 0, 0), 2.2, (.62, .78, 1), .9, target=(-.25, -.2, 1))   # planet light from below
    first = destroyer().object("super_destroyer_for_scale"); first.location = (1000, 1300, -40)
    for loc in ((1080, 760, 80), (-900, 1500, 60), (900, -500, -190), (-1050, 500, -90)):
        c = bpy.data.objects.new("sd", first.data); bpy.context.scene.collection.objects.link(c); c.location = loc
    sz = (int(1600 * q), int(1000 * q))
    shots = {"hero": ((1950, 3300, 1150), (60, 330, -40), 36, 0), "raised": ((1300, 2900, 520), (40, 1150, 130), 30, 30), "lowered": ((1500, 2650, 120), (30, 1130, -60), 30, -18), "top": ((0, 60, 5600), (0, 61, 0), 27, 0),
             "side": ((4600, 260, 420), (0, 60, 0), 38, 0), "stern": ((-1500, -3300, 700), (-20, -1000, 0), 34, 0), "guns": ((1050, 120, 620), (60, -760, 90), 24, 0), "front": ((1500, 2350, 260), (180, 1080, 0), 34, 0), "frontlow": ((1250, 2250, -620), (160, 1100, -60), 34, 0), "join": ((1500, 900, 520), (250, 20, 0), 34, 0), "under": ((1500, 1150, -900), (20, -560, -170), 28, 0), "citadel": ((760, -420, -640), (20, -1310, -360), 30, 0), "slab": ((-820, -1980, -620), (0, -1330, -340), 32, 0), "aft": ((0, -2900, -430), (0, -1350, -260), 38, 0), "wells": ((330, 160, -560), (0, -420, -200), 26, 0)}
    for k, (c, t, l, ang) in shots.items():
        gun.rotation_euler[0] = math.radians(ang)
        if k in which: render(f"{out}/{k}.png", c, t, l, sz, smp)
