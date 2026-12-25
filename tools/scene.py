"""Blender scene library: stylised 3D family characters + living room, shot library renderer.
Run: python3 scene.py --engine WORKBENCH|CYCLES --res 720 --samples 20 --shots ID,ID|all --out DIR
"""
import bpy, math, json, sys, os, time, argparse
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

D = math.radians
_mats = {}


def mat(color, rough=0.55, emit=0.0):
    key = (tuple(color), rough, emit)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new("m%d" % len(_mats))
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if emit > 0:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    _mats[key] = m
    return m


def empty(parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new("e", None)
    bpy.context.collection.objects.link(e)
    if parent:
        e.parent = parent
    e.location = loc
    return e


def _fin(o, color, rough, parent, loc, rot, scale):
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.append(mat(color, rough))
    if parent:
        o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale
    return o


def sphere(r, loc, color, parent=None, scale=(1, 1, 1), rot=(0, 0, 0), rough=0.5, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2)
    return _fin(bpy.context.object, color, rough, parent, loc, rot, scale)


def cyl(r, depth, loc, color, parent=None, scale=(1, 1, 1), rot=(0, 0, 0), rough=0.55):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=40)
    return _fin(bpy.context.object, color, rough, parent, loc, rot, scale)


def cone(r1, r2, depth, loc, color, parent=None, rough=0.6):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, vertices=48)
    return _fin(bpy.context.object, color, rough, parent, loc, (0, 0, 0), (1, 1, 1))


def box(size, loc, color, parent=None, rot=(0, 0, 0), rough=0.6):
    bpy.ops.mesh.primitive_cube_add(size=1)
    return _fin(bpy.context.object, color, rough, parent, loc, rot, size)


def torus(R, r, loc, color, parent=None, rot=(0, 0, 0), rough=0.4):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=48, minor_segments=16)
    return _fin(bpy.context.object, color, rough, parent, loc, rot, (1, 1, 1))


def limb(a, b, r, color, parent):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=max(d.length, 0.01), vertices=24)
    o = bpy.context.object
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.append(mat(color, 0.55))
    o.parent = parent
    o.location = (a + b) / 2
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return o


# ------------------------------------------------------------------ colours
SKIN = {'R': (0.62, 0.40, 0.27), 'S': (0.72, 0.48, 0.34), 'K': (0.80, 0.56, 0.40)}
BLACK = (0.02, 0.02, 0.025)
WHITE = (0.95, 0.95, 0.93)
MOUTH = (0.30, 0.03, 0.05)
GOLD = (0.95, 0.68, 0.12)

MOUTH_CLOSED = (0.09, 0.05, 0.02)
MOUTH_OPEN = (0.08, 0.06, 0.078)

DEFAULT_POSE = dict(head=(0, 0, 0), brow=0, brow_up=0, look=(0, 0), eye_open=1.0, hl=None, hr=None,
                    prop_l=None, prop_r=None, blush=True, bend=1.0)


def prop(kind, hand, parent, side):
    """prop held in hand; hand is local coords of hand."""
    h = Vector(hand)
    if kind == 'chappal':
        sole = box((0.19, 0.46, 0.055), h + Vector((0, -0.05, 0.28)), (0.15, 0.30, 0.85), parent, rot=(D(80), 0, D(12) * side))
        box((0.14, 0.17, 0.03), h + Vector((0, -0.09, 0.40)), (0.95, 0.55, 0.1), parent, rot=(D(80), 0, D(12) * side))
    elif kind == 'cup':
        cyl(0.13, 0.17, h + Vector((0, -0.05, 0.12)), WHITE, parent, rough=0.2)
        torus(0.07, 0.022, h + Vector((0.14 * side, -0.05, 0.12)), WHITE, parent, rot=(D(90), 0, 0))
        cyl(0.115, 0.02, h + Vector((0, -0.05, 0.2)), (0.45, 0.25, 0.1), parent, rough=0.1)
    elif kind == 'pin':
        cyl(0.045, 0.55, h + Vector((0, -0.05, 0.25)), (0.75, 0.55, 0.3), parent)


