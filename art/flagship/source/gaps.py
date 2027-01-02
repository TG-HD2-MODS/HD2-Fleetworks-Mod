"""Audit Flagship doorway liners in deck coordinates. Run with Python 3 and numpy."""
import json
import struct
from pathlib import Path

import numpy as np

from layout import DOORS, ROOMS

SHIP = Path(__file__).resolve().parents[3] / 'ships' / 'flagship'


def triangles(name):
    data = (SHIP / 'models' / (name + '.glb')).read_bytes()
    length, = struct.unpack_from('<I', data, 12)
    doc = json.loads(data[20:20 + length])
    if len(doc['nodes']) != 1 or set(doc['nodes'][0]) - {'name', 'mesh'}:
        raise ValueError('Expected one untransformed mesh in ' + name)

    def array(index):
        a = doc['accessors'][index]
        v = doc['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v and 'sparse' not in a
        offset = 28 + length + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        dtype = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]
        return np.frombuffer(data, dtype, a['count'] * {'VEC3': 3, 'SCALAR': 1}[a['type']], offset)

    for p in doc['meshes'][doc['nodes'][0]['mesh']]['primitives']:
        assert p.get('mode', 4) == 4
        xyz = array(p['attributes']['POSITION']).reshape(-1, 3)
        yield xyz[array(p['indices']).reshape(-1, 3)][:, :, [0, 2, 1]] * np.array([1, -1, 1], 'f')


def joints():
    lines = [line.split() for line in (SHIP / 'ship.txt').read_text(encoding='utf8').splitlines() if line.strip()]
    # The look records share the ship origin. Positions are baked into each GLB.
    names = []
    for row in lines:
        if row[0] == 'look':
            if len(row) != 2:
                raise ValueError('Check placement: ' + ' '.join(row))
            names.append(Path(row[1]).name)
    if set(ROOMS) - set(names) != {'gun_deck_port', 'gun_deck_starboard'}:
        raise ValueError('Reconcile layout.py with the active room list')
    print('Ship origin', *next(row[1:] for row in lines if row[0] == 'origin'))
    parts = {}
    for door in DOORS:
        a, b, x, y, z, w, h, along = door
        if a not in names or b not in names:
            continue
        u = 'xy'.index(along)
        d = 1 - u
        ends = sorted(ROOMS[a][2*d:2*d+2] + ROOMS[b][2*d:2*d+2])[1:3]
        parts[a, b] = ([], u, d, ends, (x, y)[u], z, w, h)
    for name in names:
        for t in triangles(name):
            low, high = t.min(1), t.max(1)
            for pair, (out, u, d, (l, r), c, z, w, h) in parts.items():
                if name in pair:
                    mask = ((low[:, d] <= r + .4) & (high[:, d] >= l - .4) &
                            (low[:, u] <= c+w/2+1.5) & (high[:, u] >= c-w/2-1.5) &
                            (low[:, 2] <= z+h+2) & (high[:, 2] >= z-1))
                    out.append(t[mask].astype(float))
    for pair, (out, *params) in parts.items():
        yield pair, np.concatenate(out), *params


def holes(t, axis, at, d, l, r, n, lo, hi):
    # Intersect triangles with a plane, then merge projected line segments.
    p = t[:, :, axis]
    cut = t[(p.min(1) < at) & (p.max(1) >= at)]
    a, b = cut, np.roll(cut, 1, axis=1)
    hit = (a[:, :, axis] < at) != (b[:, :, axis] < at)
    a, b = a[hit], b[hit]
    f = (at-a[:, axis]) / (b[:, axis]-a[:, axis])
    p = (a + f[:, None]*(b-a)).reshape(-1, 2, 3)
    x, y = p[:, 0], p[:, 1]
    keep = (p[:,:,n].min(1) <= hi) & (p[:,:,n].max(1) >= lo)
    x, y = x[keep], y[keep]
    den = y[:, n]-x[:, n]
    den[den == 0] = 1
    edges = p[keep, :, d] + (np.clip(p[keep, :, n], lo, hi)-p[keep, :, n])*((y[:, d]-x[:, d])/den)[:, None]
    edges.sort(axis=1)
    result = []
    for start, end in edges[edges[:, 0].argsort()]:
        if start >= r:
            break
        if start > l + .0001:
            result.append((l, min(start, r)))
        l = max(l, end)
        if l >= r:
            break
    if r > l + .0001:
        result.append((l, r))
    return result


