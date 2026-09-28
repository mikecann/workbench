"""Every picture in the guide. Offsets and points are standing mm coordinates."""
import model as M

IDS = [p['id'] for p in M.parts()]
FRONT = [i for i in IDS if i[0] in 'BCDE' and i.endswith('f')]
BACK = [i for i in IDS if i[0] in 'BCDE' and i.endswith('b')]
UPPER = [f'F_u{i}' for i in range(4)]
LOWER = [f'F_l{i}' for i in range(4)]
FRAMES = FRONT + BACK
SHELF, ENDS, REAR, TOP = ['G'], ['H_l', 'H_r'], ['J'], ['A']
BACK_VIEW = (2.3, 3.1, 2.0)
FLAT_VIEW = (1.0, -0.75, 0.8)


def state(new=(), old=()):
    s = {i: 'OLD' for i in old}
    s.update({i: 'NEW' for i in new})
    return s


def lift(ids, v):
    return {i: v for i in ids}


def part(pid, fx, fy, fz):
    return ('part', pid, (fx, fy, fz))


def pt(x, y, z):
    return ('pt', (x, y, z))


SHOTS = {}

# ---- side frames, built lying flat ----
OUTER_F = ['B_uf', 'B_lf', 'D_lf', 'D_rf', 'E_lf', 'E_rf']
SHOTS['s1_posts'] = dict(
    pose='flat', view=FLAT_VIEW,
    parts=state(new=['C_lf', 'C_rf']),
    labels=[('C', part('C_lf', 0, 0, 0.6)), ('C', part('C_rf', 0, 0, 0.6))],
    dims=[(pt(-750, -355, 833), pt(750, -355, 833), (0, 0, 160), '1500')],
    points={'bl': pt(-750, -355, 0), 'tr': pt(750, -355, 833), 'br': pt(750, -355, 0), 'tl': pt(-750, -355, 833)},
)
SHOTS['s1_layer'] = dict(
    pose='flat', view=FLAT_VIEW,
    parts=state(new=OUTER_F, old=['C_lf', 'C_rf']),
    offsets=lift(OUTER_F, (0, -240, 0)),
    labels=[('B', part('B_uf', 0, -1, 1)), ('B', part('B_lf', 0, -1, 1)),
            ('D', part('D_rf', 1, -1, 0)), ('E', part('E_rf', 1, -1, 0))],
    no_arrow=['D_lf', 'E_lf'],
)
SHOTS['s2_glue'] = dict(
    pose='flat', view=FLAT_VIEW,
    parts=state(new=['D_lf', 'D_rf', 'E_lf', 'E_rf'], old=FRONT),
    fasteners=[(lambda f: f['kind'] == 's75' and f['group'] == 'f', 'NEW', 110)],
    points={'zoom': pt(705, -400, 420)},
)
SHOTS['z2_leg'] = dict(
    pose='flat', view=FLAT_VIEW, res=(1400, 1400), line=1.3,
    parts=state(new=['D_rf', 'E_rf'], old=['C_rf', 'B_uf', 'B_lf']),
    fasteners=[(lambda f: f['kind'] == 's75' and f['group'] == 'f' and f['head'][0] > 0, 'NEW', 90)],
    target=(705, -380, 416), scale=1000,
)
SHOTS['s3_bolts'] = dict(
    pose='flat', view=FLAT_VIEW,
    parts=state(old=FRONT),
    fasteners=[(lambda f: f['kind'] == 'bolt' and f['group'] == 'f', 'NEW', 150)],
    points={'zoom': pt(705, -400, 788)},
)
SHOTS['z3_bolt'] = dict(
    pose='flat', view=(0.9, -1.0, 0.45), res=(1400, 1400), line=1.4,
    parts=state(old=['C_rf', 'B_uf', 'D_rf']),
    fasteners=[(lambda f: f['kind'] == 'bolt' and f['group'] == 'f' and f['head'][0] > 0 and f['head'][2] > 700, 'NEW', 110)],
    target=(705, -360, 790), scale=520,
)

