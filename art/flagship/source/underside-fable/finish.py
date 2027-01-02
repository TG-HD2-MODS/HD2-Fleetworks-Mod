"""Turns the flagship's shapes into finished game models: rounded edges, one armor panel fitted to each plate, smooth
shading and four levels of detail.  usage: finish.py <out folder> glb [unit ...]   |   finish.py <out folder> shots <names> <scale> <samples> [2k|hd]"""
import math, os, random, sys, time
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
ARGS = sys.argv[1:]; sys.argv = ["x"]
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from kit import Mesh, NAMES, IDX, reset, render, light
import exterior as X, hero
from paint import Coat, PAINTABLE
from textures import cells, STRIP, LIGHTS

CELLS = cells(); BIG = [c for c in CELLS if c[2] >= 512]; MID = [c for c in CELLS if c[2] == 384]; MINI = [c for c in CELLS if c[2] == 128]
SURF = {"gunmetal": "hull_dark", "plate": "hull_light", "white": "hull_light", "charcoal": "structure", "rubber": "structure", "steel": "steel", "yellow": "paint_yellow", "brass": "paint_yellow"}
LAMP = {"window": "windows", "lamp": "white", "amber": "amber", "red": "red", "holo": "blue", "engine": "engine", "bridgeglass": "glass", "forcefield": "field"}
SETS = ["hull_dark", "hull_light", "structure", "facade", "steel", "paint_yellow", "lights"]
# levels of detail: smallest part kept (meters across), smallest lit part kept, rounded edges, big faces divided
LODS = [(0, 0, True, True), (7, 3, False, True), (22, 6, False, False), (70, 16, False, False)]
PAGE = (2.4, 2, False, True)      # for the phone page: every gun part, without the rounded edges


def parts_of(m):
    """Which connected piece every face belongs to, and each piece's size."""
    a = np.concatenate([np.full(len(f) - 1, f[0]) for f in m.f]); b = np.concatenate([f[1:] for f in m.f]); n = len(m.v)
    lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), (n, n)), False)[1]; v = np.array(m.v, float); k = lab.max() + 1
    lo, hi = np.full((k, 3), 1e9), np.full((k, 3), -1e9); np.minimum.at(lo, lab, v); np.maximum.at(hi, lab, v); return lab, lab[[f[0] for f in m.f]], hi - lo


def rounded(m, keep, lab, size, amount):
    """Rounds the hard edges of every closed piece, wider on bigger pieces. Returns plain faces again."""
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in m.v]; pl = bm.faces.layers.int.new("part")
    done = set()
    for i, f in enumerate(m.f):
        if not keep[i]: continue
        same = tuple(sorted(tuple(round(c, 1) for c in m.v[k]) for k in f))
        if same in done: continue      # the same face twice would flicker
        done.add(same)
        try: q = bm.faces.new([vs[k] for k in f])
        except ValueError: continue
        q.material_index = m.m[i]; q[pl] = int(lab[i])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if amount:
        s = np.sort(size, 1); ok = {k: float(np.clip(s[k][0] * .05, .22, 2.4)) for k in range(len(s)) if s[k][0] > 2.4 and s[k][2] > amount}
        glow = {IDX[k] for k in LAMP}; open_ = {f[pl] for e in bm.edges if len(e.link_faces) != 2 for f in e.link_faces}; bins = defaultdict(list)
        for e in bm.edges:
            if len(e.link_faces) != 2: continue
            f = e.link_faces[0]; k = f[pl]
            if k in ok and k not in open_ and f.material_index not in glow and e.calc_face_angle(0) > .7: bins[round(ok[k] * 3) / 3 or .25].append(e)
        for w in sorted(bins): bmesh.ops.bevel(bm, geom=[e for e in bins[w] if e.is_valid], offset=w, segments=1, profile=.5, affect="EDGES", clamp_overlap=True, material=-1)
    face_out(bm, pl); bm.verts.index_update(); bm.verts.ensure_lookup_table(); V = np.array([v.co for v in bm.verts]); out = [([v.index for v in f.verts], f.material_index, f[pl], tuple(f.normal)) for f in bm.faces if f.calc_area() > 1e-4]; bm.free(); return V, out


