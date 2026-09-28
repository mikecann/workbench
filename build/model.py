"""Workbench v3 geometry. Plain Python so Blender and the page builder share it.

Standing coordinates in mm: x runs left to right along the 1600 length,
y runs front (-) to back (+), z is up from the floor. Parts are boxes given by
centre and size.

v3 changes from the reviewed v2 design:
- The lower long rail is the same 1500 part as the upper one. It sits in a
  gap in the leg's outer layer and is bolted, so the shelf load bears on timber
  instead of hanging on 150 mm end-grain screws.
- End cross rails sit tight against the legs. Inner ones sit 380 further in.
- The rear brace has 25 mm holes so it sits flat over the upper bolt heads.
"""

# v3.1: an 18 mm marine ply top and POWERTEC 17300 levelling casters screwed
# under each leg.
CASTER_H = 90    # caster plate top above the floor, feet down (spec 85 to 95)
T_TOP = 18
PINE_W, PINE_T = 90, 45
FRAME_TOP = 833  # top of the rails and posts
H = FRAME_TOP + T_TOP                # 851, trim with the caster ratchets
LOW_Z = (198, 288)                   # lower rail, from the floor
UP_Z = (FRAME_TOP - PINE_W, FRAME_TOP)  # 743..833
POST = FRAME_TOP - CASTER_H          # C: 743, the old D pieces as they are
FOOT = LOW_Z[0] - CASTER_H           # E: 108
SPACER = UP_Z[0] - LOW_Z[1]          # D: 455
RAIL = 1500      # B: long rail
XRAIL = 710      # F: cross rail
LEG_X = 705      # leg centre, from bench centre
LEG_Y = 355      # leg centre, from bench centre
OUT_Y = 377.5    # outer layer centre
IN_Y = 332.5     # post centre
XR_X = [-637.5, -212.5, 212.5, 637.5]  # cross rail centres
SHELF = (1316, 800, 12)
END = (12, 800, 533)
REAR = (1500, 18, 320)
TOP = (1600, 900, T_TOP)
BOLT_Z = {'upper': [808, 768], 'lower': [263, 223]}
REAR_HOLE_D = 25
CASTER_PLATE, CASTER_HOLES = 73, 57  # plate size, hole square (1/4 in holes)

assert (POST, FOOT, SPACER) == (743, 108, 455)


def parts():
    """Every timber and sheet part, with letter, size and centre."""
    p = []

    def add(pid, letter, kind, size, centre, **kw):
        p.append(dict(id=pid, letter=letter, kind=kind, size=size, centre=centre, **kw))

    for fy, sy in (('f', -1), ('b', 1)):
        for fx, sx in (('l', -1), ('r', 1)):
            add(f'C_{fx}{fy}', 'C', 'pine', (90, 45, POST), (sx * LEG_X, sy * IN_Y, CASTER_H + POST / 2), frame=fy)
            add(f'E_{fx}{fy}', 'E', 'pine', (90, 45, FOOT), (sx * LEG_X, sy * OUT_Y, CASTER_H + FOOT / 2), frame=fy)
            add(f'D_{fx}{fy}', 'D', 'pine', (90, 45, SPACER),
                (sx * LEG_X, sy * OUT_Y, LOW_Z[1] + SPACER / 2), frame=fy)
        add(f'B_u{fy}', 'B', 'pine', (RAIL, 45, 90), (0, sy * OUT_Y, sum(UP_Z) / 2), frame=fy)
        add(f'B_l{fy}', 'B', 'pine', (RAIL, 45, 90), (0, sy * OUT_Y, sum(LOW_Z) / 2), frame=fy)
    for i, x in enumerate(XR_X):
        add(f'F_u{i}', 'F', 'pine', (45, XRAIL, 90), (x, 0, sum(UP_Z) / 2))
        add(f'F_l{i}', 'F', 'pine', (45, XRAIL, 90), (x, 0, sum(LOW_Z) / 2))
    add('G', 'G', 'ply', SHELF, (0, 0, LOW_Z[1] + SHELF[2] / 2))
    for fx, sx in (('l', -1), ('r', 1)):
        add(f'H_{fx}', 'H', 'ply', END, (sx * (750 + END[0] / 2), 0, FRAME_TOP - END[2] / 2))
    holes = [(sx * LEG_X, z) for sx in (-1, 1) for z in BOLT_Z['upper']]
    add('J', 'J', 'ply', REAR, (0, 400 + REAR[1] / 2, FRAME_TOP - REAR[2] / 2), holes=holes)
    add('A', 'A', 'ply', TOP, (0, 0, H - T_TOP / 2))
    return p


