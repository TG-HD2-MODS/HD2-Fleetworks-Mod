"""Finishes the rooms: rounded edges, fitted textures, a glowing mesh for lamps, screens, glass and holograms.
usage: make.py glb <out> [room ...] | make.py shot <out> <names> <scale> <samples> [2k|hd]"""
import json, math, os, random, sys, time
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); sys.path[:0] = [HERE, UP, os.path.join(UP, "final")]
ARGS = sys.argv[1:]; sys.argv = ["x"]
import bpy, bmesh, numpy as np
from kit import Mesh, NAMES, IDX, reset, render, light
import decks as D, fit
from roomtex import ART, SOFT, GEAR
from textures import cells, STRIP, LIGHTS
from finish import parts_of
import finish as FI

CELLS = cells(); BIG = [c for c in CELLS if c[2] == 512]; WIDE = [c for c in CELLS if c[2] == 1024]; MID = [c for c in CELLS if c[2] == 384]; MINI = [c for c in CELLS if c[2] == 128]
SETS = ["wall_dark", "wall_light", "wall_yellow", "machinery", "steel", "deck", "deck_yellow", "deck_white", "soft", "gear", "art", "lights"]
FI.SETS = SETS
PANEL = {"gunmetal": "wall_dark", "plate": "wall_light", "yellow": "wall_yellow"}; LAMP = {"window": "white", "lamp": "white", "amber": "amber", "holo": "blue"}
# what glows, as kinds the shader knows; the see-through ones have no body in the room model
GLOW = {"window": 0, "lamp": 1, "amber": 2, "holo": 4, "g_white": 1, "g_amber": 2, "g_red": 3, "g_holo": 4, "g_scr": 5, "g_glass": 6, "g_field": 7, "g_plasma": 8, "g_floor": 9, "g_green": 10, "g_dim": 11}
FLAT = {IDX[n] for n in [*ART, "floor", "deck_yellow", "deck_white"]}


def rounded(m, lab, size, big=False):
    """Bevels every closed piece that is big enough for it to show. Returns points and faces: (corners, surface, piece, normal)."""
    skip = {IDX[n] for n in GLOW}; bm = bmesh.new(); vs = [bm.verts.new(p) for p in m.v]; pl = bm.faces.layers.int.new("part"); done = set(); n_ = 0
    own = getattr(m, "uvq", {})
    for i, f in enumerate(m.f):
        if i in own or m.m[i] in skip or (m.m[i] in FLAT and size[lab[i]].min() < 1e-3): continue      # flat pictures and floors stay as they are
        key = tuple(sorted(tuple(round(c, 4) for c in m.v[k]) for k in f))
        if key in done: continue
        done.add(key)
        try: q = bm.faces.new([vs[k] for k in f])
        except ValueError: continue
        q.material_index = m.m[i]; q[pl] = int(lab[i])
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    open_ = {f[pl] for e in bm.edges if len(e.link_faces) != 2 for f in e.link_faces}; closed = [f for f in bm.faces if f[pl] not in open_]; bmesh.ops.recalc_face_normals(bm, faces=closed); bm.normal_update(); s = np.sort(size, 1); soft = {IDX["padding"], IDX["leather"], IDX["linen"], IDX["cloth"], IDX["canvas"]}; bins = defaultdict(list)
    for e in bm.edges:
        if len(e.link_faces) != 2: continue
        f = e.link_faces[0]; k = f[pl]; pad = f.material_index in soft
        if k in open_ or s[k][0] < (.05 if pad else .24 if big else .13) or s[k][2] < (1.0 if big else .5) or e.calc_face_angle(0) < .7: continue
        bins[round(min(.075, s[k][0] * .3), 2) + 1 if pad else round(float(np.clip(s[k][0] * .07, .008, .035)) * 125) / 125].append(e)
    for w in sorted(bins): bmesh.ops.bevel(bm, geom=[e for e in bins[w] if e.is_valid], offset=w % 1, segments=1, profile=.5, affect="EDGES", clamp_overlap=True, material=-1)
    bm.normal_update(); bm.verts.index_update(); V = np.array([v.co for v in bm.verts]); out = []
    for f in bm.faces:
        if f.calc_area() < 2e-6: continue
        out.append(([v.index for v in f.verts], f.material_index, f[pl], tuple(f.normal)))
    bm.free(); return V, out