def face_out(bm, pl):
    """The game draws only a face's front. Rays vote on which side of each sheet sees the sky; a face with no clear answer gets two sides."""
    bm.normal_update(); tree = BVHTree.FromBMesh(bm); open_ = {f[pl] for e in bm.edges if len(e.link_faces) != 2 for f in e.link_faces}; R = random.Random(4); turn, both = [], []
    def vote(f, n_rays):
        n, vs = f.normal, [v.co for v in f.verts]; c = f.calc_center_median(); a = b = 0
        for _ in range(n_rays):
            d = Vector([R.gauss(0, 1) for _ in range(3)]).normalized(); t = d.dot(n); q = c.lerp(R.choice(vs), R.uniform(0, .95))
            if abs(t) < .06: continue
            d = d if t > 0 else d - 2 * t * n; m = d - 2 * d.dot(n) * n; a += tree.ray_cast(q + n * .02, d)[0] is None; b += tree.ray_cast(q - n * .02, m)[0] is None
        return a, b
    left = {f for f in bm.faces if f[pl] in open_ or f.calc_area() > 300}; parts = {f[pl] for f in left}; left = {f for f in bm.faces if f[pl] in parts}
    for f0 in [f for f in bm.faces if f in left]:
        if f0 not in left: continue
        left.discard(f0); stack, sheet = [f0], []
        while stack:
            f = stack.pop(); sheet.append(f)
            for e in f.edges:
                if len(e.link_faces) == 2 and e.is_contiguous:
                    for g in e.link_faces:
                        if g in left: left.discard(g); stack.append(g)
        some = sheet if len(sheet) < 60 else R.sample(sheet, 60); v = [vote(f, max(4, 90 // len(some))) for f in some]; a, b = sum(x[0] for x in v), sum(x[1] for x in v)
        flip = b > a; turn += sheet if flip else []; bad = len(some) < len(sheet) or b > 0 and a > 0
        if not bad: continue
        for f in sheet:                               # lips and ledges whose back can be seen as well
            a, b = vote(f, 14 + min(34, int(f.calc_area() / 60)))
            if (a if flip else b) > 0: both.append((f, flip))
    for f in turn: f.normal_flip()
    bm.normal_update(); both = {f for f, _ in both}; sweep = 0; bm.faces.index_update(); bm.faces.ensure_lookup_table(); tree = BVHTree.FromBMesh(bm); P = np.array([f.calc_center_median() for f in bm.faces]); lo, hi = P.min(0), P.max(0)
    for f in bm.faces:       # back every face that can still be seen from behind
        w = f.calc_area()
        if w < 4 or f in both: continue
        n, vs = f.normal, [v.co for v in f.verts]; c = f.calc_center_median()
        for _ in range(8 if w < 60 else 24):
            d = Vector([R.gauss(0, 1) for _ in range(3)]).normalized(); d = d if d.dot(n) < 0 else -d
            if d.dot(n) > -.05: continue
            if tree.ray_cast(c.lerp(R.choice(vs), R.uniform(0, .93)) - n * .02, d)[0] is None: both.add(f); sweep += 1; break
    both = sorted(both, key=lambda f: f.index); warped = [f for f in both if len(f.verts) > 3 and max(abs((v.co - f.calc_center_median()).dot(f.normal)) for v in f.verts) > .05]; bent = set(warped)
    both = [f for f in both if f not in bent] + bmesh.ops.triangulate(bm, faces=warped)["faces"]; bm.normal_update()      # a warped face must fold the same way on both sides
    twins = [([v.co - f.normal * .35 for v in reversed(f.verts)], f.material_index, f[pl]) for f in both]
    for vs, mi, p in twins:
        g = bm.faces.new([bm.verts.new(v) for v in vs]); g.material_index = mi; g[pl] = p + 100000      # its own piece, so it is never welded back on
    bm.normal_update(); print("turned to face out:", len(turn), "backed:", len(both), "of them found by looking:", sweep, "faces:", len(bm.faces))


class Skin:
    """Fits texture panels to faces."""
    def __init__(self, seed, tower=False, divide=True): self.R = random.Random(seed); self.tower, self.divide = tower, divide; self.F, self.U, self.M, self.P, self.lit = [], [], [], [], []; self.coat, self.far = Coat([]), False

    def put(self, pts, uv, mat, part):
        if self.coat.R and (mat in PAINTABLE or self.far and mat == "structure"):
            pts = np.array(pts, float); n = sum(np.cross(pts[i] - pts[0], pts[i + 1] - pts[0]) for i in range(1, len(pts) - 1)); L = np.linalg.norm(n)
            if L > 1e-6:
                for p, u, yes in self.coat.cut(pts, uv, n / L): self.raw(p, u, "paint_yellow" if yes else mat, part)
                return
        self.raw(pts, uv, mat, part)

    def raw(self, pts, uv, mat, part): self.F.append(pts); self.U.append([(u / 2048, 1 - v / 2048) for u, v in uv]); self.M.append(SETS.index(mat)); self.P.append(part)

    def box(self, cell, inset=1.5): x, y, w, h = cell; return x + inset, y + inset, w - 2 * inset, h - 2 * inset

    def face(self, P, n, name, part):
        R = self.R; nf = len(P)
        down = np.array((math.copysign(1, P[:, 0].mean() or 1), 0, 0)) if abs(n[2]) > .93 else np.array((0, 0, -1.0)); down = down - n * down.dot(n); down /= np.linalg.norm(down); right = np.cross(down, n) * 1.0
        lit = LAMP.get(name); surf = "lights" if lit else SURF[name]
        if self.tower and abs(P[:, 0].mean()) < 260 and surf in ("hull_dark", "hull_light") and abs(n[2]) < .3 and np.ptp(P[:, 2]) > 6: surf = "facade"
        if nf == 4:
            e = np.roll(P, -1, 0) - P; r = max(range(4), key=lambda k: float((e[(k + 1) % 4] - e[(k + 3) % 4]).dot(down))); Q = np.roll(P, -r, 0)    # Q: top right, top left, bottom left, bottom right
            w = (np.linalg.norm(Q[1] - Q[0]) + np.linalg.norm(Q[2] - Q[3])) / 2; h = (np.linalg.norm(Q[3] - Q[0]) + np.linalg.norm(Q[2] - Q[1])) / 2
        else: Q = P; w, h = np.ptp(P @ right), np.ptp(P @ down)
        if w < 1e-3 or h < 1e-3: return self.put(P, [(8, 1990)] * nf, "hull_dark", part)
        flat = lambda k, ox=0, oy=0: [(float(p.dot(right)) * k + ox, float(p.dot(down)) * k + oy) for p in P]
        if lit:
            c = LIGHTS[lit]
            if part < 100000: self.lit.append((np.array(P), n, name, part))
            if lit == "windows":
                i, j = R.randrange(16), R.randrange(16); a = min(w, h) / max(w, h); c = (i * 128, 1024 + j * 64, 128 if max(w, h) > 1.8 * min(w, h) else 64, 64)
                if h > w and nf == 4: Q = np.roll(Q, -1, 0)
            if lit == "glass" and w < 14: c = (1024 + R.randrange(8) * 128, 0, 128, 512)
            if lit == "engine" and nf == 4: c = LIGHTS["blue"]
            x, y, cw, ch = self.box(c)
            if nf == 4: return self.put(Q, [(x + cw, y), (x, y), (x, y + ch), (x + cw, y + ch)], surf, part)
            a, b = P @ right, P @ down; k = min(cw / np.ptp(a), ch / np.ptp(b)); return self.put(P, [(x + cw / 2 + (s - (a.max() + a.min()) / 2) * k, y + ch / 2 + (t - (b.max() + b.min()) / 2) * k) for s, t in zip(a, b)], surf, part)
        if surf == "structure": return self.put(P, flat(2048 / 150), surf, part)
        if surf == "facade": return self.put(P, flat(25.6, part * 317 % 2048, part * 128 % 2048), surf, part)
        if surf == "steel" and nf == 4:     # barrel lengths run along x; slots stay whole on every facet
            L, W, q = (w, h, 0) if w >= h * .8 else (h, w, 1); T = np.roll(Q, -q, 0); axis = (T[1] - T[0]) / np.linalg.norm(T[1] - T[0]); off = part * 331 % 2048; span = 64 * max(1, round(W * 34 / 64)); u = [float(p.dot(axis)) * 34 + off for p in T]; v = R.randrange(32) * 64; return self.put(T, [(u[0], v), (u[1], v), (u[2], v + span), (u[3], v + span)], surf, part)
        if surf == "steel": return self.put(P, flat(34, part * 331 % 2048, part * 173 % 2048), surf, part)
        # painted armor
        lo, hi = min(w, h), max(w, h)
        if nf == 4 and (lo < 2.7 or (lo < 7 and hi > 2.4 * lo)):      # rims show worn metal; other narrow faces plain paint
            T = np.roll(Q, -1, 0) if h > w else Q; u0 = R.uniform(0, 900); L = min(hi * 11, 1100); y0, y1 = (1921, 1958) if lo < 2.7 else (1966, 2046); return self.put(T, [(u0 + L, y0), (u0, y0), (u0, y1), (u0 + L, y1)], surf, part)
        if nf != 4:
            c = R.choice(MINI if hi < 17 else MID if hi < 40 else BIG); x, y, cw, ch = self.box(c); a, b = P @ right, P @ down; k = min(cw / w, ch / h); return self.put(P, [(x + cw / 2 + (s - (a.max() + a.min()) / 2) * k, y + ch / 2 + (t - (b.max() + b.min()) / 2) * k) for s, t in zip(a, b)], surf, part)
        nu, nv = 1, 1
        if self.divide:
            nu, nv = (max(1, round(s / 66)) if s > 92 else 1 for s in (w, h)); pw, ph = w / nu, h / nv
            if pw > 2.5 * ph: nu = min(40, nu * max(1, round(pw / ph / 1.5)))
            elif ph > 2.5 * pw: nv = min(40, nv * max(1, round(ph / pw / 1.5)))
        at = lambda s, t: (Q[0] * (1 - s) + Q[1] * s) * (1 - t) + (Q[3] * (1 - s) + Q[2] * s) * t
        for i in range(nu):
            for j in range(nv):
                q = [at(i / nu, j / nv), at((i + 1) / nu, j / nv), at((i + 1) / nu, (j + 1) / nv), at(i / nu, (j + 1) / nv)]; pw, ph = w / nu, h / nv; asp = pw / ph; big = max(pw, ph)
                if .62 < asp < 1.55: c = R.choice(MINI if big < 17 else MID if big < 34 else [k for k in BIG if k[2] == 512])
                elif big < 14: c = R.choice(MINI)
                else: c = R.choice([k for k in BIG if k[2] == 1024]); q = q[1:] + q[:1] if asp < 1 else q
                x, y, cw, ch = self.box(c); uv = [(x + cw, y), (x, y), (x, y + ch), (x + cw, y + ch)]
                if abs(n[2]) > .8 and R.random() < .5: uv = uv[2:] + uv[:2]
                self.put(np.array(q), uv, surf, part)

    def mesh(self, name, weld=1e-3):
        ids, V, F = {}, [], []
        for f, p in zip(self.F, self.P):
            g = []
            for c in f:
                k = (p, *(round(float(t) / weld / 5) for t in c))
                if k not in ids: ids[k] = len(V); V.append(tuple(map(float, c)))
                g.append(ids[k])
            F.append(g)
        ok = [i for i, f in enumerate(F) if len(set(f)) == len(f)]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], [F[i] for i in ok])
        used = sorted({self.M[i] for i in ok}); [me.materials.append(surface(SETS[u])) for u in used]; me.polygons.foreach_set("material_index", [used.index(self.M[i]) for i in ok])
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array([c for i in ok for c in self.U[i]], np.float32).ravel()); me.polygons.foreach_set("use_smooth", [True] * len(ok)); me.update(); me.set_sharp_from_angle(angle=math.radians(47))
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); md = ob.modifiers.new("w", "WEIGHTED_NORMAL"); md.keep_sharp = True; md.weight = 60; t = ob.modifiers.new("t", "TRIANGULATE"); t.keep_custom_normals = True
        done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); ob.modifiers.clear(); ob.data = done; done.name = name; bpy.data.meshes.remove(me); return ob


