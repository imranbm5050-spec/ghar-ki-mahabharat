"""Leo / Priya / Meera + sunlit Indian home (from the 'indian-home-2d-animation' skill) on the same shot library.
Keys stay R=Leo, S=Priya, K=Meera so episodes/assemble keep working.
Run: python3 scene_leo.py --engine BLENDER_WORKBENCH|CYCLES --shots ID|all --out DIR"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import scene as S
from scene import (sphere, cyl, cone, box, torus, limb, empty, D, Vector, BLACK, WHITE, GOLD, MOUTH,
                   MOUTH_CLOSED, MOUTH_OPEN, DEFAULT_POSE, prop)

def hx(h):
    h = h.lstrip('#'); return tuple((int(h[i:i+2], 16) / 255) ** 2.2 for i in (0, 2, 4))

SKIN = {'R': (0.55, 0.36, 0.24), 'S': (0.62, 0.40, 0.27), 'K': (0.58, 0.37, 0.25)}
OLIVE, NAVY, LEATHER, OCHRE = hx('4A5D3E'), hx('252B3E'), hx('6E4024'), hx('C48E43')
MUSTARD, TEAL = hx('D4A347'), hx('185354')
MAGENTA, FOREST, MAROON, GOLD2 = hx('C2255C'), hx('1E5631'), hx('6D1822'), hx('C99324')
HAZEL = hx('8D693A')
HAIR_L = (0.12, 0.07, 0.04)


def build_char(kind, x, y, yaw, pose):
    p = dict(DEFAULT_POSE); p.update(pose)
    skin = SKIN[kind]
    root = empty(loc=(x, y, 0)); root.rotation_euler = (0, 0, D(yaw))
    wife = kind in ('S', 'K')
    sh = 0.48 if wife else 0.56
    if kind == 'S':       # Priya: mustard sari, teal border/blouse
        cone(0.85, 0.46, 1.55, (0, 0, 0.775), MUSTARD, root)
        torus(0.66, 0.05, (0, 0, 0.12), TEAL, root)
        torus(0.64, 0.045, (0, 0, 1.02), TEAL, root)
        sphere(0.5, (0, 0, 1.5), TEAL, root, scale=(1.0, 0.8, 0.62))
        box((0.14, 0.05, 0.75), (0.3, -0.5, 1.2), MUSTARD, root, rot=(0, D(-22), 0))   # pallu over shoulder
        sleeve = TEAL; hz = 2.05
        for i in range(4):                                       # mangalsutra
            sphere(0.025, (-0.1 + i * 0.066, -0.45, 1.64 - abs(i - 1.5) * 0.06), GOLD2, root)
    elif kind == 'K':     # Meera: magenta/green salwar kameez + green dupatta
        cone(0.78, 0.50, 1.25, (0, 0, 0.9), MAGENTA, root)
        for k in range(3):
            torus(0.58 + 0.03 * k, 0.03, (0, 0, 0.5 + 0.28 * k), FOREST, root)
        sphere(0.5, (0, 0, 1.5), MAGENTA, root, scale=(1.0, 0.8, 0.62))
        cone(0.45, 0.3, 0.45, (0, 0, 0.22), FOREST, root)        # salwar hem
        sc_ = torus(0.5, 0.07, (0, -0.05, 1.62), FOREST, root, rot=(D(80), 0, D(0)))   # dupatta around neck
        box((0.22, 0.07, 1.1), (-0.28, -0.5, 1.1), FOREST, root, rot=(0, D(10), 0))
        sleeve = MAGENTA; hz = 2.05
        for i in range(4):
            sphere(0.025, (-0.1 + i * 0.066, -0.5, 1.62 - abs(i - 1.5) * 0.06), GOLD2, root)
    else:                 # Leo: navy henley + olive field jacket, athletic
        sphere(1.0, (0, 0, 1.0), NAVY, root, scale=(0.78, 0.60, 0.95), rough=0.7)
        for sx in (-1, 1):
            sphere(0.62, (sx * 0.47, -0.04, 1.0), OLIVE, root, scale=(0.36, 0.85, 1.05), rough=0.8)   # open jacket panels
            box((0.16, 0.1, 0.34), (sx * 0.2, -0.5, 1.5), (0.30, 0.22, 0.13), root, rot=(0, D(18) * sx, 0))  # corduroy collar
            cyl(0.21, 0.62, (sx * 0.26, 0, 0.3), hx('1B2438'), root)                       # denim
            sphere(0.18, (sx * 0.26, -0.12, 0.07), LEATHER, root, scale=(1, 1.5, 0.6))
        box((0.08, 0.04, 1.3), (0.05, -0.6, 1.1), LEATHER, root, rot=(0, D(28), D(0)))     # bag strap
        for k in range(3):
            sphere(0.025, (0, -0.63, 1.5 - k * 0.14), NAVY, root)                           # henley buttons
        sleeve = OLIVE; hz = 2.0
    head = empty(root, (0, 0, hz))
    hp, hr_, hy = p['head']
    head.rotation_euler = (D(hp), D(hr_), D(hy))
    sphere(0.5, (0, 0, 0), skin, head, scale=(1.0, 0.93, 1.04), rough=0.6)
    sphere(0.09, (0.49, 0, 0), skin, head); sphere(0.09, (-0.49, 0, 0), skin, head)
    sphere(0.076, (0, -0.465, -0.04), tuple(c * 0.85 for c in skin), head).scale = (1.4, 1.3, 1.2)
    if p['blush']:
        for sx in (-1, 1):
            sphere(0.07, (sx * 0.29, -0.37, -0.1), (0.8, 0.38, 0.35), head, scale=(1, 0.35, 0.8))
    eo = p['eye_open']; iris = HAZEL if kind == 'R' else (0.12, 0.06, 0.03)
    for sx in (-1, 1):
        sphere(0.115, (sx * 0.17, -0.40, 0.09), WHITE, head, scale=(1, 0.8, eo), rough=0.2)
        lx, lz = p['look']
        sphere(0.07, (sx * 0.17 + lx * 0.04, -0.49, 0.09 + lz * 0.04 * eo), iris, head, scale=(1, 0.5, eo), rough=0.1)
        sphere(0.04, (sx * 0.17 + lx * 0.04, -0.52, 0.09 + lz * 0.04 * eo), BLACK, head, scale=(1, 0.4, eo))
        th = D(-p['brow']) if sx > 0 else D(p['brow'])
        box((0.17, 0.035, 0.04), (sx * 0.17, -0.43, 0.25 + p['brow_up'] * 0.05), HAIR_L if kind == 'R' else BLACK, head, rot=(0, th, 0))
    base_z = -0.25 if kind == 'R' else -0.22
    mouth = sphere(1.0, (0, -0.41, base_z), MOUTH, head, scale=MOUTH_CLOSED, rough=0.3)
    if kind == 'R':       # messy hair + stubble
        for i in range(9):
            a = D(-70 + i * 17.5)
            sphere(0.12, (0.5 * math.sin(a), 0.02 + 0.12 * abs(math.cos(a)), 0.30 + 0.12 * math.cos(a)), HAIR_L, head,
                   scale=(0.9, 1.0, 1.3), rot=(0, 0, D(i * 40)))
        sphere(0.52, (0, 0.1, 0.16), HAIR_L, head, scale=(1.0, 0.92, 0.82))
        for s_ in (-1, 1):
            sphere(0.1, (s_ * 0.2, -0.43, 0.46), HAIR_L, head, scale=(1.2, 0.7, 0.7))      # fringe tufts
        sphere(0.3, (0, -0.22, -0.3), (0.20, 0.13, 0.09), head, scale=(1.3, 0.75, 0.42), rough=0.95)   # stubble
    else:
        sphere(0.52, (0, 0.075, 0.13), HAIR_L if kind == 'K' else BLACK, head, scale=(1.0, 0.96, 0.9), rough=0.35)
        bind = GOLD2 if kind == 'S' else MAROON
        sphere(0.04, (0, -0.375, 0.3), bind, head, scale=(1, 0.5, 1))
        if kind == 'S':   # braid with jasmine gajra, gold hoops
            for sx in (-1, 1):
                torus(0.045, 0.01, (sx * 0.5, -0.02, -0.16), GOLD2, head, rot=(0, D(90), 0))
            for i in range(7):
                sphere(0.11 - i * 0.004, (0.34 + i * 0.015, 0.28 - i * 0.04, -0.15 - i * 0.2), BLACK, head, rough=0.35)
                if i % 2 == 0:
                    sphere(0.05, (0.38 + i * 0.015, 0.2 - i * 0.04, -0.12 - i * 0.2), (0.98, 0.97, 0.9), head, rough=0.2)
        else:             # low bun, jhumkas
            sphere(0.24, (0, 0.38, -0.05), HAIR_L, head, rough=0.35)
            for sx in (-1, 1):
                cone(0.07, 0.015, 0.12, (sx * 0.5, -0.02, -0.2), GOLD2, head)
                sphere(0.03, (sx * 0.5, -0.02, -0.28), GOLD2, head)
    sl, sr = (-sh, 0, 1.45), (sh, 0, 1.45)
    hl = p['hl'] or (-sh - 0.18, -0.05, 0.78); hr_pos = p['hr'] or (sh + 0.18, -0.05, 0.78)
    for s, h_, side in ((sl, hl, -1), (sr, hr_pos, 1)):
        s_, h2 = Vector(s), Vector(h_)
        mid = (s_ + h2) / 2 + Vector((side * 0.2 * p['bend'], -0.12 * p['bend'], -0.08 * p['bend']))
        limb(s_, mid, 0.115, sleeve, root); limb(mid, h2, 0.095, skin, root)
        sphere(0.115, h2, skin, root); sphere(0.115, s_, sleeve, root)
        if wife:
            for k in range(3):
                torus(0.1, 0.012, h2 + Vector((0, 0, 0.03 * k)) + (h2 - mid).normalized() * (-0.12), GOLD2 if k != 1 else (0.7, 0.9, 0.9), root, rot=(D(90), 0, 0))
    for k, h_, side in (('prop_l', hl, -1), ('prop_r', hr_pos, 1)):
        if p[k]:
            prop(p[k], h_, root, side)
    return dict(root=root, head=head, mouth=mouth, kind=kind, base_z=base_z)


def build_room():
    plaster = hx('E6B98A'); wood = hx('5A3417'); wood2 = hx('7A4A24'); terra = hx('B4552F')
    box((30, 0.2, 14), (0, 3.4, 5), plaster, rough=0.95)
    box((0.2, 14, 14), (-6.5, 0, 5), hx('DDAA7A'), rough=0.95)
    box((0.2, 14, 14), (6.5, 0, 5), hx('DDAA7A'), rough=0.95)
    box((30, 20, 0.2), (0, -2, -0.1), terra, rough=0.5)                    # terracotta floor
    for i in range(-6, 7):                                                  # tile lines
        box((30, 0.02, 0.01), (0, -2 + i * 1.1, 0.01), hx('8F3E22'))
    for i in range(-7, 8):
        box((0.02, 20, 0.01), (i * 1.1, -2, 0.012), hx('8F3E22'))
    box((30, 0.15, 0.35), (0, 3.28, 0.18), wood)
    for bx in (-4.5, -1.5, 1.5, 4.5):                                       # ceiling beams (upper wall band)
        box((0.35, 0.3, 14), (bx, 3.1, 8.2), wood, rot=(0, 0, 0))
    box((30, 0.35, 0.3), (0, 3.1, 7.4), wood)
    # window + sunlight, sheer curtains (right of centre) and balcony door (left)
    box((2.6, 0.08, 3.0), (-3.6, 3.22, 3.9), hx('FFF1C8'), rough=0.1)       # glowing window
    box((2.8, 0.1, 0.14), (-3.6, 3.19, 5.45), wood); box((2.8, 0.1, 0.14), (-3.6, 3.19, 2.4), wood)
    box((0.1, 0.1, 3.1), (-3.6, 3.19, 3.9), wood)
    for sx in (-1, 1):
        box((0.55, 0.12, 3.3), (-3.6 + sx * 1.5, 3.1, 3.75), hx('FFFFFF'), rough=0.9)       # sheer curtains
    # arched doorway to kitchen (right back)
    box((1.9, 0.1, 3.3), (4.1, 3.22, 1.75), hx('3A2412'))
    sphere(0.95, (4.1, 3.2, 3.4), hx('3A2412'), scale=(1, 0.1, 0.9))
    box((1.5, 0.08, 3.0), (4.1, 3.17, 1.6), hx('D8A060'))
    # carved wooden diwan sofa (left/back) with cushions
    box((4.4, 1.0, 0.55), (0, 2.5, 0.28), wood2)
    box((4.2, 0.9, 0.3), (0, 2.5, 0.7), hx('F0E0C0'))
    box((4.4, 0.3, 1.3), (0, 2.95, 1.0), wood2)
    for sx in (-1, 1):
        box((0.3, 1.0, 0.95), (sx * 2.25, 2.5, 0.5), wood2)
    for i, c in enumerate((hx('D9822B'), hx('1B7A74'), hx('C2255C'))):
        box((1.0, 0.25, 0.75), (-1.3 + i * 1.3, 2.62, 1.05), c, rot=(D(-8), 0, 0))
    for fx, fz, fw, fh, col in ((-0.2, 4.4, 1.0, 1.3, hx('8FB0A0')), (1.7, 3.9, 1.1, 0.9, hx('D79F5A')), (2.9, 4.6, 0.8, 1.0, hx('A9C0D0'))):
        box((fw + 0.14, 0.08, fh + 0.14), (fx, 3.25, fz), wood)
        box((fw, 0.05, fh), (fx, 3.2, fz), col)
    # brassware shelf + potted plants (money plant, palm)
    box((1.4, 0.35, 0.08), (2.9, 3.0, 2.7), wood)
    for bx in (2.5, 2.9, 3.3):
        cyl(0.11, 0.3, (bx, 3.0, 2.9), hx('C99324'), rough=0.2)
    cyl(0.32, 0.6, (5.3, 2.3, 0.3), hx('B5532E'))
    for i in range(7):
        a = i * 0.9
        sphere(0.3, (5.3 + 0.35 * math.cos(a), 2.3 + 0.3 * math.sin(a), 1.0 + 0.13 * i), (0.07, 0.35 + 0.03 * i, 0.1))
    cyl(0.28, 0.5, (-5.6, 2.2, 0.25), hx('B5532E'))
    for i in range(6):
        sphere(0.26, (-5.6 + 0.3 * math.cos(i * 1.1), 2.2 + 0.25 * math.sin(i * 1.1), 0.8 + 0.14 * i), (0.07, 0.4, 0.12))
    # low wooden coffee table with tea glasses in foreground-back
    box((1.6, 0.8, 0.08), (-4.5, 1.2, 0.42), wood2)
    for lx in (-0.5, 0.5):
        box((0.08, 0.08, 0.4), (-4.5 + lx, 1.0, 0.2), wood2)
    for gx in (-4.8, -4.4):
        cyl(0.07, 0.14, (gx, 1.2, 0.53), hx('F6E7D0'), rough=0.1)
    # rug
    cyl(2.8, 0.03, (0, -0.2, 0.015), hx('7A2A22'), scale=(1, 0.8, 1))
    cyl(2.45, 0.035, (0, -0.2, 0.017), hx('E0B060'), scale=(1, 0.8, 1))
    cyl(2.1, 0.04, (0, -0.2, 0.019), hx('7A2A22'), scale=(1, 0.8, 1))


def build_lights(warm=1.0):
    def area(loc, energy, size, color):
        bpy.ops.object.light_add(type='AREA', location=loc)
        l = bpy.context.object
        l.data.energy = energy; l.data.size = size; l.data.color = color
        l.rotation_euler = (Vector((0, 0, 1.5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area((-4, -6, 6), 500, 5, (1.0, 0.86, 0.62))          # warm golden-hour key from the window side
    area((5, -5, 3.5), 150, 5, (0.95, 0.85, 0.75))
    area((0, 0.5, 7.5), 130, 6, (1, 0.93, 0.8))
    w = bpy.context.scene.world or bpy.data.worlds.new("w")
    bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.9, 0.75, 0.55, 1); bg.inputs[1].default_value = 0.32


_orig_cam = S.make_camera
def make_camera(*a):
    cam = _orig_cam(*a)
    sc = bpy.context.scene
    sc.render.use_freestyle = True                         # ink outlines for the 2D look
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = float(os.environ.get('LINE', '1.6'))
    vl = bpy.context.view_layer
    vl.use_freestyle = True
    ls = vl.freestyle_settings.linesets.new('ink') if not vl.freestyle_settings.linesets else vl.freestyle_settings.linesets[0]
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new('inkstyle')
    ls.linestyle.color = (0.10, 0.05, 0.03)
    ls.linestyle.thickness = 2.0
    return cam


S.SKIN = SKIN
S.build_char, S.build_room, S.build_lights, S.make_camera = build_char, build_room, build_lights, make_camera

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--engine', default='BLENDER_WORKBENCH'); ap.add_argument('--res', type=int, default=720)
    ap.add_argument('--samples', type=int, default=16); ap.add_argument('--shots', default='all')
    ap.add_argument('--out', default='/home/claude/series/shots_leo'); ap.add_argument('--variants', default='')
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None)
    ids = list(S.SHOTS) if a.shots == 'all' else a.shots.split(',')
    for sid in ids:
        S.render_shot(sid, a.out, a.engine, a.res, a.samples, a.variants.split(',') if a.variants else None)
