"""Desk arcade, stick cap v2: a tapered flat slot for the KY-023's thin, roughly rectangular metal pin.

The cap v1 (v2_parts.py) had a round 3.2 mm bore, but the pin is a thin flat post. No maker publishes its size,
so v2's socket is a tapered slot that wedges onto any flat pin in a range:
  mouth 2.4 x 4.4 mm, narrowing to 0.9 x 2.6 mm at 7 mm deep. A pin from about 1.0 to 2.3 mm thick and
  2.7 to 4.3 mm wide goes in until it binds, and the cap stops there.
A slit across the sleeve's thin direction lets the two halves spring apart, so it grips rather than splits.
Same long stem and bat-top knob as v1, so it clears the deck hole at full tilt.

Run:  python cap_v2.py  -> out/cap_v2/arcade_stick_v2_red.stl and .3mf, self-checks printed
"""
import contextlib, io, json, os, sys, zipfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import cabinet as c
from cabinet import M, box, prism, circle, place_panel, to_trimesh, on_bed

OUT = os.path.join(c.OUT, "cap_v2"); os.makedirs(OUT, exist_ok=True)

MOUTH = (4.4, 2.4)       # slot width x thickness at the mouth
INNER = (2.6, 0.9)       # at the top of the slot
DEPTH = 7.0
SLEEVE_D = 6.6
SLIT_W, SLIT_H = 0.6, 5.0
STEM_D, STEM_LEN = 5.6, 16.0
KNOB_D, KNOB_H = 14.0, 6.0


def slab(w, t, z0, z1):
    return box(-w / 2, w / 2, -t / 2, t / 2, z0, z1)


def cap():
    sleeve_h = DEPTH + 1.2
    s = M.batch_hull([prism(circle(SLEEVE_D / 2 - 0.4), 0, 0.01), prism(circle(SLEEVE_D / 2), 0.4, sleeve_h)])
    s += M.batch_hull([prism(circle(SLEEVE_D / 2), sleeve_h - 0.01, sleeve_h), prism(circle(STEM_D / 2), sleeve_h + 1.0, sleeve_h + 1.01)])
    z0 = sleeve_h + STEM_LEN
    s += prism(circle(STEM_D / 2), sleeve_h, z0 + 0.01)
    cone = (KNOB_D - STEM_D) / 2
    s += M.batch_hull([prism(circle(STEM_D / 2), z0, z0 + 0.01), prism(circle(KNOB_D / 2), z0 + cone, z0 + cone + 0.01)])
    band = 1.2
    s += prism(circle(KNOB_D / 2), z0 + cone, z0 + cone + band)
    s += M.sphere(KNOB_D / 2, 96).scale((1, 1, (KNOB_H - band) / (KNOB_D / 2) * 0.9)).translate((0, 0, z0 + cone + band)) ^ box(-20, 20, -20, 20, z0 + cone + band, 99)
    # tapered slot, with a 0.4 mm lead-in at the mouth
    s -= M.batch_hull([slab(MOUTH[0] + 0.8, MOUTH[1] + 0.8, -0.01, 0.0), slab(MOUTH[0], MOUTH[1], 0.4, 0.41), slab(*INNER, DEPTH - 0.01, DEPTH)])
    s -= box(-SLEEVE_D, SLEEVE_D, -SLIT_W / 2, SLIT_W / 2, -0.01, SLIT_H)      # splits the sleeve across the thin direction
    return s


ok = True
def check(cond, what):
    global ok; ok &= bool(cond); print("PASS " if cond else "FAIL ", what)

m = cap()
t = to_trimesh(on_bed(m))
check(t.is_watertight and len(m.decompose()) == 1, f"arcade_stick_v2_red is one watertight piece  {np.round(t.extents, 1)}")

# the slot's taper, and the wall left round it
for z in (0.5, 3.0, 6.9):
    f = z / DEPTH
    w = MOUTH[0] + (INNER[0] - MOUTH[0]) * f; th = MOUTH[1] + (INNER[1] - MOUTH[1]) * f
    print(f"      slot at {z:.1f} mm deep: {w:.2f} x {th:.2f} mm")
check((SLEEVE_D - MOUTH[0]) / 2 >= 1.0, f"sleeve wall at the slot's ends at least 1 mm ({(SLEEVE_D - MOUTH[0]) / 2:.1f})")

# on the stick, swung 25 degrees every way: clear of the deck hole and the cabinet (same pin tip and pivot as cap v1)
PIN_TIP = -c.PT - c.JOY_DROP + 23.4
PIVOT = -c.PT - c.JOY_DROP + 10.0
cap_on = m.translate((c.JOY_X, c.JOY_V, PIN_TIP - DEPTH))
swings = [cap_on.translate((-c.JOY_X, -c.JOY_V, -PIVOT)).rotate((ax, ay, 0)).translate((c.JOY_X, c.JOY_V, PIVOT))
          for ax, ay in ((25, 0), (-25, 0), (0, 25), (0, -25), (18, 18), (18, -18), (-18, 18), (-18, -18), (0, 0))]
swing_a = place_panel(M.batch_hull(swings), "deck")
for k in ("body", "bezel", "marquee", "button"):
    vol = (swing_a ^ c.parts[k]).volume()
    check(vol < 0.5, f"cap at full tilt clear of {k}  ({vol:.2f} mm3)")
deck_a = place_panel(c.deck(), "deck")
vol = sum((place_panel(s_, "deck") ^ deck_a).volume() for s_ in swings)
check(vol < 0.5, f"cap at full tilt clear of the deck hole  ({vol:.2f} mm3)")

nz = t.face_normals[:, 2]; zc = t.triangles_center[:, 2]
bad = (nz < -np.sin(np.radians(45))) & (zc > 0.3)
ceiling = INNER[0] * INNER[1]
oa = float(t.area_faces[bad].sum())
check(oa < 25, f"prints upright, slot on the bed, no supports ({oa:.1f} mm2 steeper than 45 degrees: the knob's cone and the slot's small ceiling)")

t.export(os.path.join(OUT, "arcade_stick_v2_red.stl"))
SETTINGS = {"layer_height": "0.28", "wall_loops": "2", "sparse_infill_density": "5%", "enable_support": "0", "enable_prime_tower": "0"}
tt = t.copy(); b = tt.bounds
tt.apply_translation((130 - (b[0][0] + b[1][0]) / 2, 130 - (b[0][1] + b[1][1]) / 2, -b[0][2]))
vs = "".join(f'<vertex x="{a:.3f}" y="{b_:.3f}" z="{c_:.3f}"/>' for a, b_, c_ in tt.vertices)
ts = "".join(f'<triangle v1="{a}" v2="{b_}" v3="{c_}"/>' for a, b_, c_ in tt.faces)
model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
         f'<resources><object id="1" type="model" name="arcade_stick_v2_red"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object></resources>'
         '<build><item objectid="1"/></build></model>')
with zipfile.ZipFile(os.path.join(OUT, "arcade_stick_v2_red.3mf"), "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr("3D/3dmodel.model", model)
    z.writestr("Metadata/model_settings.config", '<?xml version="1.0" encoding="UTF-8"?><config><object id="1"><metadata key="name" value="arcade_stick_v2_red"/><metadata key="extruder" value="1"/></object></config>')
    z.writestr("Metadata/project_settings.config", json.dumps({"filament_colour": ["#C12E1F"], **SETTINGS}))
print(f"cap height {t.extents[2]:.1f} mm, volume {t.volume / 1000:.2f} cm3")
print("ALL OK" if ok else "SOME CHECKS FAILED")
