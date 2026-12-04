"""NINETY-NINE MILES: midnight to sunrise. Note on the fridge → rainy small town → highway → 3:15am gas station
→ violet state line → sunrise → the city. The sky's sun rises in real time across the song."""
import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import bpy, ndlib as nd
from mathutils import Vector, Matrix

random.seed(99)
S = nd.Song('ninety-nine-miles')
OUT = os.path.join(nd.ROOT, 'renders', 'ninety-nine-miles')
PREVIEW = '--preview' in sys.argv
sc = nd.reset()
nd.setup_render(S, OUT, res=(960, 540) if PREVIEW else (1920, 1080), samples=12 if PREVIEW else 24, look='AgX - Medium High Contrast')
nd.compositor(bloom=0.55, threshold=1.2, dispersion=0.01, streaks=0.18, gain=(1.03, 1.0, 1.05))
F = S.f
SEC = {f"{s['name']}{i}": s for i, s in enumerate(S.sections)}
sec = lambda n, k=0: S.sec(n, k)
DROPS = [s for s in S.sections if s['type'] == 'drop']
T_END = S.duration

# ------------------------------------------------------------------ sky: physical sun rising over the song
w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
nt = w.node_tree; N, L = nt.nodes, nt.links
bg = N['Background']
tc = N.new('ShaderNodeTexCoord')
sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs[1].default_value = -0.02; mr.inputs[2].default_value = 0.55
L.new(sep.outputs['Z'], mr.inputs[0])
grad = N.new('ShaderNodeMix'); grad.data_type = 'RGBA'; L.new(mr.outputs[0], grad.inputs['Factor'])
# horizon band + sun glow
band = N.new('ShaderNodeMath'); band.operation = 'ABSOLUTE'; L.new(sep.outputs['Z'], band.inputs[0])
band2 = N.new('ShaderNodeMath'); band2.operation = 'SUBTRACT'; band2.inputs[0].default_value = 1.0; L.new(band.outputs[0], band2.inputs[1])
band3 = N.new('ShaderNodeMath'); band3.operation = 'POWER'; band3.inputs[1].default_value = 14; L.new(band2.outputs[0], band3.inputs[0])
sundot = N.new('ShaderNodeVectorMath'); sundot.operation = 'DOT_PRODUCT'; L.new(tc.outputs['Generated'], sundot.inputs[0])
sunclamp = N.new('ShaderNodeMath'); sunclamp.operation = 'MAXIMUM'; sunclamp.inputs[1].default_value = 0.0; L.new(sundot.outputs['Value'], sunclamp.inputs[0])
sunpow = N.new('ShaderNodeMath'); sunpow.operation = 'POWER'; sunpow.inputs[1].default_value = 40; L.new(sunclamp.outputs[0], sunpow.inputs[0])
sundisc = N.new('ShaderNodeMath'); sundisc.operation = 'POWER'; sundisc.inputs[1].default_value = 3000; L.new(sunclamp.outputs[0], sundisc.inputs[0])
glowsum = N.new('ShaderNodeMath'); glowsum.operation = 'ADD'; L.new(sunpow.outputs[0], glowsum.inputs[0])
discmul = N.new('ShaderNodeMath'); discmul.operation = 'MULTIPLY'; discmul.inputs[1].default_value = 30; L.new(sundisc.outputs[0], discmul.inputs[0]); L.new(discmul.outputs[0], glowsum.inputs[1])
glowsum2 = N.new('ShaderNodeMath'); glowsum2.operation = 'ADD'; L.new(glowsum.outputs[0], glowsum2.inputs[0]); L.new(band3.outputs[0], glowsum2.inputs[1])
glowcol = N.new('ShaderNodeMix'); glowcol.data_type = 'RGBA'; glowcol.blend_type = 'MULTIPLY'; glowcol.inputs['Factor'].default_value = 1.0
L.new(glowsum2.outputs[0], glowcol.inputs['A']) if False else None
gc_rgb = N.new('ShaderNodeCombineColor'); L.new(glowsum2.outputs[0], gc_rgb.inputs[0]); L.new(glowsum2.outputs[0], gc_rgb.inputs[1]); L.new(glowsum2.outputs[0], gc_rgb.inputs[2])
L.new(gc_rgb.outputs[0], glowcol.inputs[6])
skyadd = N.new('ShaderNodeMix'); skyadd.data_type = 'RGBA'; skyadd.blend_type = 'ADD'; skyadd.inputs['Factor'].default_value = 1.0
L.new(grad.outputs[2], skyadd.inputs[6]); L.new(glowcol.outputs[2], skyadd.inputs[7])
vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 900; L.new(tc.outputs['Generated'], vor.inputs['Vector'])
stars = N.new('ShaderNodeMath'); stars.operation = 'LESS_THAN'; stars.inputs[1].default_value = 0.03; L.new(vor.outputs['Distance'], stars.inputs[0])
starmul = N.new('ShaderNodeMath'); starmul.operation = 'MULTIPLY'; L.new(stars.outputs[0], starmul.inputs[0])
add = N.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs['Factor'].default_value = 1.0
L.new(skyadd.outputs[2], add.inputs[6]); L.new(starmul.outputs[0], add.inputs[7])
L.new(add.outputs[2], bg.inputs[0])
fogbox_m = bpy.data.materials.new('fogbox'); fogbox_m.use_nodes = True
fnt = fogbox_m.node_tree; fnt.nodes.remove(fnt.nodes['Principled BSDF'])
fogv = fnt.nodes.new('ShaderNodeVolumePrincipled'); fogv.inputs['Density'].default_value = 0.003; fogv.inputs['Anisotropy'].default_value = 0.6
fnt.links.new(fogv.outputs[0], fnt.nodes['Material Output'].inputs['Volume'])
# (t, sun elevation°, zenith, horizon, glow colour, stars, fog)
TOD = [(0, -12, (0.003, 0.004, 0.015), (0.015, 0.018, 0.04), (0, 0, 0), 2.5, 0.004),
       (96, -11, (0.003, 0.004, 0.016), (0.02, 0.02, 0.05), (0.02, 0.01, 0.03), 2.5, 0.004),
       (106, -7, (0.008, 0.01, 0.04), (0.09, 0.05, 0.14), (0.15, 0.05, 0.12), 1.4, 0.004),
       (113, -4, (0.02, 0.025, 0.1), (0.35, 0.14, 0.38), (0.5, 0.15, 0.3), 0.6, 0.0035),
       (122, -1, (0.06, 0.08, 0.25), (0.9, 0.38, 0.3), (1.6, 0.6, 0.3), 0.0, 0.003),
       (134, 3, (0.16, 0.26, 0.55), (1.2, 0.68, 0.4), (3.0, 1.5, 0.7), 0.0, 0.0025),
       (160, 7, (0.22, 0.42, 0.85), (0.95, 0.82, 0.7), (4.0, 3.0, 1.9), 0.0, 0.002),
       (T_END, 9, (0.26, 0.48, 0.95), (0.95, 0.88, 0.8), (4.2, 3.4, 2.4), 0.0, 0.002)]
