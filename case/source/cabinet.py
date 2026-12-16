"""Desk arcade cabinet, Gift 4/24. Parametric, manifold3d.

Run:  python cabinet.py  -> print-ready STLs, two .3mf plates (fit test, full), assembled STLs, self-checks, in ./out/
Needs: numpy trimesh manifold3d

Assembled coordinates, right handed: x = left to right, y = front to back, z = up.

Every dimension of a bought part is tagged:
  [DS]  seller / maker spec sheet or product page (sources in DIMS below)
  [EST] ESTIMATE, no source found. These are what the fit-test plate is for.

  ESP32 board  51.74 x 29, pin rows 25.64 apart     [DS]  ELEGOO listing B0D8T53CQ5 via manuals.plus/asin/B0D8T53CQ5
  OLED module  27.50 x 27.80, active 21.744 x 10.864 [DS]  wiki.52pi.com/index.php?title=s-0018 (GeeekPi = 52Pi)
  KY-023 stick PCB 34 x 26, 32 tall to knob top     [DS]  mantech.co.za/datasheets/products/KY-023-220909A.pdf
  KY-004 btn   PCB 15 x 26, 10 tall overall         [DS]  joy-it.net/en/products/COM-KY004TM
  KY-006 buzz  PCB 18.5 x 15                        [DS]  arduinomodules.info/ky-006-passive-buzzer-module
"""
import math, os, zipfile
import numpy as np, trimesh, manifold3d as m3
from manifold3d import Manifold as M, CrossSection as CS, JoinType
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"); os.makedirs(OUT, exist_ok=True)

ESP = (29.0, 51.74, 1.6)        # [DS] width, length; thickness [EST]
OLED_W, OLED_H = 27.50, 27.80   # [DS]
OLED_PCB_T = 1.2                # [EST]
OLED_GLASS_T = 1.6              # [EST]
WIN_W, WIN_H = 23.6, 13.0       # active area [DS] + ~1 mm each side
WIN_UP = 2.0                    # [EST] active-area centre sits this far above the module centre (header at top)
JOY_W = 26.0                    # [DS]
JOY_PCB_T = 1.6                 # [EST]
JOY_DROP = 15.6                 # [EST] deck underside to joystick PCB top
JOY_HOLE = 24.0                 # [EST] clears the stick dome at full tilt
BTN_W = 15.0                    # [DS]
BTN_DROP = 9.0                  # [EST] deck underside to button PCB top
TACT_H = 5.0                    # [EST] button PCB top to plunger top
BUZ = (15.0, 18.5)              # [DS]

CLR = 0.20
SIDE = 3.0                      # side wall thickness
INT_W = 60.0                    # inside width
W = INT_W + 2 * SIDE
WALL = 2.4
LIP = 1.2                       # frame in front of the inset panels
PT = 2.4                        # inset panel thickness
END = 2.6                       # how much of each panel end hides under the frame

# side profile (y, z), counter-clockwise
A = (4, 0); B = (4, 46); C0 = (-6, 51); C1 = (-6, 56); D = (36, 64); E = (48, 118)
F0 = (31, 123); F1 = (33, 150); G = (86, 150); H = (86, 0)
PROFILE = [A, H, G, F1, F0, E, D, C1, C0, B]
PANELS = {"deck": (C1, D), "bezel": (D, E), "marquee": (F0, F1)}


def rect(x0, x1, y0, y1): return CS.square((x1 - x0, y1 - y0)).translate((x0, y0))
def rrect(x0, x1, y0, y1, r): return rect(x0 + r, x1 - r, y0 + r, y1 - r).offset(r, JoinType.Round, 2.0, 64)
def circle(r, x=0, y=0, n=96): return CS.circle(r, n).translate((x, y))
def prism(cs, z0, z1): return cs.extrude(z1 - z0).translate((0, 0, z0))
def box(x0, x1, y0, y1, z0, z1): return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def affine(m, cols, origin):
    t = np.zeros((3, 4)); t[:, :3] = np.array(cols).T; t[:, 3] = origin
    return m.transform(t.tolist())
def yz_prism(cs, x0, x1):
    """cs drawn in (y, z), extruded along x."""
    return affine(prism(cs, x0, x1), [(0, 1, 0), (0, 0, 1), (1, 0, 0)], (0, 0, 0))
def poly(pts):
    cs = CS([list(pts)])
    return cs if cs.area() > 0 else CS([list(pts)[::-1]])