TEX = None


def surface(name):
    """A material by name; with TEX set it also shows the textures, for pictures."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    if not TEX: return m
    m.use_nodes = True; m.cycles.emission_sampling = "NONE"; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); link = nt.links.new
    def tex(kind, data):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f"{TEX}/{name}_{kind}.png", check_existing=True); t.image.colorspace_settings.name = "Non-Color" if data else "sRGB"; return t.outputs[0]
    a = tex("albedo", False); link(a, b.inputs["Base Color"]); s = nt.nodes.new("ShaderNodeSeparateColor"); link(tex("mra", True), s.inputs[0]); link(s.outputs[0], b.inputs["Metallic"]); link(s.outputs[1], b.inputs["Roughness"]); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = 1.0; link(tex("normal", True), nm.inputs[1]); link(nm.outputs[0], b.inputs["Normal"])
    if os.environ.get("BACK"): g, e, mx = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "Emission", "MixShader")); e.inputs[0].default_value = (1, 0, 1, 1); e.inputs[1].default_value = 3; link(g.outputs["Backfacing"], mx.inputs[0]); link(b.outputs[0], mx.inputs[1]); link(e.outputs[0], mx.inputs[2]); link(mx.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    if name == "lights": link(a, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 3.2
    return m


# ---- the ship, in units --------------------------------------------------------------------------------------------------
def stern(m):
    y = X.Y0
    for x, z, r in ((0, 20, 88), (-215, 0, 74), (215, 0, 74)): hero.engine(m, x, y - 4, z, r)
    for x, z in ((-108, -82), (108, -82), (-345, -2), (345, -2), (-108, 98), (108, 98)): hero.engine(m, x, y - 6, z, 27, False)
    for sg in (-1, 1): m.box((sg * 470, y + 60, -34), (90, 170, 74), "gunmetal", ch=8); m.box((sg * 470, y + 60, 38), (60, 130, 16), "plate", ch=4); [m.box((sg * 470 - 30 + k * 15, y - 27, -20), (8, 6, 44), "charcoal") for k in range(5)]
    for x, z in ((-300, 60), (300, 60), (-300, -62), (300, -62), (-150, 6), (150, 6)): m.cyl((x, y + 4, z), (x, y - 14, z), 12, 11, "charcoal", 14)


def clip(poly, lo, hi, axis):
    """Cuts a flat outline to a band along one axis."""
    for lim, sg in ((lo, 1), (hi, -1)):
        out = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            da, db = (a[axis] - lim) * sg, (b[axis] - lim) * sg
            if da >= 0: out.append(a)
            if da * db < 0: t = da / (da - db); out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        poly = out
        if len(poly) < 3: return []
    return poly


def clad(m, P, out, R, size=(40, 30), bare=.1, lit=0):
    """Lays separate armor plates over a flat face, with gaps, small hatches and, if asked, lit ports."""
    P = np.array(P, float); n = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1)); n /= np.linalg.norm(n); n = n if n.dot(out) > 0 else -n
    d = np.array((0, 0, -1.0)) if abs(n[2]) < .8 else np.array((0, -1.0, 0)); d -= n * d.dot(n); d /= np.linalg.norm(d); r = np.cross(d, n); o = P.mean(0); F = [((p - o).dot(r), (p - o).dot(d)) for p in P]; at = lambda q, h: tuple(o + r * q[0] + d * q[1] + n * h)
    y0, y1 = min(q[1] for q in F), max(q[1] for q in F); rows = max(1, round((y1 - y0) / size[1])); h = (y1 - y0) / rows
    for i in range(rows):
        row = clip(F, y0 + i * h + 1, y0 + (i + 1) * h - 1, 1)
        if not row: continue
        x, x1 = min(q[0] for q in row), max(q[0] for q in row)
        while x < x1 - 1:
            w = min(size[0] * R.choice([.6, .9, 1.2, 1.7]), x1 - x); w = x1 - x if x1 - x - w < size[0] * .4 else w; c = clip(row, x + 1, x + w - 1, 0); x += w; ext = [np.ptp([q[k] for q in c]) if c else 0 for k in (0, 1)]
            if min(ext) < 5: continue
            mx, my = sum(q[0] for q in c) / len(c), sum(q[1] for q in c) / len(c); up = R.choice([3, 4, 5, 7]); k = 1 - 3 / min(ext); box = lambda u, v, a, b, z, mat: m.poly([at((u + sx * a, v + sy * b), t) for t in (up - 1, up + z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0)], mat)
            if R.random() < bare: up = 0
            else: j = len(c); top = [(mx + (q[0] - mx) * k, my + (q[1] - my) * k) for q in c]; m.poly([at(q, -.5) for q in c] + [at(q, up) for q in top], [tuple(range(j, 2 * j))] + [(a, (a + 1) % j, j + (a + 1) % j, j + a) for a in range(j)], "plate" if R.random() < .17 else "gunmetal", jitter=.1)
            if min(ext) > 16:
                for _ in range(R.randint(0, 3)): box(mx + R.uniform(-.27, .27) * ext[0], my + R.uniform(-.27, .27) * ext[1], R.uniform(1.5, 5), R.uniform(1.5, 4), R.uniform(1.5, 4), R.choice(["gunmetal", "charcoal", "steel", "plate"]))
                if R.random() < lit: [box(mx + (q - 1.5) * 6, my + .33 * ext[1], 1.9, .9, .5, "window") for q in range(4)]


def armor_front(m, first):
    """Armor over the prong tips and the walls between the prongs, which the mockup left bare. `first`: where the beams' faces begin."""
    R = random.Random(31); tip = Mesh(1); tip.v, tip.f, tip.m = m.v, m.f[first:], m.m[first:]; lab, part, size = parts_of(tip); V = np.array(m.v); mid = {k: V[np.unique(np.concatenate([f for f, p in zip(tip.f, part) if p == k]))].mean(0) for k in set(part)}; jobs = []
    for f, mat, p in zip(tip.f, tip.m, part):
        P = V[f]; a = np.linalg.norm(sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1))) / 2
        n = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1)) / a / 2; c = P.mean(0); n = n if n.dot(c - mid[p]) > 0 else -n
        if NAMES[mat] == "charcoal" and a > 2200 and (c[1] > 1450 or n[0] * c[0] < -abs(c[0]) * .35): jobs.append((P, P.mean(0) - mid[p], (44, 34), .4))
    for sg in (-1, 1):
        ys = np.arange(X.CHANNEL + 6, X.Y1 - 4, 92.0)
        for a, b in zip(ys, ys[1:]): jobs.append(([(sg * X.half(y) * 152 / 395, y, z) for y, z in ((a, -18), (b, -18), (b, X.deck(X.half(b) * 152 / 395, b) - 3), (a, X.deck(X.half(a) * 152 / 395, a) - 3))], (-sg, 0, 0), (40, 24), .55))
    for P, o, sz, l in jobs: clad(m, P, np.array(o, float), R, sz, .1, l)
    print("clad", len(jobs), "faces")


