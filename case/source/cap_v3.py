"""Desk arcade, stick cap v3: a straight flat slot sized from the original cap, printed as a fit ladder of 3.

Cap v2's tapered slot (4.4 x 2.4 mm at the mouth) was far too big. Measured from a photo of the original black
cap on an inch cutting mat (about 10.1 px per mm, checked against the red cap's 14 mm knob and 5.6 mm stem):
  hub about 5.2 mm across, slot about 1.4-1.75 mm by 2.5-2.8 mm, so roughly 1.5 x 2.7 mm.
v3 uses a straight slot (no taper) at three sizes, so one print finds the fit:
  1 = 1.5 x 2.7 mm (tight, same as the original), 2 = 1.7 x 2.9 mm (best guess for a printed hole), 3 = 1.9 x 3.1 mm (loose).
Notches on the knob's rim tell them apart: one notch = size 1, two = size 2, three = size 3.
Same long stem, sleeve, slit and bat-top knob as v1 and v2, so it clears the deck hole at full tilt.

Run:  python cap_v3.py  -> out/cap_v3/arcade_stick_v3_red.3mf and .stl (all three), plus one STL per size
"""
import contextlib, io, json, os, sys, zipfile
import numpy as np
import trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import cabinet as c
from cabinet import M, box, prism, circle, place_panel, to_trimesh, on_bed

OUT = os.path.join(c.OUT, "cap_v3"); os.makedirs(OUT, exist_ok=True)

SIZES = {1: (2.7, 1.5), 2: (2.9, 1.7), 3: (3.1, 1.9)}   # slot width x thickness, straight
DEPTH = 7.0
SLEEVE_D = 6.6
SLIT_W, SLIT_H = 0.5, 4.0
STEM_D, STEM_LEN = 5.6, 16.0
KNOB_D, KNOB_H = 14.0, 6.0
BAND = 1.2


def slab(w, t, z0, z1):
    return box(-w / 2, w / 2, -t / 2, t / 2, z0, z1)


def cap(n):
    w, th = SIZES[n]
    sleeve_h = DEPTH + 1.2
    s = M.batch_hull([prism(circle(SLEEVE_D / 2 - 0.4), 0, 0.01), prism(circle(SLEEVE_D / 2), 0.4, sleeve_h)])
    s += M.batch_hull([prism(circle(SLEEVE_D / 2), sleeve_h - 0.01, sleeve_h), prism(circle(STEM_D / 2), sleeve_h + 1.0, sleeve_h + 1.01)])
    z0 = sleeve_h + STEM_LEN
    s += prism(circle(STEM_D / 2), sleeve_h, z0 + 0.01)
    cone = (KNOB_D - STEM_D) / 2
    zb = z0 + cone
    s += M.batch_hull([prism(circle(STEM_D / 2), z0, z0 + 0.01), prism(circle(KNOB_D / 2), zb, zb + 0.01)])
    s += prism(circle(KNOB_D / 2), zb, zb + BAND)
    s += M.sphere(KNOB_D / 2, 96).scale((1, 1, (KNOB_H - BAND) / (KNOB_D / 2) * 0.9)).translate((0, 0, zb + BAND)) ^ box(-20, 20, -20, 20, zb + BAND, 99)
    # straight slot with a 0.3 mm lead-in at the mouth and a pointed roof (prints without a bridge)
    s -= M.batch_hull([slab(w + 0.6, th + 0.6, -0.01, 0.0), slab(w, th, 0.3, 0.31)])
    s -= slab(w, th, 0.3, DEPTH)
    s -= M.batch_hull([slab(w, th, DEPTH - 0.01, DEPTH), slab(w, 0.05, DEPTH + th / 2, DEPTH + th / 2 + 0.01)])
    s -= box(-SLEEVE_D, SLEEVE_D, -SLIT_W / 2, SLIT_W / 2, -0.01, SLIT_H)      # lets the sleeve spring onto the pin
    # size notches on the knob's rim: V-shaped, so they need no support
    for k in range(n):
        a = np.radians(90 + (k - (n - 1) / 2) * 14)
        r = KNOB_D / 2
        notch = M.batch_hull([box(-0.45, 0.45, -0.01, 0.01, zb + 0.2, zb + BAND + 0.6), box(-0.01, 0.01, -0.6, 0.6, zb + 0.2, zb + BAND + 0.6)])
        s -= notch.rotate((0, 0, np.degrees(a) - 90)).translate((r * np.cos(a), r * np.sin(a), 0))
    return s


ok = True
def check(cond, what):
    global ok; ok &= bool(cond); print("PASS " if cond else "FAIL ", what)

