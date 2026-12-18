"""Desk arcade, v2 parts. Run after a real build showed two problems:

1. the control deck flexed (and something broke) when the button and the stick were pressed hard.
   -> arcade_deck_v2_blue: the same deck, plus a spine down the middle that joins the two inner rails,
      and a leg off the front of that spine down to the cabinet floor, in front of the ESP32 tray.
      The leg sits between the stick and the button, so the wires off the back of both boards stay clear.
2. the stock black stick cap was too broad for the deck hole.
   -> arcade_stick_v1_red: a long thin stem that pushes onto the stick's metal pin, with an arcade bat-top knob.
   -> arcade_stick_bore_test_red: ten short sleeves with bores from 2.6 to 4.4 mm. Print this first.

Run:  python v2_parts.py            -> STLs in ./out/v2/, self-checks printed
      python v2_parts.py --bore 3.4 -> the stick cap with a 3.4 mm bore (the sleeve that fit on the test print)
Needs: numpy trimesh manifold3d (same as cabinet.py). Nothing in cabinet.py changes; the v1 files stay as they are.

Assembled coordinates are the ones in cabinet.py: x = left to right, y = front to back, z = up.
"""
import argparse, contextlib, io, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):          # cabinet.py builds and checks v1 on import; keep it quiet
    import cabinet as c
from cabinet import M, CS, box, prism, circle, place_panel, frame_of, to_trimesh, on_bed, affine

ap = argparse.ArgumentParser()
ap.add_argument("--bore", type=float, default=None, help="stick cap bore, mm (default PIN_D + BORE_CLR)")
args = ap.parse_args()
OUT = os.path.join(c.OUT, "v2"); os.makedirs(OUT, exist_ok=True)

# ---------- deck v2 ----------
FOOT_GAP = 0.2          # foot to floor with the deck seated. Pressing takes this up, then the floor carries it
FOOT_Y = (0.6, 9.0)     # in front of the ESP32 tray (tray starts at y = 9.66), clear of the front wall (y = -0.2)
FOOT_X = (23.0, 38.0)   # local x (from the left inner wall), centred between the stick and the button
FOOT_T = 3.0            # foot pad thickness
SPINE_X = (28.3, 32.75)  # the solid part of the stick's right rail and the button's left rail, joined
LEG_V = (5.5, 13.0)     # where the leg leaves the spine, along the deck from its front edge
COL_DEPTH = 24.0        # the leg stays spine-width down to this far below the deck face (clears the stick PCB's pins)

D_O, D_V, D_N, D_L = frame_of(*c.PANELS["deck"])
D_FACE = D_O - D_N * c.LIP
R_DECK = np.array([(1, 0, 0), (0, D_V[0], D_V[1]), (0, D_N[0], D_N[1])], float).T     # local -> assembled rotation


def to_deck_local(m):
    """inverse of place_panel(..., 'deck')"""
    t = np.array((c.SIDE, D_FACE[0], D_FACE[1]))
    Ri = R_DECK.T
    return affine(m, [tuple(Ri[:, 0]), tuple(Ri[:, 1]), tuple(Ri[:, 2])], tuple(-Ri @ t))


def spine():
    """joins the two inner rails into one beam the full rail length, as deep as the stick's rail"""
    bottom = -c.PT - c.JOY_DROP - c.JOY_PCB_T - 1.6
    return box(SPINE_X[0], SPINE_X[1], LEG_V[0], D_L - 4.6, bottom, -c.PT + 0.01)


def leg_local():
    bottom = -c.PT - c.JOY_DROP - c.JOY_PCB_T - 1.6
    col = box(SPINE_X[0], SPINE_X[1], LEG_V[0], LEG_V[1], -COL_DEPTH, bottom + 0.01)
    top = box(SPINE_X[0], SPINE_X[1], LEG_V[0], LEG_V[1], -COL_DEPTH, -COL_DEPTH + 0.5)
    zf = c.WALL + FOOT_GAP
    foot = to_deck_local(box(c.SIDE + FOOT_X[0], c.SIDE + FOOT_X[1], FOOT_Y[0], FOOT_Y[1], zf, zf + FOOT_T))
    return col + M.batch_hull([top, foot])


def deck_v2():
    return c.deck() + spine() + leg_local()


