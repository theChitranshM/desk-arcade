"""Desk arcade cabinet, Gift 4/24. Parametric, manifold3d.

Run:  python cabinet.py  -> print-ready STLs, two .3mf plates (all red, all blue; laid out for by-object printing, settings in), assembled STLs, self-checks, in ./out/
Needs: numpy trimesh manifold3d

Assembled coordinates, right handed: x = left to right, y = front to back, z = up.

Every dimension of a bought part is tagged:
  [DS]  seller / maker spec sheet or product page (sources in DIMS below)
  [EST] ESTIMATE, no source found. Check these first if something doesn't fit.

  ESP32 board  51.74 x 29, pin rows 25.64 apart     [DS]  ELEGOO listing B0D8T53CQ5 via manuals.plus/asin/B0D8T53CQ5
  OLED module  27.50 x 27.80, active 21.744 x 10.864 [DS]  wiki.52pi.com/index.php?title=s-0018 (GeeekPi = 52Pi)
  KY-023 stick PCB 34 x 26, 32 tall to knob top     [DS]  mantech.co.za/datasheets/products/KY-023-220909A.pdf
  MX switch    14.0 plate cutout, 1.5 plate         [DS]  Cherry MX datasheet (his are blue clones); stem height [EST]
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
MX_CUT = 14.0                   # [DS]
MX_PLATE = 1.5                  # [DS] plate thickness the switch's clips expect
MX_STEM_TOP = 10.2              # [EST] plate top to stem top
MX_CROSS_L, MX_CROSS_W = 4.2, 1.35   # [DS] stem cross, plus print clearance [EST]
BUZ = (15.0, 18.5)              # [DS]

CLR = 0.20
SIDE = 2.2                      # side wall thickness
INT_W = 50.0                    # inside width
W = INT_W + 2 * SIDE
WALL = 1.8
LIP = 1.2                       # frame in front of the inset panels
PT = 2.4                        # inset panel thickness
END = 2.6                       # how much of each panel end hides under the frame

# side profile (y, z), counter-clockwise
A = (-2, 0); B = (-2, 46); C0 = (-5, 49.5); C1 = (-5, 55); D = (31, 61.5); E = (39, 100)
F0 = (25, 104); F1 = (27, 123); G = (68, 123); H = (68, 0)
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
    for i, z in enumerate((14, 21, 28)):
        lines += rrect(10 + 6 * i, 60, z, z + 3.0, 1.49)
    return ring + lines


BUZ_Y, BUZ_Z = 56.0, 72.0       # buzzer pocket, up inside behind the screen, facing the back vents


def body():
    wall = outer - inner
    ledges = CS(); slots = CS()
    for name, (p0, p1) in PANELS.items():
        L = frame_of(p0, p1)[3]
        wall -= strip(p0, p1, END, L - END, -1, WALL + 0.6)
        for a, b in ((0.3, END + 1.0), (L - END - 1.0, L - 0.3)):
            ledges += strip(p0, p1, a, b, LIP, LIP + PT + 1.6) ^ outer.offset(-LIP, JoinType.Miter, 4.0)
        slots += strip(p0, p1, 0.6, L - 0.6, LIP, LIP + PT + 2 * CLR)
    shell2d = (wall + ledges) - slots
    b = yz_prism(shell2d, SIDE - 0.01, W - SIDE) + yz_prism(outer, 0, SIDE)
    b -= yz_prism(side_art(), -1, 0.6)
    # coin door on the front
    for x in (W / 2 - 6, W / 2 + 6):
        b -= box(x - 1.1, x + 1.1, A[0] - 1, A[0] + WALL + 1, 14, 30)
    door = (rrect(W / 2 - 14, W / 2 + 14, 8, 36, 3) - rrect(W / 2 - 12.9, W / 2 + 12.9, 9.1, 34.9, 2))
    b -= affine(prism(door, 0, 1.5), [(1, 0, 0), (0, 0, 1), (0, 1, 0)], (0, A[0] - 1, 0))
    # usb-c, out of the back
    b -= box(W / 2 - 7, W / 2 + 7, H[0] - WALL - 1, H[0] + 1, WALL + 0.6, WALL + 9.6)
    # the buzzer slides into two grooved rails off the left wall, and is heard through the back
    z1 = BUZ_Z + BUZ[0] + 2 * CLR
    for za, zb, ga, gb in ((BUZ_Z - 2.0, BUZ_Z + 1.2, BUZ_Z, BUZ_Z + 2), (z1 - 1.2, z1 + 2.0, z1 - 2, z1)):
        b += box(SIDE - 0.01, SIDE + 19, BUZ_Y - 1.4, BUZ_Y + 3.4, za, zb) - box(0 + SIDE, SIDE + 20, BUZ_Y, BUZ_Y + 2.0, ga, gb)
    for i in range(4):
        x = SIDE + 4 + 5.5 * i
        b -= box(x - 1, x + 1, H[0] - WALL - 1, H[0] + 1, 72, 90)
    return b


def side_right():
    p = yz_prism(outer, W - SIDE, W) - yz_prism(side_art(), W - 0.6, W + 1)
    g = WALL + 0.15
    lip = CS()
    for y0, y1, z0, z1 in ((10, 50, g, g + 1.6), (68 - g - 1.6, 68 - g, 16, 112), (32, 58, 123 - g - 1.6, 123 - g)):
        lip += rrect(y0, y1, z0, z1, 0.5)
    p += yz_prism(lip, W - SIDE - 3.0, W - SIDE + 0.01)
    for y, z in ((20, g), (42, g), (68 - g, 40), (68 - g, 92), (45, 123 - g)):
        p += yz_prism(circle(0.28, y, z, 24), W - SIDE - 2.6, W - SIDE - 0.4)
    return p


def panel_blank(name):
    L = frame_of(*PANELS[name])[3]
    return box(CLR / 2, INT_W - CLR / 2, 0.8, L - 0.8, -PT, 0), L


JOY_X, JOY_V = 15.6, 21.0
BTN_X, BTN_V = 40.6, 19.0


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
    h = MX_CUT / 2
    p -= box(BTN_X - h, BTN_X + h, BTN_V - h, BTN_V + h, -10, 1)
    p -= box(BTN_X - 8.3, BTN_X + 8.3, BTN_V - 8.3, BTN_V + 8.3, -10, -MX_PLATE)   # thin to 1.5 so the clips bite
    p -= prism(circle(JOY_HOLE / 2 + 2.0, JOY_X, JOY_V) - circle(JOY_HOLE / 2 + 1.2, JOY_X, JOY_V), -0.6, 1)
    p += pcb_rails(JOY_X, 7, L - 4.6, JOY_W, JOY_DROP, JOY_PCB_T)
    return p


def button_cap(w=MX_CROSS_W):
    """Keycap, printed top down. Modelled in that pose: z = 0 is the top."""
    top, r = 3.2, 8.2
    c = M.batch_hull([prism(circle(r - 1.0), 0, 0.01), prism(circle(r), 1.0, 1.01)]) + prism(circle(r), 1.0, top)
    post = prism(circle(2.75), top - 0.01, top + 3.6)
    cross = box(-MX_CROSS_L / 2, MX_CROSS_L / 2, -w / 2, w / 2, top - 0.2, top + 9) + box(-w / 2, w / 2, -MX_CROSS_L / 2, MX_CROSS_L / 2, top - 0.2, top + 9)
    return c + (post - cross)


def bezel():
    p, L = panel_blank("bezel")
    cx, cv = INT_W / 2, L / 2 + 2.0                      # module centre on the panel
    wv = cv + WIN_UP
    p -= M.batch_hull([prism(rrect(cx - WIN_W / 2, cx + WIN_W / 2, wv - WIN_H / 2, wv + WIN_H / 2, 0.8), -PT - 0.01, -1.2),
                       prism(rrect(cx - WIN_W / 2 - 1.6, cx + WIN_W / 2 + 1.6, wv - WIN_H / 2 - 1.6, wv + WIN_H / 2 + 1.6, 2), 0, 0.01)])
    frame = rrect(cx - 19, cx + 19, wv - 12.6, wv + 12.6, 5) - rrect(cx - 17.9, cx + 17.9, wv - 11.5, wv + 11.5, 4)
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


def bug_cs(grow):
    k = 1.55; w = 9 * k; h = 8 * k
    cs = CS()
    for j, row in enumerate(BUG):
        for i, ch in enumerate(row):
            if ch == "#":      # cells overlap a hair so diagonal neighbours print as one piece
                cs += rect(i * k - 0.2, (i + 1) * k + 0.2, (7 - j) * k - 0.2, (8 - j) * k + 0.2)
    if grow: cs = cs.offset(grow, JoinType.Miter, 2.0)
    return cs.translate((-w / 2, -h / 2))


def marquee():
    """blue plate with a pocket for the red bug"""
    p, L = panel_blank("marquee")
    p -= prism(bug_cs(0.12).translate((INT_W / 2, L / 2)), -1.0, 1)
    dots = CS()
    for s_ in (-1, 1):
        for i in range(3):
            dots += circle(1.4, INT_W / 2 + s_ * (12.5 + 4.2 * i), L / 2, 48)
    return p + prism(dots, -0.01, 0.8)


def bug():
    return prism(bug_cs(0), 0, 2.0)


def sled():
    """Floor tray: ESP32 upside down (pins up, USB to the back)."""
    y1 = H[0] - WALL - 0.3
    by1 = y1 - 0.5; by0 = by1 - ESP[1]
    y0 = by0 - 4.0
    t = 1.6
    s = box(0.3, INT_W - 3.3, y0, y1, 0, t)
    cx = INT_W / 2
    zb = t + 4.6
    hw = ESP[0] / 2
    s += box(cx - 8, cx + 8, by0 - 3.2, by0 + 2.0, t - 0.01, zb + ESP[2] + 2.0) - box(cx - 9, cx + 9, by0 - CLR, by0 + 3, zb - 0.1, zb + ESP[2] + 0.25)
    for sg in (-1, 1):
        a, b_ = sorted((cx + sg * (hw - 2.2), cx + sg * (hw + CLR + 1.6)))
        post = box(a, b_, by1 - 5, by1, t - 0.01, zb + ESP[2] + 1.2)
        ca, cb = sorted((cx + sg * (hw - 3), cx + sg * (hw + CLR)))
        s += post - box(ca, cb, by1 - 6, by1 + 1, zb, zb + 10)
    return affine(s, [(1, 0, 0), (0, 1, 0), (0, 0, 1)], (SIDE, 0, WALL + 0.15))


mq_L = frame_of(*PANELS["marquee"])[3]
parts = {
    "body": body(), "side": side_right(),
    "deck": place_panel(deck(), "deck"), "bezel": place_panel(bezel(), "bezel"), "marquee": place_panel(marquee(), "marquee"),
    "bug": place_panel(bug().translate((INT_W / 2, mq_L / 2, -1.0)), "marquee"),
    "sled": sled(),
}
cap_local = button_cap()
CAP_TOP_Z = MX_STEM_TOP + 3.2
parts["button"] = place_panel(affine(cap_local, [(1, 0, 0), (0, -1, 0), (0, 0, -1)], (BTN_X, BTN_V, CAP_TOP_Z)), "deck")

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
    "joystick pcb": envelope_deck(JOY_X, 4.0, 38.0, JOY_W, -PT - JOY_DROP - JOY_PCB_T, -PT - JOY_DROP),
    "switch + plugged wires": envelope_deck(BTN_X, BTN_V - 6.9, BTN_V + 6.9, 13.8, -23, -MX_PLATE - 0.05),
    "keycap pressed": parts["button"].translate(tuple(-4.0 * np.array([0, *frame_of(*PANELS["deck"])[2]]))),
    "oled module": place_panel(box(INT_W / 2 - OLED_W / 2, INT_W / 2 + OLED_W / 2, cv - OLED_H / 2, cv + OLED_H / 2, -PT - OLED_GLASS_T - OLED_PCB_T, -PT - OLED_GLASS_T), "bezel"),
    "oled dupont plugs (16 mm)": place_panel(box(INT_W / 2 - 5.5, INT_W / 2 + 5.5, cv + 10.5, cv + 13.5, -PT - 2.8 - 16, -PT - 2.9), "bezel"),
    "esp32 + plugged wires": box(W / 2 - 14.5, W / 2 + 14.5, H[0] - WALL - 0.8 - ESP[1], H[0] - WALL - 0.8, WALL + 0.15 + 10.7, WALL + 0.15 + 8.2 + 22),
    "buzzer": box(SIDE + 0.3, SIDE + 18.8, BUZ_Y + 0.2, BUZ_Y + 1.8, BUZ_Z + CLR, BUZ_Z + CLR + BUZ[0]),
}
inside = yz_prism(inner, SIDE, W - SIDE)
for n_, e in env.items():
    for pn, p in parts.items():
        if pn == "button" and n_ == "keycap pressed": continue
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
RED, BLUE = 1, 2
colour = {"body": RED, "button": RED, "bug": RED, "sled": RED, "side": BLUE, "deck": BLUE, "bezel": BLUE, "marquee": BLUE}
full = {
    "body": on_bed(body_print), "side": on_bed(side_print),
    "deck": on_bed(flip_x(deck())), "bezel": on_bed(flip_x(bezel())), "marquee": on_bed(marquee()),
    "sled": on_bed(parts["sled"]), "button": on_bed(cap_local), "bug": on_bed(bug()),
}
prints = {f"arcade_{k}_{'red' if colour[k] == RED else 'blue'}": v for k, v in full.items()}
prints["arcade_button_red_tighter"] = on_bed(button_cap(1.25))
prints["arcade_button_red_looser"] = on_bed(button_cap(1.45))
coupons = {}

for n_, p in {**prints, **coupons}.items():
    t = to_trimesh(p); t.export(os.path.join(OUT, n_ + ".stl"))
    check(t.is_watertight and p.num_tri() > 0 and len(p.decompose()) == 1, f"{n_} is one watertight piece  {np.round(t.extents, 1)}")


# By-object printing: the K2 profile in Creality Print wants 64 mm between objects, and only the last one may be over 24 mm.
GAP, ROD = 64.0, 24.0


def arrange(items, bed=260, edge=4):
    """Random search for positions (and 90 degree turns) that keep GAP between every pair of footprints."""
    import random
    rng = random.Random(4)
    order = sorted(items, key=lambda k: -np.prod(to_trimesh(items[k]).extents[:2]))
    for _ in range(400000):
        placed = {}
        for n_ in order:
            for _try in range(250):
                turn = rng.random() < 0.5
                w, h = to_ext[n_][::-1] if turn else to_ext[n_]
                if w > bed - 2 * edge or h > bed - 2 * edge: continue
                xs = [edge, bed - edge - w, rng.uniform(edge, bed - edge - w)]; ys = [edge, bed - edge - h, rng.uniform(edge, bed - edge - h)]
                x, y = rng.choice(xs), rng.choice(ys)
                if all(math.hypot(max(a - (x + w), x - (a + c), 0), max(b - (y + h), y - (b + d), 0)) >= GAP + 0.5 for a, b, c, d, _ in placed.values()):
                    placed[n_] = (x, y, w, h, turn); break
            else: break
        if len(placed) == len(order): return placed
        if _ > 4000: break
    return None


def plate(path, items, col):
    import json
    global to_ext
    to_ext = {k: tuple(to_trimesh(v).extents[:2]) for k, v in items.items()}
    pos = arrange(items)
    if pos is None: return False
    seq = sorted(items, key=lambda k: to_trimesh(items[k]).extents[2])      # shortest first, the tall one last
    assert all(to_trimesh(items[k]).extents[2] < ROD for k in seq[:-1]), "more than one part taller than the rod"
    objs, build, cfg = [], [], []
    for i, n_ in enumerate(seq, 1):
        x, y, w, h, turn = pos[n_]
        t = to_trimesh(on_bed(items[n_].rotate((0, 0, 90))) if turn else items[n_])
        vs = "".join(f'<vertex x="{a:.3f}" y="{b:.3f}" z="{c:.3f}"/>' for a, b, c in t.vertices)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t.faces)
        objs.append(f'<object id="{i}" type="model" name="{n_}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
        build.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x:.2f} {y:.2f} 0"/>')
        cfg.append(f'<object id="{i}"><metadata key="name" value="{n_}"/><metadata key="extruder" value="1"/></object>')
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources>{"".join(objs)}</resources><build>{"".join(build)}</build></model>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", '<?xml version="1.0" encoding="UTF-8"?><config>' + "".join(cfg) + '</config>')
        z.writestr("Metadata/project_settings.config", json.dumps({"print_sequence": "by object", "enable_prime_tower": "0", "filament_colour": [col], "enable_support": "0", "wall_loops": "2", "sparse_infill_density": "5%", "layer_height": "0.28"}))
    return True

for label, cid, hexcol in (("1_red", RED, "#C12E1F"), ("2_blue", BLUE, "#1F4FBF")):
    items = {k: v for k, v in full.items() if colour[k] == cid}
    check(plate(os.path.join(OUT, f"arcade_plate_{label}.3mf"), items, hexcol), f"plate {label}: {', '.join(items)} fit with {GAP:.0f} mm between them for by-object printing")
print("outside %.0f x %.0f x %.0f mm" % (W, H[0] - C1[0], G[1]))
print("volume of all parts: %.0f cm3 solid" % (sum(p.volume() for p in full.values()) / 1000))
print("ALL OK" if ok else "SOME CHECKS FAILED")
