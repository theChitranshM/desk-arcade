"""Desk arcade, control deck v4: v3 plus deep ribs to the back and a second rear post, for hard presses.

v4 adds to v3: every rail (stick outer, the spine, button outer) runs as a deep rib from the front legs to the back
slot ledge, down to just above the ESP32 and its wires; a ridge ties the three front legs together under the boards;
the button side gets a second post onto the tray plate near the back, joined to the first by a foot rail.
Geometry gives the strength, so it prints at the original v1 settings (2 walls, 5% infill).

v3 notes:

v2 (v2_parts.py) had one leg in the middle. v3 has:
  - a front-left leg off the stick's outer rail
  - the middle leg off the spine between the stick and the button (as v2)
  - a right-hand frame off the button's outer rail: one leg to the floor at the front, one onto the ESP32 tray's
    base plate beside the board, joined by a web, so the button side is held at the front and under the button
  - a tie bar along the floor joining the three front feet into one frame
Everything that meets the v1 body (both slot ends, the face, the width) is v1's deck, unchanged.

Where legs can go: the ESP32 and its wires fill the middle of the floor behind y = 13.7, so the front feet stand in the
strip in front of the tray, and the only leg further back is on the right, beside the board. The deck slides in from
the right (the open side), so a leg on the left that far back would have to pass through the board on the way in.

Run:  python v3_deck.py   -> out/v3/arcade_deck_v4_blue.stl and .3mf, self-checks printed
Needs: numpy trimesh manifold3d (same as cabinet.py). v1 and v2 files are not touched.
"""
import contextlib, io, json, os, sys, zipfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):          # cabinet.py builds and checks v1 on import; keep it quiet
    import cabinet as c
from cabinet import M, box, place_panel, frame_of, to_trimesh, on_bed, affine

OUT = os.path.join(c.OUT, "v4"); os.makedirs(OUT, exist_ok=True)

GAP = 0.1               # every foot to what it stands on, with the deck seated
SLED_TOP_REAL = c.WALL + 1.6   # the tray rests on the floor (the model floats it 0.15 for clearance): its plate top
FRONT_Y = (0.6, 9.2)    # floor strip in front of the tray (tray starts at y = 9.66), clear of the front wall (y = -0.2)
FOOT_H = 3.0            # front feet are this tall before they start to narrow, so the hull clears the tray's edge

D_O, D_V, D_N, D_L = frame_of(*c.PANELS["deck"])
D_FACE = D_O - D_N * c.LIP
R_DECK = np.array([(1, 0, 0), (0, D_V[0], D_V[1]), (0, D_N[0], D_N[1])], float).T

JOY_BOT = -c.PT - c.JOY_DROP - c.JOY_PCB_T - 1.6        # bottom of the stick's rails
BTN_BOT = -c.PT - c.BTN_DROP - 1.6 - 1.6                # bottom of the button's rails
UNDER_JOY = -24.0       # below this, nothing of the stick board (pins included)
UNDER_BTN = -16.5       # below this, nothing of the button board (pins included)
V_FRONT = 5.5           # legs start this far along the deck: clear of the body's front ledge (to 3.6)


def to_deck_local(m):
    t = np.array((c.SIDE, D_FACE[0], D_FACE[1]))
    Ri = R_DECK.T
    return affine(m, [tuple(Ri[:, 0]), tuple(Ri[:, 1]), tuple(Ri[:, 2])], tuple(-Ri @ t))


def A(x0, x1, y0, y1, z0, z1):
    """a box given in assembled coordinates (x from the left inner wall), returned in deck-local coordinates"""
    return to_deck_local(box(c.SIDE + x0, c.SIDE + x1, y0, y1, z0, z1))


def front_foot(x0, x1):
    z = c.WALL + GAP
    return A(x0, x1, FRONT_Y[0], FRONT_Y[1], z, z + FOOT_H)


def leg(x0, x1, v0, v1, top, x_foot):
    """rail-width column from the deck down to `top`, then a hull to a foot on the front floor strip (convex parts)"""
    col = box(x0, x1, v0, v1, top, -c.PT + 0.01)
    neck = box(x0, x1, v0, v1, top, top + 0.5)
    return [col, M.batch_hull([neck, front_foot(*x_foot)])]