# ---------- stick cap ----------
PIN_D = 3.0        # [EST] the stick's metal pin. Not measured: the bore test print settles it
BORE_CLR = 0.15    # PLA holes print a little small; 0.15 over the pin is a push fit on most printers
BORE_DEPTH = 7.0   # [EST] how far the cap goes down over the pin
SLEEVE_D = 7.5     # stem diameter round the bore
STEM_D = 6.5       # stem above the sleeve
STEM_LEN = 16.0    # sleeve top to the underside of the knob. Long, so the knob rides well above the deck
KNOB_D, KNOB_H = 16.0, 7.0
BORE = args.bore if args.bore else PIN_D + BORE_CLR
TEST_BORES = [round(2.6 + 0.2 * i, 1) for i in range(10)]


def stick_cap(bore):
    """printed upright, bore opening on the bed, knob on top. No supports: the knob's underside is a 45 degree cone."""
    sleeve_h = BORE_DEPTH + 1.2
    s = M.batch_hull([prism(circle(SLEEVE_D / 2 - 0.4), 0, 0.01), prism(circle(SLEEVE_D / 2), 0.4, sleeve_h)])
    s += M.batch_hull([prism(circle(SLEEVE_D / 2), sleeve_h - 0.01, sleeve_h), prism(circle(STEM_D / 2), sleeve_h + 1.0, sleeve_h + 1.01)])
    z0 = sleeve_h + STEM_LEN
    s += prism(circle(STEM_D / 2), sleeve_h, z0 + 0.01)
    cone = (KNOB_D - STEM_D) / 2
    s += M.batch_hull([prism(circle(STEM_D / 2), z0, z0 + 0.01), prism(circle(KNOB_D / 2), z0 + cone, z0 + cone + 0.01)])
    band = 2.0
    s += prism(circle(KNOB_D / 2), z0 + cone, z0 + cone + band)
    dome = M.sphere(KNOB_D / 2, 96).scale((1, 1, (KNOB_H - band) / (KNOB_D / 2) * 0.9)).translate((0, 0, z0 + cone + band))
    s += dome ^ box(-20, 20, -20, 20, z0 + cone + band, z0 + 60)
    s -= M.batch_hull([prism(circle(bore / 2 + 0.4), -0.01, 0.0), prism(circle(bore / 2), 0.4, BORE_DEPTH)])   # chamfered mouth
    return s


def bore_test():
    """ten sleeves on a strip, bore 2.6 mm at the end with the tab, +0.2 mm each step. Each sleeve is 0.5 mm taller than the last."""
    pitch = SLEEVE_D + 2.5
    n = len(TEST_BORES)
    t = box(-SLEEVE_D / 2, (n - 1) * pitch + SLEEVE_D / 2, -2, 2, 0, 1.2)
    t += box(-SLEEVE_D / 2 - 4, -SLEEVE_D / 2 + 0.01, -2, 2, 0, 1.2)                 # tab = the 2.6 mm end
    for i, b in enumerate(TEST_BORES):
        h = 5.0 + 0.5 * i
        sl = prism(circle(SLEEVE_D / 2), 0, h).translate((i * pitch, 0, 0))
        sl -= M.batch_hull([prism(circle(b / 2 + 0.4), -0.01, 0.0), prism(circle(b / 2), 0.4, h + 1)]).translate((i * pitch, 0, 0))
        t += sl
    return t


# ---------- checks ----------
ok = True
def check(cond, what):
    global ok; ok &= bool(cond); print("PASS " if cond else "FAIL ", what)

deck_a = place_panel(deck_v2(), "deck")
others = {k: v for k, v in c.parts.items() if k != "deck"}
deck_v1_a = c.parts["deck"]
added = deck_a - deck_v1_a                 # what v2 adds; v1's own fits are checked by cabinet.py
for k, p in others.items():
    vol = (added ^ p).volume()
    check(vol < 0.5, f"deck v2 additions clear of {k}  ({vol:.2f} mm3)")

# the deck slides in along x from the open side: everything the leg passes on the way must be clear too
sweep = M.batch_hull([place_panel(leg_local(), "deck"), place_panel(leg_local(), "deck").translate((60, 0, 0))])
for k in ("body", "sled", "bezel", "marquee"):
    vol = (sweep ^ c.parts[k]).volume()
    check(vol < 0.5, f"leg slides in past {k}  ({vol:.1f} mm3)")