def units():
    for r in (X.R, sys.modules["superdestroyer"].R): r.seed(7)
    X.turret, X.casemate = hero.turret, hero.casemate; X.survey(); m = X.hull(); X.flanks(m); X.plates(m); k = len(m.f); X.beams(m, True); armor_front(m, k); X.spine(m, True)
    below = Mesh(21); X.city(below); X.keep(below); below = X.flip(below)
    g = Mesh(9); X.guns(g); X.bow_mount(g)
    s = Mesh(10); X.topside(s); stern(s); hero.gear(s, X); X.underside(s)
    rim = Mesh(12)
    for y in (-1180, -760):
        for sg in (-1, 1): hero.dock_rim(rim, sg * 270, y, X.belly(270, y) - 34, 170, 260)
    s.add(rim); b = X.bow_gun(); b.v = [tuple(c - p for c, p in zip(v, X.PIVOT)) for v in b.v]; b.paint = [r.moved(np.eye(3), [-c for c in X.PIVOT]) for r in b.paint]
    return {"hull": m, "citadel": below, "guns": g, "systems": s, "bow_gun": b}


KIND = {"window": 0, "lamp": 1, "amber": 2, "red": 3, "holo": 4, "engine": 4, "bridgeglass": 8, "forcefield": 9}
ENGINES = [(x, X.Y0 - 4, z, r) for x, z, r in ((0, 20, 88), (-215, 0, 74), (215, 0, 74))] + [(x, X.Y0 - 6, z, 27) for x, z in ((-108, -82), (108, -82), (-345, -2), (345, -2), (-108, 98), (108, 98))]