def U(parts):
    return M.batch_boolean(parts, __import__("manifold3d").OpType.Add) if len(parts) > 1 else parts[0]


# solid parts of the rails, in deck-local x (see cabinet.pcb_rails)
JL = (0.3, 1.9)          # stick, outer (left) rail
JR = (28.3, 29.9)        # stick, inner rail
BL = (31.15, 32.75)      # button, inner rail
BR = (48.15, 49.75)      # button, outer (right) rail


def spine():
    """joins the two inner rails into one beam the full rail length"""
    web = box(JR[0], BL[1], V_FRONT, D_L - 4.6, BTN_BOT, -c.PT + 0.01)
    deep = box(JR[0], BL[1], V_FRONT, 17.0, JOY_BOT, -c.PT + 0.01)
    return web + deep


def left_leg():
    rail_ext = box(JL[0], JL[1], V_FRONT, 7.01, JOY_BOT, -c.PT + 0.01)        # the rail starts at v = 7
    return [rail_ext] + leg(JL[0], JL[1], V_FRONT, 13.0, UNDER_JOY, (0.3, 9.5))


def middle_leg():
    return leg(JR[0], BL[1], V_FRONT, 13.0, UNDER_JOY, (25.0, 36.0))


def right_frame():
    """button side: the outer rail taken down past the board, a leg to the floor at the front,
    and a post onto the tray plate beside the ESP32, all joined by a sloped beam under the button"""
    rail = box(BR[0], BR[1], V_FRONT, D_L - 4.6, UNDER_BTN, -c.PT + 0.01)    # rail deepened, and run forward
    # beam under the button: its top slopes at 45 degrees out from the rail, so it prints without supports
    beam = M.batch_hull([box(BR[0], BR[1], V_FRONT, 28.0, UNDER_BTN - 0.5, UNDER_BTN + 0.01),
                         box(44.5, BR[1], V_FRONT, 28.0, UNDER_BTN - 4.6, UNDER_BTN - 4.1)])
    front = leg(BR[0], BR[1], V_FRONT, 13.0, UNDER_BTN, (40.0, 47.0))
    rear_foot = A(42.0, 46.4, 16.0, 27.0, SLED_TOP_REAL + GAP, SLED_TOP_REAL + GAP + 2.0)
    rear = M.batch_hull([beam ^ A(-5, 70, 16.0, 27.0, -50, 90), rear_foot])
    return [rail, beam] + front + [rear]


def tie_bar():
    """along the floor, joining the three front feet; a ridge, so it bridges cleanly when printed upside down"""
    z = c.WALL + GAP
    y0 = FRONT_Y[0]
    return [M.batch_hull([A(0.3, 47.0, y0, y0 + 4.0, z, z + 0.4), A(0.3, 47.0, y0 + 1.6, y0 + 2.4, z + 3.6, z + 4.0)])]


ESP_TOP = 32.15 + 1.5   # wires off the esp32 reach z = 32.15 (assembled); ribs stay this far above, so they slide in over it


def d_bot(v):
    """deepest a rib may go at v without coming within 1.5 mm of the esp32 and its wires"""
    return (ESP_TOP - D_FACE[1] - D_V[1] * v) / D_N[1] + 0.05


def deep_rib(x0, x1, v0, v1):
    return M.batch_hull([box(x0, x1, v0, v0 + 0.01, d_bot(v0), -c.PT + 0.01),
                         box(x0, x1, v1 - 0.01, v1, d_bot(v1), -c.PT + 0.01)])


V_BACK = D_L - 4.6


def ribs():
    return [deep_rib(JL[0], JL[1], 7.0, V_BACK), deep_rib(JR[0], BL[1], 13.0, V_BACK), deep_rib(BR[0], BR[1], 13.0, V_BACK)]


def front_tie():
    """a ridge across under both boards at the front legs, tying the three legs and the ribs into one frame"""
    return [M.batch_hull([box(JL[0], BR[1], 10.4, 13.0, -27.0, -26.4), box(JL[0], BR[1], 11.69, 11.71, -24.2, -24.0)])]