def scan(t, axis, start, end, d, left, right, n, lo, hi):
    # Parallel rays across a face. Split at mesh vertices as well as regular
    # intervals so a thin horizontal opening gets its own section.
    keep = (t[:, :, n].min(1) <= hi) & (t[:, :, n].max(1) >= lo)
    t = t[keep]
    vertices = np.unique(np.clip(t[:, :, axis], start, end))
    extra = np.clip(vertices[:, None] + [-.00001, .00001], start, end)
    grid = np.linspace(start, end, 1 + int(np.ceil((end-start)/.02)))
    bounds = np.unique(np.r_[grid, vertices, extra.ravel()])
    for a, b in zip(bounds, bounds[1:]):
        if b-a > 1e-7:
            yield a, b, holes(t, axis, (a+b)/2, d, left, right, n, lo, hi)


def groups(rows):
    # Keep the outer envelope of each connected opening. Ribs may divide
    # one opening into several clear slots for part of its height.
    regions = []
    active = []
    for a, b, gaps in rows:
        current = []
        for x, y in gaps:
            region = [x, y, a, b]
            for i, j, old in active:
                if i < y and j > x and old is not region:
                    region = [min(region[0], old[0]), max(region[1], old[1]),
                              min(region[2], old[2]), b]
                    for item in active + current:
                        if item[2] is old:
                            item[2] = region
                    regions = [r for r in regions if r is not old]
            regions.append(region)
            current.append([x, y, region])
        active = current
    return sorted(regions)


def faces(u, c, z, w, h):
    for sign in (-1, 1):
        edge = c + sign*w/2
        yield 'wall', u, edge, 2, z, z+h, *sorted((c, edge+sign*1.1))
    yield 'floor', 2, z, u, c-w/2, c+w/2, z-1, z+h/2
    yield 'ceiling', 2, z+h, u, c-w/2, c+w/2, z+h/2, z+h+1.1


def rims(t, u, d, ends, c, z, w, h):
    # Check both room walls around the cutout, including a flush joint
    # where the passage itself has no length.
    for at in sorted(set(ends)):
        for a, b, bottom in [(c-w/2-.75, c-w/2, z), (c+w/2, c+w/2+.75, z),
                             (c-w/2, c+w/2, z+h)]:
            yield at, groups(scan(t, 2, bottom, z+h+.75, u, a, b, d, at-.35, at+.35))


def panel_mesh(bounds):
    # Triangulate the proposed box in memory for a second pass.
    corners = np.array(np.meshgrid(*bounds, indexing='ij')).reshape(3, -1).T
    faces = []
    for bit in (1, 2, 4):
        a, b = [step for step in (1, 2, 4) if step != bit]
        for base in (0, bit):
            faces.extend([[base, base+a, base+b], [base+a, base+b, base+a+b]])
    return corners[faces]

def fmt(x):
    return f'{x:.4f}'.rstrip('0').rstrip('.') if abs(x) >= .00005 else '0'


def span(axis, a, b):
    return 'XYZ'[axis] + ' ' + fmt(a) + '..' + fmt(b)


def box(kind, n, edge, c, z, w, h, left, right, u, d):
    # One continuous backing behind the trim also catches oblique views
    # past its ends. The existing floor extends 25 cm under each jamb.
    bounds = [None]*3
    bounds[d] = (left-.04, right+.04)
    if kind == 'wall':
        sign = 1 if edge > c else -1
        bounds[n] = sorted((edge+sign*.185, edge+sign*.345))
        bounds[2] = (z-.12, z+h+.32)
    elif kind == 'ceiling':
        bounds[u] = (c-w/2-.31, c+w/2+.31)
        bounds[2] = (edge+.185, edge+.345)
    else:
        bounds[u] = (c-w/2-.31, c+w/2+.31)
        bounds[2] = (edge-.15, edge+.003)
    return bounds