def glow_mesh(sk, engines):
    """What glows, as its own see-through mesh for glow/glow.hlsl: [(points, uvs)]. The whole part of u is the kind of light."""
    out, R = [], random.Random(3); lift = lambda P, n: np.array(P) + n * .25
    for P, n, name, part in sk.lit:
        if engines and name == "engine" and P[:, 1].mean() < X.Y0: continue         # the throats get a glow of their own below
        k = KIND[name]; v = R.random() if name == "window" else .5; P = lift(P, np.array(n)); out.append((P, [(k + .5, v)] * len(P)))
    for x, y, z, r in engines:
        N = 40 if r > 40 else 24; at = lambda a, rr, yy: (x + rr * math.cos(a), y - yy, z + rr * math.sin(a)); ang = [2 * math.pi * i / N for i in range(N + 1)]
        def skin(kind, prof):       # a surface of revolution; prof: (radius, distance behind the ship, v)
            for (r0, d0, v0), (r1, d1, v1) in zip(prof, prof[1:]):
                for i in range(N): u0, u1 = kind + .01 + .97 * i / N, kind + .01 + .97 * (i + 1) / N; out.append((np.array([at(ang[i], r0, d0), at(ang[i + 1], r0, d0), at(ang[i + 1], r1, d1), at(ang[i], r1, d1)]), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]))
        for q0, q1 in ((.02, .3), (.3, .6), (.6, .86)):       # throat: here u is the distance from the middle
            for i in range(N): out.append((np.array([at(ang[i], r * q0, r * .262), at(ang[i + 1], r * q0, r * .262), at(ang[i + 1], r * q1, r * .262), at(ang[i], r * q1, r * .262)]), [(5 + q0, .5), (5 + q0, .5), (5 + q1, .5), (5 + q1, .5)]))
        skin(6, [(r * .85, r * .27, 0), (r * .85, r * .6, .4), (r * .885, r * 1.1, 1)])
        for wide, far in ((.86, 1.42), (.62, 1.34), (.36, 1.26)):        # the exhaust: a short cushion that ends just outside the ring (the mouth is at 1.12)
            skin(7, [(r * wide * (1 - .85 * t ** 2.6), r * (.86 + (far - .86) * t), t) for t in (0, .12, .25, .38, .5, .62, .74, .84, .92, 1)])
    return out