def build_char(kind, x, y, yaw, pose):
    p = dict(DEFAULT_POSE)
    p.update(pose)
    skin = SKIN[kind]
    root = empty(loc=(x, y, 0))
    root.rotation_euler = (0, 0, D(yaw))
    wife = kind in ('S', 'K')
    sh = 0.5 if wife else 0.62
    # ---- body
    if wife:
        saree = (0.78, 0.07, 0.10) if kind == 'S' else (0.08, 0.50, 0.25)
        blouse = (0.95, 0.72, 0.15) if kind == 'S' else (0.98, 0.85, 0.2)
        cone(0.85, 0.46, 1.55, (0, 0, 0.775), saree, root)
        sphere(0.5, (0, 0, 1.5), blouse, root, scale=(1.0, 0.8, 0.62))
        torus(0.64, 0.045, (0, 0, 1.02), GOLD, root)
        sleeve = blouse
        hz = 2.05
    else:
        kurta = (0.96, 0.90, 0.72)
        sphere(1.0, (0, 0, 0.98), kurta, root, scale=(0.84, 0.66, 0.92), rough=0.7)
        for sx in (-1, 1):
            cyl(0.2, 0.6, (sx * 0.27, 0, 0.27), WHITE, root)
            sphere(0.17, (sx * 0.27, -0.12, 0.06), (0.35, 0.2, 0.1), root, scale=(1, 1.5, 0.6))
        cyl(0.02, 0.01, (0, -0.64, 1.3), BLACK, root)  # button hint
        hz = 2.02
    sleeve = blouse if wife else (0.96, 0.90, 0.72)
    # ---- head
    head = empty(root, (0, 0, hz))
    hp, hr_, hy = p['head']
    head.rotation_euler = (D(hp), D(hr_), D(hy))
    sphere(0.5, (0, 0, 0), skin, head, scale=(1.0, 0.93, 1.04), rough=0.6)
    sphere(0.09, (0.49, 0.0, 0.0), skin, head); sphere(0.09, (-0.49, 0.0, 0.0), skin, head)
    sphere(0.19 * 0.4, (0, -0.465, -0.04), tuple(c * 0.85 for c in skin), head, scale=(1.0, 1.0, 1.0)).scale = (1.4, 1.3, 1.2)  # nose
    if p['blush']:
        for sx in (-1, 1):
            sphere(0.075, (sx * 0.29, -0.37, -0.1), (0.9, 0.42, 0.42), head, scale=(1, 0.35, 0.8))
    eo = p['eye_open']
    for sx in (-1, 1):
        sphere(0.115, (sx * 0.17, -0.40, 0.09), WHITE, head, scale=(1, 0.8, eo), rough=0.2)
        lx, lz = p['look']
        sphere(0.062, (sx * 0.17 + lx * 0.04, -0.495, 0.09 + lz * 0.04 * eo), BLACK, head, scale=(1, 0.5, eo), rough=0.1)
        # brows
        tilt = p['brow']
        th = D(-tilt) if sx > 0 else D(tilt)
        box((0.17, 0.035, 0.04), (sx * 0.17, -0.43, 0.25 + p['brow_up'] * 0.05 - 0.0), BLACK if kind != 'K' else (0.08, 0.04, 0.02),
            head, rot=(0, th, 0))
    base_z = -0.25 if kind == 'R' else -0.22
    mouth = sphere(1.0, (0, -0.41, base_z), MOUTH, head, scale=MOUTH_CLOSED, rough=0.3)
    # ---- hair / accessories
    if kind == 'R':
        for sx in (-1, 1):
            sphere(0.1, (sx * 0.42, 0.08, 0.14), BLACK, head, scale=(0.8, 1.2, 1.6))
            sphere(1.0, (sx * 0.14, -0.395, -0.115), BLACK, head, scale=(0.17, 0.06, 0.07), rot=(0, D(-14) * sx, 0))
            sphere(0.06, (sx * 0.32, -0.38, -0.06), BLACK, head)
        sphere(0.5, (0, 0.14, 0.2), BLACK, head, scale=(0.9, 0.7, 0.55))  # thin back hair
        box((0.025, 0.02, 0.09), (0, -0.425, 0.33), (0.85, 0.12, 0.1), head)  # tilak
    else:
        hair = BLACK if kind == 'S' else (0.12, 0.06, 0.03)
        sphere(0.52, (0, 0.075, 0.13), hair, head, scale=(1.0, 0.96, 0.9), rough=0.35)
        bind = (0.9, 0.05, 0.1) if kind == 'S' else (0.1, 0.2, 0.9)
        sphere(0.04, (0, -0.375, 0.3), bind, head, scale=(1, 0.5, 1))
        for sx in (-1, 1):
            sphere(0.05, (sx * 0.5, -0.02, -0.16), GOLD, head, rough=0.2)
        if kind == 'S':
            sphere(0.27, (0, 0.3, 0.42), hair, head, rough=0.35)  # bun
        else:
            for i in range(7):  # braid hanging over shoulder
                sphere(0.11 - i * 0.004, (0.34 + i * 0.015, 0.28 - i * 0.04, -0.15 - i * 0.2), hair, head, rough=0.35)
    # ---- arms
    sl = (-sh, 0, 1.45)
    sr = (sh, 0, 1.45)
    hl = p['hl'] or (-sh - 0.18, -0.05, 0.78)
    hr_pos = p['hr'] or (sh + 0.18, -0.05, 0.78)
    for s, h_, side in ((sl, hl, -1), (sr, hr_pos, 1)):
        s_, h2 = Vector(s), Vector(h_)
        mid = (s_ + h2) / 2 + Vector((side * 0.2 * p['bend'], -0.12 * p['bend'], -0.08 * p['bend']))
        limb(s_, mid, 0.115, sleeve, root)
        limb(mid, h2, 0.095, skin, root)
        sphere(0.115, h2, skin, root)
        sphere(0.115, s_, sleeve, root)
    for k, h_, side in (('prop_l', hl, -1), ('prop_r', hr_pos, 1)):
        if p[k]:
            prop(p[k], h_, root, side)
    return dict(root=root, head=head, mouth=mouth, kind=kind, base_z=base_z)


