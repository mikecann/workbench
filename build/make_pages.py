"""Build the step-by-step guide as A4 landscape pages.

python3 make_pages.py  ->  pages/guide.html (all pages) and pages/page-NN.html

Every page is one SVG measured in millimetres, so hardware drawn at scale 1
prints at true size. Renders come from render.py; their JSON files give the
pixel positions used for arrows, labels and dimensions.
"""
import html, json, math
from pathlib import Path
import model as M

ROOT = Path(__file__).resolve().parent.parent
RENDERS = ROOT / 'renders'
OUT = ROOT / 'pages'
OUT.mkdir(exist_ok=True)

INK, GREY, LIGHT, WOOD, PAPER = '#141414', '#8c8c8c', '#e9e9e9', '#f5e9d2', '#ffffff'
FONT = "'Helvetica Neue', Helvetica, Arial, sans-serif"
W, H = 297, 210
esc = html.escape


class Page:
    def __init__(self, number=None, title=None):
        self.el, self.number, self.title = [], number, title

    def __call__(self, s):
        self.el.append(s)

    def svg(self, footer):
        foot = (f'<text x="{W - 12}" y="{H - 7}" font-size="3" fill="{GREY}" text-anchor="end">{esc(footer)}</text>'
                if footer else '')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'viewBox="0 0 {W} {H}" width="{W}mm" height="{H}mm" font-family="{FONT}">'
                f'<defs>{DEFS}</defs><rect width="{W}" height="{H}" fill="{PAPER}"/>{"".join(self.el)}{foot}</svg>')


DEFS = f'''
<marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse">
  <path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>
<marker id="dh" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
  <path d="M0,1.5 L10,5 L0,8.5 z" fill="{INK}"/></marker>
<pattern id="hatch" width="2.4" height="2.4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
  <rect width="2.4" height="2.4" fill="#f3f3f3"/><line x1="0" y1="0" x2="0" y2="2.4" stroke="#c4c4c4" stroke-width="0.5"/></pattern>
'''


def text(x, y, s, size=4.2, weight=400, anchor='start', fill=INK, extra=''):
    return (f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}" {extra}>{esc(str(s))}</text>')


def para(x, y, w, h, body, size=4.4):
    """A block of wrapped HTML text."""
    return (f'<foreignObject x="{x}" y="{y}" width="{w}" height="{h}"><div xmlns="http://www.w3.org/1999/xhtml" '
            f'style="font-family:{FONT};font-size:{size}px;line-height:1.3;color:{INK}">{body}</div></foreignObject>')


def line(x1, y1, x2, y2, w=0.35, c=INK, dash=None, extra=''):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    return f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{c}" stroke-width="{w}"{d} {extra}/>'


def arrow(x1, y1, x2, y2, w=1.1):
    """Solid black motion arrow, IKEA style."""
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy)
    if L < 1:
        return ''
    ux, uy = dx / L, dy / L
    hl, hw = min(5.5, L * 0.45), 3.4
    bx, by = x2 - ux * hl, y2 - uy * hl
    px, py = -uy, ux
    head = f'{x2:.2f},{y2:.2f} {bx + px * hw / 2:.2f},{by + py * hw / 2:.2f} {bx - px * hw / 2:.2f},{by - py * hw / 2:.2f}'
    return (f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{bx:.2f}" y2="{by:.2f}" stroke="white" stroke-width="{w + 1.4}" stroke-linecap="round"/>'
            f'<polygon points="{head}" fill="white" stroke="white" stroke-width="1.4" stroke-linejoin="round"/>'
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{bx:.2f}" y2="{by:.2f}" stroke="{INK}" stroke-width="{w}" stroke-linecap="round"/>'
            f'<polygon points="{head}" fill="{INK}"/>')


def badge(x, y, letter, r=3.6, fill='white'):
    return (f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}" stroke="{INK}" stroke-width="0.45"/>'
            + text(x, y + r * 0.42, letter, size=r * 1.2, weight=700, anchor='middle'))


def dim(ax, ay, bx, by, label, size=3.6, ext=None):
    """Dimension line between two page points with the number in the middle."""
    out = []
    if ext:
        for (px, py), (qx, qy) in ext:
            out.append(line(px, py, qx, qy, 0.2, GREY))
    out.append(f'<line x1="{ax:.2f}" y1="{ay:.2f}" x2="{bx:.2f}" y2="{by:.2f}" stroke="{INK}" stroke-width="0.3" '
               f'marker-start="url(#dh)" marker-end="url(#dh)"/>')
    mx, my = (ax + bx) / 2, (ay + by) / 2
    w = len(str(label)) * size * 0.6 + 2
    out.append(f'<rect x="{mx - w / 2:.2f}" y="{my - size * 0.75:.2f}" width="{w:.2f}" height="{size * 1.3:.2f}" fill="white"/>')
    out.append(text(mx, my + size * 0.36, label, size, 700, 'middle'))
    return ''.join(out)


# ---------------- renders ----------------
class Fig:
    """A render placed on the page, with its overlay positions mapped to mm."""

    def __init__(self, page, name, x, y, w=None, h=None):
        self.data = json.loads((RENDERS / f'{name}.json').read_text())
        pw, ph = self.data['size']
        if w is None:
            w = h * pw / ph
        self.s = w / pw
        self.x, self.y, self.w, self.h = x, y, w, ph * self.s
        page(f'<image href="../renders/{name}.png" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{self.h:.2f}"/>')
        self.page = page

    def m(self, p):
        return self.x + p[0] * self.s, self.y + p[1] * self.s

    def point(self, key):
        return self.m(self.data['points'][key])

    def overlays(self, labels=True, arrows=True, dims=True, dashes=True, label_shift=(5, -5)):
        p = self.page
        if dashes:
            for d in self.data['dashes']:
                (ax, ay), (bx, by) = self.m(d['a']), self.m(d['b'])
                p(line(ax, ay, bx, by, 0.3, INK, '1.2 0.9'))
        if arrows:
            for a in self.data['arrows']:
                (ax, ay), (bx, by) = self.m(a['start']), self.m(a['end'])
                p(arrow(ax, ay, bx, by))
        if dims:
            for d in self.data['dims']:
                a, b, a2, b2 = (self.m(d[k]) for k in ('a', 'b', 'a2', 'b2'))
                p(dim(*a2, *b2, d['text'], ext=[(a, a2), (b, b2)]))
        if labels:
            for l in self.data['labels']:
                x, y = self.m(l['at'])
                lx, ly = x + label_shift[0], y + label_shift[1]
                p(line(x, y, lx, ly, 0.3))
                p(badge(lx, ly, l['text']))


