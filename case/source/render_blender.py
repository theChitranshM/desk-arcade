"""Stills of the assembled cabinet.  Blender -b -P render_blender.py -- <assembled_dir> <screen.png> <outdir>
Render only: the colours are a suggestion and the joystick cap is a stand-in for the bought one."""
import bpy, math, sys, os
from mathutils import Vector, Matrix
src, screen_png, out = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def mat(name, rgb, rough=.55):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    return m
black = mat("black", (.018, .018, .022)); yellow = mat("yellow", (.95, .56, .012)); red = mat("red", (.62, .012, .012), .3)
grey = mat("grey", (.06, .06, .065))
col = {"body": black, "side": black, "deck": yellow, "bezel": yellow, "marquee": yellow, "sled": grey, "button": red}
for n, m in col.items():
    bpy.ops.wm.stl_import(filepath=os.path.join(src, n + ".stl"), global_scale=0.001)
    o = bpy.context.selected_objects[0]; o.data.materials.append(m); bpy.context.view_layer.update()
    if n == "marquee":
        # raised art in black: the filament change
        o.data.materials.append(black)
        p0 = Vector((0, .031, .123)); p1 = Vector((0, .033, .150))
        v = (p1 - p0).normalized(); nrm = Vector((0, -v.z, v.y))
        face = p0 - nrm * .0012
        for f in o.data.polygons:
            if (o.matrix_world @ f.center - face).dot(nrm) > .0004: f.material_index = 1
def frame(p0, p1):
    p0 = Vector((0, *p0)) * .001; p1 = Vector((0, *p1)) * .001
    v = (p1 - p0); L = v.length; v.normalize(); n = Vector((0, -v.z, v.y))
    return p0 - n * .0012, v, n, L
# screen
o, v, n, L = frame((36, 64), (48, 118))
c = o + v * (L / 2 + .004) + Vector((.033, 0, 0)) - n * .0022
bpy.ops.mesh.primitive_plane_add(size=1); pl = bpy.context.object
w, h = .021744, .010864
R = Matrix((Vector((1, 0, 0)), v, n)).transposed().to_4x4()
pl.matrix_world = Matrix.Translation(c) @ R @ Matrix.Diagonal((w, h, 1, 1))
sm = bpy.data.materials.new("screen"); sm.use_nodes = True; t = sm.node_tree
t.nodes.clear()
tex = t.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(screen_png); tex.interpolation = "Closest"
e = t.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value = 3.0
ou = t.nodes.new("ShaderNodeOutputMaterial")
t.links.new(tex.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], ou.inputs[0])
pl.data.materials.append(sm)
bpy.ops.mesh.primitive_plane_add(size=1); gl = bpy.context.object
gl.matrix_world = Matrix.Translation(c - n * .0003) @ R @ Matrix.Diagonal((.026, .016, 1, 1)); gl.data.materials.append(mat("glass", (.004, .004, .005), .15))
# joystick cap (stand-in)
o, v, n, L = frame((-6, 56), (36, 64))
j = o + v * .027 + Vector((.022, 0, 0))
bpy.ops.mesh.primitive_cylinder_add(radius=.0045, depth=.026, location=j + n * .001, vertices=48)
s = bpy.context.object; s.rotation_mode = "QUATERNION"; s.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(n); s.data.materials.append(grey)
bpy.ops.mesh.primitive_cylinder_add(radius=.0102, depth=.008, location=j + n * .0125, vertices=64)
s = bpy.context.object; s.rotation_mode = "QUATERNION"; s.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(n); s.data.materials.append(red)
bv = s.modifiers.new("b", "BEVEL"); bv.width = .0022; bv.segments = 5
for ob in sc.objects:
    if ob.type == "MESH" and "Cylinder" in ob.name:
        for f in ob.data.polygons: f.use_smooth = True
# floor, lights
bpy.ops.mesh.primitive_plane_add(size=6); bpy.context.object.data.materials.append(mat("floor", (.028, .03, .036), .7))
def light(loc, energy, size, rgb=(1, 1, 1)):
    d = bpy.data.lights.new("l", "AREA"); d.energy = energy; d.size = size; d.color = rgb
    ob = bpy.data.objects.new("l", d); sc.collection.objects.link(ob); ob.location = loc
    ob.rotation_mode = "QUATERNION"; ob.rotation_quaternion = (Vector((.033, .04, .075)) - Vector(loc)).to_track_quat("-Z", "Y")
light((-.35, -.4, .42), 5.5, .35); light((.45, -.15, .25), 2.2, .5, (.75, .85, 1)); light((.1, .45, .35), 5, .2, (1, .75, .5))
wd = bpy.data.worlds.new("w"); wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = (.012, .013, .017, 1); sc.world = wd
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 70
sc.render.engine = "CYCLES"; sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 900, 1100
for name, loc in {"cabinet-front": (-.02, -.50, .24), "cabinet-hero": (-.30, -.42, .26), "cabinet-side": (.47, -.25, .19)}.items():
    cam.location = loc; cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (Vector((.033, .04, .074)) - Vector(loc)).to_track_quat("-Z", "Y")
    sc.render.filepath = os.path.join(out, name + ".png"); bpy.ops.render.render(write_still=True)