def build_room():
    wall = (0.96, 0.78, 0.58)
    box((30, 0.2, 14), (0, 3.4, 5), wall, rough=0.9)                       # back wall
    box((0.2, 14, 14), (-6.5, 0, 5), (0.93, 0.74, 0.55), rough=0.9)        # left wall
    box((0.2, 14, 14), (6.5, 0, 5), (0.93, 0.74, 0.55), rough=0.9)         # right wall
    box((30, 20, 0.2), (0, -2, -0.1), (0.62, 0.40, 0.25), rough=0.45)       # floor
    box((30, 0.15, 0.35), (0, 3.28, 0.18), (0.55, 0.33, 0.2))               # skirting
    # sofa
    box((4.2, 1.0, 0.7), (0, 2.5, 0.35), (0.45, 0.12, 0.18))
    box((4.2, 0.35, 1.3), (0, 2.95, 1.0), (0.5, 0.14, 0.2))
    for sx in (-1, 1):
        box((0.35, 1.1, 1.0), (sx * 2.2, 2.5, 0.5), (0.5, 0.14, 0.2))
    for sx in (-1.2, 0, 1.2):
        box((1.15, 0.25, 0.8), (sx, 2.62, 1.05), (0.9, 0.75, 0.3) if sx else (0.2, 0.5, 0.55), rot=(D(-8), 0, 0))
    # wall decor: frames, clock, window
    for fx, fz, fw, fh, col in ((-2.4, 4.1, 1.0, 1.3, (0.8, 0.5, 0.3)), (2.5, 3.9, 1.2, 0.9, (0.3, 0.5, 0.7)), (0.0, 4.5, 0.9, 1.1, (0.5, 0.7, 0.4))):
        box((fw + 0.12, 0.08, fh + 0.12), (fx, 3.25, fz), (0.25, 0.14, 0.08))
        box((fw, 0.05, fh), (fx, 3.2, fz), col)
    cyl(0.5, 0.08, (3.4, 3.22, 5.0), WHITE, rot=(D(90), 0, 0), rough=0.2)
    box((0.04, 0.03, 0.32), (3.4, 3.17, 5.14), BLACK)
    box((0.26, 0.03, 0.04), (3.53, 3.17, 5.0), BLACK)
    box((2.0, 0.08, 2.6), (-4.2, 3.22, 3.8), (0.6, 0.85, 0.95), rough=0.1)
    box((2.2, 0.1, 0.12), (-4.2, 3.2, 5.15), (0.3, 0.15, 0.08))
    for sx in (-1, 1):
        box((0.7, 0.2, 3.2), (-4.2 + sx * 1.25, 3.1, 3.6), (0.8, 0.25, 0.25))
    # plant
    cyl(0.3, 0.6, (5.0, 2.4, 0.3), (0.7, 0.35, 0.2))
    for i in range(6):
        a = i * 1.05
        sphere(0.3, (5.0 + 0.3 * math.cos(a), 2.4 + 0.3 * math.sin(a), 1.0 + 0.12 * i), (0.15, 0.5 + 0.03 * i, 0.2))
    # rug
    cyl(2.8, 0.03, (0, -0.2, 0.015), (0.75, 0.25, 0.2), scale=(1, 0.8, 1))
    cyl(2.5, 0.035, (0, -0.2, 0.017), (0.95, 0.75, 0.35), scale=(1, 0.8, 1))
    cyl(2.1, 0.04, (0, -0.2, 0.019), (0.75, 0.25, 0.2), scale=(1, 0.8, 1))