class RoomSkin(FI.Skin):
    def __init__(self, seed): super().__init__(seed); self.step = 2.0
    def raw(self, pts, uv, mat, part): self.F.append(pts); self.U.append([(u / 2048, 1 - v / 2048) for u, v in uv]); self.M.append(SETS.index(mat)); self.P.append(part)

    def face(self, P, n, name, part, uvq=None):
        R = self.R; nf = len(P)
        if uvq is not None: return self.put(P, uvq, "art", part)
        if name in ART: x, y, w, h = self.box(ART[name], 2); assert nf == 4, name; return self.put(P, [(x + w, y), (x, y), (x, y + h), (x + w, y + h)], "art", part)
        if name in ("floor", "deck_yellow", "deck_white"):
            s = {"floor": "deck"}.get(name, name)
            if abs(n[2]) > .7: return self.put(P, [(float(p[0]) * 512, float(p[1]) * -512) for p in P], s, part)
            if name == "floor": name = "gunmetal"
            else: a = 0 if abs(n[1]) > abs(n[0]) else 1; return self.put(P, [(float(p[a]) * 512, float(p[2]) * -512) for p in P], s, part)
        k = int(np.argmax(np.abs(n))); down = np.array((0, 0, -1.0)) if abs(n[2]) < .93 else np.array((0, -1.0, 0)); down = down - n * down.dot(n); down /= np.linalg.norm(down); right = np.cross(down, n)
        if nf == 4: e = np.roll(P, -1, 0) - P; r = max(range(4), key=lambda k: float((e[(k + 1) % 4] - e[(k + 3) % 4]).dot(down))); Q = np.roll(P, -r, 0); w = (np.linalg.norm(Q[1] - Q[0]) + np.linalg.norm(Q[2] - Q[3])) / 2; h = (np.linalg.norm(Q[3] - Q[0]) + np.linalg.norm(Q[2] - Q[1])) / 2
        else: Q = P; w, h = np.ptp(P @ right), np.ptp(P @ down)
        lo, hi = min(w, h), max(w, h); surf = None
        if hi < 1e-5: return
        def fill(c, inset=3, turn=False):       # the whole cell on the face
            x, y, cw, ch = self.box(c, inset); q = np.roll(Q, -1, 0) if turn and nf == 4 else Q
            if nf == 4: return self.put(q, [(x + cw, y), (x, y), (x, y + ch), (x + cw, y + ch)], surf, part)
            a, b = P @ right, P @ down; k = min(cw / max(w, 1e-6), ch / max(h, 1e-6)); return self.put(P, [(x + cw / 2 + (s - (a.max() + a.min()) / 2) * k, y + ch / 2 + (t - (b.max() + b.min()) / 2) * k) for s, t in zip(a, b)], surf, part)
        def crop(c, k):                         # a piece of the cell, at k pixels a meter
            x, y, cw, ch = self.box(c, 8); a, b = (P @ right), (P @ down); a, b = a - a.min(), b - b.min(); q = min(k, cw / max(np.ptp(a), 1e-6), ch / max(np.ptp(b), 1e-6)); ox, oy = R.uniform(0, max(0, cw - np.ptp(a) * q)), R.uniform(0, max(0, ch - np.ptp(b) * q)); return self.put(P, [(x + ox + s * q, y + oy + t * q) for s, t in zip(a, b)], surf, part)
        def tiled(c, size, how):                # split into squares of about `size` meters, each with its own piece
            if nf != 4 or hi < size * 1.35: return how(c() if callable(c) else c)
            nu, nv = max(1, round(w / size)), max(1, round(h / size)); at = lambda s, t: (Q[0] * (1 - s) + Q[1] * s) * (1 - t) + (Q[3] * (1 - s) + Q[2] * s) * t
            for i in range(nu):
                for j in range(nv): x, y, cw, ch = self.box(c() if callable(c) else c, 3); self.put(np.array([at(i / nu, j / nv), at((i + 1) / nu, j / nv), at((i + 1) / nu, (j + 1) / nv), at(i / nu, (j + 1) / nv)]), [(x + cw, y), (x, y), (x, y + ch), (x + cw, y + ch)], surf, part)
        if name in LAMP: surf = "lights"; return fill(LIGHTS[LAMP[name]], 20)
        if name == "steel":
            surf = "steel"
            if nf == 4: L, W, q = (w, h, 0) if w >= h * .8 else (h, w, 1); T = np.roll(Q, -q, 0); ax = (T[1] - T[0]) / max(1e-6, np.linalg.norm(T[1] - T[0])); off = part * 331 % 2048; span = 64 * max(1, round(W * 300 / 64)); u = [float(p.dot(ax)) * 300 + off for p in T]; v = R.randrange(32) * 64; return self.put(T, [(u[0], v), (u[1], v), (u[2], v + span), (u[3], v + span)], surf, part)
            return self.put(P, [(float(p.dot(right)) * 300 + part * 331 % 2048, float(p.dot(down)) * 300) for p in P], surf, part)
        if name == "charcoal":
            if lo > .3: surf = "machinery"; return self.put(P, [(float(p.dot(right)) * 460, float(p.dot(down)) * 460) for p in P], surf, part)
            name = "black"
        if name in SOFT or name == "padding":
            surf = "soft"
            if name == "carpet": x, y, cw, ch = SOFT["carpet"]; return tiled((x, y, 512, 512), 1.6, lambda c: crop(c, 330))
            if name == "padding": return fill(SOFT[f"padding{part % 4}"], 2) if lo > .25 else crop(SOFT["padding2"], 300)
            return tiled(SOFT[name], 1.3, lambda c: crop(c, 420))
        if name in GEAR:
            surf = "gear"; c = GEAR[name]
            if name in ("olive", "white"): return (tiled(lambda: R.choice(c if .5 < w / max(h, 1e-6) < 2 else c[3:]), 1.7, fill) if lo > .3 else crop(c[3], 330))
            return tiled(lambda: R.choice(c), .8, fill) if lo > .16 and .4 < w / max(h, 1e-6) < 2.5 else crop(c[(part % 4) * 2 + 1], 300)
        surf = PANEL[name]
        # painted metal: thin faces show the worn edge or plain paint, the rest gets whole panels
        if nf == 4 and (lo < .06 or (lo < .30 and hi > 2.2 * lo)):
            T = np.roll(Q, -1, 0) if h > w else Q; u0 = R.uniform(0, 1200); L = min(hi * 260, 840); y0, y1 = (1922, 1957) if lo < .06 else (1968, 2044); return self.put(T, [(u0 + L, y0), (u0, y0), (u0, y1), (u0 + L, y1)], surf, part)
        if nf != 4: return crop(R.choice(MINI) if hi < .5 else R.choice(MID if hi < 1.3 else BIG), 260)
        nu, nv = (max(1, round(s / self.step)) if s > 1.45 * self.step else 1 for s in (w, h)); pw, ph = w / nu, h / nv
        if pw > 2.6 * ph: nu = min(60, nu * max(1, round(pw / ph / 1.7)))
        elif ph > 2.6 * pw: nv = min(60, nv * max(1, round(ph / pw / 1.7)))
        at = lambda s, t: (Q[0] * (1 - s) + Q[1] * s) * (1 - t) + (Q[3] * (1 - s) + Q[2] * s) * t; pw, ph = w / nu, h / nv; asp = pw / ph; big = max(pw, ph)
        for i in range(nu):
            for j in range(nv):
                q = [at(i / nu, j / nv), at((i + 1) / nu, j / nv), at((i + 1) / nu, (j + 1) / nv), at(i / nu, (j + 1) / nv)]
                if .6 < asp < 1.6: c = R.choice(MINI if big < .55 else MID if big < 1.2 else BIG)
                elif big < .9: c = R.choice(MINI)
                else: c = R.choice(WIDE); q = q[1:] + q[:1] if asp < 1 else q
                x, y, cw, ch = self.box(c); self.put(np.array(q), [(x + cw, y), (x, y), (x, y + ch), (x + cw, y + ch)], surf, part)