def rear_right():
    """a second post onto the tray plate under the back of the button side, and a foot rail joining both posts"""
    beam = M.batch_hull([box(BR[0], BR[1], 26.0, V_BACK, UNDER_BTN - 0.5, UNDER_BTN + 0.01),
                         box(44.5, BR[1], 26.0, V_BACK, UNDER_BTN - 4.6, UNDER_BTN - 4.1)])
    foot = A(42.0, 46.4, 29.0, 34.0, SLED_TOP_REAL + GAP, SLED_TOP_REAL + GAP + 2.0)
    post = M.batch_hull([beam ^ A(-5, 70, 28.0, 34.0, -50, 90), foot])
    z = SLED_TOP_REAL + GAP
    rail = M.batch_hull([A(42.0, 46.4, 16.0, 34.0, z, z + 0.4), A(44.19, 44.21, 16.0, 34.0, z + 2.4, z + 2.6)])   # a ridge
    return [beam, post, rail]


def leg_parts():
    return left_leg() + middle_leg() + right_frame() + tie_bar() + front_tie() + rear_right()


def additions():
    return spine() + U(leg_parts() + ribs())


def deck_v3():
    return c.deck() + additions()


# ---------- checks ----------
ok = True
def check(cond, what):
    global ok; ok &= bool(cond); print("PASS " if cond else "FAIL ", what)

v1_deck = c.deck()
v3 = deck_v3()
check((v1_deck - v3).volume() < 1e-6, "all of the v1 deck is still there")
ends = box(-5, 60, -5, 4.5, -8, 5) + box(-5, 60, D_L - 4.5, D_L + 5, -8, 5)
add_local = v3 - v1_deck
check((add_local ^ ends).volume() < 1e-3, "nothing added at either slot end")
check((add_local ^ box(-5, 60, -5, D_L + 5, -c.PT + 0.02, 5)).volume() < 1e-3, "nothing added on or above the panel's underside")
b1, b3 = v1_deck.bounding_box(), v3.bounding_box()
check(b3[0] >= b1[0] - 1e-6 and b3[3] <= b1[3] + 1e-6, f"width unchanged ({b1[0]:.2f} to {b1[3]:.2f})")

# against the v1 prints: the committed v1 STLs, placed where cabinet.py puts them
v1_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for k, p in c.full.items():
    fn = os.path.join(v1_dir, f"arcade_{k}_{'red' if c.colour[k] == c.RED else 'blue'}.stl")
    t = __import__("trimesh").load(fn)
    t2 = to_trimesh(p)
    same = t.vertices.shape == t2.vertices.shape and np.allclose(np.sort(t.vertices, 0), np.sort(t2.vertices, 0), atol=1e-3)
    check(same, f"v1 print {os.path.basename(fn)} is the shape cabinet.py places in the fit checks")

added = place_panel(add_local, "deck")
sled_real = c.parts["sled"].translate((0, 0, -0.15))          # tray resting on the floor
for k, p in {**{k: v for k, v in c.parts.items() if k not in ("deck", "sled")}, "sled (resting on the floor, as it sits)": sled_real}.items():
    vol = (added ^ p).volume()
    check(vol < 0.5, f"v4 additions clear of {k}  ({vol:.2f} mm3)")

placed_parts = [place_panel(x, "deck") for x in leg_parts() + ribs()]
def swept(target):
    return sum((M.batch_hull([pp, pp.translate((60, 0, 0))]) ^ target).volume() for pp in placed_parts)
for k in ("body", "sled", "bezel", "marquee"):
    vol = swept(c.parts[k] if k != "sled" else sled_real)
    check(vol < 0.5, f"legs slide in from the open side past {k}  ({vol:.2f} mm3)")
for nm, e in c.env.items():
    vol = swept(e)
    if nm.startswith("esp32"):
        check(vol < 0.5, f"legs slide in past the {nm}  ({vol:.2f} mm3)")