def write_obj(path, faces):
    """Welds and writes the glow mesh in Blender's axes (Z up)."""
    vi, ti, V, T, F = {}, {}, [], [], []
    for P, uv in faces:
        f = []
        for p, t in zip(P, uv):
            a, b = tuple(round(float(c), 3) for c in p), tuple(round(float(c), 4) for c in t)
            if a not in vi: vi[a] = len(V) + 1; V.append(a)
            if b not in ti: ti[b] = len(T) + 1; T.append(b)
            f.append((vi[a], ti[b]))
        F.append(f)
    open(path, "w").write("".join("v %g %g %g\n" % v for v in V) + "".join("vt %g %g\n" % t for t in T) + "".join("f " + " ".join("%d/%d" % c for c in f) + "\n" for f in F)); print("GLOW", os.path.basename(path), len(V), "vertices", len(F), "faces")


def build(name, m, lod):
    small, lit, bevel, divide = PAGE if lod == 9 else LODS[lod]; vl, part, size = parts_of(m); diag = np.linalg.norm(size, axis=1); glow = np.isin(m.m, [IDX[k] for k in LAMP]); keep = np.where(glow, diag[part] >= lit, diag[part] >= small)
    V, F = rounded(m, keep, part, size, {"citadel": 22, "guns": 13, "systems": 11}.get(name, 5) if bevel else 0); sk = Skin(len(name) * 7, name == "citadel", divide); sk.coat, sk.far = Coat(m.paint), lod in (2, 3)
    area = lambda P: np.linalg.norm(sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1))) / 2
    win = IDX["window"]; most = {}
    for f, mat, p, n in F:
        if mat == win: most[p] = max(most.get(p, 0), area(V[f]))
    for f, mat, p, n in F: sk.face(V[f], np.array(n), "charcoal" if mat == win and area(V[f]) < .6 * most[p] else NAMES[mat], p)      # only the front of a port is lit
    if lod == 0: GLOWS[name] = glow_mesh(sk, ENGINES if name == "systems" else [])
    return sk.mesh("body" + (f"_lod{lod}" if lod else ""))