def finish(name, m):
    """(object, glowing faces)"""
    lab, part, size = parts_of(m); V, F = rounded(m, part, size, name in D.BIG_ROOMS); sk = RoomSkin(len(name) * 7); sk.step = 3.2 if name in D.BIG_ROOMS else 2.0; z0 = D.ROOMS.get(name, (0, 0, 0, 0, -99, 0))[4]; uvq = getattr(m, "uvq", {}); glow = []; skip = {IDX[n] for n in GLOW}
    for f, mat, p, n in F:
        P = V[f]
        if n[2] < -.95 and P[:, 2].max() < z0 + .02: continue      # undersides on the floor
        sk.face(P, np.array(n), NAMES[mat], p)
    v = np.array(m.v, float)
    for i, f in enumerate(m.f):
        mat = m.m[i]; P = v[f]; n = np.cross(P[1] - P[0], P[2] - P[0]) if len(P) == 3 else sum(np.cross(P[j] - P[0], P[j + 1] - P[0]) for j in range(1, len(P) - 1)); L = np.linalg.norm(n)
        if L < 1e-9: continue
        n = n / L
        if i in uvq or (mat in FLAT and size[part[i]].min() < 1e-3): sk.face(P, n, NAMES[mat], int(part[i]) + 10 ** 6, uvq.get(i))
        elif mat in skip:
            nm = NAMES[mat]; k = GLOW[nm]
            if nm in LAMP: sk.face(P, n, nm, int(part[i]) + 10 ** 6)
            if k in (5,): u = [(k + .02 + .96 * (j in (0, 3)), float(j in (0, 1))) for j in range(4)] if len(P) == 4 else [(k + .5, .5)] * len(P)
            elif k == 8: zz = P[:, 2]; a = np.arctan2(P[:, 1] - P[:, 1].mean(), 1); u = [(k + .5, float((q - v[:, 2].min()) / 14)) for q in zz]
            else: u = [(k + .5, .5)] * len(P)
            glow.append((P + n * (.004 if nm in LAMP else 0), u))
    return sk.mesh(name, 1e-4), glow