env = dict(c.env)
env["joystick pcb + pins under it"] = c.envelope_deck(c.JOY_X, 4.0, 38.0, c.JOY_W, -c.PT - c.JOY_DROP - c.JOY_PCB_T - 2.2, -c.PT - c.JOY_DROP)
env["button pcb + pins under it"] = c.envelope_deck(c.BTN_X, 7.0, 33.0, c.BTN_W, -c.PT - c.BTN_DROP - 1.6 - 2.2, -c.PT - c.BTN_DROP)
env["stick wires off the back (16 mm plugs)"] = c.envelope_deck(c.JOY_X, 36.0, 52.0, 14.0, -c.PT - c.JOY_DROP - c.JOY_PCB_T - 2.6, -c.PT - c.JOY_DROP + 1.0)
env["button wires off the back"] = c.envelope_deck(c.BTN_X, 31.0, 47.0, 10.0, -c.PT - c.BTN_DROP - 1.6 - 2.6, -c.PT - c.BTN_DROP + 1.0)
env["esp32 wires, 2 mm of spread each side"] = box(c.W / 2 - 16.5, c.W / 2 + 16.5, c.H[0] - c.WALL - 0.8 - c.ESP[1], c.H[0] - c.WALL - 0.8, c.WALL + 0.15 + 10.7, c.WALL + 0.15 + 8.2 + 22)
vol = swept(env["esp32 wires, 2 mm of spread each side"])
check(vol < 0.5, f"legs slide in past the esp32 wires with 2 mm of spread  ({vol:.2f} mm3)")
for k, e in env.items():
    vol = (added ^ e).volume()
    check(vol < 0.5, f"v4 additions clear of {k}  ({vol:.2f} mm3)")

seated = place_panel(v3, "deck")
lo = seated.bounding_box()[2]
check(abs(lo - (c.WALL + GAP)) < 0.02, f"front feet {lo - c.WALL:.2f} mm above the floor")
rf = place_panel(U(right_frame() + rear_right()), "deck") ^ box(0, 60, 16.0, 34.0, -1, SLED_TOP_REAL + 1.0)
check(abs(rf.bounding_box()[2] - SLED_TOP_REAL - GAP) < 0.02, f"rear foot {rf.bounding_box()[2] - SLED_TOP_REAL:.2f} mm above the tray plate (tray resting on the floor)")
n_feet = len((seated ^ box(-10, 70, -10, 80, -1, c.WALL + GAP + 0.3)).decompose()) + len(rf.decompose())
check(n_feet >= 2, "feet on the floor and on the tray")

pr = on_bed(v3.rotate((180, 0, 0)))          # face down, legs up, like v1
t = to_trimesh(pr)
check(t.is_watertight and len(pr.decompose()) == 1, f"arcade_deck_v4_blue is one watertight piece  {np.round(t.extents, 1)}")


def overhang_area(t, limit=45.0):
    nz = t.face_normals[:, 2]; zc = t.triangles_center[:, 2]
    bad = (nz < -np.sin(np.radians(90 - limit))) & (zc > 0.3)
    return float(t.area_faces[bad].sum())

base = overhang_area(to_trimesh(on_bed(v1_deck.rotate((180, 0, 0)))))
oa = overhang_area(t) - base
check(oa < 25, f"prints face down without supports ({oa:.1f} mm2 steeper than 45 degrees beyond v1's short bridges)")
t.export(os.path.join(OUT, "arcade_deck_v4_blue.stl"))

# ---------- .3mf with the print settings in ----------
SETTINGS = {"layer_height": "0.28", "wall_loops": "2", "sparse_infill_density": "5%", "enable_support": "0",
            "enable_prime_tower": "0"}       # the original v1 settings (arcade_plate_2_blue.3mf)
tt = t.copy(); b = tt.bounds
tt.apply_translation((130 - (b[0][0] + b[1][0]) / 2, 130 - (b[0][1] + b[1][1]) / 2, -b[0][2]))
vs = "".join(f'<vertex x="{a:.3f}" y="{b_:.3f}" z="{c_:.3f}"/>' for a, b_, c_ in tt.vertices)
ts = "".join(f'<triangle v1="{a}" v2="{b_}" v3="{c_}"/>' for a, b_, c_ in tt.faces)
model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
         f'<resources><object id="1" type="model" name="arcade_deck_v4_blue"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object></resources>'
         '<build><item objectid="1"/></build></model>')
with zipfile.ZipFile(os.path.join(OUT, "arcade_deck_v4_blue.3mf"), "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr("3D/3dmodel.model", model)
    z.writestr("Metadata/model_settings.config", '<?xml version="1.0" encoding="UTF-8"?><config><object id="1"><metadata key="name" value="arcade_deck_v4_blue"/><metadata key="extruder" value="1"/></object></config>')
    z.writestr("Metadata/project_settings.config", json.dumps({"filament_colour": ["#1F4FBF"], **SETTINGS}))
print("ALL OK" if ok else "SOME CHECKS FAILED")