GLOWS = {}


def plumes():
    """The exhaust for pictures, with the same falloff as the game shader's."""
    fs = [(P, uv) for P, uv in GLOWS["systems"] if 6 <= uv[0][0] < 8]; me = bpy.data.meshes.new("exhaust"); me.from_pydata([tuple(p) for P, _ in fs for p in P], [], [tuple(range(4 * i, 4 * i + 4)) for i in range(len(fs))])
    uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array([c for _, t in fs for c in t], np.float32).ravel()); me.polygons.foreach_set("use_smooth", [True] * len(fs)); me.validate()
    import bmesh as bmm; bm = bmm.new(); bm.from_mesh(me); bmm.ops.remove_doubles(bm, verts=bm.verts, dist=.01); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new("exhaust"); m.use_nodes = True; m.cycles.emission_sampling = "NONE"; nt = m.node_tree; nt.nodes.clear(); N = lambda k, **kw: nt.nodes.new("ShaderNode" + k); link = nt.links.new
    def math_(op, a, b): n = N("Math"); n.operation = op; [link(q, n.inputs[i]) if not isinstance(q, (int, float)) else setattr(n.inputs[i], "default_value", q) for i, q in enumerate((a, b))]; return n.outputs[0]
    t = N("TexCoord"); sep = N("SeparateXYZ"); link(t.outputs["UV"], sep.inputs[0]); v = sep.outputs[1]; lw = N("LayerWeight"); lw.inputs[0].default_value = .5; face = math_("SUBTRACT", 1, lw.outputs["Facing"]); bell = math_("LESS_THAN", sep.outputs[0], 7)
    ramp = N("ValToRGB"); ramp.color_ramp.elements[0].color = (.45, .99, 1.5, 1); ramp.color_ramp.elements[1].color = (.06, .36, 1.5, 1); ramp.color_ramp.elements[1].position = .67; link(v, ramp.inputs[0])
    fade = math_("POWER", math_("MAXIMUM", math_("SUBTRACT", 1, v), 0), 1.1); s = math_("MULTIPLY", math_("MULTIPLY", fade, math_("MINIMUM", math_("MULTIPLY", v, 5), 1)), math_("POWER", face, 1.7))
    s = math_("ADD", math_("MULTIPLY", s, math_("SUBTRACT", 1, bell)), math_("MULTIPLY", bell, math_("MULTIPLY", math_("POWER", math_("MAXIMUM", math_("SUBTRACT", 1, v), 0), 1.5), 1.6)))
    em, tr, add, o = N("Emission"), N("BsdfTransparent"), N("AddShader"), N("OutputMaterial"); link(ramp.outputs[0], em.inputs[0]); link(s, em.inputs[1]); link(em.outputs[0], add.inputs[0]); link(tr.outputs[0], add.inputs[1]); link(add.outputs[0], o.inputs[0]); me.materials.append(m); ob = bpy.data.objects.new("exhaust", me); bpy.context.scene.collection.objects.link(ob); ob.visible_shadow = False
    bpy.context.scene.cycles.transparent_max_bounces = 24