def surface_glow(kinds_seen={}):
    """The glow for pictures: light that is added, by kind, like the game's shader."""
    COL = {0: ((1, .9, .75), 3), 1: ((1, .96, .9), 5), 2: ((1, .5, .1), 3.2), 3: ((1, .06, .03), 4), 4: ((.18, .6, 1), 2.4), 5: ((.05, .2, .4), .16), 6: ((.4, .6, .75), .035), 7: ((.2, .5, 1), .22), 8: ((.35, .65, 1), 6), 9: ((1, .95, .88), 4), 10: ((.1, 1, .35), 1.8), 11: ((.1, .4, .8), .45)}; out = {}
    for k, (c, s) in COL.items():
        m = bpy.data.materials.new(f"glow{k}"); m.use_nodes = True; m.cycles.emission_sampling = "NONE"; nt = m.node_tree; nt.nodes.clear(); N = lambda t: nt.nodes.new("ShaderNode" + t); em, tr, add, o = N("Emission"), N("BsdfTransparent"), N("AddShader"), N("OutputMaterial"); em.inputs[0].default_value = (*c, 1); em.inputs[1].default_value = s
        nt.links.new(em.outputs[0], add.inputs[0]); nt.links.new(tr.outputs[0], add.inputs[1]); nt.links.new(add.outputs[0], o.inputs[0]); out[k] = m
        if k == 6: lw, mu = N("LayerWeight"), N("Math"); lw.inputs[0].default_value = .35; mu.operation = "MULTIPLY_ADD"; mu.inputs[1].default_value = .22; mu.inputs[2].default_value = .02; nt.links.new(lw.outputs[1], mu.inputs[0]); nt.links.new(mu.outputs[0], em.inputs[1])      # brighter at a slant, as in the game's shader
    return out