for t, el, zen, hor, glow, sl, fd in TOD:
    fr = F(t); e = math.radians(el)
    grad.inputs[6].default_value = (*hor, 1); grad.inputs[6].keyframe_insert('default_value', frame=fr)
    grad.inputs[7].default_value = (*zen, 1); grad.inputs[7].keyframe_insert('default_value', frame=fr)
    glowcol.inputs[7].default_value = (*glow, 1); glowcol.inputs[7].keyframe_insert('default_value', frame=fr)
    sundot.inputs[1].default_value = (0, math.cos(e), math.sin(e)); sundot.inputs[1].keyframe_insert('default_value', frame=fr)
    starmul.inputs[1].default_value = sl; starmul.inputs[1].keyframe_insert('default_value', frame=fr)
    fogv.inputs['Density'].default_value = fd * 0.8; fogv.inputs['Density'].keyframe_insert('default_value', frame=fr)
TOD = [(t, el, 1, sl, fd) for t, el, zen, hor, glow, sl, fd in TOD]
sun = nd.light('SUN', (0, 0, 50), 0.05, (0.5, 0.6, 1.0), name='sun'); sun.data.angle = math.radians(2)
for t, el, *_ in TOD:
    e = max(el, -2); sun.rotation_euler = (math.radians(90 - e), 0, math.radians(180)); sun.keyframe_insert('rotation_euler', frame=F(t))
    sun.data.energy = 0.08 if el < -3 else (1.5 if el < 3 else 3.5); sun.data.keyframe_insert('energy', frame=F(t))
    col = (0.45, 0.55, 1.0) if el < -3 else ((1.0, 0.45, 0.35) if el < 3 else (1.0, 0.8, 0.6)); sun.data.color = col; sun.data.keyframe_insert('color', frame=F(t))

# ------------------------------------------------------------------ materials
asphalt = bpy.data.materials.new('asphalt'); asphalt.use_nodes = True
an = asphalt.node_tree; ab = an.nodes['Principled BSDF']
ab.inputs['Base Color'].default_value = (0.02, 0.02, 0.022, 1)
noise = an.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 3
rr = an.nodes.new('ShaderNodeMapRange'); rr.inputs[3].default_value = 0.05; rr.inputs[4].default_value = 0.45
an.links.new(noise.outputs['Fac'], rr.inputs[0]); an.links.new(rr.outputs[0], ab.inputs['Roughness'])
wet_key = ab.inputs['Roughness']
dash_m = nd.mat_emit('dash', (0.9, 0.85, 0.6), 0.6)
white_paint = nd.mat_pbr('paint', (0.8, 0.8, 0.75), 0.4)
grass_m = nd.mat_pbr('grass', (0.02, 0.03, 0.015), 0.9)
concrete = nd.mat_pbr('concrete', (0.25, 0.25, 0.26), 0.8)
dark = nd.mat_pbr('dark', (0.015, 0.015, 0.018), 0.6)
lampglow = nd.mat_emit('lampglow', (1.0, 0.62, 0.3), 40)
warm_win = nd.mat_emit('warmwin', (1.0, 0.65, 0.35), 6)

def text(name, body, loc, size, mat, rot=(90, 0, 0), extrude=0.0, align='CENTER', font=None):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = align; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = [math.radians(r) for r in rot]
    ob.data.materials.append(mat); return ob

def import_car(name, loc, rot=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(nd.ASSETS, 'ferrari.glb'))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type in ('CAMERA', 'LIGHT') or o.name.startswith('Cube'): bpy.data.objects.remove(o, do_unlink=True)
    new = [o for o in bpy.data.objects if o not in before]
    root = next(o for o in new if o.parent is None)
    root.name = name; root.location = loc; root.rotation_euler = (root.rotation_euler.x, root.rotation_euler.y, rot)
    parts = {o.name.split('.')[0]: o for o in new}
    wheels = [o for o in new if o.name.startswith('wheel_')]
    # headlights + taillights as real lights
    hl = []
    for x in (-0.6, 0.6):
        l = nd.light('SPOT', (0, 0, 0), 0, (1.0, 0.95, 0.85), spot=55, blend=0.5, size=0.05, name=f'{name}_head{x}', volume=0.8)
        l.parent = root; l.location = (x, 2.1, 0.62); l.rotation_euler = (math.radians(-86), 0, 0); hl.append(l)
    for x in (-0.55, 0.55):
        l = nd.light('POINT', (0, 0, 0), 25, (1, 0.02, 0.02), size=0.1, name=f'{name}_tail{x}', volume=0.2); l.parent = root; l.location = (x, -2.3, 0.8)
    for o in new:
        for slot in getattr(o, 'material_slots', []):
            m = slot.material
            if m and 'glass' in m.name.lower() and m.use_nodes and 'fixed' not in m:
                b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if b:
                    b.inputs['Alpha'].default_value = 0.12; b.inputs['Roughness'].default_value = 0.02
                    for l in list(b.inputs['Alpha'].links): m.node_tree.links.remove(l)
                    for l in list(b.inputs['Transmission Weight'].links): m.node_tree.links.remove(l)
                    b.inputs['Transmission Weight'].default_value = 0.0
                m['fixed'] = 1
    for o in new:
        if o.name.split('.')[0] == 'glass': o.hide_render = True
    return root, wheels, hl, new