env = dict(c.env)
env["joystick pcb + pins under it"] = c.envelope_deck(c.JOY_X, 4.0, 38.0, c.JOY_W, -c.PT - c.JOY_DROP - c.JOY_PCB_T - 2.2, -c.PT - c.JOY_DROP)
env["button pcb + pins under it"] = c.envelope_deck(c.BTN_X, 7.0, 33.0, c.BTN_W, -c.PT - c.BTN_DROP - 1.6 - 2.2, -c.PT - c.BTN_DROP)
env["stick wires off the back (16 mm plugs)"] = c.envelope_deck(c.JOY_X, 36.0, 52.0, 14.0, -c.PT - c.JOY_DROP - c.JOY_PCB_T - 2.6, -c.PT - c.JOY_DROP + 1.0)
env["button wires off the back"] = c.envelope_deck(c.BTN_X, 31.0, 47.0, 10.0, -c.PT - c.BTN_DROP - 1.6 - 2.6, -c.PT - c.BTN_DROP + 1.0)
for k, e in env.items():
    vol = (added ^ e).volume()
    check(vol < 0.5, f"deck v2 additions clear of {k}  ({vol:.2f} mm3)")

# the stick cap on the stick, swung 25 degrees every way about the gimbal: clear of the deck hole and the cabinet
PIN_TIP = -c.PT - c.JOY_DROP + 23.4     # [EST] deck-local z of the pin tip (KY-023 is 32 to the stock knob top [DS], knob ~8.6 [EST])
PIVOT = -c.PT - c.JOY_DROP + 10.0       # [EST] gimbal centre, above the stick PCB
cap_on = stick_cap(BORE).translate((c.JOY_X, c.JOY_V, PIN_TIP - BORE_DEPTH))
swings = []
for ax, ay in ((25, 0), (-25, 0), (0, 25), (0, -25), (18, 18), (18, -18), (-18, 18), (-18, -18), (0, 0)):
    swings.append(cap_on.translate((-c.JOY_X, -c.JOY_V, -PIVOT)).rotate((ax, ay, 0)).translate((c.JOY_X, c.JOY_V, PIVOT)))
swing_a = place_panel(M.batch_hull(swings), "deck")
for k in ("body", "bezel", "marquee", "button"):
    vol = (swing_a ^ c.parts[k]).volume()
    check(vol < 0.5, f"stick cap at full tilt clear of {k}  ({vol:.2f} mm3)")
vol = sum((place_panel(s_, "deck") ^ deck_a).volume() for s_ in swings)
check(vol < 0.5, f"stick cap at full tilt clear of the deck hole  ({vol:.2f} mm3)")

floor_gap = deck_a.bounding_box()[2] - c.WALL
check(abs(floor_gap - FOOT_GAP) < 0.05, f"foot sits {floor_gap:.2f} mm above the floor with the deck seated")

prints = {
    "arcade_deck_v2_blue": on_bed(deck_v2().rotate((180, 0, 0))),     # show face down, like v1
    "arcade_stick_v1_red": on_bed(stick_cap(BORE)),
    "arcade_stick_bore_test_red": on_bed(bore_test()),
}


def overhang_area(t, limit=45.0):
    """downward-facing area steeper than `limit` from vertical, not on the bed"""
    nz = t.face_normals[:, 2]
    zc = t.triangles_center[:, 2]
    bad = (nz < -np.sin(np.radians(90 - limit))) & (zc > 0.3)
    return float(t.area_faces[bad].sum())

base = {"arcade_deck_v2_blue": overhang_area(to_trimesh(on_bed(c.deck().rotate((180, 0, 0)))))}   # v1's rail-groove bridges
for n_, p in prints.items():
    t = to_trimesh(p); t.export(os.path.join(OUT, n_ + ".stl"))
    check(t.is_watertight and len(p.decompose()) == 1, f"{n_} is one watertight piece  {np.round(t.extents, 1)}")
    oa = overhang_area(t) - base.get(n_, 0.0)
    check(oa < 25, f"{n_} prints without supports ({oa:.1f} mm2 steeper than 45 degrees beyond v1's short bridges)")

print(f"stick cap bore {BORE:.2f} mm, {BORE_DEPTH:.0f} mm deep, total height {to_trimesh(prints['arcade_stick_v1_red']).extents[2]:.1f} mm")
print("bore test, from the tab end:", ", ".join(f"{b:.1f}" for b in TEST_BORES))
print("ALL OK" if ok else "SOME CHECKS FAILED")