def glow_object(name, faces, mats):
    ks = sorted({int(u[0][0]) for _, u in faces}); me = bpy.data.meshes.new("glow_" + name); V, F, o = [], [], 0
    for P, _ in faces: V += [tuple(p) for p in P]; F.append(tuple(range(o, o + len(P)))); o += len(P)
    me.from_pydata(V, [], F); [me.materials.append(mats[k]) for k in ks]; me.polygons.foreach_set("material_index", [ks.index(int(u[0][0])) for _, u in faces]); me.update(); ob = bpy.data.objects.new("glow_" + name, me); bpy.context.scene.collection.objects.link(ob); ob.visible_shadow = False; return ob


SHOTS = {"hangar_wide": ((72, -153.5, 15), (-25, -245, -6), 13), "hangar_floor": ((0, -152, 2.2), (0, -285, 6), 15), "bridge": ((-6.5, 1.2, 4.6), (1.6, 22, 2.9), 20), "bridge2": ((8.2, 8.5, 2.2), (13.5, 12.5, 1.3), 26), "concourse": ((-2.6, -3.0, 3.0), (.6, -60, 4.2), 20), "armory": ((-21.5, -31, 2.4), (-42, -20.5, 1.9), 22), "engineering": ((17, -10.5, 3.4), (34, -28, 5.2), 18), "barracks": ((-17, -66, 2.6), (-40, -69.5, 1.6), 19), "trophy_hall": ((15.4, -63.4, 2.3), (39, -69.5, 2.0), 20), "hellpod_bay": ((-1.5, -94.2, 4.6), (.8, -124, -.6), 19), "hangar": ((36.5, -153.5, 10.2), (-10, -212, -5), 17), "gun_deck_starboard": ((50.4, -160.5, -1.6), (61.5, -190, -1.8), 21), "gun": ((51.5, -164, -1.9), (59, -171, -1.6), 24),
         "briefing": ((-24.5, -1.5, 4.4), (-45, 24, 2.0), 20), "war_council": ((27, -2, 3.6), (45, 20, 2.2), 20), "firing_range": ((-50, -11, 3.0), (-76, -28, .8), 21), "cryo_bay": ((-50.5, -66, 2.6), (-75, -70.5, 1.6), 20), "workshop": ((50.5, -20.5, 3.4), (72, -25, 1.4), 18), "broadcast": ((52, -62, 3.4), (84, -69, 2.4), 22), "door": ((1.5, -20.5, 2.0), (-13, -24.5, 3.0), 22), "wall": ((-33, -27, 1.8), (-33.5, -39.5, 2.0), 22)}
ROOM_OF = {"hangar_wide": "hangar", "hangar_floor": "hangar", "bridge2": "bridge", "gun": "gun_deck_starboard", "door": "concourse", "wall": "armory"}


FAST = bool(os.environ.get("FAST"))


def planet(room):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=80, radius=3200, location=(0, -1500, -3450) if room == "hellpod_bay" else (-900, -4300, -2700) if room == "hangar" else (300, 2500, -2950)); p = bpy.context.object; [setattr(f, "use_smooth", True) for f in p.data.polygons]; pm = bpy.data.materials.new("p"); pm.use_nodes = True; nt = pm.node_tree; N = nt.nodes; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); L = nt.links.new
    nz = N.new("ShaderNodeTexNoise"); tc = N.new("ShaderNodeTexCoord"); rp = N.new("ShaderNodeValToRGB"); L(tc.outputs["Object"], nz.inputs["Vector"]); nz.inputs["Scale"].default_value = 1 / 420; nz.inputs["Detail"].default_value = 9; nz.inputs["Distortion"].default_value = 1.2; e = rp.color_ramp.elements; e[0].position, e[1].position = .42, .68; e[0].color, e[1].color = (.05, .17, .36, 1), (.75, .82, .9, 1); q = e.new(.52); q.color = (.14, .3, .36, 1); L(nz.outputs[0], rp.inputs[0]); L(rp.outputs[0], b.inputs["Emission Color"]); L(rp.outputs[0], b.inputs["Base Color"]); b.inputs["Emission Strength"].default_value = .45; p.data.materials.append(pm)