def frame_of(p0, p1):
    """origin, along-panel unit v, outward normal n (both in yz), length. Profile is CCW in (y,z)."""
    v = np.subtract(p1, p0); L = float(np.hypot(*v)); v = v / L
    n = np.array([-v[1], v[0]])          # deck/bezel/marquee are walked front-bottom to back-top: outward = left
    return np.array(p0, float), v, n, L


def strip(p0, p1, v0, v1, d0, d1):
    """Region along segment p0->p1 from v0 to v1, between depths d0..d1 below the outer surface."""
    o, v, n, _ = frame_of(p0, p1)
    return poly([tuple(o + v * a - n * d) for a, d in ((v0, d0), (v1, d0), (v1, d1), (v0, d1))])


def place_panel(local, name):
    """local: x = width, y = along panel from p0, z = outward from the panel's front face. -> assembled."""
    p0, p1 = PANELS[name]
    o, v, n, _ = frame_of(p0, p1)
    face = o - n * LIP
    return affine(local, [(1, 0, 0), (0, v[0], v[1]), (0, n[0], n[1])], (SIDE, face[0], face[1]))


outer = poly(PROFILE)
inner = outer.offset(-WALL, JoinType.Miter, 4.0)


def side_art():
    """A groove following the outline, like the edge trim on a real cabinet, plus three speed lines."""
    ring = outer.offset(-3.0, JoinType.Round) - outer.offset(-4.2, JoinType.Round)
    lines = CS()
    for i, z in enumerate((20, 27, 34)):
        lines += rrect(16 + 7 * i, 76, z, z + 3.0, 1.49)
    return ring + lines


def body():
    wall = outer - inner
    ledges = CS(); slots = CS()
    for name, (p0, p1) in PANELS.items():
        L = frame_of(p0, p1)[3]
        wall -= strip(p0, p1, END, L - END, -1, WALL + 0.6)                          # the window in the frame
        for a, b in ((0.3, END + 1.0), (L - END - 1.0, L - 0.3)):                      # ledges behind each end
            ledges += strip(p0, p1, a, b, LIP, LIP + PT + 1.6) ^ outer.offset(-LIP, JoinType.Miter, 4.0)
        slots += strip(p0, p1, 0.6, L - 0.6, LIP, LIP + PT + 2 * CLR)
    shell2d = (wall + ledges) - slots
    b = yz_prism(shell2d, SIDE - 0.01, W - SIDE) + yz_prism(outer, 0, SIDE)
    b -= yz_prism(side_art(), -1, 0.6)
    # coin door on the front: two slits (they are also where the buzzer is heard)
    for x in (W / 2 - 7, W / 2 + 7):
        b -= box(x - 1.1, x + 1.1, A[0] - 1, A[0] + WALL + 1, 12, 30)
    door = (rrect(W / 2 - 16, W / 2 + 16, 6, 36, 3) - rrect(W / 2 - 14.8, W / 2 + 14.8, 7.2, 34.8, 2))
    b -= affine(prism(door, 0, 1.6), [(1, 0, 0), (0, 0, 1), (0, 1, 0)], (0, A[0] - 1, 0))
    # usb-c, out of the back
    b -= box(W / 2 - 7, W / 2 + 7, H[0] - WALL - 1, H[0] + 1, WALL + 0.6, WALL + 9.6)
    # vents, high on the back
    for i in range(5):
        x = W / 2 - 16 + 8 * i
        b -= box(x - 1, x + 1, H[0] - WALL - 1, H[0] + 1, 112, 134)
    return b


def side_right():
    p = yz_prism(outer, W - SIDE, W) - yz_prism(side_art(), W - 0.6, W + 1)
    # locating lip on the straight, plain walls only (floor, back, roof, front)
    g = WALL + 0.15
    lip = CS()
    for y0, y1, z0, z1 in ((14, 70, g, g + 1.6), (86 - g - 1.6, 86 - g, 20, 140), (44, 76, 150 - g - 1.6, 150 - g)):
        lip += rrect(y0, y1, z0, z1, 0.5)
    p += yz_prism(lip, W - SIDE - 3.0, W - SIDE + 0.01)
    for y, z in ((30, g), (58, g), (86 - g, 50), (86 - g, 100), (60, 150 - g)):   # crush bumps
        p += yz_prism(circle(0.28, y, z, 24), W - SIDE - 2.6, W - SIDE - 0.4)
    return p


def panel_blank(name):
    L = frame_of(*PANELS[name])[3]
    return box(CLR / 2, INT_W - CLR / 2, 0.8, L - 0.8, -PT, 0), L


JOY_X, JOY_V = 19.0, 27.0
BTN_X, BTN_V = 47.5, 21.0


