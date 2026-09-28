"""Render IKEA-style line drawings of the v3 bench with Blender Freestyle.

blender -b --factory-startup --python render.py -- [shot names...]

Each shot writes renders/<name>.png plus renders/<name>.json holding the
pixel positions of labels, arrows, dimension points and screw guide lines.
The page builder draws those on top as SVG.
"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import model as M
from shots import SHOTS

OUT = HERE.parent / 'renders'
OUT.mkdir(exist_ok=True)
MM = 0.001

scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

COLL = {}
for name in ('NEW', 'OLD', 'METAL', 'CUT'):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    COLL[name] = c

# ---------- look ----------
r = scene.render
r.engine = 'BLENDER_EEVEE'
r.film_transparent = True
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
r.use_freestyle = True
r.line_thickness_mode = 'ABSOLUTE'
fs = bpy.context.view_layer.freestyle_settings
fs.crease_angle = math.radians(120)
for ls in list(fs.linesets):
    fs.linesets.remove(ls)
LINES = {}
for name, colour in (('NEW', (0.05, 0.05, 0.05)), ('OLD', (0.42, 0.42, 0.42)), ('METAL', (0.1, 0.1, 0.1))):
    ls = fs.linesets.new(name)
    ls.select_by_visibility = True
    ls.visibility = 'VISIBLE'
    ls.select_by_edge_types = True
    for e in ('select_silhouette', 'select_border', 'select_crease', 'select_external_contour'):
        setattr(ls, e, True)
    ls.select_by_collection = True
    ls.collection = COLL[name]
    ls.linestyle.color = colour
    ls.linestyle.caps = 'ROUND'
    LINES[name] = ls

LIGHT = Vector((0.35, -0.55, 0.9)).normalized()


def flat_material(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = LIGHT
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = 0
    ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'
    ma.inputs[1].default_value = 0.30; ma.inputs[2].default_value = 0.70
    sc = nt.nodes.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'
    sc.inputs[0].default_value = rgb
    em = nt.nodes.new('ShaderNodeEmission')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(geo.outputs['Normal'], dot.inputs[0])
    nt.links.new(dot.outputs['Value'], mx.inputs[0])
    nt.links.new(mx.outputs[0], ma.inputs[0])
    nt.links.new(ma.outputs[0], sc.inputs['Scale'])
    nt.links.new(sc.outputs['Vector'], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


MAT = {
    ('NEW', 'pine'): flat_material('new_pine', (1.0, 0.93, 0.80)),
    ('NEW', 'ply'): flat_material('new_ply', (0.98, 0.90, 0.76)),
    ('OLD', 'pine'): flat_material('old_pine', (0.90, 0.90, 0.90)),
    ('OLD', 'ply'): flat_material('old_ply', (0.88, 0.88, 0.88)),
    ('METAL', 'metal'): flat_material('metal', (0.78, 0.80, 0.84)),
}

# ---------- poses ----------
# The front side frame lying on its back, outer face up, legs pointing away.
FLAT = Matrix.Translation((0, -M.POST / 2, -310)) @ Matrix.Rotation(math.radians(-90), 4, 'X')
POSES = {'stand': Matrix.Identity(4), 'flat': FLAT}


def box_points(lo, hi):
    return [Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


def make_mesh(name, verts, faces, coll, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v * MM) for v in verts], [], faces)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    COLL[coll].objects.link(ob)
    if mat:
        ob.data.materials.append(mat)
    return ob


BOX_FACES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def make_box(name, lo, hi, pose, coll, mat):
    pts = [pose @ p for p in box_points(lo, hi)]
    return make_mesh(name, pts, BOX_FACES, coll, mat)


def make_cyl(name, a, b, radius, pose, coll, mat, n=24):
    a, b = pose @ Vector(a), pose @ Vector(b)
    axis = (b - a).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    ring = [u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n) for i in range(n)]
    verts = [a + d * radius for d in ring] + [b + d * radius for d in ring]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    faces += [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    return make_mesh(name, verts, faces, coll, mat, smooth=n > 8)


PARTS = {p['id']: p for p in M.parts()}


def part_box(pid, offset=(0, 0, 0)):
    p = PARTS[pid]
    (sx, sy, sz), (cx, cy, cz) = p['size'], p['centre']
    c = Vector((cx, cy, cz)) + Vector(offset)
    h = Vector((sx, sy, sz)) / 2
    return c - h, c + h


def part_point(pid, frac, offsets):
    lo, hi = part_box(pid, offsets.get(pid, (0, 0, 0)))
    return Vector([lo[i] + (hi[i] - lo[i]) * (frac[i] + 1) / 2 for i in range(3)])


def add_fastener(f, state, pull, pose, tag):
    """Draw one bolt or screw, pulled back `pull` mm out of its hole."""
    L, dia, head_d, _ = M.SCREW[f['kind']]
    d = Vector(f['dir'])
    hole = Vector(f['head'])
    h = hole - d * pull
    coll = 'METAL'
    mat = MAT[('METAL', 'metal')]
    if f['kind'] == 'bolt':
        make_cyl(f'{tag} shaft', h, h + d * L, dia / 2, pose, coll, mat)
        make_cyl(f'{tag} head', h - d * 5.5, h, head_d / 2 * 1.1, pose, coll, mat, n=6)
        make_cyl(f'{tag} washer1', hole - d * (pull * 0.5 + 1.6), hole - d * pull * 0.5, 9, pose, coll, mat)
        far = hole + d * 90
        make_cyl(f'{tag} washer2', far + d * pull * 0.5, far + d * (pull * 0.5 + 1.6), 9, pose, coll, mat)
        make_cyl(f'{tag} nut', far + d * pull, far + d * (pull + 6.5), 7.5, pose, coll, mat, n=6)
        return dict(hole=hole, head=h, far=far, far_nut=far + d * pull)
    make_cyl(f'{tag} shaft', h, h + d * L, dia / 2, pose, coll, mat, n=16)
    make_cyl(f'{tag} head', h - d * 0.8, h + d * dia * 0.6, head_d / 2, pose, coll, mat, n=16)
    return dict(hole=hole, head=h)


def add_caster(c, state, off, pose):
    """A POWERTEC-style levelling caster: plate, housing, wheel, foot and ratchet lever."""
    x, y = c['x'] + off.x, c['y'] + off.y
    z0, top = off.z, M.CASTER_H + off.z
    out = 1 if c['y'] > 0 else -1  # lever points out the front or back
    mat = MAT[('METAL', 'metal')]
    p = M.CASTER_PLATE / 2
    make_box(f"{c['id']} plate", Vector((x - p, y - p, top - 4.8)), Vector((x + p, y + p, top)), pose, 'METAL', mat)
    make_box(f"{c['id']} body", Vector((x - 26, y - 26, z0 + 56)), Vector((x + 26, y + 26, top - 4.8)), pose, 'METAL', mat)
    make_cyl(f"{c['id']} wheel", (x - 10, y - out * 6, z0 + 28), (x + 10, y - out * 6, z0 + 28), 25, pose, 'METAL', mat)
    make_cyl(f"{c['id']} stem", (x, y + out * 18, z0 + 8), (x, y + out * 18, z0 + 56), 6, pose, 'METAL', mat)
    make_cyl(f"{c['id']} foot", (x, y + out * 18, z0), (x, y + out * 18, z0 + 8), 16, pose, 'METAL', mat)
    make_box(f"{c['id']} lever", Vector((x - 5, y + out * 26 if out > 0 else y - 66, z0 + 64)),
             Vector((x + 5, y + 66 if out > 0 else y - 26, z0 + 72)), pose, 'METAL', mat)


def build(shot):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    pose = POSES[shot.get('pose', 'stand')]
    offsets = {k: Vector(v) for k, v in shot.get('offsets', {}).items()}
    objs = []
    for pid, state in shot['parts'].items():
        p = PARTS[pid]
        lo, hi = part_box(pid, offsets.get(pid, (0, 0, 0)))
        ob = make_box(pid, lo, hi, pose, state, MAT[(state, p['kind'])])
        objs.append(ob)
        if p.get('holes') and shot.get('holes', True):
            for i, (hx, hz) in enumerate(p['holes']):
                o = offsets.get(pid, Vector((0, 0, 0)))
                cut = make_cyl(f'cut{i}', (hx + o.x, lo.y - 5, hz + o.z), (hx + o.x, hi.y + 5, hz + o.z),
                               M.REAR_HOLE_D / 2, pose, 'CUT', None, n=32)
                cut.hide_render = True
                mod = ob.modifiers.new('hole', 'BOOLEAN')
                mod.object = cut
                mod.operation = 'DIFFERENCE'
    cs = shot.get('casters')
    if cs:
        off = Vector(cs.get('offset', (0, 0, 0)))
        for c in M.casters():
            if c['frame'] in cs.get('frames', 'fb'):
                add_caster(c, cs.get('state', 'OLD'), off, pose)
    fast = []
    for i, (flt, state, pull) in enumerate(shot.get('fasteners', [])):
        for j, f in enumerate([f for f in M.fasteners() if flt(f)]):
            info = add_fastener(f, state, pull, pose, f'f{i}_{j}')
            info['kind'] = f['kind']
            fast.append(info)
    return pose, offsets, fast


def setup_camera(shot, pose):
    W, H = shot.get('res', (2400, 1500))
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    cam_data = bpy.data.cameras.new('cam')
    cam_data.type = 'ORTHO'
    cam = bpy.data.objects.new('cam', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    d = Vector(shot.get('view', (2.3, -3.1, 2.0))).normalized()
    rot = (-d).to_track_quat('-Z', 'Y')
    right, up = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0))
    cam.rotation_euler = rot.to_euler()
    if 'target' in shot:
        c3 = pose @ Vector(shot['target']) * MM
        scale = shot['scale'] * MM
    else:
        pts = [o.matrix_world @ Vector(v.co) for o in scene.objects if o.type == 'MESH' and not o.hide_render
               for v in o.data.vertices]
        xs, ys = [p.dot(right) for p in pts], [p.dot(up) for p in pts]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        c3 = right * cx + up * cy
        scale = max(max(xs) - min(xs), (max(ys) - min(ys)) * W / H) * shot.get('margin', 1.12)
    cam.location = c3 + d * 20
    cam_data.ortho_scale = scale
    cam_data.clip_start, cam_data.clip_end = 0.01, 60
    k = W / 2400 * shot.get('line', 1.0)
    LINES['NEW'].linestyle.thickness = 3.4 * k
    LINES['OLD'].linestyle.thickness = 1.8 * k
    LINES['METAL'].linestyle.thickness = 2.2 * k
    return cam, W, H


def project(cam, pose, p, W, H):
    v = world_to_camera_view(scene, cam, (pose @ Vector(p)) * MM)
    return [round(v.x * W, 1), round((1 - v.y) * H, 1)]


def resolve(spec, offsets):
    if spec[0] == 'pt':
        return Vector(spec[1])
    if spec[0] == 'part':
        return part_point(spec[1], spec[2], offsets)
    raise ValueError(spec)


def render(name, shot):
    pose, offsets, fast = build(shot)
    cam, W, H = setup_camera(shot, pose)
    bpy.context.view_layer.update()
    P = lambda p: project(cam, pose, p, W, H)
    data = dict(size=[W, H], labels=[], arrows=[], dims=[], dashes=[], points={})
    for text, spec in shot.get('labels', []):
        data['labels'].append(dict(text=text, at=P(resolve(spec, offsets))))
    for pid, off in offsets.items():
        if pid not in shot['parts'] or shot['parts'][pid] != 'NEW' or pid in shot.get('no_arrow', ()):
            continue
        lo, hi = part_box(pid)
        c = (lo + hi) / 2
        n = off.normalized()
        half = Vector(PARTS[pid]['size']) / 2
        lead = c - Vector([n[i] * half[i] for i in range(3)])
        data['arrows'].append(dict(id=pid, start=P(lead + off * 0.85), end=P(lead + off * 0.12)))
    for a, b, off, text in shot.get('dims', []):
        a, b, off = resolve(a, offsets), resolve(b, offsets), Vector(off)
        data['dims'].append(dict(text=text, a=P(a), b=P(b), a2=P(a + off), b2=P(b + off)))
    for f in fast:
        data['dashes'].append(dict(kind=f['kind'], a=P(f['head']), b=P(f['hole'])))
        if 'far' in f:
            data['dashes'].append(dict(kind='nut', a=P(f['far']), b=P(f['far_nut'])))
    for key, spec in shot.get('points', {}).items():
        data['points'][key] = P(resolve(spec, offsets))
    r.filepath = str(OUT / f'{name}.png')
    bpy.ops.render.render(write_still=True)
    (OUT / f'{name}.json').write_text(json.dumps(data))
    print('rendered', name)


argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
for name, shot in SHOTS.items():
    if not argv or name in argv:
        render(name, shot)

# Save the finished bench, every bolt and screw in place, as an editable .blend.
if 'save' in argv:
    build(dict(parts={p['id']: 'NEW' for p in M.parts()}, fasteners=[(lambda f: True, 'NEW', 0)]))
    setup_camera(dict(res=(2400, 1700)), POSES['stand'])
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE.parent / 'workbench.blend'))
    print('saved blend')
