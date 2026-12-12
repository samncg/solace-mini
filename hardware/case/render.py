"""Headless preview renders of the case STLs.
usage: blender -b -P render.py -- <out_dir>      (Blender 4.2+; reads ./out/*.stl next to this file)"""
import bpy, sys, os, math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'out')
DST = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.join(HERE, 'renders')
os.makedirs(DST, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 48
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1000, 1400
sc.render.film_transparent = False
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.86, 0.87, 0.89, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.9


def mat(name, rgb, rough=0.6, metal=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Alpha'].default_value = alpha
    return m


M = {'case': mat('case', (0.045, 0.05, 0.058), 0.8), 'orange': mat('orange', (1.0, 0.11, 0.0), 0.5),
     'knob': mat('knob', (0.55, 0.57, 0.6), 0.3, 1.0), 'ref': mat('ref', (0.83, 0.84, 0.81), 0.6)}   # white-mask boards
COL = {'front_shell': 'case', 'back_lid': 'case', 'button_cap_1': 'case', 'button_cap_2': 'case', 'button_cap_3': 'case',
       'collar': 'orange', 'knob': 'knob', 'ref_internals': 'ref'}
obj = {}
for n, mk in COL.items():
    bpy.ops.wm.stl_import(filepath=os.path.join(SRC, n + '.stl'))
    o = bpy.context.selected_objects[0]; o.name = n
    o.data.materials.append(M[mk])
    o.rotation_euler = (math.radians(90), 0, 0)      # case y (along the stick) -> up, display (+z) -> -Y
    obj[n] = o

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 85
for loc, e in (((150, -200, 220), 900000), ((-200, 120, 120), 350000), ((0, -50, -150), 150000)):
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'POINT')); l.data.energy = e; l.data.shadow_soft_size = 40
    l.location = loc; sc.collection.objects.link(l)


def shoot(name, eye, target=(0, 0, 55), show=None, offs=None):
    for n, o in obj.items():
        o.hide_render = show is not None and n not in show
        o.location = Vector((0, 0, 0))
    for n, d in (offs or {}).items():
        obj[n].location = Vector(d)
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(DST, name + '.png')
    bpy.ops.render.render(write_still=True)


case = ['front_shell', 'back_lid', 'button_cap_1', 'button_cap_2', 'button_cap_3', 'collar', 'knob']
shoot('case_front', (170, -260, 150), show=case)
shoot('case_back', (-170, 260, 140), show=case)
shoot('case_exploded', (230, -230, 160), (0, 0, 55), show=case + ['ref_internals'],
      offs={'front_shell': (0, -32, 0), 'back_lid': (0, 32, 0), 'knob': (0, 0, 14), 'collar': (0, 0, 7),
            'button_cap_1': (-10, 26, 0), 'button_cap_2': (-10, 26, 0), 'button_cap_3': (-10, 26, 0)})
shoot('case_top_end', (60, -90, 190), (0, 0, 100), show=case)