def pcb_rails(x, v0, v1, width, drop, t):
    """Two rails hanging under the deck with a groove each; the module's PCB slides in along v."""
    m = M()
    top = -PT - drop                      # z of the PCB's top face
    for s in (-1, 1):
        xi = x + s * (width / 2 + CLR)
        a, b_ = sorted((xi - s * 1.2, xi + s * 2.0))
        rail = box(a, b_, v0, v1, top - t - 1.6, -PT + 0.01)
        ga, gb = sorted((xi - s * 2.0, xi))
        rail -= box(ga, gb, v0 - 1, v1 + 1, top - t - 0.25, top + 0.15)
        m += rail
    return m


def deck():
    p, L = panel_blank("deck")
    p -= prism(circle(JOY_HOLE / 2, JOY_X, JOY_V), -10, 1)
    p -= prism(circle(5.5, BTN_X, BTN_V), -10, 1)
    ring = circle(JOY_HOLE / 2 + 2.4, JOY_X, JOY_V) - circle(JOY_HOLE / 2 + 1.5, JOY_X, JOY_V)
    ring += circle(8.6, BTN_X, BTN_V) - circle(7.7, BTN_X, BTN_V)
    p -= prism(ring, -0.6, 1)
    p += pcb_rails(JOY_X, 13, L - 3.6, JOY_W, JOY_DROP, JOY_PCB_T)
    p += pcb_rails(BTN_X, 13, L - 6, BTN_W, BTN_DROP, 1.6)
    return p


def button_cap(extra=0.0):
    """Printed face down. z = 0 is the top of the button."""
    proud, flange = 4.5, 1.2
    nub = BTN_DROP - TACT_H - flange + extra
    c = M.batch_hull([prism(circle(4.5), 0, 0.01), prism(circle(5.2), 0.7, 0.71)]) + prism(circle(5.2), 0.7, proud + PT)
    c += prism(circle(6.35), proud + PT, proud + PT + flange)
    c += prism(circle(2.4), proud + PT + flange - 0.01, proud + PT + flange + nub)
    return c


def bezel():
    p, L = panel_blank("bezel")
    cx, cv = INT_W / 2, L / 2 + 2.0                      # module centre on the panel
    wv = cv + WIN_UP
    p -= M.batch_hull([prism(rrect(cx - WIN_W / 2, cx + WIN_W / 2, wv - WIN_H / 2, wv + WIN_H / 2, 0.8), -PT - 0.01, -1.2),
                       prism(rrect(cx - WIN_W / 2 - 1.6, cx + WIN_W / 2 + 1.6, wv - WIN_H / 2 - 1.6, wv + WIN_H / 2 + 1.6, 2), 0, 0.01)])
    frame = rrect(cx - 21, cx + 21, wv - 16.5, wv + 16.5, 6) - rrect(cx - 19.8, cx + 19.8, wv - 15.3, wv + 15.3, 5)
    p -= prism(frame, -0.6, 1)
    # holder behind: two side rails with a lip, a floor. The module drops in from the top, glass against the panel.
    pcb_front = -PT - OLED_GLASS_T
    back = pcb_front - OLED_PCB_T
    hw = OLED_W / 2 + CLR
    for s in (-1, 1):
        a, b_ = sorted((cx + s * hw, cx + s * (hw + 2.0)))
        rail = box(a, b_, cv - OLED_H / 2 - 2.0, cv + OLED_H / 2 - 4, back - 0.2 - 1.4, -PT + 0.01)
        a2, b2 = sorted((cx + s * (hw - 1.1), cx + s * (hw + 0.01)))
        rail += box(a2, b2, cv - OLED_H / 2 - 2.0, cv + OLED_H / 2 - 4, back - 0.2 - 1.4, back - 0.2)
        p += rail
    p += box(cx - 8, cx + 8, cv - OLED_H / 2 - 2.0, cv - OLED_H / 2 - CLR, back - 0.2, -PT + 0.01)
    return p


BUG = ["#.......#", ".#.....#.", "..#####..", "##.###.##", ".#######.", "#########", "#.#...#.#", "...#.#..."]