PIN_TIP = -c.PT - c.JOY_DROP + 23.4
PIVOT = -c.PT - c.JOY_DROP + 10.0
deck_a = place_panel(c.deck(), "deck")
meshes = {}
for n, (w, th) in SIZES.items():
    m = cap(n)
    t = to_trimesh(on_bed(m))
    check(t.is_watertight and len(m.decompose()) == 1, f"size {n} ({w} x {th} mm slot) is one watertight piece  {np.round(t.extents, 1)}")
    # the slot really is that size, all the way up
    for z in (0.5, 3.5, 6.8):
        inside = (m ^ slab(w - 0.02, th - 0.02, z - 0.05, z + 0.05)).volume()
        walls = (m ^ (slab(w + 0.2, th + 0.2, z - 0.05, z + 0.05) - slab(w, th, z - 0.05, z + 0.05))).volume()
        check(inside < 1e-4 and walls > 1e-3, f"size {n}: slot exactly {w} x {th} mm at {z} mm deep (open inside, walls at the edge)")
    check((SLEEVE_D - w) / 2 >= 1.5, f"size {n}: sleeve wall at the slot's ends {(SLEEVE_D - w) / 2:.2f} mm")
    cap_on = m.translate((c.JOY_X, c.JOY_V, PIN_TIP - DEPTH))
    swings = [cap_on.translate((-c.JOY_X, -c.JOY_V, -PIVOT)).rotate((ax, ay, 0)).translate((c.JOY_X, c.JOY_V, PIVOT))
              for ax, ay in ((25, 0), (-25, 0), (0, 25), (0, -25), (18, 18), (18, -18), (-18, 18), (-18, -18), (0, 0))]
    swing_a = place_panel(M.batch_hull(swings), "deck")
    worst = max((swing_a ^ c.parts[k]).volume() for k in ("body", "bezel", "marquee", "button"))
    dv = sum((place_panel(s_, "deck") ^ deck_a).volume() for s_ in swings)
    check(worst < 0.5 and dv < 0.5, f"size {n}: at 25 degrees tilt clear of body, bezel, marquee, button ({worst:.2f}) and deck hole ({dv:.2f} mm3)")
    nz = t.face_normals[:, 2]; zc = t.triangles_center[:, 2]
    oa = float(t.area_faces[(nz < -np.sin(np.radians(45))) & (zc > 0.3)].sum())
    check(oa < 25, f"size {n}: prints upright, slot on the bed, no supports ({oa:.1f} mm2 steeper than 45 degrees)")
    t.export(os.path.join(OUT, f"arcade_stick_v3_red_size{n}.stl"))
    meshes[n] = t

SETTINGS = {"layer_height": "0.28", "wall_loops": "2", "sparse_infill_density": "5%", "enable_support": "0", "enable_prime_tower": "0"}
placed = []
for i, n in enumerate(SIZES):
    tt = meshes[n].copy(); b = tt.bounds
    tt.apply_translation((110 + 20 * i - (b[0][0] + b[1][0]) / 2, 130 - (b[0][1] + b[1][1]) / 2, -b[0][2]))
    placed.append((n, tt))
trimesh.util.concatenate([p[1] for p in placed]).export(os.path.join(OUT, "arcade_stick_v3_red.stl"))
objs = []
for oid, (n, tt) in enumerate(placed, 1):
    vs = "".join(f'<vertex x="{a:.3f}" y="{b_:.3f}" z="{c_:.3f}"/>' for a, b_, c_ in tt.vertices)
    ts = "".join(f'<triangle v1="{a}" v2="{b_}" v3="{c_}"/>' for a, b_, c_ in tt.faces)
    objs.append(f'<object id="{oid}" type="model" name="arcade_stick_v3_red_size{n}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
         f'<resources>{"".join(objs)}</resources><build>{"".join(f"<item objectid=\"{i}\"/>" for i in range(1, len(objs) + 1))}</build></model>')
cfg = "".join(f'<object id="{i}"><metadata key="name" value="arcade_stick_v3_red_size{n}"/><metadata key="extruder" value="1"/></object>' for i, (n, _) in enumerate(placed, 1))
with zipfile.ZipFile(os.path.join(OUT, "arcade_stick_v3_red.3mf"), "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr("3D/3dmodel.model", model)
    z.writestr("Metadata/model_settings.config", f'<?xml version="1.0" encoding="UTF-8"?><config>{cfg}</config>')
    z.writestr("Metadata/project_settings.config", json.dumps({"filament_colour": ["#C12E1F"], **SETTINGS}))
print("volumes cm3:", {n: round(meshes[n].volume / 1000, 2) for n in meshes}, "height", round(meshes[1].extents[2], 1))
print("ALL OK" if ok else "SOME CHECKS FAILED")