def main():
    print('FLAGSHIP | Room joints in metres, XYZ relative to origin, +Y bow, Z up.')
    print('Input: ship.txt look records and indexed GLB triangles (x, -z, y).')
    print('Door positions from layout.py. Gun decks have no active look records.')
    print('Only connecting passages and their rims. Excludes windows, hangar mouth and floor glass.')
    print('Face-normal rays through the local lining, both triangle sides. No exterior hull.')
    print('Sections at most 20 mm apart plus vertex cuts. Ignore gaps <= 0.1 mm along a section.')
    print('Each line bounds one connected clear area on one face, including any bevels.')
    print('Sizes are bounding spans, not clear rectangles. Trim can split a gap at eye level.')
    print('Wall and ceiling locations use the nominal doorway planes. Eye samples are 1.6 m up.')
    print('Local openings only. Oblique-only leaks may be missed. No in-game test.')
    count = affected = total = 0
    boxes = []
    for pair, t, u, d, ends, c, z, w, h in joints():
        total += 1
        left, right = ends
        label = ' / '.join(name+'.glb' for name in pair)
        print('\n' + label + ' | ' + span(d, left, right))
        for at, gaps in rims(t, u, d, ends, c, z, w, h):
            if gaps:
                raise ValueError(f'Unexpected wall rim opening at {at}: {gaps}')
        if left == right:
            gaps = groups(scan(t, u, c-w/2, c+w/2, d, left-.1, right+.1, 2, z-1, z+.2))
            if gaps:
                raise ValueError(f'Unexpected flush floor opening: {gaps}')
            print('  Flush walls. No open rim or floor seam found.')
            continue
        before = count
        for kind, n, edge, axis, start, end, lo, hi in faces(u, c, z, w, h):
            regions = groups(scan(t, axis, start, end, d, left, right, n, lo, hi))
            face = kind + ' ' + 'XYZ'[n] + '=' + fmt(edge)
            if not regions:
                print('  ' + face + ' clear of gaps')
                continue
            for x, y, a, b in regions:
                count += 1
                print(f'  {count:02} {face} | {span(d,x,y)} | {span(axis,a,b)} | {fmt(y-x)} x {fmt(b-a)}')
            if kind == 'wall':
                eye = holes(t, axis, z+1.6, d, left, right, n, lo, hi)
                print('     Eye slots: ' + ', '.join(span(d,x,y) for x,y in eye))
            runs = [(x, y) for x,y,_,_ in regions] if kind == 'floor' else [ends]
            for x, y in runs:
                bounds = box(kind, n, edge, c, z, w, h, x, y, u, d)
                boxes.append((label, face, bounds))
            # Each gap envelope must fit behind one proposed panel.
            for x, y, a, b in regions:
                assert any(panel[d][0] <= x < y <= panel[d][1] and
                           panel[axis][0] <= a < b <= panel[axis][1]
                           for _, _, panel in boxes[-len(runs):])
        panels = [panel_mesh(panel) for owner, _, panel in boxes if owner == label]
        if panels:
            patched = np.concatenate([t] + panels)
            for kind, n, edge, axis, start, end, lo, hi in faces(u, c, z, w, h):
                remaining = groups(scan(patched, axis, start, end, d, left, right, n, lo, hi))
                if remaining:
                    raise ValueError(f'{label} {kind} still open: {remaining}')
        affected += count > before
    print(f'\n{count} face openings at {affected} of {total} joints. All 0.75 m wall rims checked.')
    print(f'\nPROPOSAL | {len(boxes)} opaque visual boxes. Centre XYZ | full size XYZ in metres.')
    print('Use the second model in each pair. Keep existing lights, stripes and collision.')
    print('Back each side and header continuously, overlapping the ends by 40 mm.')
    print('Bridge the floor gaps individually with a 3 mm raised lip to avoid coincident faces.')
    print('Second scan with box triangles in memory: no remaining gaps on the tested passage faces.')
    print('Check appearance and oblique views in game.')
    previous = None
    for label, face, bounds in boxes:
        if label != previous:
            print('\n'+label)
            previous = label
        centre = ' '.join(fmt((a+b)/2) for a,b in bounds)
        size = ' '.join(fmt(b-a) for a,b in bounds)
        print(f'  {face:<16} {centre} | {size}')


if __name__ == '__main__':
    main()