def marquee():
    p, L = panel_blank("marquee")
    k = 1.95; w = 9 * k; h = 8 * k
    x0, y0 = (INT_W - w) / 2, (L - h) / 2
    cs = CS()
    for j, row in enumerate(BUG):
        for i, ch in enumerate(row):
            if ch == "#":      # cells overlap a hair so diagonal neighbours print as one piece
                cs += rect(x0 + i * k - 0.12, x0 + (i + 1) * k + 0.12, y0 + (7 - j) * k - 0.12, y0 + (8 - j) * k + 0.12)
    for s in (-1, 1):          # two rows of "bulbs" either side
        for i in range(3):
            cs += circle(1.7, INT_W / 2 + s * (16.5 + 5 * i), L / 2, 48)
    return p + prism(cs, -0.01, 1.0)


def sled():
    """Floor tray: ESP32 upside down (pins up, USB to the back), buzzer standing at the front."""
    y0, y1 = A[0] + WALL + 0.6, H[0] - WALL - 0.3
    t = 2.0
    s = box(0.3, INT_W - 3.3, y0, y1, 0, t)
    by1 = y1 - 0.5; by0 = by1 - ESP[1]
    cx = INT_W / 2
    zb = t + 4.6                                  # underside of the board (components face down)
    hw = ESP[0] / 2
    # front end: a fork the antenna end pushes into
    s += box(cx - 8, cx + 8, by0 - 3.2, by0 + 2.0, t - 0.01, zb + ESP[2] + 2.0) - box(cx - 9, cx + 9, by0 - CLR, by0 + 3, zb - 0.1, zb + ESP[2] + 0.25)
    # back end: two corner posts with side fences, clear of the usb shell
    for sg in (-1, 1):
        a, b_ = sorted((cx + sg * (hw - 2.2), cx + sg * (hw + CLR + 1.6)))
        post = box(a, b_, by1 - 5, by1, t - 0.01, zb + ESP[2] + 1.2)
        ca, cb = sorted((cx + sg * (hw - 3), cx + sg * (hw + CLR)))
        s += post - box(ca, cb, by1 - 6, by1 + 1, zb, zb + 10)
    # buzzer: stands on edge in two grooved posts, facing the coin slits
    bw = BUZ[0] / 2 + CLR
    for sg in (-1, 1):
        a, b_ = sorted((cx + sg * (bw - 1.2), cx + sg * (bw + 1.8)))
        post = box(a, b_, y0 + 9.0, y0 + 13.4, t - 0.01, t + 12)
        ga, gb = sorted((cx + sg * (bw - 2), cx + sg * bw))
        s += post - box(ga, gb, y0 + 10.2, y0 + 12.2, t + 1.0, t + 13)
    return affine(s, [(1, 0, 0), (0, 1, 0), (0, 0, 1)], (SIDE, 0, WALL + 0.15))


parts = {
    "body": body(), "side": side_right(),
    "deck": place_panel(deck(), "deck"), "bezel": place_panel(bezel(), "bezel"), "marquee": place_panel(marquee(), "marquee"),
    "sled": sled(),
}
cap_local = button_cap()
parts["button"] = place_panel(affine(cap_local, [(1, 0, 0), (0, -1, 0), (0, 0, -1)], (BTN_X, BTN_V, 4.5)), "deck")

# ---------- self-checks ----------
ok = True
def check(cond, what):
    global ok; ok &= bool(cond); print("PASS " if cond else "FAIL ", what)

names = list(parts)
for i, a in enumerate(names):
    for b_ in names[i + 1:]:
        v = (parts[a] ^ parts[b_]).volume()
        if {a, b_} == {"body", "side"} or {a, b_} == {"side", "sled"}:
            v = max(0, v - 0.0)
        check(v < 6, f"no interference {a} / {b_}  ({v:.1f} mm3)")


def envelope_deck(x, v0, v1, w, z0, z1): return place_panel(box(x - w / 2, x + w / 2, v0, v1, z0, z1), "deck")
bz_L = frame_of(*PANELS["bezel"])[3]
cv = bz_L / 2 + 2.0
env = {
    "joystick pcb": envelope_deck(JOY_X, 10.0, 44.0, JOY_W, -PT - JOY_DROP - JOY_PCB_T, -PT - JOY_DROP),
    "button pcb": envelope_deck(BTN_X, 11, 37, BTN_W, -PT - BTN_DROP - 1.6, -PT - BTN_DROP),
    "oled module": place_panel(box(30 - OLED_W / 2, 30 + OLED_W / 2, cv - OLED_H / 2, cv + OLED_H / 2, -PT - OLED_GLASS_T - OLED_PCB_T, -PT - OLED_GLASS_T), "bezel"),
    "oled dupont plugs (16 mm)": place_panel(box(30 - 5.5, 30 + 5.5, cv + 10.5, cv + 13.5, -PT - 2.8 - 16, -PT - 2.9), "bezel"),
    "esp32 + plugged wires": box(W / 2 - 14.5, W / 2 + 14.5, H[0] - WALL - 0.8 - ESP[1], H[0] - WALL - 0.8, WALL + 0.15 + 10.7, WALL + 0.15 + 8.2 + 22),
    "buzzer": box(W / 2 - 7.5, W / 2 + 7.5, A[0] + WALL + 0.6 + 10.4, A[0] + WALL + 0.6 + 12.0, WALL + 3.2, WALL + 3.2 + 18.5),
}
inside = yz_prism(inner, SIDE, W - SIDE)
for n_, e in env.items():
    for pn, p in parts.items():
        if pn == "button" and n_ == "button pcb": continue
        v = (e ^ p).volume()
        check(v < 3, f"{n_} clear of {pn}  ({v:.1f} mm3)")