# ------------------------------------------------------------------ SET K: kitchen (x = -600)
KX = -600
nd.plane('k_floor', (6, 6), (KX, 0, 0), nd.mat_pbr('tile', (0.35, 0.33, 0.3), 0.3))
nd.box('k_wall_back', (6, 0.2, 3), (KX, 2.5, 1.5), nd.mat_pbr('kwall', (0.55, 0.45, 0.38), 0.8))
nd.box('k_wall_left', (0.2, 6, 3), (KX - 3, 0, 1.5), nd.mat_pbr('kwall2', (0.5, 0.42, 0.36), 0.8))
fridge = nd.box('fridge', (0.8, 0.7, 1.9), (KX - 1.4, 2.0, 0.95), nd.mat_pbr('fridgem', (0.85, 0.85, 0.83), 0.25, 0.1))
nd.box('fridge_handle', (0.04, 0.05, 0.7), (KX - 1.08, 1.63, 1.2), nd.mat_pbr('chromeh', (0.8, 0.8, 0.8), 0.1, 1.0))
note = nd.plane('note', (0.16, 0.2), (KX - 1.5, 1.644, 1.35), nd.mat_pbr('paper', (0.95, 0.93, 0.8), 0.9), rot=(90, 0, 3))
text('note_txt', "I love you,\ndon't wait up\n  — M ♥", (KX - 1.5, 1.641, 1.35), 0.022, nd.mat_pbr('ink', (0.05, 0.05, 0.25), 0.9), rot=(90, 0, 3))
nd.cyl('magnet', 0.025, 0.012, (KX - 1.46, 1.64, 1.44), nd.mat_pbr('magm', (0.7, 0.1, 0.08), 0.3), rot=(90, 0, 0))
text('magnet_txt', 'ROMA', (KX - 1.46, 1.633, 1.44), 0.012, nd.mat_pbr('magt', (1, 0.9, 0.3), 0.3), rot=(90, 0, 0))
nd.box('k_window', (1.4, 0.05, 1.0), (KX + 0.8, 2.42, 1.6), nd.mat_emit('kwin', (0.05, 0.08, 0.16), 1.5))
nd.box('k_counter', (2.2, 0.6, 0.9), (KX + 0.8, 2.1, 0.45), nd.mat_pbr('counter', (0.15, 0.1, 0.07), 0.4))
nd.cyl('k_lampshade', 0.22, 0.25, (KX - 0.2, 0.8, 2.3), nd.mat_pbr('shade', (0.9, 0.6, 0.3), 0.5, emit=(1, 0.6, 0.3), emit_strength=2))
nd.light('POINT', (KX - 0.2, 0.8, 2.1), 180, (1.0, 0.65, 0.35), size=0.2, name='k_lamp')
nd.light('AREA', (KX + 0.8, 3.2, 1.6), 30, (0.4, 0.5, 1.0), rot=(90, 0, 0), size=1.4, name='k_moon')

# ------------------------------------------------------------------ SET T: rainy small-town street + house (x = -300)
TX = -300
nd.plane('t_road', (8, 400), (TX, 150, 0.0), asphalt)
nd.plane('t_grass', (120, 400), (TX, 150, -0.02), grass_m)
for y in range(-10, 330, 12): nd.box(f't_dash{y}', (0.12, 3, 0.01), (TX, y, 0.005), dash_m)
houses = []
for i, y in enumerate(range(-20, 300, 22)):
    for side in (-1, 1):
        hx = TX + side * (13 + random.uniform(0, 6))
        h = nd.box(f'house{i}{side}', (7, 6, 3.4), (hx, y, 1.7), nd.mat_pbr(f'hw{i}{side}', (0.12, 0.11, 0.1), 0.8))
        roof = nd.box(f'roof{i}{side}', (7.4, 4.4, 0.25), (hx, y, 3.9), dark); roof.rotation_euler = (0, math.radians(18 * side), 0)
        for wx in (-1.6, 1.6):
            if random.random() < 0.45: nd.box(f'win{i}{side}{wx}', (1.0, 0.05, 0.8), (hx + wx, y - 3.01 * side * 0 - 3.01, 1.7), warm_win)
    if i % 2 == 0:
        for side in (-1, 1):
            nd.cyl(f't_pole{i}{side}', 0.06, 5.5, (TX + side * 5, y + 11, 2.75), dark, verts=8)
            nd.box(f't_lamp{i}{side}', (0.5, 0.25, 0.1), (TX + side * 4.6, y + 11, 5.5), lampglow)
            nd.light('POINT', (TX + side * 4.6, y + 11, 5.3), 900, (1.0, 0.6, 0.3), size=0.2, name=f't_light{i}{side}', volume=1.5)
home = nd.box('home', (8, 7, 3.6), (TX - 11, -30, 1.8), nd.mat_pbr('homem', (0.2, 0.16, 0.13), 0.8))
nd.box('porchlamp', (0.2, 0.2, 0.3), (TX - 7.0, -27.0, 2.4), lampglow)
nd.light('POINT', (TX - 6.8, -26.6, 2.3), 200, (1.0, 0.6, 0.3), size=0.1, name='porch', volume=2)
nd.box('home_win', (1.4, 0.05, 1.1), (TX - 9.5, -26.46, 1.8), warm_win)
car_t, wheels_t, hl_t, _ = import_car('car_town', (TX + 1.8, -24, 0), 0.0)

# ------------------------------------------------------------------ SET H: highway, car static at origin, world scrolls
speed_keys = [(0, 0), (sec('Pre-Chorus')['start'], 20), (sec('Chorus')['start'], 28), (DROPS[0]['start'], 44), (DROPS[0]['end'], 40),
              (sec('Verse 2')['start'], 30), (sec('Bridge')['start'] + 1.5, 0), (sec('Bridge')['end'] - 1.0, 0), (sec('Chorus', 1)['start'], 30),
              (DROPS[1]['start'], 48), (DROPS[1]['end'], 42), (sec('Outro')['start'] + 4.4, 10), (T_END, 0)]
def speed(t):
    for (a, va), (b, vb) in zip(speed_keys, speed_keys[1:]):
        if a <= t <= b: return va + (vb - va) * (t - a) / max(b - a, 1e-6)
    return speed_keys[-1][1]
travel, acc = {}, 0.0
for fr in range(1, F(T_END) + 2):
    t = (fr - 1) / nd.FPS; travel[fr] = acc; acc += speed(t) / nd.FPS
def tv(t): return travel[max(1, min(F(t), max(travel)))]