if __name__ == "__main__":
    t0 = time.time(); mode, out = ARGS[0], ARGS[1]; os.makedirs(out, exist_ok=True); reset(); D.build(); print("built", round(time.time() - t0), "s", {k: len(m.f) for k, m in D.MESH.items()}, flush=True)
    room_of = lambda p: next((k for k, (x0, x1, y0, y1, z, h) in D.ROOMS.items() if x0 - 1 <= p[0] <= x1 + 1 and y0 - 1 <= p[1] <= y1 + 1), None)
    if mode == "glb":
        total = 0
        for k in ARGS[2:] or D.MESH:
            o, g = finish(k, D.MESH[k]); o.name = o.data.name = "body"; total += len(o.data.polygons); print("ROOM", k, len(o.data.polygons), "triangles", len(g), "glowing", round(time.time() - t0), "s", flush=True); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
            bpy.ops.export_scene.gltf(filepath=f"{out}/{k}.glb", export_format="GLB", use_selection=True, export_yup=True, export_vertex_color="NONE", export_tangents=False, export_materials="EXPORT", export_image_format="NONE"); bpy.data.objects.remove(o); FI.write_obj(f"{out}/glow_{k}.obj", g)
        print("TOTAL", total); json.dump(D.SOLID, open(f"{out}/solids.json", "w"), indent=1); json.dump([dict(l, room=room_of(l["at"])) for l in D.LAMPS], open(f"{out}/lamps.json", "w"), indent=1)
    if mode == "shot":
        FI.TEX = f"{HERE}/tex/{ARGS[5] if len(ARGS) > 5 else '2k'}"; mats = surface_glow(); names, q, smp = ARGS[2].split(","), float(ARGS[3]), int(ARGS[4])
        done = {}
        def have(k, m):      # finish each room once, then only show or hide it
            if k not in done: o, g = finish(k, m); done[k] = [o] + ([glow_object(k, g, mats)] if g else []); print(k, len(o.data.polygons), "triangles", flush=True)
            return done[k]
        for nm in names:
            keep = [o for v in done.values() for o in v]
            for o in list(bpy.data.objects):
                if o not in keep: bpy.data.objects.remove(o)
            for o in keep: o.hide_render = True
            room = ROOM_OF.get(nm, nm); near = {room} | {b if a == room else a for a, b, *_ in D.DOORS if room in (a, b)}; near = {room} if nm in ("wall", "bridge2", "gun") or FAST else near; tot = 0
            for k in near:
                for o in have(k, D.MESH[k]): o.hide_render = False
            tot = len(done[room][0].data.polygons)
            for k, m in D.EXTRA.items():
                if m.f:
                    for o in have(k, m): o.hide_render = False
            FI.X.space(planet=False)
            for o in list(bpy.data.objects):
                if o.type == "LIGHT": bpy.data.objects.remove(o)
            planet(room)
            for l in D.LAMPS:
                if room_of(l["at"]) in near: o = light("AREA", l["at"], l["watts"], l["color"], l["size"], target=[a + b for a, b in zip(l["at"], l["aim"])], size_y=l["size_y"]); o.data.spread = 2.6
            c, t, lens = SHOTS[nm]; bpy.context.scene.cycles.transparent_max_bounces = 24; render(f"{out}/{nm}.png", c, t, lens, (int(1600 * q), int(1000 * q)), smp, exposure=1.0); print("SHOT", nm, tot, "triangles", round(time.time() - t0), "s", flush=True)