en = list(env)
for i, a in enumerate(en):
    for b_ in en[i + 1:]:
        v = (env[a] ^ env[b_]).volume()
        check(v < 3, f"{a} clear of {b_}  ({v:.1f} mm3)")


def to_trimesh(m):
    g = m.to_mesh()
    return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts))


def on_bed(m):
    b_ = m.bounding_box()
    return m.translate((-b_[0], -b_[1], -b_[2]))


os.makedirs(os.path.join(OUT, "assembled"), exist_ok=True)
for n_, p in parts.items():
    to_trimesh(p).export(os.path.join(OUT, "assembled", n_ + ".stl"))

body_print = affine(parts["body"], [(0, 0, 1), (1, 0, 0), (0, 1, 0)], (0, 0, 0))       # open side up
side_print = affine(parts["side"], [(0, 0, -1), (-1, 0, 0), (0, 1, 0)], (0, 0, 0))     # outer face down
flip_x = lambda m: m.rotate((180, 0, 0))                                               # show face down
prints = {
    "arcade_body": on_bed(body_print), "arcade_side": on_bed(side_print),
    "arcade_deck": on_bed(flip_x(deck())), "arcade_bezel": on_bed(flip_x(bezel())),
    "arcade_marquee": on_bed(marquee()), "arcade_sled": on_bed(parts["sled"]),
    "arcade_button": on_bed(button_cap()),
    "arcade_button_shorter": on_bed(button_cap(-1.0)), "arcade_button_longer": on_bed(button_cap(1.0)),
}
# fit test: only the guesses. Cut out of the real parts, so a pass here is a pass there.
d_ = deck(); b_ = bezel()
coupon_deck = d_ ^ box(1, INT_W - 1, 6, 41, -40, 5)
coupon_bezel = b_ ^ box(INT_W / 2 - 18.5, INT_W / 2 + 18.5, cv - 17, cv + 15.5, -20, 5)
coupons = {"fit_deck": on_bed(flip_x(coupon_deck)), "fit_bezel": on_bed(flip_x(coupon_bezel)), "fit_button": on_bed(button_cap())}

for n_, p in {**prints, **coupons}.items():
    t = to_trimesh(p); t.export(os.path.join(OUT, n_ + ".stl"))
    check(t.is_watertight and p.num_tri() > 0 and len(p.decompose()) == 1, f"{n_} is one watertight piece  {np.round(t.extents, 1)}")


def plate(path, items, bed=260, gap=4):
    objs, build, x, y, row = [], [], gap, gap, 0
    for i, (n_, p) in enumerate(items.items(), 1):
        t = to_trimesh(p); w, h = t.extents[:2]
        if x + w + gap > bed: x, y, row = gap, y + row + gap, 0
        assert y + h + gap <= bed, "does not fit on the bed: " + n_
        vs = "".join(f'<vertex x="{a:.3f}" y="{b:.3f}" z="{c:.3f}"/>' for a, b, c in t.vertices)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t.faces)
        objs.append(f'<object id="{i}" type="model" name="{n_}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
        build.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x:.2f} {y:.2f} 0"/>')
        x += w + gap; row = max(row, h)
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources>{"".join(objs)}</resources><build>{"".join(build)}</build></model>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", model)

full = {k: v for k, v in prints.items() if not k.endswith(("shorter", "longer"))}
plate(os.path.join(OUT, "arcade_plate.3mf"), full)
plate(os.path.join(OUT, "arcade_fit_test.3mf"), coupons)
check(True, "both plates fit a 260 mm bed")
print("volume of the full plate: %.0f cm3 solid" % (sum(p.volume() for p in full.values()) / 1000))
print("ALL OK" if ok else "SOME CHECKS FAILED")