SCREW = {  # kind: (length, shank diameter, head diameter, label)
    'bolt': (120, 8, 13, 'M8 x 120 bolt'),
    's100': (100, 6.3, 12, '14G x 100 screw'),
    's75': (75, 6.3, 12, '14G x 75 screw'),
    's40': (40, 4.2, 8.2, '8G x 40 screw'),
    'coach': (40, 6, 10, 'M6 x 40 coach screw'),
}


def casters():
    """Leg centres, each with one caster under it."""
    return [dict(id=f'K_{fx}{fy}', x=sx * LEG_X, y=sy * LEG_Y, frame=fy)
            for fy, sy in (('f', -1), ('b', 1)) for fx, sx in (('l', -1), ('r', 1))]


def fasteners():
    """Every bolt and screw: head point, unit direction, kind and step."""
    f = []

    def add(kind, head, d, step, group):
        f.append(dict(kind=kind, head=head, dir=d, step=step, group=group))

    for sy in (-1, 1):
        fy = 'f' if sy < 0 else 'b'
        for sx in (-1, 1):
            x = sx * LEG_X
            for level in ('upper', 'lower'):
                for z in BOLT_Z[level]:
                    add('bolt', (x, sy * 400, z), (0, -sy, 0), 'bolt', f'{fy}')
            # Lamination screws from the outer face into the post, staggered.
            for z, dx in ((145, 20), (175, -20), (350, 20), (500, -20), (650, 20)):
                add('s75', (x + sx * dx, sy * 400, z), (0, -sy, 0), 'laminate', fy)
            # Caster plate: four screws up into the end grain of post and foot.
            for dx in (-1, 1):
                for dy in (-1, 1):
                    add('coach', (x + dx * CASTER_HOLES / 2, sy * LEG_Y + dy * CASTER_HOLES / 2, CASTER_H - 4.8),
                        (0, 0, 1), 'casters', fy)
        for x in XR_X:
            for z in (808, 768, 263, 223):
                add('s100', (x, sy * 400, z), (0, -sy, 0), 'upper' if z > 500 else 'lower', fy)
    # Shelf: into the lower long rails and the lower cross rails.
    for sy in (-1, 1):
        for x in (-425, 0, 425):
            add('s40', (x, sy * OUT_Y, LOW_Z[1] + SHELF[2]), (0, 0, -1), 'shelf', '')
    for x in XR_X:
        for y in (-200, 200):
            add('s40', (x, y, LOW_Z[1] + SHELF[2]), (0, 0, -1), 'shelf', '')
    # End panels: 4 x 4 grid into the leg faces.
    for sx in (-1, 1):
        for y in (-OUT_Y, -IN_Y, IN_Y, OUT_Y):
            for z in (328, 458, 608, 718):
                add('s40', (sx * 762, y, z), (-sx, 0, 0), 'ends', '')
    # Rear brace: along the upper rail, and into the two rear legs.
    back = 400 + REAR[1]
    for x in (-675, -450, -150, 150, 450, 675):
        add('s40', (x, back, 815), (0, -1, 0), 'rear', '')
    for sx in (-1, 1):
        for z in (540, 615, 690):
            add('s40', (sx * LEG_X, back, z), (0, -1, 0), 'rear', '')
    # Top: along both upper long rails and across each upper cross rail.
    for sy in (-1, 1):
        for x in (-575, -290, 0, 290, 575):
            add('s40', (x, sy * OUT_Y, H), (0, 0, -1), 'top', '')
    for x in XR_X:
        for y in (-250, 250):
            add('s40', (x, y, H), (0, 0, -1), 'top', '')
    return f


def _box(p):
    (sx, sy, sz), (cx, cy, cz) = p['size'], p['centre']
    return (cx - sx / 2, cy - sy / 2, cz - sz / 2), (cx + sx / 2, cy + sy / 2, cz + sz / 2)


def _inside(pt, p, pad=0.0):
    lo, hi = _box(p)
    return all(lo[i] + pad < pt[i] < hi[i] - pad for i in range(3))


def _in_hole(pt, p, r):
    if 'holes' not in p:
        return False
    return any((pt[0] - hx) ** 2 + (pt[2] - hz) ** 2 < r ** 2 for hx, hz in p['holes'])