# ---- joining the frames, bench standing ----
SHOTS['s35_casters'] = dict(
    pose='flat', view=FLAT_VIEW,
    parts=state(old=FRONT),
    casters=dict(state='NEW', frames='f', offset=(0, 0, -170)),
    fasteners=[(lambda f: f['kind'] == 'coach' and f['group'] == 'f', 'NEW', 250)],
    points={'zoom': pt(705, -355, 90)},
)
SHOTS['z35_caster'] = dict(
    pose='flat', view=FLAT_VIEW, res=(1400, 1400), line=1.4,
    parts=state(old=['C_rf', 'E_rf', 'B_lf']),
    casters=dict(state='NEW', frames='f', offset=(0, 0, -90)),
    fasteners=[(lambda f: f['kind'] == 'coach' and f['group'] == 'f' and f['head'][0] > 0, 'NEW', 150)],
    target=(705, -355, 60), scale=420,
)
SHOTS['s4_upper'] = dict(
    casters=dict(state='OLD'),
    parts=state(new=UPPER, old=FRAMES),
    offsets=lift(UPPER, (0, 0, 320)),
    labels=[('F', part('F_u0', 0, -1, 1))],
    points={'zoom': pt(650, -400, 788)},
)
SHOTS['z4_joint'] = dict(
    view=(1.5, -2.2, 1.5), res=(1400, 1400), line=1.5,
    parts=state(new=['F_u3', 'F_u2'], old=['C_rf', 'D_rf', 'B_uf', 'C_rb', 'B_ub']),
    fasteners=[(lambda f: f['kind'] == 's100' and f['head'][1] < 0 and f['head'][0] in (637.5, 212.5) and f['head'][2] > 500, 'NEW', 70)],
    target=(520, -300, 760), scale=560,
)
SHOTS['s5_lower'] = dict(
    casters=dict(state='OLD'),
    parts=state(new=LOWER, old=FRAMES + UPPER),
    offsets=lift(LOWER, (0, 0, 170)),
    labels=[('F', part('F_l3', 0, -1, 1))],
)
SHOTS['s6_shelf'] = dict(
    casters=dict(state='OLD'),
    parts=state(new=SHELF, old=FRAMES + UPPER + LOWER),
    offsets={'G': (0, -820, 0)},
    labels=[('G', part('G', 0.6, -1, 1))],
)
SHOTS['s7_ends'] = dict(
    casters=dict(state='OLD'),
    parts=state(new=ENDS, old=FRAMES + UPPER + LOWER + SHELF),
    offsets={'H_l': (-330, 0, 0), 'H_r': (330, 0, 0)},
    labels=[('H', part('H_r', 1, 0, 0.6)), ('H', part('H_l', -1, -0.6, 0.6))],
)
SHOTS['s8_rear'] = dict(
    casters=dict(state='OLD'),
    view=BACK_VIEW,
    parts=state(new=REAR, old=FRAMES + UPPER + LOWER + SHELF + ENDS),
    fasteners=[(lambda f: f['kind'] == 'bolt' and f['group'] == 'b' and f['head'][2] > 500, 'OLD', 0)],
    offsets={'J': (0, 360, 0)},
    labels=[('J', part('J', 0.3, 1, 1))],
)
SHOTS['s9_top'] = dict(
    casters=dict(state='OLD'),
    parts=state(new=TOP, old=FRAMES + UPPER + LOWER + SHELF + ENDS + REAR),
    offsets={'A': (0, 0, 330)},
    labels=[('A', part('A', 0.7, -1, 1))],
)
SHOTS['s10_done'] = dict(parts=state(new=IDS), casters=dict(state='NEW'), res=(2400, 1700))
SHOTS['s0_frame'] = dict(parts=state(new=FRAMES + UPPER + LOWER), res=(2400, 1600))

# ---- one picture per part for the parts page ----
for letter, pid, view in [('A', 'A', None), ('B', 'B_uf', None), ('C', 'C_lf', None), ('D', 'D_lf', None),
                          ('E', 'E_lf', None), ('F', 'F_u0', None), ('G', 'G', None), ('H', 'H_r', None),
                          ('J', 'J', BACK_VIEW)]:
    SHOTS[f'part_{letter}'] = dict(parts=state(new=[pid]), res=(900, 700), line=0.9, margin=1.05,
                                   **({'view': view} if view else {}))