nd.plane('h_road', (12, 1400), (0, 400, 0), asphalt)
nd.plane('h_shoulder', (400, 1400), (0, 400, -0.03), grass_m)
dash = nd.box('h_dash', (0.15, 3, 0.01), (-1.9, 0, 0.004), dash_m)
arr = dash.modifiers.new('arr', 'ARRAY'); arr.count = 60; arr.relative_offset_displace = (0, 4, 0)
dash2 = nd.box('h_dash2', (0.15, 3, 0.01), (1.9, 0, 0.004), dash_m)
arr2 = dash2.modifiers.new('arr', 'ARRAY'); arr2.count = 60; arr2.relative_offset_displace = (0, 4, 0)
for x in (-5.6, 5.6): nd.box(f'h_edge{x}', (0.12, 1400, 0.01), (x, 400, 0.004), nd.mat_emit('edge', (0.8, 0.8, 0.8), 0.3))
# car + driver
car, wheels, hl, carobjs = import_car('car', (0, 0, 0), 0.0)
nd.load_actions()
driver = nd.Char('Michelle.glb', 'driver', loc=(-0.36, -0.22, -0.43), rot=math.pi)
sit = driver.pose_action('sitdrive', {'LeftUpLeg': (-80, 0, 0), 'RightUpLeg': (-80, 0, 0), 'LeftLeg': (80, 0, 0), 'RightLeg': (80, 0, 0),
                                      'LeftForeArm': (0, 0, 25), 'RightForeArm': (0, 0, -25), 'Spine': (-8, 0, 0)})
driver.clip(sit, 0, T_END, S)
driver.root.parent = car
drvhead = driver
# dashboard
nd.box('radio', (0.16, 0.02, 0.05), (0.0, 0.62, 0.74), nd.mat_emit('radioglow', (0.2, 0.6, 1.0), 2))
radio_txt = text('radio_txt', '99.9', (0.0, 0.605, 0.742), 0.028, nd.mat_emit('radiot', (0.6, 0.9, 1.0), 12), rot=(80, 0, 180))
radio_txt.parent = car
dashl = nd.light('POINT', (-0.37, 0.25, 0.95), 18, (0.35, 0.6, 1.0), size=0.25, name='dashglow', volume=0); dashl.parent = car
# wipers keeping time with the heart: sweep on every beat through the pre-chorus and whenever it rains
wiper_pivots = []
for x in (-0.55, 0.15):
    piv = bpy.data.objects.new(f'wpiv{x}', None); sc.collection.objects.link(piv); piv.location = (x, 1.02, 0.8); piv.parent = car
    blade = nd.box(f'wiper{x}', (0.018, 0.018, 0.62), (0, 0, 0.31), dark); blade.parent = piv
    wiper_pivots.append(piv)
RAIN_END = sec('Verse 2')['start']
for b in S.beats:
    if b > RAIN_END: break
    for i, piv in enumerate(wiper_pivots):
        up = (S.beats.index(b) % 2 == 0)
        piv.rotation_euler = (math.radians(-62), math.radians(78 if up else 0), 0); piv.keyframe_insert('rotation_euler', frame=F(b))
# rain: stretched droplets in a box around the car, scrolling down (constant motion, rendered as streaks by motion blur)
rain_src = nd.cyl('raindrop', 0.006, 0.5, (0, 0, -50), nd.mat_pbr('rainm', (0.7, 0.8, 1.0), 0.05, transmission=1.0), verts=5)
rainbox = []
for i in range(900):
    d = rain_src.copy(); d.data = rain_src.data; sc.collection.objects.link(d)
    x, y, z = random.uniform(-9, 9), random.uniform(-10, 22), random.uniform(0, 12)
    rainbox.append((d, x, y, z))
FR_RAIN_END = F(RAIN_END)
for d, x, y, z in rainbox:
    period = 12 / 9.0
    ph = z / 12 * period
    # keyframe a falling cycle and repeat it with a cycles modifier
    d.location = (x, y, 12); d.keyframe_insert('location', index=2, frame=1 - int(ph * nd.FPS))
    d.location = (x, y, 0); d.keyframe_insert('location', index=2, frame=1 - int(ph * nd.FPS) + int(period * nd.FPS))
    fc = nd.fcurves(d.animation_data.action)[0]
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    fc.modifiers.new('CYCLES')
    d.hide_render = False; d.keyframe_insert('hide_render', frame=1)
    d.hide_render = True; d.keyframe_insert('hide_render', frame=FR_RAIN_END)
rain_src.hide_render = True
# streetlights scrolling past (real lights → they sweep across the car and her face)
SPACING, NL = 34.0, 14
lamps = []
for k in range(NL):
    g = bpy.data.objects.new(f'lampgrp{k}', None); sc.collection.objects.link(g)
    side = -1 if k % 2 else 1
    pole = nd.cyl(f'pole{k}', 0.08, 8, (side * 7.2, 0, 4), dark, verts=8); pole.parent = g
    arm = nd.box(f'arm{k}', (1.8, 0.1, 0.1), (side * 6.4, 0, 8), dark); arm.parent = g
    head = nd.box(f'head{k}', (0.7, 0.3, 0.12), (side * 5.6, 0, 7.92), lampglow); head.parent = g
    li = nd.light('SPOT', (side * 5.6, 0, 7.8), 5500, (1.0, 0.6, 0.3), spot=110, blend=0.6, size=0.2, name=f'sl{k}', volume=1.2); li.parent = g
    li.rotation_euler = (0, 0, 0)
    lamps.append(g)
LOOP = SPACING * NL
for g in lamps:
    for ch in g.children:
        if ch.type == 'LIGHT':
            for t, e in [(0, 5500), (128, 5500), (131, 0)]: ch.data.energy = e; ch.data.keyframe_insert('energy', frame=F(t))
em = next(n for n in lampglow.node_tree.nodes if n.type == 'EMISSION')
for t, e in [(0, 40), (128, 40), (131, 0.5)]: em.inputs[1].default_value = e; em.inputs[1].keyframe_insert('default_value', frame=F(t))
for fr in range(1, F(T_END) + 1, 1):
    tr_ = travel[fr]
    for k, g in enumerate(lamps):
        y = ((k * SPACING - tr_) % LOOP) - 60
        g.location = (0, y, 0); g.keyframe_insert('location', index=1, frame=fr)
    if fr % 2 == 0:
        for dsh in (dash, dash2):
            dsh.location = (dsh.location.x, -40 - (tr_ % 12.0), 0.004); dsh.keyframe_insert('location', index=1, frame=fr)