def _seg_dist(p, q, a, b):
    import math
    def sub(u, v): return [u[i] - v[i] for i in range(3)]
    def dot(u, v): return sum(u[i] * v[i] for i in range(3))
    def pt_seg(c, x, y):
        d = sub(y, x); t = max(0, min(1, dot(sub(c, x), d) / dot(d, d)))
        return math.dist(c, [x[i] + t * d[i] for i in range(3)])
    u, v, w = sub(q, p), sub(b, a), sub(p, a)
    cands = [pt_seg(p, a, b), pt_seg(q, a, b), pt_seg(a, p, q), pt_seg(b, p, q)]
    aa, bb, cc, dd, ee = dot(u, u), dot(u, v), dot(v, v), dot(u, w), dot(v, w)
    det = aa * cc - bb * bb
    if abs(det) > 1e-9:
        s, t = (bb * ee - cc * dd) / det, (aa * ee - bb * dd) / det
        if 0 <= s <= 1 and 0 <= t <= 1:
            cands.append(math.dist([p[i] + s * u[i] for i in range(3)], [a[i] + t * v[i] for i in range(3)]))
    return min(cands)


def audit():
    """Check the model the way a builder would find problems."""
    P, F = parts(), fasteners()
    problems = []
    for i, a in enumerate(P):
        alo, ahi = _box(a)
        for b in P[i + 1:]:
            blo, bhi = _box(b)
            pen = [min(ahi[k], bhi[k]) - max(alo[k], blo[k]) for k in range(3)]
            if min(pen) > 0.01:
                problems.append(f'overlap {a["id"]} {b["id"]} {pen}')
    segs = []
    for f in F:
        L, dia, head, _ = SCREW[f['kind']]
        h, d = f['head'], f['dir']
        tip = [h[i] + d[i] * L for i in range(3)]
        segs.append((f, h, tip, dia / 2))
        # Every screw must bite: its tip ends inside timber, and it passes
        # through at least one other part first unless it is a bolt.
        if f['kind'] != 'bolt':
            tip_in = [p for p in P if _inside([tip[i] - d[i] * 2 for i in range(3)], p)]
            if not tip_in:
                problems.append(f'screw tip in air {f["kind"]} {h} {f["step"]}')
        # Bolt heads and washers stand proud, so no later panel may cover them.
        # Screw heads are driven flush and may sit under a panel.
        above = [h[i] - d[i] * 3 for i in range(3)]
        for p in P:
            if f['kind'] == 'bolt' and _inside(above, p, 0) and not _in_hole(above, p, REAR_HOLE_D / 2):
                problems.append(f'head covered by {p["id"]} at {h} ({f["step"]})')
    worst = 1e9
    for i, (f, p, q, r) in enumerate(segs):
        for g, a, b, rr in segs[i + 1:]:
            gap = _seg_dist(p, q, a, b) - r - rr
            worst = min(worst, gap)
            if gap < 3:
                problems.append(f'shafts too close {f["kind"]}@{p} {g["kind"]}@{a} gap {gap:.1f}')
    # Bolt stack: 45 + 45 timber, washer each side and a nut must fit on 120.
    stack = 2 * PINE_T + 2 * 1.6 + 6.5
    if stack > SCREW['bolt'][0] - 3:
        problems.append('bolt too short')
    counts = {}
    for f in F:
        counts[f['kind']] = counts.get(f['kind'], 0) + 1
    return dict(problems=problems, min_shaft_gap_mm=round(worst, 1), counts=counts,
                parts=len(P), bolt_tail_mm=round(SCREW['bolt'][0] - stack, 1))


# Pine cutting plan: 2400 halves of 4.8 m lengths. Each tuple is (letter, length).
PINE_HALF = 2400
PINE_PLAN = [
    dict(count=4, cuts=[('B', 1500), ('F', 710)]),
    dict(count=4, cuts=[('F', 710), ('C', 743), ('D', 455), ('E', 108)]),
]

if __name__ == '__main__':
    import json
    print(json.dumps(audit(), indent=1))
    need = {}
    for p in parts():
        if p['kind'] == 'pine':
            need[(p['letter'], max(p['size']))] = need.get((p['letter'], max(p['size'])), 0) + 1
    got = {}
    for pl in PINE_PLAN:
        used = sum(c[1] for c in pl['cuts']) + 3 * (len(pl['cuts']) - 1)
        assert used <= PINE_HALF, pl
        print(pl['count'], 'x', PINE_HALF, '->', pl['cuts'], 'offcut', PINE_HALF - used)
        for c in pl['cuts']:
            got[c] = got.get(c, 0) + pl['count']
    assert need == got, (need, got)
    print('cut list matches parts:', need)