SHOTS = {"deck_front": ((-520, -700, -640), (0, -1270, -330), 30), "deck_aft": ((560, -1900, -560), (0, -1290, -330), 32), "deck_keel": ((260, -1020, -900), (0, -1265, -400), 34), "bridge_view": ((0, -1076, -398), (0, 0, -450), 20), "bridge_up": ((0, -1076, -398), (0, -300, -70), 20), "deck_side": ((3400, -900, -330), (0, -900, -200), 70), "thrust": ((-620, -3150, 330), (10, -1900, -20), 34), "tip": ((620, 2050, 190), (235, 1640, 20), 40), "prong": ((-60, 2150, -120), (190, 1500, -40), 42), "hero": ((1950, 3300, 1150), (90, 640, -60), 46), "bow": ((560, 2500, 330), (120, 1250, 10), 30), "turret": ((560, -300, 330), (240, -480, 185), 34), "hull": ((930, 420, 330), (330, 120, 60), 34), "stern": ((-1000, -2750, 420), (-60, -1500, -60), 40), "bridge": ((520, -640, -560), (20, -1300, -360), 32),
         "orbital": ((900, 1950, -420), (330, 1290, -160), 40), "aft": ((0, -2900, -430), (0, -1350, -260), 38), "side": ((4600, 260, 420), (0, 0, -60), 44), "wells": ((330, 160, -560), (0, -420, -200), 26), "deckview": ((130, -1500, 330), (60, -700, 170), 26)}
if __name__ == "__main__":
    out, what = ARGS[0], ARGS[1]; t0 = time.time(); reset(); os.makedirs(out, exist_ok=True)
    if what == "glow":
        U = units()
        for k in U: build(k, U[k], 0); write_obj(f"{out}/glow_{k}.obj", GLOWS[k])
        sys.exit()
    if what == "page":      # guns and equipment in the page's own level of detail
        U = units()
        for k in ("guns", "systems"):
            o = build(k, U[k], 9); o.name = "body_page"; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); print("PAGE", k, len(o.data.polygons)); bpy.ops.export_scene.gltf(filepath=f"{out}/page_{k}.glb", export_format="GLB", use_selection=True, export_yup=True, export_vertex_color="NONE", export_materials="EXPORT", export_image_format="NONE"); bpy.data.objects.remove(o)
        sys.exit()
    if what == "glb":
        U = units()
        for k in ARGS[2:] or U:
            obs = []
            for l in range(len(LODS)):
                o = build(k, U[k], l); o.name = "body" + (f"_lod{l}" if l else ""); obs.append(o); print("UNIT", k, "lod", l, len(o.data.polygons), "triangles", round(time.time() - t0), "s", flush=True)
            bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs]
            bpy.ops.export_scene.gltf(filepath=f"{out}/flagship_{k}.glb", export_format="GLB", use_selection=True, export_yup=True, export_vertex_color="NONE", export_tangents=False, export_materials="EXPORT", export_image_format="NONE"); [bpy.data.objects.remove(o) for o in obs]
        for k in ARGS[2:] or U: write_obj(f"{out}/glow_{k}.obj", GLOWS[k])
    else:
        TEX = f"{HERE}/tex/{ARGS[5] if len(ARGS) > 5 else '2k'}"; U = units(); lod = int(ARGS[6]) if len(ARGS) > 6 else 0; q, smp = float(ARGS[3]), int(ARGS[4])
        for k, m in U.items(): o = build(k, m, lod); o.name = k; o.location = X.PIVOT if k == "bow_gun" else (0, 0, 0); print("UNIT", k, len(o.data.polygons), round(time.time() - t0), "s", flush=True)
        X.space(); plumes()
        for o in bpy.data.objects:
            if o.type == "MESH" and max(o.dimensions) > 5000: o.visible_shadow = False
        light("SUN", (0, 0, 0), 2.2, (.62, .78, 1), .9, target=(-.25, -.2, 1))
        for k in ARGS[2].split(","): c, t, l = SHOTS[k]; render(f"{out}/{k}.png", c, t, l, (int(1600 * q), int(1000 * q)), smp); print("SHOT", k, round(time.time() - t0), "s", flush=True)