for g in lamps + [dash, dash2]:
    for fc in nd.fcurves(g.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
# wheel spin + a little body float
for fr in range(1, F(T_END) + 1, 6):
    ang = travel[fr] / 0.36
    for wh in wheels:
        wh.rotation_mode = 'XYZ'; wh.rotation_euler = (ang, 0, 0); wh.keyframe_insert('rotation_euler', index=0, frame=fr)
for wh in wheels:
    for fc in nd.fcurves(wh.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
body_float = [o for o in carobjs if o.name.startswith('main')]
# tunnel: rings with orange strip lights, active in the middle of each drop
TUN = [(DROPS[0]['start'] + 8, DROPS[0]['start'] + 20), (DROPS[1]['start'] + 10, DROPS[1]['start'] + 22)]
tunnel_m = nd.mat_pbr('tunnelm', (0.12, 0.12, 0.12), 0.35)
tstrip = nd.mat_emit('tstrip', (1.0, 0.55, 0.15), 30)
rings = []
for k in range(24):
    g = bpy.data.objects.new(f'ring{k}', None); sc.collection.objects.link(g)
    for side in (-1, 1):
        wall = nd.box(f'twall{k}{side}', (0.5, 6.2, 7.5), (side * 7.5, 0, 3.75), tunnel_m); wall.parent = g
        s_ = nd.box(f'tstrip{k}{side}', (0.08, 1.8, 0.08), (side * 7.2, 0, 6.2), tstrip); s_.parent = g
    roof = nd.box(f'troof{k}', (15.5, 6.2, 0.5), (0, 0, 7.6), tunnel_m); roof.parent = g
    li = nd.light('POINT', (0, 0, 6.8), 2200, (1.0, 0.55, 0.2), size=0.3, name=f'tl{k}', volume=0.6); li.parent = g
    rings.append(g)
def in_tunnel(t): return any(a <= t < b for a, b in TUN)
for fr in range(1, F(T_END) + 1):
    t = (fr - 1) / nd.FPS
    for k, g in enumerate(rings):
        y = ((k * 6.0 - travel[fr]) % 144.0) - 40
        g.location = (0, y, 0 if in_tunnel(t) else -40); g.keyframe_insert('location', frame=fr)
for g in rings:
    for fc in nd.fcurves(g.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT' if fc.array_index == 2 else 'LINEAR'
# signs that pass the car right on the lyric
sign_green = nd.mat_pbr('signgreen', (0.02, 0.18, 0.06), 0.4, emit=(0.02, 0.2, 0.06), emit_strength=0.8)
sign_white = nd.mat_emit('signwhite', (1, 1, 1), 3)
def road_sign(name, lines, t_pass, x=8.5):
    g = bpy.data.objects.new(name, None); sc.collection.objects.link(g)
    board = nd.box(f'{name}_b', (5.5, 0.15, 2.4), (x, 0, 6.2), sign_green); board.parent = g
    for p in (-2, 2): pp = nd.cyl(f'{name}_p{p}', 0.08, 6, (x + p, 0.1, 3), dark, verts=8); pp.parent = g
    tx = text(f'{name}_t', lines, (x, -0.09, 6.2), 0.62, sign_white, rot=(90, 0, 0)); tx.parent = g
    for fr in range(max(1, F(t_pass - 12)), min(F(T_END), F(t_pass + 4)) + 1, 2):
        g.location = (0, 30 + tv(t_pass) - travel[fr], 0); g.keyframe_insert('location', index=1, frame=fr)
    g.location.y = -5000; g.keyframe_insert('location', index=1, frame=max(1, F(t_pass - 12) - 1))
    g.keyframe_insert('location', index=1, frame=F(t_pass + 4) + 1)
    return g
road_sign('sign99', 'CITY   99 mi', 51.0)
road_sign('signstate', 'STATE LINE\nWELCOME', 110.3)
road_sign('sign5', 'CITY   5 mi', 133.1)
road_sign('sign0', 'CITY LIMITS\n0 mi', 178.4)
# mountains + the city skyline that rises into view at the end
for i in range(9):
    m = nd.box(f'mtn{i}', (220, 40, 90 + random.uniform(0, 60)), (-800 + i * 200, 1200 + random.uniform(0, 200), 0), nd.mat_pbr(f'mtnm{i}', (0.02, 0.02, 0.03), 0.9))
    m.rotation_euler = (0, math.radians(random.uniform(-30, 30)), math.radians(random.uniform(-20, 20)))
city = bpy.data.objects.new('city', None); sc.collection.objects.link(city)
winm = bpy.data.materials.new('cityglass'); winm.use_nodes = True
cn = winm.node_tree; cb = cn.nodes['Principled BSDF']
brick = cn.nodes.new('ShaderNodeTexBrick'); brick.inputs['Scale'].default_value = 40; brick.inputs['Mortar Size'].default_value = 0.2
cn.links.new(brick.outputs['Color'], cb.inputs['Base Color']); cb.inputs['Metallic'].default_value = 0.6; cb.inputs['Roughness'].default_value = 0.15
cn.links.new(brick.outputs['Fac'], cb.inputs['Emission Strength'])
cb.inputs['Emission Color'].default_value = (1, 0.7, 0.4, 1)
for i in range(40):
    hgt = random.uniform(40, 220) * (1.4 if abs(i - 20) < 6 else 1)
    b = nd.box(f'tower{i}', (random.uniform(18, 40), random.uniform(18, 40), hgt), ((i - 20) * 26 + random.uniform(-6, 6), random.uniform(0, 60), hgt / 2), winm); b.parent = city
city.location = (0, 2600, -20); city.keyframe_insert('location', frame=F(sec('Outro')['start'] - 30))
city.location = (0, 1100, 0); city.keyframe_insert('location', frame=F(T_END))

# ------------------------------------------------------------------ SET G: gas station at 3:15am (x = +300)
GX = 300
nd.plane('g_lot', (60, 50), (GX, 0, 0), asphalt)
nd.box('canopy', (16, 10, 0.8), (GX, 0, 5.6), nd.mat_pbr('canopym', (0.8, 0.8, 0.8), 0.5))
nd.box('canopy_edge', (16.1, 10.1, 0.3), (GX, 0, 5.2), nd.mat_emit('redband', (1, 0.08, 0.05), 6))
for x in (-6, 0, 6):
    for y in (-3, 3):
        nd.box(f'cpanel{x}{y}', (2.4, 1.0, 0.05), (GX + x, y, 5.18), nd.mat_emit('cpan', (0.95, 0.97, 1.0), 20))
        nd.light('AREA', (GX + x, y, 5.1), 900, (0.9, 0.95, 1.0), rot=(0, 0, 0), size=2.5, name=f'cl{x}{y}', volume=0.3)
for x in (-4, 4):
    nd.box(f'pump{x}', (0.8, 0.6, 1.7), (GX + x, 0, 0.85), nd.mat_pbr('pumpm', (0.7, 0.1, 0.08), 0.4))
    nd.box(f'pumpscr{x}', (0.5, 0.02, 0.3), (GX + x, -0.31, 1.3), nd.mat_emit('pscr', (0.3, 1.0, 0.5), 4))
    nd.cyl(f'pumppost{x}', 0.2, 5.2, (GX + x, 1.2, 2.6), concrete)
store = nd.box('store', (16, 10, 4.2), (GX, 16, 2.1), nd.mat_pbr('storem', (0.3, 0.3, 0.32), 0.7))
nd.box('storewin', (10, 0.1, 2.4), (GX, 10.96, 1.7), nd.mat_pbr('storeglass', (0.9, 0.95, 1.0), 0.02, transmission=1.0))
nd.box('store_in', (15, 0.1, 3.8), (GX, 20.5, 2.0), nd.mat_emit('storebk', (0.9, 0.85, 0.7), 0.45))
nd.box('counter', (4, 0.9, 1.05), (GX + 2, 13.0, 0.52), nd.mat_pbr('counterm', (0.5, 0.4, 0.3), 0.5))
nd.light('AREA', (GX, 15, 3.9), 700, (1, 0.95, 0.85), rot=(0, 0, 0), size=8, name='storelight', volume=0.2)
nd.box('clockpanel', (2.0, 0.05, 0.9), (GX - 3.5, 20.44, 3.0), dark)
text('storeclock', '3:15', (GX - 3.5, 20.39, 3.0), 0.55, nd.mat_emit('clockm', (1, 0.1, 0.05), 30), rot=(90, 0, 0))
text('open', 'OPEN 24H', (GX + 4, 10.9, 3.2), 0.4, nd.mat_emit('openm', (1, 0.2, 0.5), 25), rot=(90, 0, 180))
nd.cyl('gsignpole', 0.25, 12, (GX - 12, -8, 6), dark)
nd.box('gsign', (4, 0.4, 3), (GX - 12, -8, 12.5), nd.mat_emit('gsignm', (1, 0.95, 0.9), 3))
text('gsign_t', 'GAS', (GX - 12, -8.21, 12.8), 1.4, nd.mat_pbr('gsignt', (0.8, 0.05, 0.05), 0.4), rot=(90, 0, 0))
text('gsign_p', '3.99', (GX - 12, -8.21, 11.6), 0.8, nd.mat_emit('gprice', (1, 0.25, 0.05), 10), rot=(90, 0, 0))
gfill = nd.light('SPOT', (GX + 3.5, 6.0, 3.2), 700, (1.0, 0.85, 0.75), spot=35, blend=0.8, size=0.5, name='gfill', volume=0.1); nd.point_at(gfill, (GX + 1.5, 10.1, 1.4)); gfill.data.energy = 1600
car_g, wheels_g, hl_g, _ = import_car('car_gas', (GX - 2.4, 0.2, 0), math.pi / 2)
for l in hl_g: l.data.energy = 0

for nm, loc, size in [('fog_town', (TX, 140, 20), (140, 420, 40)), ('fog_hwy', (0, 150, 30), (500, 700, 60)), ('fog_gas', (GX, 0, 15), (120, 120, 30))]:
    fb = nd.box(nm, size, loc, fogbox_m); fb.display_type = 'WIRE'
# ------------------------------------------------------------------ people
walker = nd.Char('Michelle.glb', 'walker', loc=(KX - 0.2, -1.5, 0), rot=0)  # kitchen → gas station → roadside → city, moved between sets
cashier = nd.Char('readyplayer.me.glb', 'cashier', loc=(GX + 2, 13.6, 0), rot=0.0)
cashier.timeline('idle', 0, T_END, S)
cashier_line = S.line_at(107.8)
cashier.lipsync(S, cashier_line['start'] - 0.1, cashier_line['end'] + 0.1)
look_pt = bpy.data.objects.new('cashlook', None); sc.collection.objects.link(look_pt); look_pt.location = (GX - 1, 9, 1.6)
cashier.look_at(look_pt, S, [(0, 0.6)])

v2 = sec('Verse 2'); br = sec('Bridge'); outro = sec('Outro')
# walker schedule: (t0, t1, clip, path [(t, x, y, rot)])
W = [
    (0, 9.7, 'walk', [(3.5, KX - 0.2, -1.5, 0.0), (9.6, KX - 0.2, -4.5, 0.0)]),
    (v2['start'], v2['start'] + 10.5, 'idle', [(v2['start'], GX + 1.5, 10.1, 0.0)]),
    (v2['start'] + 10.5, v2['end'], 'walk', [(v2['start'] + 10.5, GX + 1.5, 10.1, 0.0), (v2['end'], GX + 0.6, 2.4, 0.15)]),
    (br['start'] + 1.6, br['end'], 'idle2', [(br['start'] + 1.6, 3.4, 1.2, math.pi)]),
    (outro['start'] + 5.0, T_END, 'idle', [(outro['start'] + 5.0, 2.8, 0.5, math.pi)]),
]
last = None
for t0, t1, clip, path in W:
    walker.clip(clip, t0, t1, S, blend=0.05)
    if last:  # hold the previous spot until the cut, then teleport
        x, y, r = last
        walker.root.location = (x, y, 0); walker.root.keyframe_insert('location', frame=F(path[0][0]) - 1)
        walker.root.rotation_euler = (walker.root.rotation_euler.x, 0, r); walker.root.keyframe_insert('rotation_euler', frame=F(path[0][0]) - 1)
    last = path[-1][1:]
    for t, x, y, r in path:
        walker.root.location = (x, y, 0); walker.root.keyframe_insert('location', frame=F(t))
        walker.root.rotation_euler = (walker.root.rotation_euler.x, 0, r); walker.root.keyframe_insert('rotation_euler', frame=F(t))
    walker.root.hide_render = False; walker.root.keyframe_insert('hide_render', frame=F(t0))
for m in walker.meshes:
    m.hide_render = True; m.keyframe_insert('hide_render', frame=1)
    for t0, t1, clip, path in W:
        m.hide_render = False; m.keyframe_insert('hide_render', frame=F(t0))
        m.hide_render = True; m.keyframe_insert('hide_render', frame=F(t1))
for fc in nd.fcurves(walker.root.animation_data.action):
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR' if fc.data_path == 'location' else 'CONSTANT'
# driver visible only while driving (hidden while she's out of the car in the bridge/outro)
for m in driver.meshes:
    for t, hidden in [(0, False), (br['start'] + 1.6, True), (br['end'] - 0.2, False), (outro['start'] + 5.0, True)]:
        m.hide_render = hidden; m.keyframe_insert('hide_render', frame=F(t))
# car doors-open moment: just stop headlights at the roadside
for l in hl:
    for t, e in [(0, 0), (10.2, 0), (10.25, 2500), (br['start'] + 1.6, 2500), (br['start'] + 1.7, 600), (br['end'] - 0.5, 2500)]:
        l.data.energy = e; l.data.keyframe_insert('energy', frame=F(t))
for l in hl_t:
    for t, e in [(0, 0), (10.2, 0), (10.25, 2500)]:
        l.data.energy = e; l.data.keyframe_insert('energy', frame=F(t))
# town car pulls out and drives away down the street during verse 1
v1 = sec('Verse 1')
for t, (x, y, r) in [(0, (TX + 1.8, -24, 0)), (14.5, (TX + 1.8, -24, 0)), (17.0, (TX + 1.8, -14, 0)), (30.0, (TX + 1.8, 260, 0))]:
    car_t.location = (x, y, 0); car_t.keyframe_insert('location', frame=F(t))
fc = [f for f in nd.fcurves(car_t.animation_data.action) if f.array_index == 1][0]
for fr in range(1, F(40), 4):
    for wh in wheels_t:
        wh.rotation_mode = 'XYZ'; wh.rotation_euler = (fc.evaluate(fr) / 0.36, 0, 0); wh.keyframe_insert('rotation_euler', index=0, frame=fr)

# ------------------------------------------------------------------ shots
sh = nd.Shots(S)
def cam_keys(i, t0, t1, s, keys, lens=35, focus=None, fstop=2.2, shake=0.0, linear=False):
    c = nd.camera(f'cam{i}', lens)
    for k, (p, g, *rest) in enumerate(keys):
        t = t0 + (t1 - t0) * k / max(1, len(keys) - 1)
        nd.key_cam(c, F(t), p, g, roll=rest[0] if rest else 0)
    if linear: nd.linear(c)
    if focus is not None:
        if isinstance(focus, nd.Char): nd.focus_track(c, focus, S, t0, t1, fstop=fstop)
        else: c.data.dof.use_dof = True; c.data.dof.focus_distance = focus; c.data.dof.aperture_fstop = fstop
    if shake: nd.handheld(c, shake)
    return c
def shot(t0, t1, keys, **kw): sh.add(t0, t1, cam_keys, keys=keys, **kw)

# car-relative helpers (highway set: car at origin facing +Y); sample her real head position
sc.frame_set(F(40)); _hb = driver.bone('Head')
DH = tuple(driver.rig.matrix_world @ _hb.head)
print('DRIVER HEAD', [round(x, 2) for x in DH])
def through_windshield(t0, t1, lens=60): shot(t0, t1, [((DH[0] + 0.1, 3.3, DH[2] + 0.42), DH), ((DH[0] - 0.05, 3.1, DH[2] + 0.4), DH)], lens=lens, focus=driver, fstop=2.0, shake=0.5)
def passenger_side(t0, t1): shot(t0, t1, [((1.6, 1.8, DH[2] + 0.35), DH), ((1.5, 1.6, DH[2] + 0.33), DH)], lens=45, focus=driver, fstop=1.8, shake=0.6)
def profile_out(t0, t1): shot(t0, t1, [((-2.6, DH[1] + 0.4, DH[2] + 0.05), DH), ((-2.5, DH[1] - 0.2, DH[2] + 0.05), DH)], lens=50, focus=driver, fstop=2.0, shake=0.4)
def wheel_cu(t0, t1): shot(t0, t1, [((-2.0, 2.4, 0.35), (-0.84, 1.16, 0.36)), ((-2.0, 2.0, 0.35), (-0.84, 1.16, 0.36))], lens=35, shake=0.8)
def rear_low(t0, t1): shot(t0, t1, [((0.9, -6.5, 0.4), (0, 3, 0.8)), ((0.5, -5.5, 0.35), (0, 3, 0.8))], lens=24, shake=0.7)
def front_low(t0, t1): shot(t0, t1, [((0.4, 6.0, 0.3), (0, 0, 0.9)), ((0.2, 5.4, 0.28), (0, 0, 0.9))], lens=22, shake=0.9)
def drone(t0, t1): shot(t0, t1, [((14, -26, 16), (0, 20, 0)), ((6, -18, 11), (0, 25, 0))], lens=28)
def top_down(t0, t1): shot(t0, t1, [((0, 0.5, 14), (0, 0.51, 0)), ((0, 0.5, 11), (0, 0.51, 0))], lens=35)
def side_track(t0, t1): shot(t0, t1, [((-6.5, -2, 1.1), (0, 1, 0.8)), ((-6.5, 2, 1.0), (0, 2, 0.8))], lens=35, shake=0.5)
def radio_cu(t0, t1): shot(t0, t1, [((DH[0] - 0.45, 3.4, DH[2] + 0.5), DH), ((DH[0] - 0.5, 3.3, DH[2] + 0.48), DH)], lens=90, focus=driver, fstop=1.6, shake=0.3)
def wipers_cu(t0, t1): shot(t0, t1, [((-0.2, 0.05, 1.08), (-0.1, 3, 1.0)), ((-0.18, 0.05, 1.08), (-0.1, 3, 0.98))], lens=24, focus=1.0, fstop=2.8, shake=0.3)
def mirror_back(t0, t1): shot(t0, t1, [((TX + 1.8, 0, 1.2), (TX, -40, 2)), ((TX + 1.8, 0, 1.2), (TX, -40, 2))], lens=35)

intro = sec('Intro')
shot(0, 4.0, [((KX - 1.52, 1.25, 1.36), (KX - 1.5, 1.64, 1.36)), ((KX - 1.5, 1.4, 1.37), (KX - 1.5, 1.64, 1.37))], lens=50, focus=0.3, fstop=1.4)
shot(4.0, 9.7, [((KX + 1.8, -3.5, 1.7), (KX - 0.5, 0.5, 1.2)), ((KX + 1.6, -3.2, 1.65), (KX - 0.4, -2.5, 1.1))], lens=28, focus=walker, fstop=2.2, shake=0.4)
shot(9.7, 14.0, [((TX + 9, -34, 2.2), (TX + 1.8, -24, 0.8)), ((TX + 8, -31, 2.0), (TX + 1.8, -24, 0.8))], lens=35, shake=0.3)
# verse 1: pulling out of town, 2-bar cuts, lyric-locked inserts
BAR = 240 / S.bpm
cuts_v1 = [(14.0, 17.0, lambda a, b: shot(a, b, [((TX - 2.5, -12, 1.0), (TX + 1.8, -24, 0.9)), ((TX - 2.5, -12, 1.0), (TX + 1.8, -15, 0.9))], lens=35)),
           (17.0, 21.7, lambda a, b: shot(a, b, [((TX + 6, 0, 3.5), (TX + 1.8, 10, 0.8)), ((TX + 6, 20, 3.5), (TX + 1.8, 60, 0.8))], lens=24)),
           (21.7, 24.5, lambda a, b: shot(a, b, [((KX - 1.55, 1.3, 1.42), (KX - 1.47, 1.64, 1.43)), ((KX - 1.52, 1.35, 1.43), (KX - 1.47, 1.64, 1.43))], lens=60, focus=0.3, fstop=1.2)),
           (24.5, 27.3, lambda a, b: shot(a, b, [((TX - 4, -34, 1.6), (TX - 7, -27, 2)), ((TX - 4, -34, 1.6), (TX + 1.8, 80, 1))], lens=35)),
           (27.3, 30.1, lambda a, b: mirror_back(a, b)),
           (30.1, 33.0, lambda a, b: radio_cu(a, b)),
           (33.0, 35.5, lambda a, b: passenger_side(a, b)),
           (35.5, 38.0, lambda a, b: profile_out(a, b))]
for a, b, fn in cuts_v1: fn(a, b)
pre = sec('Pre-Chorus')
wipers_cu(pre['start'], 41.4); through_windshield(41.4, 44.2, lens=60)
pat = [rear_low, wheel_cu, side_track, front_low]
for k, (a, b) in enumerate(nd.cut_times(S, 44.2, pre['end'], 1)): pat[k % 4](a, b)
ch = sec('Chorus')
drone(ch['start'], 52.9); passenger_side(52.9, 55.8); side_track(55.8, 58.6); top_down(58.6, 61.4); through_windshield(61.4, ch['end'])
def drop_cuts(d, tail_half=True):
    pat = [wheel_cu, front_low, top_down, side_track, rear_low, through_windshield, drone, profile_out]
    tpat = [wheel_cu, front_low, side_track, rear_low, through_windshield, profile_out]
    cuts = nd.cut_times(S, d['start'], d['end'], 1)
    k = 0
    def pick(a): return (tpat if in_tunnel(a + 0.1) else pat)
    for a, b in cuts:
        if tail_half and a >= d['end'] - 4 * BAR:
            for a2, b2 in nd.cut_times(S, a, b, 0.5): pp = pick(a2); pp[k % len(pp)](a2, b2); k += 1
        else: pp = pick(a); pp[k % len(pp)](a, b); k += 1
drop_cuts(DROPS[0])
# verse 2: the gas station
shot(v2['start'], v2['start'] + 5.5, [((GX - 22, -18, 4), (GX, 4, 3)), ((GX - 18, -15, 3.5), (GX, 4, 3))], lens=28)
shot(v2['start'] + 5.5, 104.8, [((GX + 2.6, 7.0, 1.6), (GX + 1.5, 10.1, 1.45)), ((GX + 2.4, 7.3, 1.6), (GX + 1.5, 10.1, 1.45))], lens=50, focus=walker, fstop=2.0, shake=0.4)
shot(104.8, 107.6, [((GX - 3.5, 17.5, 3.0), (GX - 3.5, 20.4, 3.0)), ((GX - 3.5, 17.8, 3.0), (GX - 3.5, 20.4, 3.0))], lens=50, focus=2.8, fstop=2.0)
shot(107.6, 110.3, [((GX + 1.6, 12.0, 1.7), (GX + 2, 13.6, 1.62)), ((GX + 1.7, 12.1, 1.7), (GX + 2, 13.6, 1.62))], lens=55, focus=cashier, fstop=1.8, shake=0.3)
shot(110.3, 112.8, [((GX - 6, -20, 1.5), (GX - 40, 60, 6)), ((GX - 6, -20, 1.5), (GX - 30, 80, 8))], lens=24)
shot(112.8, v2['end'], [((GX + 2.2, 0.6, 1.6), (GX + 0.9, 3.4, 1.45)), ((GX + 2.0, 0.9, 1.6), (GX + 0.7, 2.8, 1.45))], lens=50, focus=walker, fstop=2.0, shake=0.4)
# bridge: roadside at the violet edge of the state, long takes
shot(br['start'], br['start'] + 1.6, [((-6, -10, 2), (0, 5, 0.8)), ((-5, -8, 1.8), (0, 5, 0.8))], lens=28)
shot(br['start'] + 1.6, 122.1, [((3.0, -3.0, 1.5), (3.4, 20, 2.5)), ((3.2, -2.2, 1.55), (3.4, 20, 2.5))], lens=35, focus=walker, fstop=2.8)
shot(122.1, 127.0, [((3.6, 3.2, 1.62), (3.4, 1.2, 1.55)), ((3.55, 3.0, 1.6), (3.4, 1.2, 1.55))], lens=85, focus=walker, fstop=1.6, shake=0.3)
shot(127.0, br['end'], [((-10, -30, 25), (0, 30, 0)), ((-6, -24, 18), (0, 40, 0))], lens=28)
ch2 = sec('Chorus', 1)
drone(ch2['start'], 133.1); side_track(133.1, 136.0); through_windshield(136.0, 138.6); front_low(138.6, 141.4); top_down(141.4, ch2['end'])
drop_cuts(DROPS[1])
shot(outro['start'], outro['start'] + 5.0, [((5, -14, 4), (0, 60, 10)), ((4, -10, 3), (0, 120, 25))], lens=24)
shot(outro['start'] + 5.0, T_END, [((3.8, -1.0, 1.5), (2.8, 0.5, 1.4)), ((8, -12, 9), (0, 200, 40))], lens=28)
sh.build()
# fade in / out
sc.view_settings.exposure = -10; sc.view_settings.keyframe_insert('exposure', frame=1)
sc.view_settings.exposure = 0; sc.view_settings.keyframe_insert('exposure', frame=F(1.0))
sc.view_settings.exposure = 0; sc.view_settings.keyframe_insert('exposure', frame=F(T_END - 3))
sc.view_settings.exposure = -10; sc.view_settings.keyframe_insert('exposure', frame=F(T_END))

nd.save(os.path.join(nd.ROOT, 'blender', 'ninety_nine.blend'))
if PREVIEW:
    for t in [float(x) for x in sys.argv[sys.argv.index('--preview') + 1].split(',')]:
        sc.frame_set(F(t)); sc.render.filepath = f'/tmp/nn_{t:06.2f}.jpg'; bpy.ops.render.render(write_still=True)
print('BUILD OK', len(sc.timeline_markers), 'cuts')