def zoom(page, name, cx, cy, r, target=None, fill=0.96):
    """Round close-up with a leader line back to the spot on the main picture."""
    data = json.loads((RENDERS / f'{name}.json').read_text())
    pw, ph = data['size']
    side = 2 * r / fill
    cid = f'clip_{name}_{int(cx)}_{int(cy)}'
    if target:
        tx, ty = target
        d = math.hypot(tx - cx, ty - cy)
        ex, ey = cx + (tx - cx) / d * r, cy + (ty - cy) / d * r
        page(line(ex, ey, tx, ty, 0.45))
        page(f'<circle cx="{tx:.2f}" cy="{ty:.2f}" r="4" fill="none" stroke="{INK}" stroke-width="0.45"/>')
    page(f'<clipPath id="{cid}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>')
    page(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="white"/>')
    page(f'<image href="../renders/{name}.png" x="{cx - side / 2:.2f}" y="{cy - side / 2 * ph / pw:.2f}" '
         f'width="{side:.2f}" height="{side * ph / pw:.2f}" clip-path="url(#{cid})"/>')
    page(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{INK}" stroke-width="0.7"/>')
    s = side / pw
    ox, oy = cx - side / 2, cy - side / 2 * ph / pw
    return data, (lambda p: (ox + p[0] * s, oy + p[1] * s))


# ---------------- hardware drawings (true size at scale 1) ----------------
def hw_bolt(x, y, s=1.0, with_nut=True):
    """M8 x 120 bolt drawn left to right, head at x, axis at y."""
    o = []
    hh, hl, L, d = 13 * s, 5.3 * s, 120 * s, 8 * s
    o.append(f'<rect x="{x:.2f}" y="{y - hh / 2:.2f}" width="{hl:.2f}" height="{hh:.2f}" fill="{LIGHT}" stroke="{INK}" stroke-width="{0.3 * max(s, .5)}"/>')
    o.append(line(x, y - hh / 6, x + hl, y - hh / 6, 0.2 * max(s, .5)))
    o.append(line(x, y + hh / 6, x + hl, y + hh / 6, 0.2 * max(s, .5)))
    o.append(f'<rect x="{x + hl:.2f}" y="{y - d / 2:.2f}" width="{L:.2f}" height="{d:.2f}" fill="{LIGHT}" stroke="{INK}" stroke-width="{0.3 * max(s, .5)}"/>')
    t0 = x + hl + L - 30 * s
    k = t0
    while k < x + hl + L - 0.5 * s:
        o.append(line(k, y - d / 2, k + 0.9 * s, y + d / 2, 0.15 * max(s, .5)))
        k += 1.25 * s
    if with_nut:
        wx = x + hl + L + 5 * s
        o.append(f'<rect x="{wx:.2f}" y="{y - 8.5 * s:.2f}" width="{1.6 * s:.2f}" height="{17 * s:.2f}" fill="{LIGHT}" stroke="{INK}" stroke-width="{0.3 * max(s, .5)}"/>')
        nx = wx + 5 * s
        o.append(f'<rect x="{nx:.2f}" y="{y - 6.5 * s:.2f}" width="{6.5 * s:.2f}" height="{13 * s:.2f}" fill="{LIGHT}" stroke="{INK}" stroke-width="{0.3 * max(s, .5)}"/>')
        o.append(line(nx, y - 2.2 * s, nx + 6.5 * s, y - 2.2 * s, 0.2 * max(s, .5)))
        o.append(line(nx, y + 2.2 * s, nx + 6.5 * s, y + 2.2 * s, 0.2 * max(s, .5)))
    return ''.join(o)


def hw_washer(x, y, s=1.0):
    return (f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{8.5 * s:.2f}" fill="{LIGHT}" stroke="{INK}" stroke-width="{0.3 * max(s, .5)}"/>'
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{4.3 * s:.2f}" fill="white" stroke="{INK}" stroke-width="{0.3 * max(s, .5)}"/>')


def hw_screw(x, y, L, d, head, s=1.0, countersunk=False):
    """Screw drawn left to right with a bugle or countersunk head."""
    sw = 0.3 * max(s, .5)
    L, d, head = L * s, d * s, head * s
    hl = head * (0.45 if countersunk else 0.55)
    o = [f'<path d="M{x:.2f},{y - head / 2:.2f} L{x + hl:.2f},{y - d / 2:.2f} L{x + L - d:.2f},{y - d / 2:.2f} '
         f'L{x + L:.2f},{y:.2f} L{x + L - d:.2f},{y + d / 2:.2f} L{x + hl:.2f},{y + d / 2:.2f} L{x:.2f},{y + head / 2:.2f} z" '
         f'fill="{LIGHT}" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"/>']
    k = x + L * 0.35
    while k < x + L - d * 1.2:
        o.append(line(k, y - d / 2, k + d * 0.45, y + d / 2, sw * 0.6))
        k += max(d * 0.45, 0.9 * s)
    o.append(line(x, y - head * 0.18, x, y + head * 0.18, sw * 2.5, INK))
    return ''.join(o)


def hw_coach(x, y, s=1.0):
    """M6 hex-head coach screw, head at x."""
    sw = 0.3 * max(s, .5)
    hh, hl, L, d = 11 * s, 4 * s, 40 * s, 6 * s
    o = [f'<rect x="{x:.2f}" y="{y - hh / 2:.2f}" width="{hl:.2f}" height="{hh:.2f}" fill="{LIGHT}" stroke="{INK}" stroke-width="{sw}"/>',
         line(x, y - hh / 6, x + hl, y - hh / 6, sw * 0.7), line(x, y + hh / 6, x + hl, y + hh / 6, sw * 0.7),
         f'<path d="M{x + hl:.2f},{y - d / 2:.2f} L{x + hl + L - d:.2f},{y - d / 2:.2f} L{x + hl + L:.2f},{y:.2f} '
         f'L{x + hl + L - d:.2f},{y + d / 2:.2f} L{x + hl:.2f},{y + d / 2:.2f} z" fill="{LIGHT}" stroke="{INK}" stroke-width="{sw}"/>']
    k = x + hl + L * 0.3
    while k < x + hl + L - d:
        o.append(line(k, y - d / 2, k + d * 0.5, y + d / 2, sw * 0.6))
        k += max(d * 0.5, 0.9 * s)
    return ''.join(o)


HW = {
    'bolt': dict(code='1', name='M8 × 120 bolt + nut', draw=lambda x, y, s=1: hw_bolt(x, y, s), length=148),
    'washer': dict(code='2', name='M8 washer', draw=lambda x, y, s=1: hw_washer(x + 8.5 * s, y, s), length=17),
    's100': dict(code='3', name='14G × 100 screw', draw=lambda x, y, s=1: hw_screw(x, y, 100, 6.3, 12, s), length=100),
    's75': dict(code='4', name='14G × 75 screw', draw=lambda x, y, s=1: hw_screw(x, y, 75, 6.3, 12, s), length=75),
    's40': dict(code='5', name='8G × 40 screw', draw=lambda x, y, s=1: hw_screw(x, y, 40, 4.2, 8.2, s, True), length=40),
    'coach': dict(code='6', name='M6 × 40 coach screw', draw=lambda x, y, s=1: hw_coach(x, y, s), length=44),
}


def code_badge(x, y, code, r=2.6):
    return (f'<rect x="{x - r:.2f}" y="{y - r:.2f}" width="{2 * r:.2f}" height="{2 * r:.2f}" rx="0.6" fill="{INK}"/>'
            + text(x, y + r * 0.45, code, r * 1.25, 700, 'middle', 'white'))


# ---------------- small icons ----------------
def person(x, y, h, fill=INK):
    return (f'<circle cx="{x:.2f}" cy="{y + h * 0.13:.2f}" r="{h * 0.13:.2f}" fill="{fill}"/>'
            f'<path d="M{x - h * 0.2:.2f},{y + h:.2f} L{x - h * 0.2:.2f},{y + h * 0.5:.2f} Q{x - h * 0.2:.2f},{y + h * 0.3:.2f} '
            f'{x:.2f},{y + h * 0.3:.2f} Q{x + h * 0.2:.2f},{y + h * 0.3:.2f} {x + h * 0.2:.2f},{y + h * 0.5:.2f} '
            f'L{x + h * 0.2:.2f},{y + h:.2f} z" fill="{fill}"/>')


def two_people(x, y, h=11):
    return (f'<rect x="{x:.2f}" y="{y:.2f}" width="{h * 1.5:.2f}" height="{h * 1.15:.2f}" rx="1.5" fill="none" stroke="{INK}" stroke-width="0.4"/>'
            + person(x + h * 0.5, y + h * 0.12, h * 0.9) + person(x + h * 1.0, y + h * 0.12, h * 0.9)
            + text(x + h * 1.5 + 2, y + h * 0.7, '2 people', 3.4, 700))


def glue(x, y, h=11, no=False):
    b = (f'<rect x="{x + h * 0.25:.2f}" y="{y + h * 0.35:.2f}" width="{h * 0.5:.2f}" height="{h * 0.6:.2f}" rx="{h * 0.08:.2f}" '
         f'fill="white" stroke="{INK}" stroke-width="0.45"/>'
         f'<path d="M{x + h * 0.36:.2f},{y + h * 0.35:.2f} L{x + h * 0.46:.2f},{y + h * 0.08:.2f} L{x + h * 0.54:.2f},{y + h * 0.08:.2f} '
         f'L{x + h * 0.64:.2f},{y + h * 0.35:.2f} z" fill="{INK}"/>'
         f'<path d="M{x + h * 0.82:.2f},{y + h * 0.12:.2f} q{h * 0.07:.2f},{h * 0.14:.2f} 0,{h * 0.2:.2f} q{-h * 0.07:.2f},{-h * 0.06:.2f} 0,{-h * 0.2:.2f} z" fill="{INK}"/>')
    if no:
        b += (f'<circle cx="{x + h * 0.5:.2f}" cy="{y + h * 0.55:.2f}" r="{h * 0.55:.2f}" fill="none" stroke="#c0271d" stroke-width="0.8"/>'
              + line(x + h * 0.12, y + h * 0.93, x + h * 0.88, y + h * 0.17, 0.8, '#c0271d'))
    label = 'no glue' if no else 'glue'
    return b + text(x + h * 1.2, y + h * 0.7, label, 3.4, 700)


def bit(x, y, d, note=''):
    r = 4.3
    o = (f'<circle cx="{x + r:.2f}" cy="{y + r:.2f}" r="{r}" fill="white" stroke="{INK}" stroke-width="0.45"/>'
         + text(x + r, y + r + 1.25, f'⌀{d}', 3.3, 700, 'middle'))
    if note:
        o += text(x + 2 * r + 2, y + r + 1.2, note, 3.2)
    return o


def spanner(x, y, size=13):
    return (f'<path d="M{x:.2f},{y + 6:.2f} l12,-4 a3.2,3.2 0 1 1 1.5,4 l-12,4 z" fill="white" stroke="{INK}" stroke-width="0.45"/>'
            + text(x + 20, y + 6.5, f'{size} mm spanner × 2', 3.2))


def times(x, y, n, r=6.5):
    return (f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{INK}"/>'
            + text(x, y + r * 0.38, f'{n}×', r * 1.05, 700, 'middle', 'white'))


def check_box(x, y, w, h, items, title='Check'):
    rows = ''.join(f'<div style="display:flex;gap:1.5px;margin:0 0 1.2px 0"><span style="display:inline-block;'
                   f'width:3.2px;height:3.2px;border:0.35px solid {INK};margin-top:0.6px;flex:none"></span>'
                   f'<span>{i}</span></div>' for i in items)
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="1.5" fill="#f6f6f6"/>'
            + para(x + 3, y + 2.5, w - 6, h - 4, f'<b>{title}</b><div style="margin-top:1.2px">{rows}</div>', 3.5))


# ---------------- page frame ----------------
def step_head(page, n, title, need_parts=(), need_hw=(), tools=(), twice=False, people=False, glued=None):
    """Big step number, title, and the column of things you need."""
    page(text(12, 27, n, 20, 700))
    page(text(12 + len(str(n)) * 11.5 + 3, 25.5, title, 6.2, 700))
    y = 36
    if need_parts:
        page(text(12, y, 'Parts', 3.2, 700, fill=GREY)); y += 3
        for letter, qty, size in need_parts:
            page(badge(15.6, y + 3.6, letter))
            page(text(21.5, y + 5, f'× {qty}', 4, 700))
            page(text(33, y + 5, size, 3.2, fill=GREY))
            y += 9
        y += 2
    if need_hw:
        page(text(12, y, 'Hardware', 3.2, 700, fill=GREY)); y += 3
        for kind, qty in need_hw:
            h = HW[kind]
            page(code_badge(14.6, y + 4, h['code']))
            page(text(19.5, y + 5.4, f'{qty}×', 4, 700))
            s = min(0.28, 34 / h['length'])
            page(h['draw'](29, y + 4, s))
            page(text(19.5, y + 10.2, h['name'], 2.8, fill=GREY))
            y += 13.5
        y += 1
    if tools:
        page(text(12, y, 'Drill', 3.2, 700, fill=GREY)); y += 2.5
        for t in tools:
            if isinstance(t, tuple) and t[0] == 'bit':
                page(bit(12, y, t[1], t[2] if len(t) > 2 else '')); y += 10.5
            elif t == 'spanner':
                page(spanner(12, y)); y += 11
            elif isinstance(t, tuple) and t[0] == 'socket':
                page(spanner(12, y, t[1]).replace('mm spanner × 2', 'mm socket or spanner')); y += 11
            elif t == 'countersink':
                page(f'<path d="M12,{y + 1.5} l8.6,0 l-4.3,6 z" fill="white" stroke="{INK}" stroke-width="0.45"/>'
                     + text(23, y + 6, 'countersink', 3.2)); y += 10.5
    if glued is not None:
        page(glue(12, y, 9, no=not glued)); y += 12
    if people:
        page(two_people(12, y, 9)); y += 13
    if twice:
        page(times(W - 22, 22, 2, 8))
        page(text(W - 32, 23.8, 'Make two frames', 3.6, 700, 'end'))
    return y


# ---------------- 2D maps ----------------
def face_map(page, x, y, w, W_mm, H_mm, dots=(), holes=(), bands=(), vlines=(), hlines=(),
             xs=(), ys=(), title='', origin_note='', ys_from='top', label=None, fill=WOOD, max_h=None):
    """A flat view of one face, with screw dots and measurements from the top-left corner."""
    s = w / W_mm
    if max_h and H_mm * s > max_h:
        s = max_h / H_mm
        w = W_mm * s
    h = H_mm * s
    X = lambda v: x + v * s
    Y = (lambda v: y + v * s) if ys_from == 'top' else (lambda v: y + h - v * s)
    if title:
        page(text(x, y - 11.5, title, 3.6, 700))
    page(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="{INK}" stroke-width="0.4"/>')
    for (a, b, lab) in bands:  # grey bands for parts seen behind or across
        page(f'<rect x="{x:.2f}" y="{min(Y(a), Y(b)):.2f}" width="{w:.2f}" height="{abs(Y(b) - Y(a)):.2f}" fill="url(#hatch)" stroke="{INK}" stroke-width="0.25"/>')
        if lab:
            page(text(x + w / 2, (Y(a) + Y(b)) / 2 + 1.2, lab, 3.2, 700, 'middle', GREY))
    for v in vlines:
        page(line(X(v), y, X(v), y + h, 0.25, GREY, '1.5 1'))
    for v in hlines:
        page(line(x, Y(v), x + w, Y(v), 0.25, GREY, '1.5 1'))
    for (hx, hy, d) in holes:
        page(f'<circle cx="{X(hx):.2f}" cy="{Y(hy):.2f}" r="{d / 2 * s:.2f}" fill="white" stroke="{INK}" stroke-width="0.4"/>')
    for (dx, dy) in dots:
        page(f'<circle cx="{X(dx):.2f}" cy="{Y(dy):.2f}" r="1.05" fill="{INK}"/>')
    # Ordinate measurements. Labels that would touch move up (or left) a row.
    rows = []
    for v in sorted(xs):
        half = len(fmt(v)) * 0.9 + 0.8
        row = next((i for i, last in enumerate(rows) if X(v) - half > last), len(rows))
        if row == len(rows):
            rows.append(-1e9)
        rows[row] = X(v) + half
        ty = y - 4 - row * 3.6
        page(line(X(v), y - 0.8, X(v), ty + 1.1, 0.25))
        page(text(X(v), ty, fmt(v), 2.9, 700, 'middle'))
    cols = []
    for v in sorted(ys, key=Y):
        col = next((i for i, last in enumerate(cols) if Y(v) - 1.8 > last), len(cols))
        if col == len(cols):
            cols.append(-1e9)
        cols[col] = Y(v) + 1.8
        tx = x - 4 - col * 8
        page(line(x - 0.8, Y(v), tx + 0.8, Y(v), 0.25))
        page(text(tx, Y(v) + 1, fmt(v), 2.9, 700, 'end'))
    page(f'<circle cx="{x:.2f}" cy="{y if ys_from == "top" else y + h:.2f}" r="1.1" fill="#c0271d"/>')
    if origin_note:
        page(text(x, (y + h + 5) if ys_from == 'top' else y - 1.5, origin_note, 2.9, fill='#c0271d')
             if ys_from == 'top' else text(x, y + h + 5, origin_note, 2.9, fill='#c0271d'))
    if label:
        page(text(x + w / 2, y + h / 2 + 1.5, label, 4.2, 700, 'middle', GREY))
    return x, y, w, h, s


def fmt(v):
    return f'{v:g}' if abs(v - round(v)) > 0.01 else str(int(round(v)))


# ============================ pages ============================
pages = []
FOOT = 'Workbench 1600 × 900 × 850 · all sizes in mm'


def new_page(footer=True):
    p = Page()
    pages.append((p, FOOT if footer else ''))
    return p


# ---- cover ----
p = new_page(footer=False)
Fig(p, 's10_done', 92, 38, w=196)
p(text(14, 40, 'WORKBENCH', 15, 800, extra='letter-spacing="0.6"'))
p(text(14, 50, '1600 × 900 × 850 mm', 6, 400))
p(text(14, 58, 'Pine frame, plywood top and shelf, levelling casters', 4.2, 400, fill=GREY))
p(two_people(14, 150, 11))
p(text(14, 178, 'Step-by-step build guide', 3.4, fill=GREY))

# ---- before you start ----
p = new_page()
p(text(12, 24, 'Before you start', 9, 700))
tools = [
    ('Circular saw and a straight guide board', 'or a mitre saw for the pine'),
    ('Drill/driver and a second driver if you have one', ''),
    ('Drill bits: ⌀4, ⌀6, ⌀25 spade', ''),
    ('⌀10 long bit, at least 150 mm of cutting length', 'auger or spade with extension. It must go through 90 mm of pine'),
    ('Countersink bit', ''),
    ('Two 13 mm spanners, or socket + spanner', 'for the M8 nuts'),
    ('10 mm socket or spanner', 'for the caster screws'),
    ('4 clamps, 150 mm opening or more', ''),
    ('Tape, square, pencil, sandpaper', ''),
    ('Glasses, hearing protection, dust mask', 'the pine is H3 treated. Mask on when cutting, sweep up, don\'t burn offcuts'),
]
y = 38
p(text(12, y, 'Tools', 4.6, 700)); y += 7
for t, note in tools:
    p(f'<rect x="12" y="{y - 3}" width="3.2" height="3.2" fill="none" stroke="{INK}" stroke-width="0.35"/>')
    p(text(18, y, t, 3.8, 600))
    if note:
        p(text(18, y + 4.2, note, 3.1, fill=GREY)); y += 4
    y += 7.5
p(two_people(160, 36, 11))
p(para(160, 52, 125, 30, 'You need a helper from <b>step 6</b> on. Two frames standing up are floppy until the cross rails go in.', 4.2))
p(text(160, 92, 'Try the height first', 4.6, 700))
p(para(160, 96, 125, 34, 'Put a board on something stable at <b>850 mm</b> and pretend to saw, drill and sand. '
                         'The casters let you fine-tune it by about 5 mm either way, no more.', 4.2))
p(text(160, 136, 'Colours in the pictures', 4.6, 700))
p(f'<rect x="160" y="141" width="14" height="8" fill="{WOOD}" stroke="{INK}" stroke-width="0.6"/>')
p(text(178, 146.5, 'add this now', 3.8))
p(f'<rect x="160" y="153" width="14" height="8" fill="#e6e6e6" stroke="{GREY}" stroke-width="0.35"/>')
p(text(178, 158.5, 'already done', 3.8))
p(para(160, 168, 125, 30, 'This is a DIY bench for general jobs. Nobody has load-tested it. '
                          'Don\'t stand on it, and fit big vices or machines only after checking the fixings.', 3.4))

# ---- shopping list ----
p = new_page()
p(text(12, 24, 'Shopping list', 9, 700))
p(text(12, 32, 'Bunnings prices, September 2026. Item numbers (I/N) work at any Bunnings.', 3.6, fill=GREY))
SHOP = [
    dict(item='H3 treated pine 90 × 45, 4.8 m', qty=4, each=44.11, inum='8032180', note='ask the desk to cut each in half'),
    dict(item='Marine AA ply 2440 × 1220 × 18', qty=1, each=149.00, inum='0488096', note='top and rear brace'),
    dict(item='CD ply 2400 × 1200 × 12', qty=1, each=46.00, inum='0354353', note='shelf and end panels'),
    dict(item='Zenith M8 × 120 galv bolt + nut', qty=16, each=1.38, inum='2448937', note='sold singly'),
    dict(item='Zenith M8 flat washer, 22 pack', qty=2, each=4.87, inum='2420275'),
    dict(item='Buildex 14G × 100 batten screws, 25 pack', qty=2, each=12.95, inum='0890590', note='need 32'),
    dict(item='Buildex 14G × 75 batten screws, 25 pack', qty=1, each=11.85, note='need 20'),
    dict(item='Zenith 8G × 40 countersunk screws, 100 pack', qty=1, each=11.68, note='need 76'),
    dict(item='Zenith M6 × 40 galv coach screw', qty=16, each=0.42, inum='2310078', note='for the casters, sold singly'),
    dict(item='Selleys Aquadhere Exterior PVA, 500 mL', qty=1, each=24.50),
    dict(item='POWERTEC 17300 levelling casters, 4 pack', qty=1, each=115.51, note='Amazon'),
]
TOOLS = [
    dict(item='Craftright 200 mm auger bits, 8/10/12', each=9.98, inum='6350166'),
    dict(item='Craftright spade bits, 8 pc with 25 mm', each=9.98, inum='0189426'),
    dict(item='Craftright countersink set, 3 pc', each=6.91, inum='6360320'),
]
y = 44
SHOP_TOTAL = 0
for r in SHOP:
    t = r['qty'] * r['each']
    SHOP_TOTAL += t
    p(f'<rect x="12" y="{y - 3.2}" width="3.4" height="3.4" fill="none" stroke="{INK}" stroke-width="0.35"/>')
    p(text(18, y, r['item'], 3.4, 600))
    sub = ' · '.join(v for v in (r.get('inum') and f"I/N {r['inum']}", r.get('note')) if v)
    if sub:
        p(text(18, y + 3.5, sub, 2.7, fill=GREY))
    p(text(150, y, f"{r['qty']} ×" if r['qty'] > 1 else '', 3.2, anchor='end', fill=GREY))
    p(text(168, y, f"${r['each']:.2f}" if r['qty'] > 1 else '', 3.2, anchor='end', fill=GREY))
    p(text(190, y, f'${t:.2f}', 3.4, 700, 'end'))
    y += 7.6 if sub else 5.6
p(line(12, y - 3, 190, y - 3, 0.3))
p(text(12, y + 2, 'Total', 3.8, 700))
p(text(190, y + 2, f'${SHOP_TOTAL:.2f}', 3.8, 700, 'end'))
p(para(200, 40, 86, 150,
       '<b>Pine.</b> Four 4.8 m lengths, each cut in half at the desk so they fit in the car. '
       'Page 6 shows what comes out of each 2.4 m half.<br/><br/>'
       '<b>Plywood.</b> One sheet of each. Page 7 shows the cuts. Ask the desk to make the long cuts if you don\'t have a track saw.<br/><br/>'
       '<b>Tools you may not have:</b><br/>%s' % '<br/>'.join(
           f"{t['item']}: ${t['each']:.2f}" + (f" (I/N {t['inum']})" if t.get('inum') else '') for t in TOOLS), 3.3))

# ---- parts ----
p = new_page()
p(text(12, 24, 'Parts', 9, 700))
p(text(12, 32, 'Cut these first. Pages 6 and 7 show how they come out of the pine and plywood.', 3.6, fill=GREY))
PARTLIST = [('A', 1, '1600 × 900 × 18 marine ply', 'Top'), ('B', 4, '1500 pine', 'Long rail'),
            ('C', 4, '743 pine', 'Leg post'), ('D', 4, '455 pine', 'Leg spacer'),
            ('E', 4, '108 pine', 'Foot'), ('F', 8, '710 pine', 'Cross rail'),
            ('G', 1, '1316 × 800 × 12 ply', 'Shelf'), ('H', 2, '800 × 533 × 12 ply', 'End panel'),
            ('J', 1, '1500 × 320 × 18 marine ply', 'Rear brace')]
for i, (L, q, size, name) in enumerate(PARTLIST):
    cx, cy = 12 + (i % 3) * 92, 40 + (i // 3) * 54
    p(f'<rect x="{cx}" y="{cy}" width="88" height="50" rx="2" fill="#fafafa" stroke="{LIGHT}" stroke-width="0.4"/>')
    Fig(p, f'part_{L}', cx + 36, cy + 4, w=50)
    p(badge(cx + 8, cy + 9, L, 5))
    p(text(cx + 4, cy + 22, f'{q}×', 6, 700))
    p(text(cx + 4, cy + 30, name, 3.4, 700))
    p(para(cx + 4, cy + 32, 30, 16, size, 3.1))

# ---- hardware ----
p = new_page()
p(text(12, 24, 'Hardware', 9, 700))
p(text(12, 32, 'Drawn at real size when printed on A4 at 100%. Hold a screw against the page to check.', 3.6, fill=GREY))
counts = M.audit()['counts']
HW_ROWS = [('bolt', counts['bolt'], 'Step 4. ⌀10 hole through rail and post.'),
           ('washer', 2 * counts['bolt'], 'One under the bolt head, one under the nut.'),
           ('s100', counts['s100'], 'Cross rails. ⌀6 through the long rail, ⌀4 pilot into the cross rail.'),
           ('s75', counts['s75'], 'Leg spacers and feet. ⌀6 through, ⌀4 pilot into the post.'),
           ('s40', counts['s40'], 'Plywood. ⌀4 through the ply, countersink, then drive.'),
           ('coach', counts['coach'], 'Casters, 4 each. ⌀4 pilot 40 deep into the leg end.')]
y = 45
for kind, qty, note in HW_ROWS:
    h = HW[kind]
    p(code_badge(15, y, h['code'], 3.2))
    p(text(22, y + 1.6, f'{qty}×', 5, 700))
    p(h['draw'](40, y))
    p(text(40 + h['length'] + 8 if kind != 'washer' else 70, y - 1, h['name'], 3.8, 700))
    p(text(40 + h['length'] + 8 if kind != 'washer' else 70, y + 4, note, 3.1, fill=GREY))
    y += 23
p(text(22, y, 'Plus: wood glue and 4 POWERTEC 17300 casters. The packs have spares.', 3.6, fill=GREY))

# ---- cutting the pine ----
KERF = 3
PINE_HALF = M.PINE_HALF
PINE_PLAN = M.PINE_PLAN
got = {}
for pl in PINE_PLAN:
    used = sum(L for _, L in pl['cuts']) + KERF * (len(pl['cuts']) - 1)
    assert used <= PINE_HALF, pl
    pl['spare'] = PINE_HALF - used
    for letter, _ in pl['cuts']:
        got[letter] = got.get(letter, 0) + pl['count']
assert got == dict(B=4, C=4, D=4, E=4, F=8), got

p = new_page()
p(text(12, 24, 'Cutting the pine', 9, 700))
p(text(12, 32, 'Eight 2.4 m halves from four 4.8 m lengths. Measure each piece from a square end and write its letter on it.', 3.6, fill=GREY))
sc = 230 / 2400
y = 54
for pl in PINE_PLAN:
    p(text(14, y - 6, f"{pl['count']} ×  2400", 4.2, 700))
    p(f'<rect x="14" y="{y}" width="{PINE_HALF * sc:.2f}" height="11" fill="url(#hatch)" stroke="{INK}" stroke-width="0.3"/>')
    x = 14
    for letter, L in pl['cuts']:
        p(f'<rect x="{x:.2f}" y="{y}" width="{L * sc:.2f}" height="11" fill="{WOOD}" stroke="{INK}" stroke-width="0.45"/>')
        if L * sc > 18:
            p(badge(x + 5.5, y + 5.5, letter, 3.4))
            p(text(x + 11, y + 7, L, 3.6, 700))
        else:
            p(badge(x + L * sc / 2, y - 4, letter, 2.8))
            p(text(x + L * sc / 2, y + 7, L, 3.1, 700, 'middle'))
        x += (L + KERF) * sc
    p(text(14 + PINE_HALF * sc + 4, y + 7, f"{pl['spare']} spare", 3.2, fill=GREY))
    y += 34
p(para(14, y - 6, 240, 20, 'Each half in the second row gives one cross rail F plus a full leg set: C, D and E. '
       'Cut a <b>380 spacer stick</b> from any offcut. Step 6 uses it to space the cross rails.', 3.6))
p(check_box(14, y + 14, 150, 26, ['24 pine pieces: 4 B, 4 C, 4 D, 4 E, 8 F',
                                  'Every piece labelled with its letter']))

# ---- cutting the plywood ----
p = new_page()
p(text(12, 24, 'Cutting the plywood', 9, 700))
p(text(12, 32, 'One sheet of each. Support both sides of every cut so the saw doesn\'t pinch. Numbers show the cut order.', 3.6, fill=GREY))
sc = 0.052


def piece(x, y, W, Hh, title, parts, cuts, note):
    p(text(x, y - 4, title, 3.8, 700))
    p(f'<rect x="{x}" y="{y}" width="{W * sc:.2f}" height="{Hh * sc:.2f}" fill="url(#hatch)" stroke="{INK}" stroke-width="0.4"/>')
    for (L, px, py, pw, ph) in parts:
        p(f'<rect x="{x + px * sc:.2f}" y="{y + py * sc:.2f}" width="{pw * sc:.2f}" height="{ph * sc:.2f}" fill="{WOOD}" stroke="{INK}" stroke-width="0.5"/>')
        cy = y + (py + ph / 2) * sc
        if ph * sc > 12:
            p(badge(x + (px + pw / 2) * sc, cy - 2.5, L, 3.2))
            p(text(x + (px + pw / 2) * sc, cy + 5, f'{pw} × {ph}', 3, 700, 'middle'))
        else:
            p(badge(x + px * sc + 5, cy, L, 2.8))
            p(text(x + px * sc + 10, cy + 1.1, f'{pw} × {ph}', 3, 700))
    for i, (x1, y1, x2, y2) in enumerate(cuts):
        X1, Y1, X2, Y2 = x + x1 * sc, y + y1 * sc, x + x2 * sc, y + y2 * sc
        p(line(X1, Y1, X2, Y2, 0.6, '#c0271d', '2 1'))
        p(f'<circle cx="{X1:.2f}" cy="{Y1:.2f}" r="2.4" fill="#c0271d"/>' + text(X1, Y1 + 1.05, i + 1, 2.8, 700, 'middle', 'white'))
    p(para(x, y + Hh * sc + 2, W * sc, 20, note, 3.2))


piece(14, 46, 2440, 1220, '2440 × 1220 · 18 mm marine ply',
      [('A', 0, 0, 1600, 900), ('J', 0, 903, 1500, 317)],
      [(0, 900, 2440, 900), (1600, 0, 1600, 900), (1500, 903, 1500, 1220)],
      '<b>Three cuts.</b> Rip at 900, cut A to 1600, then cut the strip to 1500 for J. '
      'J is whatever the strip measures, about 317 to 320. That\'s fine.')
piece(152, 46, 2400, 1200, '2400 × 1200 · 12 mm CD ply',
      [('G', 0, 0, 1316, 800), ('H', 1319, 0, 533, 800), ('H', 1855, 0, 533, 800)],
      [(0, 800, 2400, 800), (1316, 0, 1316, 800), (1852, 0, 1852, 800), (2388, 0, 2388, 800)],
      '<b>Four cuts.</b> Rip at 800, then cut G at 1316 and two H at 533.')
p(para(14, 150, 120, 30, '<b>Spare:</b> 837 × 900 and 937 × 317 of the 18 mm, and a 2400 × 397 strip of the 12 mm. Good for a tool shelf or drawer later.', 3.2))
p(check_box(152, 150, 110, 26, ['5 panels: A, G, J and two H', 'H is 800 × 533, not 800 × 800']))

# ============ assembly steps ============
LEG_Y = [55, 85, 260, 410, 560]
LEG_X = [25, 65, 25, 65, 25]

# Step 1
p = new_page()
step_head(p, 1, 'Lay out the posts', [('C', 2, '743')], twice=True)
f = Fig(p, 's1_posts', 70, 36, w=210)
f.overlays(label_shift=(-6, -7))
p(para(70, 176, 210, 24, 'Lay two posts <b>C</b> flat on a level floor, parallel. <b>Outside edges 1500 apart.</b> '
       'Ends lined up.', 4.6))

# Step 2
p = new_page()
step_head(p, 2, 'Lay the rails and fillers on top', [('B', 2, '1500'), ('D', 2, '455'), ('E', 2, '108')], twice=True)
f = Fig(p, 's1_layer', 64, 30, w=215)
f.overlays(label_shift=(6, -7))
p(para(70, 164, 150, 36, 'Stack on each post, from the foot end: <b>E, B, D, B</b>. It fills the post exactly. '
       'Rail ends flush with the post edges. <b>No glue yet.</b>', 4.4))
# diagonal check icon
dx, dy = 232, 160
p(f'<rect x="{dx}" y="{dy}" width="40" height="24" fill="none" stroke="{INK}" stroke-width="0.6"/>')
p(line(dx, dy, dx + 40, dy + 24, 0.35, INK, '1.4 1') + line(dx, dy + 24, dx + 40, dy, 0.35, INK, '1.4 1'))
p(text(dx + 20, dy + 30, 'Diagonals equal, then clamp', 3.3, 700, 'middle'))

# Step 3
p = new_page()
step_head(p, 3, 'Glue and screw the fillers', [], [('s75', 10)], [('bit', 6, 'through'), ('bit', 4, 'pilot')], twice=True, glued=True)
f = Fig(p, 's2_glue', 60, 30, w=150)
f.overlays()
zoom(p, 'z2_leg', 243, 72, 38, target=f.point('zoom'))
# Leg map, drawn lying down like the frame: foot end on the left.
mx, my = 70, 150
p(text(mx, my - 12, 'Screws on each leg, outside face', 3.6, 700))
_, _, lw, lh, ls = face_map(p, mx, my, 150, 743, 90, dots=[(z, x) for x, z in zip(LEG_X, LEG_Y)],
                            bands=[], vlines=[108, 198, 653], xs=LEG_Y, ys=[25, 65], fill=WOOD)
for lab, a0, a1 in (('E', 0, 108), ('B', 108, 198), ('D', 198, 653), ('B', 653, 743)):
    p(f'<rect x="{mx + a0 * ls:.2f}" y="{my + lh + 1.5:.2f}" width="{(a1 - a0) * ls:.2f}" height="4.5" '
      f'fill="{WOOD if lab in "DE" else "url(#hatch)"}" stroke="{INK}" stroke-width="0.25"/>')
    p(text(mx + (a0 + a1) / 2 * ls, my + lh + 5, lab, 3, 700, 'middle'))
p(text(mx, my + lh + 10, 'foot end', 2.9, fill='#c0271d'))
p(text(mx + lw, my + lh + 10, 'top end', 2.9, anchor='end', fill=GREY))
p(text(mx + lw + 3, my + 1.5, 'rail-end edge', 2.9, fill='#c0271d'))
p(para(12, 118, 52, 60, 'Do one piece at a time. Lift it, spread glue on its underside, put it back, screw it. '
       '<b>5 screws per leg</b>: 2 in E, 3 in D. Wipe off squeeze-out.', 3.8))

# Step 4
p = new_page()
step_head(p, 4, 'Bolt the rails to the posts', [], [('bolt', 8), ('washer', 16)], [('bit', 10, 'long, straight through'), 'spanner'], twice=True)
f = Fig(p, 's3_bolts', 60, 28, w=150)
f.overlays()
zoom(p, 'z3_bolt', 243, 68, 36, target=f.point('zoom'))
# Bolt map: the last 200 of a rail, seen from outside, rail end on the right.
mx, my = 204, 128
p(text(mx, my - 12, 'Same at all 8 rail ends', 3.6, 700))
_, _, bw, bh, bs = face_map(p, mx, my, 70, 200, 90, holes=[(155, 25, 10), (155, 65, 10)], ys=[25, 65], fill=WOOD)
p(line(mx + 110 * bs, my, mx + 110 * bs, my + bh, 0.3, GREY, '1.2 1'))
p(f'<path d="M{mx - 0.1},{my - 0.5} l1.6,{bh * 0.25:.2f} l-3.2,{bh * 0.25:.2f} l3.2,{bh * 0.25:.2f} l-1.6,{bh * 0.25 + 1:.2f}" '
  f'fill="white" stroke="white" stroke-width="1.2"/>')
p(dim(mx + 155 * bs, my - 4, mx + 200 * bs, my - 4, '45', 3.2, ext=[((mx + 155 * bs, my + 25 * bs), (mx + 155 * bs, my - 5.5))]))
p(text(mx + 55 * bs, my + bh + 4.5, 'rail B', 3, 700, 'middle', GREY))
p(text(mx + 155 * bs, my + bh + 4.5, 'over the post', 3, 700, 'middle', GREY))
p(text(mx + bw + 2, my + 2, 'rail end', 2.9, fill=GREY))
p(para(mx, my + bh + 7, 82, 20, '25 and 65 are measured from the rail edge nearest the <b>top end</b> of the post.', 3.2))
p(para(62, 158, 132, 44, 'Rest the frame on offcuts so the bit can come out underneath. Drill <b>⌀10 straight through</b> rail and post. '
       'Washer under the head, washer under the nut. Tighten firmly without crushing the wood.', 4.2))

# Step 5: casters, frame still lying flat
p = new_page()
step_head(p, 5, 'Screw on the casters', [], [('coach', 8)], [('bit', 4, 'pilot, 40 deep'), ('socket', 10)], twice=True)
f = Fig(p, 's35_casters', 60, 26, w=150)
f.overlays()
zoom(p, 'z35_caster', 246, 65, 31, target=f.point('zoom'))
mx, my = 222, 112
p(text(mx - 8, my - 12, 'Leg end, seen from below', 3.6, 700))
_, _, ew, eh, es = face_map(p, mx, my, 44, 90, 90, dots=[(x, y) for x in (16.5, 73.5) for y in (16.5, 73.5)],
                            vlines=[45], xs=[16.5, 73.5], ys=[16.5, 73.5], fill=WOOD)
p(f'<rect x="{mx + 8.5 * es:.2f}" y="{my + 8.5 * es:.2f}" width="{73 * es:.2f}" height="{73 * es:.2f}" fill="none" stroke="{INK}" stroke-width="0.35" stroke-dasharray="1.5 1"/>')
p(text(mx + 22.5 * es, my + eh + 4.5, 'C', 3, 700, 'middle', GREY))
p(text(mx + 67.5 * es, my + eh + 4.5, 'E', 3, 700, 'middle', GREY))
p(para(mx - 8, my + eh + 7, 70, 20, 'Plate centred on the leg. Dashed = plate outline.', 3.1))
p(para(62, 160, 140, 36, 'Centre a caster on each leg end. Point the ratchet lever <b>outwards</b> so you can reach it later. '
       'Drill ⌀4 pilots 40 deep through the plate holes, then drive the coach screws.', 4.1))
p(f'<rect x="206" y="180" width="80" height="16" rx="2" fill="{INK}"/>')
p(para(209, 182.5, 76, 14, '<span style="color:white"><b>Now repeat steps 1 to 5</b> for the second frame.</span>', 4.0))

# Step 6
p = new_page()
step_head(p, 6, 'Join the frames: top cross rails', [('F', 4, '710')], [('s100', 16)], [('bit', 6, 'through'), ('bit', 4, 'pilot')], people=True)
f = Fig(p, 's4_upper', 58, 22, w=140)
f.overlays(label_shift=(-7, -6))
# Plan view of the frame top: where the four cross rails go.
px, py, ps = 205, 50, 80 / 1500
PX = lambda v: px + (v + 750) * ps
PY = lambda v: py + (400 - v) * ps
p(text(px, py - 9, 'Seen from above', 3.6, 700))
for sy in (-1, 1):
    p(f'<rect x="{PX(-750):.2f}" y="{PY(sy * 400 if sy > 0 else -355):.2f}" width="{1500 * ps:.2f}" height="{45 * ps:.2f}" fill="#e6e6e6" stroke="{GREY}" stroke-width="0.25"/>')
    for sx in (-1, 1):
        x0 = 660 if sx > 0 else -750
        y0 = 355 if sy > 0 else -310
        p(f'<rect x="{PX(x0):.2f}" y="{PY(y0):.2f}" width="{90 * ps:.2f}" height="{45 * ps:.2f}" fill="#9a9a9a" stroke="{INK}" stroke-width="0.25"/>')
for xc in M.XR_X:
    p(f'<rect x="{PX(xc - 22.5):.2f}" y="{PY(355):.2f}" width="{45 * ps:.2f}" height="{710 * ps:.2f}" fill="{WOOD}" stroke="{INK}" stroke-width="0.4"/>')
gy = PY(0)
for a, b in ((-615, -235), (-190, 190), (235, 615)):
    p(dim(PX(a), gy, PX(b), gy, '380', 3.2))
p(line(PX(-705), PY(-332), PX(-705) - 3, PY(-332) + 9, 0.3))
p(text(PX(-705) - 3, PY(-332) + 12, 'leg', 2.9, 700, 'middle'))
p(text(PX(750), PY(-400) + 5, 'front', 2.9, anchor='end', fill=GREY))
p(para(px, PY(-400) + 14, 84, 20, 'End rails <b>touch the legs</b>. Use the 380 stick between the others.', 3.3))
mx, my = 122, 158
XR = [112.5, 537.5, 962.5, 1387.5]
p(text(mx, my - 12, 'Screw positions on each long rail B (outside face)', 3.6, 700))
face_map(p, mx, my, 164, 1500, 90, dots=[(x, z) for x in XR for z in (25, 65)],
         holes=[(45, 25, 10), (45, 65, 10), (1455, 25, 10), (1455, 65, 10)],
         vlines=XR, xs=[112, 538, 962, 1388], ys=[25, 65], fill=WOOD)
p(text(mx + 82, my + 90 * 164 / 1500 + 5.5, 'dots = screws · circles = bolts already fitted', 2.9, anchor='middle', fill=GREY))
p(para(12, 140, 92, 56, 'Stand both frames up, rails facing out. A helper holds them while you clamp the first cross rail. '
       'Tops flush. <b>2 screws per end</b>, through the long rail into the cross rail.', 4.1))

# Step 7
p = new_page()
step_head(p, 7, 'Bottom cross rails', [('F', 4, '710')], [('s100', 16)], [('bit', 6, 'through'), ('bit', 4, 'pilot')], people=True)
f = Fig(p, 's5_lower', 62, 22, w=160)
f.overlays(label_shift=(8, -6))
p(para(62, 160, 120, 40, 'Same as step 6, on the bottom rails. Tilt each cross rail to get it past the top ones. '
       'Same screw positions: 25 and 65 down from the top edge of the rail.', 4.2))
dx, dy = 206, 150
p(text(dx, dy - 4, 'Then square it up', 3.8, 700))
p(f'<rect x="{dx}" y="{dy}" width="56" height="30" fill="none" stroke="{INK}" stroke-width="0.6"/>')
p(line(dx, dy, dx + 56, dy + 30, 0.35, INK, '1.4 1') + line(dx, dy + 30, dx + 56, dy, 0.35, INK, '1.4 1'))
p(f'<rect x="{dx + 19}" y="{dy + 11.5}" width="18" height="7" fill="white"/>')
p(text(dx + 28, dy + 16.6, 'A = B', 4.2, 700, 'middle'))
p(para(dx, dy + 33, 80, 20, 'Measure corner to corner across the top. Push the frame until both match.', 3.3))

# Step 8
p = new_page()
step_head(p, 8, 'Slide in the shelf', [('G', 1, '1316 × 800')], [('s40', 14)], [('bit', 4, 'through ply'), 'countersink'], glued=False)
f = Fig(p, 's6_shelf', 58, 20, w=160)
f.overlays(label_shift=(8, -8))
mx, my = 222, 60
s = 60 / 1316
face_map(p, mx, my, 60, 1316, 800, dots=[(x, y) for x in (233, 658, 1083) for y in (22.5, 777.5)] +
         [(x, y) for x in (20.5, 445.5, 870.5, 1295.5) for y in (200, 600)],
         xs=[20, 233, 445, 658, 871, 1083, 1296], ys=[22, 200, 600, 778], title='Shelf, seen from above', fill=WOOD)
p(text(mx, my + 800 * s + 5, 'front edge', 2.9, fill=GREY))
p(para(62, 160, 150, 40, 'Slide <b>G</b> in from the front, over the bottom rails. It fits between the legs with 2 mm to spare, and its edges line up with the rails. '
       'Screw it down into the rails. No glue, so it can come out later.', 4.2))

# Step 9
p = new_page()
step_head(p, 9, 'End panels', [('H', 2, '800 × 533')], [('s40', 32)], [('bit', 4, 'through ply'), 'countersink'], glued=True)
f = Fig(p, 's7_ends', 58, 20, w=165)
f.overlays(label_shift=(6, -8))
mx, my = 226, 60
face_map(p, mx, my, 56, 800, 533, dots=[(x, y) for x in (22.5, 67.5, 732.5, 777.5) for y in (115, 225, 375, 505)],
         xs=[22.5, 67.5, 732.5, 777.5], ys=[115, 225, 375, 505], title='Each panel, outside face', fill=WOOD)
p(text(mx + 28, my + 533 * 56 / 800 + 5, '800 runs front to back', 2.9, anchor='middle', fill=GREY))
p(para(62, 160, 150, 40, 'Top edge <b>flush with the frame top</b>. The bottom edge lines up with the shelf. '
       'Check the frame is square, glue where the panel touches the legs, then screw.', 4.2))
p(check_box(226, 120, 60, 30, ['800 goes front to back', 'Top edge flush', 'Every screw hits a leg']))

# Step 10
p = new_page()
step_head(p, 10, 'Rear brace', [('J', 1, '1500 × 320')], [('s40', 12)], [('bit', 25, 'spade, 4 holes'), ('bit', 4, 'through ply'), 'countersink'], glued=True)
f = Fig(p, 's8_rear', 60, 18, w=160)
f.overlays(label_shift=(-8, -8))
mx, my = 110, 158
rear_dots = [(x, 18) for x in (75, 300, 600, 900, 1200, 1425)] + [(x, y) for x in (45, 1455) for y in (143, 218, 293)]
face_map(p, mx, my - 6, 160, 1500, 320, dots=rear_dots, holes=[(45, 25, 25), (45, 65, 25), (1455, 25, 25), (1455, 65, 25)],
         xs=[45, 75, 300, 600, 900, 1200, 1425, 1455], ys=[18, 25, 65, 143, 218, 293],
         title='Brace J, outside face', fill=WOOD)
p(para(12, 150, 92, 50, '<b>First drill the four ⌀25 holes</b> so J sits flat over the bolt heads. '
       'Then glue and screw it to the <b>back</b>, top edge flush.', 4.1))

# Step 11
p = new_page()
step_head(p, 11, 'Tabletop', [('A', 1, '1600 × 900 × 18')], [('s40', 18)], [('bit', 4, 'through ply'), 'countersink'], glued=False, people=True)
f = Fig(p, 's9_top', 58, 16, w=160)
f.overlays(label_shift=(8, -8))
mx, my = 222, 60
top_dots = [(x, y) for x in (225, 510, 800, 1090, 1375) for y in (72.5, 827.5)] + \
           [(x, y) for x in (162.5, 587.5, 1012.5, 1437.5) for y in (200, 700)]
face_map(p, mx, my, 64, 1600, 900, dots=top_dots, vlines=[162.5, 587.5, 1012.5, 1437.5], hlines=[72.5, 827.5],
         xs=[162, 225, 510, 588, 800, 1012, 1090, 1375, 1438], ys=[72, 200, 700, 828], title='Top, seen from above', fill=WOOD)
p(text(mx, my + 900 * 64 / 1600 + 5, 'front edge', 2.9, fill=GREY))
p(para(62, 160, 150, 40, 'Centre <b>A</b> on the frame, best face up. It overhangs about 50 at the front and ends. '
       '<b>Screw only, no glue</b>, so you can replace the top when it\'s worn out.', 4.2))
p(check_box(222, 112, 64, 34, ['Screws hit the rails', 'Heads flush or just below', 'Top is about 850 off the floor']))

# Step 11 done
p = new_page()
p(text(12, 27, '12', 20, 700))
p(text(38, 25.5, 'Finish and check', 6.2, 700))
Fig(p, 's10_done', 100, 20, w=185)
p(check_box(12, 40, 84, 118, [
    'Sand sharp edges and corners',
    'All four caster feet are down and the bench doesn\'t rock',
    'Push it both ways. Nothing moves or creaks',
    'No sharp bolt ends where hands go',
    'Re-tighten all 16 nuts after 2 to 3 weeks. New timber shrinks as it dries',
    'Don\'t stand on the bench',
], 'Before you use it'))
p(para(12, 166, 270, 30, '<b>Park it.</b> Ratchet all four feet down until the wheels just lift and the bench stops rocking. '
       'The top should sit at about 850. Measure it and even it up with the ratchets. '
       '<b>To move it</b>, ratchet the feet up, roll it, and park it again before you work.', 3.8))


# ---------------- write ----------------
CSS = ('@page{size:297mm 210mm;margin:0}html,body{margin:0;padding:0;background:#ddd}'
       '.page{width:297mm;height:210mm;overflow:hidden;background:white;page-break-after:always;break-after:page;margin:0 auto}'
       '@media screen{.page{margin:6mm auto;box-shadow:0 1px 6px rgba(0,0,0,.2)}}')


def doc(body, title='Workbench build guide'):
    return f'<!doctype html><html><head><meta charset="utf-8"><title>{title}</title><style>{CSS}</style></head><body>{body}</body></html>'


all_pages = []
for i, (pg, foot) in enumerate(pages, 1):
    svg = pg.svg(f'{foot}   ·   {i}' if foot else '')
    all_pages.append(f'<div class="page">{svg}</div>')
    (OUT / f'page-{i:02d}.html').write_text(doc(f'<div class="page">{svg}</div>'))
(OUT / 'guide.html').write_text(doc(''.join(all_pages)))
print(len(pages), 'pages; shopping total', f'{SHOP_TOTAL:.2f}')