def build_lights(warm=1.0):
    def area(loc, energy, size, color=(1, 1, 1)):
        bpy.ops.object.light_add(type='AREA', location=loc)
        l = bpy.context.object
        l.data.energy = energy; l.data.size = size; l.data.color = color
        l.rotation_euler = (Vector((0, 0, 1.5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area((-3, -6, 6), 420 * warm, 5, (1.0, 0.93, 0.82))
    area((5, -5, 3.5), 150 * warm, 5, (0.85, 0.9, 1.0))
    area((0, 0.5, 7.5), 120 * warm, 6, (1, 0.95, 0.9))
    w = bpy.context.scene.world or bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.8, 0.7, 0.6, 1)
    bg.inputs[1].default_value = 0.30


def make_camera(loc, target, lens):
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = lens
    cam_data.sensor_width = 36
    cam_data.sensor_fit = 'HORIZONTAL'
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam
    return cam


# ------------------------------------------------------------------ shot library
ANGRY = dict(brow=26, brow_up=-0.3, eye_open=0.85, look=(0, 0))
SMUG = dict(brow=-6, brow_up=0.5, eye_open=0.6, head=(-6, 6, 0))
SCARED = dict(brow=-24, brow_up=1.0, eye_open=1.25, look=(-1, 0.3), blush=False)


def CU(x, kind, pose, side_look=None):
    return dict(chars=[(kind, x, 0, 0, pose)], cam=((x, -2.5, 2.0), (x, 0, 2.0), 50), speakers=[kind])


SHOTS = {
    'CU_R_cam': dict(chars=[('R', 0, 0, 0, dict(brow=0, brow_up=0.2, eye_open=0.8, head=(0, 4, 0)))],
                     cam=((0, -2.5, 2.0), (0, 0, 2.0), 50), speakers=['R']),
    'CU_R_scared': dict(chars=[('R', 0, 0, 0, dict(SCARED, head=(0, -5, 8)))],
                        cam=((0, -2.5, 2.0), (0, 0, 2.0), 50), speakers=['R']),
    'CU_R_smile': dict(chars=[('R', 0, 0, 0, dict(brow=-14, brow_up=0.8, eye_open=1.0, head=(0, 6, -6), look=(1, 0.2)))],
                       cam=((0, -2.5, 2.0), (0, 0, 2.0), 50), speakers=['R']),
    'CU_S_angry': dict(chars=[('S', 0, 0, 6, dict(ANGRY, head=(4, -5, 10), hr=(0.8, -0.35, 1.3), hl=(-0.7, -0.3, 1.1)))],
                       cam=((0, -2.5, 2.0), (0, 0, 2.0), 50), speakers=['S']),
    'CU_S_smug': dict(chars=[('S', 0, 0, -6, dict(SMUG, hl=(-0.55, -0.35, 1.0), hr=(0.55, -0.35, 1.0)))],
                      cam=((0, -2.5, 2.0), (0, 0, 2.0), 50), speakers=['S']),
    'CU_K_angry': dict(chars=[('K', 0, 0, -6, dict(ANGRY, head=(4, 5, -10), hr=(0.7, -0.3, 1.1), hl=(-0.8, -0.3, 1.3)))],
                       cam=((0, -2.5, 2.0), (0, 0, 2.0), 50), speakers=['K']),
    'CU_K_smug': dict(chars=[('K', 0, 0, 6, dict(SMUG, head=(-6, -6, 0), hl=(-0.55, -0.35, 1.0), hr=(0.55, -0.35, 1.0)))],
                      cam=((0, -2.5, 2.0), (0, 0, 2.0), 50), speakers=['K']),
    'W_calm': dict(chars=[('S', -1.45, 0.3, 14, dict(brow=4, head=(0, 3, 8), hl=(-0.6, -0.3, 1.0), hr=(0.55, -0.35, 1.0))),
                          ('R', 0, -0.7, 0, dict(brow=-6, brow_up=0.6, head=(0, 0, 0))),
                          ('K', 1.45, 0.3, -14, dict(brow=4, head=(0, -3, -8), hr=(0.6, -0.3, 1.0), hl=(-0.55, -0.35, 1.0)))],
                   cam=((0, -5.0, 2.3), (0, 0, 1.75), 40), speakers=['S', 'R', 'K']),
    'W_fight': dict(chars=[('S', -1.5, 0.3, 22, dict(ANGRY, head=(4, -4, 14), hr=(0.3, -0.7, 1.8), hl=(-0.75, -0.2, 1.0))),
                           ('R', 0, -0.5, 0, dict(SCARED, head=(0, 6, 0), hl=(-0.5, -0.5, 1.7), hr=(0.5, -0.5, 1.7))),
                           ('K', 1.5, 0.3, -22, dict(ANGRY, head=(4, 4, -14), hl=(-0.3, -0.7, 1.8), hr=(0.75, -0.2, 1.0)))],
                    cam=((0, -5.0, 2.3), (0, 0, 1.75), 40), speakers=['S', 'R', 'K']),
    'W_throw': dict(chars=[('S', -1.5, 0.3, 22, dict(ANGRY, head=(6, -4, 14), hl=(-0.6, -0.3, 2.5), hr=(0.5, -0.3, 1.0), prop_l='chappal')),
                           ('R', 0, -0.5, 0, dict(SCARED, head=(14, 8, 0), hl=(-0.45, -0.55, 1.9), hr=(0.45, -0.55, 1.9), bend=1.4)),
                           ('K', 1.5, 0.3, -22, dict(ANGRY, head=(6, 4, -14), hr=(0.6, -0.3, 2.5), hl=(-0.5, -0.3, 1.0), prop_r='chappal'))],
                    cam=((0, -5.0, 2.3), (0, 0, 1.75), 40), speakers=['S', 'R', 'K']),
    'W_cups': dict(chars=[('S', -1.5, 0.3, 20, dict(brow=14, eye_open=0.8, head=(0, -4, 12), hl=(-0.55, -0.3, 1.0), hr=(0.6, -0.4, 1.0))),
                          ('R', 0, -0.6, 0, dict(brow=-18, brow_up=0.8, eye_open=1.2, look=(0, 0.2), hl=(-1.0, -0.45, 1.3), hr=(1.0, -0.45, 1.3), prop_l='cup', prop_r='cup')),
                          ('K', 1.5, 0.3, -20, dict(brow=14, eye_open=0.8, head=(0, 4, -12), hr=(0.55, -0.3, 1.0), hl=(-0.6, -0.4, 1.0)))],
                   cam=((0, -5.0, 2.3), (0, 0, 1.75), 40), speakers=['S', 'R', 'K']),
    'M_R_S': dict(chars=[('R', -0.95, 0, 14, dict(SCARED, head=(0, 4, 10), hl=(-0.6, -0.4, 1.5), hr=(0.5, -0.5, 1.2))),
                         ('S', 0.95, 0, -14, dict(ANGRY, head=(4, -4, -8), hl=(-0.5, -0.5, 1.2), hr=(0.9, -0.3, 1.5)))],
                  cam=((0, -3.9, 2.2), (0, 0, 1.75), 40), speakers=['R', 'S']),
    'M_R_K': dict(chars=[('K', -0.95, 0, 14, dict(ANGRY, head=(4, 5, 8), hl=(-0.9, -0.3, 1.5), hr=(0.5, -0.5, 1.2))),
                         ('R', 0.95, 0, -14, dict(SCARED, head=(0, -4, -10), hr=(0.6, -0.4, 1.5), hl=(-0.5, -0.5, 1.2)))],
                  cam=((0, -3.9, 2.2), (0, 0, 1.75), 40), speakers=['K', 'R']),
}


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()


def render_shot(sid, outdir, engine, res_w, samples, variants=None):
    spec = SHOTS[sid]
    clear_scene()
    sc = bpy.context.scene
    build_room()
    build_lights()
    chars = {}
    for kind, x, y, yaw, pose in spec['chars']:
        chars[kind] = build_char(kind, x, y, yaw, pose)
    cam = make_camera(*spec['cam'])
    sc.render.engine = engine
    sc.render.resolution_x = res_w
    sc.render.resolution_y = int(res_w * 16 / 9)
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'Standard'
    if engine == 'CYCLES':
        sc.cycles.device = 'CPU'
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 4
        sc.cycles.diffuse_bounces = 3
        sc.cycles.glossy_bounces = 2
        sc.cycles.transmission_bounces = 0
        sc.cycles.volume_bounces = 0
    else:
        sc.display.shading.light = 'STUDIO'
        sc.display.shading.color_type = 'MATERIAL'
    meta = {}
    bpy.context.view_layer.update()
    for kind, c in chars.items():
        wp = c['head'].matrix_world.translation
        v = world_to_camera_view(sc, cam, wp)
        top = world_to_camera_view(sc, cam, wp + Vector((0, 0, 0.55)))
        meta[kind] = dict(x=v.x, y=1 - v.y, r=abs(top.y - v.y))
    os.makedirs(outdir, exist_ok=True)
    json.dump(meta, open(os.path.join(outdir, sid + '.json'), 'w'))
    vs = variants or (['c'] + spec['speakers'])
    for v in vs:
        for kind, c in chars.items():
            c['mouth'].scale = MOUTH_OPEN if v == kind else MOUTH_CLOSED
            c['mouth'].location.z = c['base_z'] - (0.025 if v == kind else 0)
        sc.render.filepath = os.path.join(outdir, '%s_%s.png' % (sid, v))
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('rendered', sid, v, round(time.time() - t, 1), 's', flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--engine', default='BLENDER_WORKBENCH')
    ap.add_argument('--res', type=int, default=720)
    ap.add_argument('--samples', type=int, default=20)
    ap.add_argument('--shots', default='all')
    ap.add_argument('--out', default='/home/claude/series/shots')
    ap.add_argument('--variants', default='')
    a = ap.parse_args()
    ids = list(SHOTS) if a.shots == 'all' else a.shots.split(',')
    for sid in ids:
        render_shot(sid, a.out, a.engine, a.res, a.samples, a.variants.split(',') if a.variants else None)
