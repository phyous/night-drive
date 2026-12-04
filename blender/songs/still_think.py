"""STILL THINK ABOUT IT: stop-motion miniature diorama (tilt-shift, papercraft, toy plane on a rod, 12fps). Nineteen on a rooftop counting planes above the bay; years later he's in a
window seat tracing city lights; a wedding photo by the sea; flying over a sea of clouds at sunrise with the storks."""
import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import bpy, ndlib as nd
from mathutils import Vector, Matrix

random.seed(19)
S = nd.Song('still-think-about-it')
OUT = os.path.join(nd.ROOT, 'renders', 'still-think-about-it')
PREVIEW = '--preview' in sys.argv
sc = nd.reset()
nd.setup_render(S, OUT, res=(960, 540) if PREVIEW else (1920, 1080), samples=12 if PREVIEW else 20, look='AgX - Base Contrast')
nd.compositor(bloom=0.45, threshold=1.2, dispersion=0.003, gain=(1.03, 1.0, 0.97), lift=(1.0, 0.99, 0.97))
F = S.f; T_END = S.duration; BAR = 240 / S.bpm
sec = lambda n, k=0: S.sec(n, k)
DROPS = [s for s in S.sections if s['type'] == 'drop']
v1, pre, ch1, v2, br, ch2, out = sec('Verse 1'), sec('Pre-Chorus'), sec('Chorus'), sec('Verse 2'), sec('Bridge'), sec('Chorus', 1), sec('Outro')
T = lambda name, color, shadow=None: nd.mat_paper(name, color)[0]

# ------------------------------------------------------------------ painted sky, keyed per scene/time of day
w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
nt = w.node_tree; N, L = nt.nodes, nt.links
tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs[1].default_value = -0.1; mr.inputs[2].default_value = 0.6; L.new(sep.outputs['Z'], mr.inputs[0])
grad = N.new('ShaderNodeMix'); grad.data_type = 'RGBA'; L.new(mr.outputs[0], grad.inputs['Factor'])
vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 700; L.new(tc.outputs['Generated'], vor.inputs['Vector'])
stl = N.new('ShaderNodeMath'); stl.operation = 'LESS_THAN'; stl.inputs[1].default_value = 0.035; L.new(vor.outputs['Distance'], stl.inputs[0])
stm = N.new('ShaderNodeMath'); stm.operation = 'MULTIPLY'; L.new(stl.outputs[0], stm.inputs[0])
add = N.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs['Factor'].default_value = 1
L.new(grad.outputs[2], add.inputs[6]); L.new(stm.outputs[0], add.inputs[7]); L.new(add.outputs[2], N['Background'].inputs[0])
sun = nd.light('SUN', (0, 0, 100), 3.0, (1, 0.9, 0.75), rot=(60, 0, 160), name='sun')
GOLD = ((1.0, 0.72, 0.45), (0.25, 0.5, 0.95), 0.0, 3.2, (1.0, 0.82, 0.62), (70, 0, 200))
DAY = ((0.72, 0.86, 1.0), (0.12, 0.38, 0.9), 0.0, 3.5, (1.0, 0.97, 0.92), (40, 0, 150))
NIGHT = ((0.06, 0.1, 0.25), (0.005, 0.01, 0.05), 2.2, 0.15, (0.5, 0.6, 1.0), (50, 0, 30))
SUNRISE = ((1.0, 0.62, 0.42), (0.35, 0.45, 0.85), 0.0, 3.0, (1.0, 0.78, 0.6), (82, 0, 0))
SUNSET = ((1.0, 0.55, 0.45), (0.3, 0.32, 0.7), 0.0, 2.6, (1.0, 0.7, 0.55), (80, 0, 250))
DUSK = ((0.75, 0.42, 0.5), (0.12, 0.14, 0.4), 0.6, 1.0, (0.9, 0.55, 0.6), (86, 0, 250))
def sky_at(t, P, cut=True):
    fr = F(t)
    hor, zen, stars, se, sc_, rot = P
    for fr_ in ([fr - 1] if cut else []) + [fr]:
        pass
    grad.inputs[6].default_value = (*hor, 1); grad.inputs[6].keyframe_insert('default_value', frame=fr)
    grad.inputs[7].default_value = (*zen, 1); grad.inputs[7].keyframe_insert('default_value', frame=fr)
    stm.inputs[1].default_value = stars; stm.inputs[1].keyframe_insert('default_value', frame=fr)
    sun.data.energy = se; sun.data.keyframe_insert('energy', frame=fr)
    sun.data.color = sc_; sun.data.keyframe_insert('color', frame=fr)
    sun.rotation_euler = [math.radians(x) for x in rot]; sun.keyframe_insert('rotation_euler', frame=fr)
# scene time-of-day schedule (constant between cuts)
SKY = [(0, GOLD), (pre['start'], NIGHT), (DROPS[0]['start'], SUNRISE), (v2['start'], SUNSET), (br['start'], DUSK), (130.3, NIGHT), (132.6, DUSK),
       (134.0, NIGHT), (DROPS[1]['start'], SUNRISE), (out['start'], DAY)]
for t, P in SKY: sky_at(t, P)
for dp in (grad.inputs[6], grad.inputs[7], stm.inputs[1]): pass
for ad in (nt.animation_data, sun.animation_data, sun.data.animation_data):
    if ad and ad.action:
        for fc in nd.fcurves(ad.action):
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

COTTON = nd.mat_paper('cotton', (0.97, 0.96, 0.95), rough=1.0, bump=0.6, fiber=8, sss=0.4)
# ------------------------------------------------------------------ SET R: rooftop by the bay (golden hour)
roof_top = 20.0
bld = T('bldg', (0.82, 0.74, 0.62)); bld2 = T('bldg2', (0.66, 0.72, 0.8)); bld3 = T('bldg3', (0.85, 0.62, 0.5))
nd.box('b_main', (26, 26, 20), (0, 0, 10), bld)
for x in (-13, 13): nd.box(f'par{x}', (0.4, 26, 0.9), (x, 0, 20.45), bld)
for y in (-13, 13): nd.box(f'pary{y}', (26, 0.4, 0.9), (0, y, 20.45), bld)
nd.box('roofdeck', (25.6, 25.6, 0.1), (0, 0, 20.05), T('deck', (0.55, 0.5, 0.45)))
for i in range(40):
    x, y = random.uniform(-160, 160), random.uniform(-30, 200)
    if abs(x) < 20 and abs(y) < 20: continue
    h = random.uniform(6, 30); m = random.choice([bld, bld2, bld3])
    nd.box(f'nb{i}', (random.uniform(8, 18), random.uniform(8, 18), h), (x, y, h / 2), m)
tower_m = T('tower', (0.55, 0.35, 0.25))
nd.cyl('wt', 1.6, 3, (7, 6, 23.6), tower_m, verts=16)
bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=1.8, depth=1.2, location=(7, 6, 25.7)); bpy.context.active_object.data.materials.append(tower_m)
for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)): nd.cyl(f'wtl{dx}{dy}', 0.08, 2.2, (7 + dx, 6 + dy, 21.1), tower_m, verts=6)
nd.cyl('antenna', 0.05, 6, (-9, 9, 23), tower_m, verts=6)
water = T('bay', (0.25, 0.55, 0.78), shadow=(0.7, 0.75, 0.9))
nd.plane('bay', (3000, 1500), (0, -800, 0.5), water)
nd.plane('land', (3000, 1500), (0, 700, 0.3), T('landr', (0.4, 0.5, 0.3)))
hills = T('hills', (0.35, 0.5, 0.45), shadow=(0.6, 0.7, 0.9))
for i in range(6):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=160, location=(-700 + i * 280, -1400, -60)); h_ = bpy.context.active_object; h_.scale = (1.4, 0.6, 0.55); h_.data.materials.append(hills)
for i, (x, y, z, s) in enumerate([(-300, -700, 160, 70), (250, -800, 190, 90), (600, -500, 150, 60), (-650, -300, 170, 70), (0, -1100, 230, 110)]):
    nd.cumulus(f'rc{i}', (x, y, z), s, seed=i, mat=COTTON)

# airliners crossing the sky with contrails
white = T('planewhite', (0.96, 0.96, 0.98), shadow=(0.6, 0.65, 0.85)); red = T('planered', (0.85, 0.2, 0.2))
def airliner(name, scale=1.0, windows=False):
    g = bpy.data.objects.new(name, None); sc.collection.objects.link(g)
    parts = [nd.cyl(f'{name}_fus', 2.0, 34, (0, 0, 0), white, rot=(90, 0, 0), verts=24)]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.0, location=(0, 17, 0)); n_ = bpy.context.active_object; n_.scale = (1, 1.6, 1); n_.data.materials.append(white); parts.append(n_)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=2.0, radius2=0.4, depth=7, location=(0, -20.5, 0.8), rotation=(math.radians(-90), 0, 0)); tl = bpy.context.active_object; tl.data.materials.append(white); parts.append(tl)
    for sx in (-1, 1):
        wg = nd.box(f'{name}_w{sx}', (16, 4.5, 0.4), (sx * 9.5, 1, -0.8), white); wg.rotation_euler = (0, math.radians(-sx * 4), math.radians(sx * 18)); parts.append(wg)
        e = nd.cyl(f'{name}_e{sx}', 0.9, 4, (sx * 6.5, 4, -1.8), T(f'{name}eng', (0.7, 0.7, 0.75)), rot=(90, 0, 0), verts=16); parts.append(e)
        st = nd.box(f'{name}_s{sx}', (5, 2.4, 0.25), (sx * 3.2, -20, 1.2), white); parts.append(st)
    fin = nd.box(f'{name}_fin', (0.35, 4.5, 6), (0, -20, 4.0), red); fin.rotation_euler = (math.radians(-25), 0, 0); parts.append(fin)
    if windows:
        wm = nd.mat_emit(f'{name}_win', (1.0, 0.85, 0.55), 6)
        for sx in (-1, 1): parts.append(nd.box(f'{name}_wins{sx}', (0.05, 24, 0.25), (sx * 1.98, 1, 0.5), wm))
    for p in parts: p.parent = g
    g.scale = (scale, scale, scale)
    return g
contrail_m = nd.mat_emit('contrail', (1, 1, 1), 1.5)
def contrail(plane, length=600):
    c = nd.cyl(f'{plane.name}_trail', 1.2, length, (0, -length / 2 - 22, 0), contrail_m, rot=(90, 0, 0), verts=10); c.parent = plane
    return c
sky_planes = []
for i, (t0, t1, y, z, d) in enumerate([(0, 30, -600, 320, 1), (18, 48, -900, 420, -1), (110, 140, -700, 360, 1), (120, 150, -500, 300, -1)]):
    p = airliner(f'sp{i}', 1.0); contrail(p)
    p.rotation_euler = (0, 0, math.radians(-90 if d > 0 else 90))
    p.location = (-900 * d, y, z); p.keyframe_insert('location', frame=F(t0))
    p.location = (900 * d, y, z); p.keyframe_insert('location', frame=F(t1))
    for fc in nd.fcurves(p.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    sky_planes.append(p)

# ------------------------------------------------------------------ SET B: the cabin at night (x = 2000)
BX = 2000
cabin_w = T('cabinw', (0.88, 0.86, 0.82)); seat_m = T('seat', (0.25, 0.3, 0.55)); floor_c = T('cabinfloor', (0.3, 0.3, 0.35))
nd.box('c_floor', (4.6, 20, 0.2), (BX, 0, -0.1), floor_c)
nd.box('c_ceil', (4.6, 20, 0.2), (BX, 0, 2.3), cabin_w)
nd.box('c_leftwall', (0.2, 20, 2.4), (BX - 2.3, 0, 1.1), cabin_w)
# right wall with a window opening at y 0.1..0.55, z 1.05..1.5
for (sy, cy), (sz, cz) in [((20, 0), (1.05, 0.52)), ((20, 0), (0.8, 1.9)), ((9.9, -4.83), (0.45, 1.275)), ((9.55, 5.325), (0.45, 1.275))]:
    nd.box(f'c_rw{cy}{cz}', (0.2, sy, sz), (BX + 2.3, cy, cz), cabin_w)
frame_m = T('winframe', (0.95, 0.95, 0.95))
nd.box('c_winframe_t', (0.25, 0.55, 0.05), (BX + 2.22, 0.325, 1.52), frame_m); nd.box('c_winframe_b', (0.25, 0.55, 0.05), (BX + 2.22, 0.325, 1.03), frame_m)
for y in range(-8, 9, 1):
    for x in (BX - 1.4, BX - 0.8, BX + 0.8, BX + 1.4):
        nd.box(f'seat{x}{y}', (0.52, 0.5, 0.45), (x, y, 0.35), seat_m)
        nd.box(f'seatb{x}{y}', (0.52, 0.12, 0.8), (x, y - 0.3, 0.85), seat_m)
readl = nd.light('SPOT', (BX + 1.4, 0.1, 2.15), 25, (1, 0.85, 0.6), spot=35, blend=0.8, size=0.1, name='readlight'); nd.point_at(readl, (BX + 1.4, 0.2, 0.9))
nd.light('AREA', (BX, 0, 2.1), 30, (0.6, 0.7, 1.0), rot=(0, 0, 0), size=3, name='cabinfill')
# city lights far below the window
city_m = bpy.data.materials.new('citylights'); city_m.use_nodes = True; cn = city_m.node_tree; cn.nodes.clear()
ctc = cn.nodes.new('ShaderNodeTexCoord'); cmap = cn.nodes.new('ShaderNodeMapping'); cn.links.new(ctc.outputs['Object'], cmap.inputs[0])
cv = cn.nodes.new('ShaderNodeTexVoronoi'); cv.inputs['Scale'].default_value = 0.012; cn.links.new(cmap.outputs[0], cv.inputs['Vector'])
cth = cn.nodes.new('ShaderNodeMath'); cth.operation = 'LESS_THAN'; cth.inputs[1].default_value = 0.16; cn.links.new(cv.outputs['Distance'], cth.inputs[0])
cnoise = cn.nodes.new('ShaderNodeTexNoise'); cnoise.inputs['Scale'].default_value = 0.0007; cn.links.new(cmap.outputs[0], cnoise.inputs['Vector'])
cmask = cn.nodes.new('ShaderNodeMath'); cmask.operation = 'GREATER_THAN'; cmask.inputs[1].default_value = 0.47; cn.links.new(cnoise.outputs['Fac'], cmask.inputs[0])
cmul = cn.nodes.new('ShaderNodeMath'); cmul.operation = 'MULTIPLY'; cn.links.new(cth.outputs[0], cmul.inputs[0]); cn.links.new(cmask.outputs[0], cmul.inputs[1])
cem = cn.nodes.new('ShaderNodeEmission'); cem.inputs[0].default_value = (1.0, 0.72, 0.4, 1); cn.links.new(cmul.outputs[0], cem.inputs[1])
cem2 = cn.nodes.new('ShaderNodeEmission'); cem2.inputs[0].default_value = (0.01, 0.012, 0.03, 1)
cadd = cn.nodes.new('ShaderNodeAddShader'); cn.links.new(cem.outputs[0], cadd.inputs[0]); cn.links.new(cem2.outputs[0], cadd.inputs[1])
cout = cn.nodes.new('ShaderNodeOutputMaterial'); cn.links.new(cadd.outputs[0], cout.inputs[0])
cem.inputs[1].default_value = 80

for fr in range(1, F(T_END) + 1, 48):
    cmap.inputs['Location'].default_value = (0, fr * 1.5, 0); cmap.inputs['Location'].keyframe_insert('default_value', frame=fr)
for fc in nd.fcurves(city_m.node_tree.animation_data.action):
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ------------------------------------------------------------------ SET C: in the sky (plane at (0, 6000, 1200) heading +Y)
CY, CZ = 6000.0, 1200.0
hero_plane = airliner('hero_plane', 1.0, windows=True); hero_plane.location = (0, CY, CZ)
navr = nd.light('POINT', (-19, CY + 1, CZ - 0.5), 0, (1, 0.1, 0.1), size=0.1, name='navred'); navg = nd.light('POINT', (19, CY + 1, CZ - 0.5), 0, (0.1, 1, 0.2), size=0.1, name='navgreen')
for b in S.beats[::2]:
    for l in (navr, navg):
        l.data.energy = 3000; l.data.keyframe_insert('energy', frame=F(b)); l.data.energy = 0; l.data.keyframe_insert('energy', frame=F(b) + 3)
for t, dz, roll in [(0, 0, 0), (60, 0, 0), (66, 30, -6), (80, 40, 8), (96, 30, 0), (152, 30, 0), (166, 45, -8), (182, 40, 6), (T_END, 60, 0)]:
    hero_plane.location.z = CZ + dz; hero_plane.keyframe_insert('location', index=2, frame=F(t))
    hero_plane.rotation_euler.y = math.radians(roll); hero_plane.keyframe_insert('rotation_euler', index=1, frame=F(t))
# cotton-ball cloud banks drifting past + a toy rod holding the plane
rod = nd.cyl('rod', 0.25, 400, (0, CY + 2, CZ - 202), nd.mat_pbr('rodm', (0.6, 0.6, 0.62), 0.25, 1.0), verts=12)
towers = []
for i in range(60):
    x = random.choice([-1, 1]) * random.uniform(40, 700); y = CY + random.uniform(-500, 9600); z = CZ - random.uniform(40, 110)
    parts, col = nd.cumulus(f'tc{i}', (x, y, z), random.uniform(30, 80), seed=100 + i, mat=COTTON); towers.append((parts, col))
led = bpy.data.objects.new('led', bpy.data.meshes.new('ledm')); sc.collection.objects.link(led); led.location = (0, 0, -8000)
import bmesh as _bm
_b = _bm.new(); _bm.ops.create_uvsphere(_b, u_segments=8, v_segments=6, radius=1.0); _b.to_mesh(led.data); _b.free()
led.data.materials.append(nd.mat_emit('ledglow', (1.0, 0.7, 0.35), 22))
board_m = nd.mat_paper('board', (0.04, 0.045, 0.07))[0]
sea = nd.plane('cityboard', (3000, 20000), (0, CY + 4800, CZ - 170), board_m)
nd.scatter(sea, led, 0.00008, scale=(2.5, 5.0), wind=0.0, tilt=0.0, name='citylights_gn')
cabin_board = nd.plane('cabinboard', (4000, 4000), (BX + 2200, 0, -160), board_m)
nd.scatter(cabin_board, led, 0.00012, scale=(1.5, 3.0), wind=0.0, tilt=0.0, name='cabinlights_gn')
cloud_root = bpy.data.objects.new('cloudroot', None); sc.collection.objects.link(cloud_root)
sea.parent = cloud_root
for parts, _ in towers:
    for p in parts: p.parent = cloud_root
cloud_root.location = (0, 0, 0); cloud_root.keyframe_insert('location', frame=1)
cloud_root.location = (0, -50 * T_END, 0); cloud_root.keyframe_insert('location', frame=F(T_END))
for fc in nd.fcurves(cloud_root.animation_data.action):
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
cloud_colors = []
for t, P in SKY:
    hor = P[0]; col = (min(1, 0.85 + hor[0] * 0.2), min(1, 0.8 + hor[1] * 0.2), min(1, 0.8 + hor[2] * 0.2)) if P is not NIGHT else (0.3, 0.35, 0.55)
    for cc in cloud_colors: cc.default_value = (*col, 1); cc.keyframe_insert('default_value', frame=F(t))
# storks flying in formation beside the plane (shape-key flap animation from the glTF)
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(nd.ASSETS, 'Stork.glb'))
stork = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
stork_m, _ = nd.mat_paper('storkm', (0.95, 0.95, 0.93)); stork.data.materials.clear(); stork.data.materials.append(stork_m)
sk = stork.data.shape_keys
if sk and sk.animation_data and sk.animation_data.action:
    act = sk.animation_data.action; sk.animation_data.action = None
    tr = sk.animation_data.nla_tracks.new(); st_ = tr.strips.new('flap', 1, act)
    try: st_.action_slot = act.slots[0]
    except Exception: pass
    st_.repeat = (F(T_END)) / max(1, act.frame_range[1] - act.frame_range[0])
stork.scale = (0.03, 0.03, 0.03); stork.rotation_euler = (math.radians(90), 0, 0)
flock = []
for i in range(9):
    b = stork.copy(); sc.collection.objects.link(b)
    row = (i + 1) // 2; side = -1 if i % 2 else 1
    b.location = (side * (26 + row * 5), CY + 10 - row * 6, CZ + 4 + row * 0.8)
    b.keyframe_insert('location', frame=1); b.keyframe_insert('location', frame=F(T_END))
    for fc in nd.fcurves(b.animation_data.action):
        n = fc.modifiers.new('NOISE'); n.scale = 60; n.strength = 1.5; n.phase = random.uniform(0, 100)
    flock.append(b)
stork.location = (0, 0, -9000)

SKYX = 30000.0
skyset = bpy.data.objects.new('skyset', None); sc.collection.objects.link(skyset); skyset.location = (SKYX, 0, 0)
for o in [hero_plane, rod, navr, navg, cloud_root] + flock:
    o.parent = skyset
# ------------------------------------------------------------------ SET D: the wedding on a green cliff by the sea (x = -2000)
DXX = -2000
lawn = T('lawn', (0.35, 0.6, 0.25), shadow=(0.55, 0.65, 0.85))
nd.plane('w_lawn', (120, 120), (DXX, 0, 0), lawn)
nd.plane('w_sea', (4000, 3000), (DXX, -1600, -30), T('sea', (0.2, 0.5, 0.75), shadow=(0.7, 0.75, 0.9)))
bpy.ops.mesh.primitive_torus_add(major_radius=2.2, minor_radius=0.12, location=(DXX, -8, 0)); arch = bpy.context.active_object; arch.rotation_euler = (math.radians(90), 0, 0)
arch.data.materials.append(T('archm', (0.95, 0.95, 0.92)))
bulb_m = nd.mat_emit('bulbs', (1.0, 0.78, 0.45), 14)
for line in range(4):
    for k in range(24):
        x = DXX - 14 + k * 28 / 23; y = -6 + line * 5; z = 4.2 - 1.0 * math.sin(math.pi * k / 23)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.07, location=(x, y, z)); bpy.context.active_object.data.materials.append(bulb_m)
for x in (-14, 14):
    for y in (-6, 9): nd.cyl(f'pole{x}{y}', 0.06, 4.4, (DXX + x, y, 2.2), T('polew', (0.5, 0.35, 0.25)), verts=8)
nd.light('AREA', (DXX, 1.5, 6), 400, (1.0, 0.8, 0.55), rot=(0, 0, 0), size=20, name='w_warm')
for i in range(6):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.9, depth=0.05, location=(DXX + random.uniform(-12, 12), random.uniform(6, 16), 0.75))
    bpy.context.active_object.data.materials.append(T('cloth', (0.96, 0.95, 0.92)))

# ------------------------------------------------------------------ cast
nd.load_actions()
her = nd.Char('Michelle.glb', 'her'); him = nd.Char('readyplayer.me.glb', 'him'); him_c = nd.Char('readyplayer.me.glb', 'him_cabin'); her_w = nd.Char('Michelle.glb', 'her_wed')

sitroof = {'LeftUpLeg': (-85, 0, 0), 'RightUpLeg': (-85, 0, 0), 'LeftLeg': (95, 0, 0), 'RightLeg': (95, 0, 0), 'LeftArm': (62, 0, 8), 'RightArm': (62, 0, -8), 'LeftForeArm': (0, 0, 30), 'RightForeArm': (0, 0, -30), 'Spine': (-6, 0, 0)}
sitc = {'LeftUpLeg': (-85, 0, 0), 'RightUpLeg': (-85, 0, 0), 'LeftLeg': (85, 0, 0), 'RightLeg': (85, 0, 0), 'LeftArm': (62, 0, 8), 'RightArm': (62, 0, -8), 'LeftForeArm': (0, 0, 30), 'RightForeArm': (0, 0, -30)}
point_up = her.pose_action('pointup', {'RightArm': (-20, 0, -70), 'RightForeArm': (0, 0, -10), 'Head': (-20, 0, 0)})
her.clip(her.pose_action('sitroof', sitroof), 0, T_END, S)
him.clip(him.pose_action('sitroof', sitroof), 0, T_END, S)
her.root.location = (-0.45, -13.0, roof_top + 0.42); her.root.rotation_euler.z = 0.0
him.root.location = (0.55, -13.0, roof_top + 0.42); him.root.rotation_euler.z = 0.0
for ln in S.lines:
    txt = ' '.join(w_['w'] for w_ in ln['words']).lower()
    if 'pick one' in txt and ln['start'] < 30: her.overlay(point_up, ln['start'] - 0.4, ln['end'] + 0.6, S)
    if 'pick one, pick one' in txt: her.overlay(point_up, ln['start'] - 0.4, ln['end'] + 0.4, S)
laugh = him.pose_action('laugh', {'Spine1': (-8, 12, 0), 'Neck': (-10, 20, 0), 'Head': (-10, 22, 0)})
lline = S.line_at(27.5); him.overlay(laugh, lline['start'] - 0.2, lline['end'] + 0.8, S)
him_c.clip(him_c.pose_action('sitc', sitc), 0, T_END, S)
him_c.root.location = (BX + 1.4, 0.3, 0.15); him_c.root.rotation_euler.z = math.pi
look_win = him_c.pose_action('lookwin', {'Neck': (0, -20, 0), 'Head': (6, -28, 0)})
for a_, b_ in [(pre['start'], ch1['end']), (br['start'] + 10, br['end']), (ch2['start'], T_END)]: him_c.overlay(look_win, a_, b_, S, fade=0.8)
her_w.timeline('idle2', 0, T_END, S, freeze=[(101.8, 105.7)])
her_w.root.location = (DXX + 1.2, 6.5, 0); her_w.root.rotation_euler.z = 0.0
look_back = her_w.pose_action('lookback', {'Neck': (0, 18, 0), 'Head': (0, 22, 0)})
her_w.overlay(look_back, 113.6, v2['end'], S, fade=0.6)
mann = nd.Char('Xbot.glb', 'wg'); dancers = []
for i in range(18):
    x, y = DXX + random.uniform(-9, 9), random.uniform(-2, 5)
    c = mann.clone(f'wd{i}', loc=(x, y, 0), rot=random.uniform(0, math.tau))
    c.timeline(random.choice(['samba', 'samba2', 'dance3']), 0, T_END, S, offset=random.uniform(0, 8), freeze=[(101.8, 105.7)]); dancers.append(c)
mann.root.location = (DXX, 500, -50)
wed_m = T('wedguest', (0.85, 0.78, 0.7))
for d in [mann] + dancers:
    for m in d.meshes:
        for sl in m.material_slots: sl.material = wed_m

# ------------------------------------------------------------------ shots
sh = nd.Shots(S)
def cam_keys(i, t0, t1, s, keys, lens=35, focus=None, fstop=2.2, shake=0.0):
    c = nd.camera(f'cam{i}', lens)
    for k, (p, g, *rest) in enumerate(keys):
        t = t0 + (t1 - t0) * k / max(1, len(keys) - 1)
        nd.key_cam(c, F(t), p, g, roll=rest[0] if rest else 0)
    if isinstance(focus, nd.Char): nd.focus_track(c, focus, S, t0, t1, fstop=min(fstop, 0.9))
    else:
        c.data.dof.use_dof = True
        c.data.dof.focus_distance = focus if focus else (Vector(keys[0][1]) - Vector(keys[0][0])).length
        c.data.dof.aperture_fstop = 0.5 if not focus else min(fstop, 0.9)
    if shake: nd.handheld(c, shake * 0.5)
    c.data.clip_end = 20000
    return c
def shot(t0, t1, keys, **kw): sh.add(t0, t1, cam_keys, keys=keys, **kw)
def head(ch, t):
    sc.frame_set(F(t)); return ch.rig.matrix_world @ ch.bone('Head').head + Vector((0, 0, 0.1))
V = Vector
HR, MR = head(her, 20), head(him, 20)
MID = (HR + MR) / 2
P0 = V((SKYX, CY, CZ))
# rooftop
def roof_back(a, b): shot(a, b, [(MID + V((0.4, 3.2, 0.9)), MID + V((0, -40, 12))), (MID + V((0.3, 2.9, 0.8)), MID + V((0, -40, 14)))], lens=35, focus=4.0, fstop=4)
def roof_her(a, b): shot(a, b, [(HR + V((-0.6, -1.5, 0.05)), HR), (HR + V((-0.55, -1.4, 0.05)), HR)], lens=70, focus=her, fstop=1.8, shake=0.3)
def roof_him(a, b): shot(a, b, [(MR + V((0.6, -1.5, 0.05)), MR), (MR + V((0.55, -1.4, 0.05)), MR)], lens=70, focus=him, fstop=1.8, shake=0.3)
def roof_two(a, b): shot(a, b, [(MID + V((0, -3.4, 0.2)), MID), (MID + V((0, -3.1, 0.2)), MID)], lens=40, focus=her, fstop=2.2)
def roof_side(a, b): shot(a, b, [(MID + V((9, -3, 1.2)), MID), (MID + V((8, -2, 1.6)), MID)], lens=35)
def roof_up(a, b, plane): shot(a, b, [(MID + V((0, 0.5, 0.2)), V((-200, -600, 330))), (MID + V((0, 0.5, 0.2)), V((200, -600, 330)))], lens=30)
def roof_wide(a, b): shot(a, b, [(V((-60, -90, 45)), V((0, 0, 20))), (V((-50, -80, 40)), V((0, 0, 20)))], lens=35)
def sky_wide(a, b): shot(a, b, [(V((0, -60, 30)), V((0, -700, 300))), (V((0, -60, 30)), V((120, -700, 320)))], lens=28)
# cabin
CH = head(him_c, 40)
def cab_face(a, b): shot(a, b, [(CH + V((-0.1, 1.1, 0.0)), CH), (CH + V((-0.12, 1.0, 0.0)), CH)], lens=50, focus=him_c, fstop=1.8)
def cab_window(a, b): shot(a, b, [(V((BX + 1.75, 0.33, 1.3)), V((BX + 1500, -200, -160))), (V((BX + 1.8, 0.33, 1.3)), V((BX + 1500, 200, -160)))], lens=30)
def cab_aisle(a, b): shot(a, b, [(V((BX, 6, 1.5)), CH), (V((BX - 0.2, 5, 1.45)), CH)], lens=40, focus=him_c, fstop=2.8)
# sky
def plane_chase(a, b): shot(a, b, [(P0 + V((-40, -60, 12)), P0), (P0 + V((-30, -50, 10)), P0 + V((0, 10, 0)))], lens=35, shake=0.2)
def plane_side(a, b): shot(a, b, [(P0 + V((60, 10, 4)), P0), (P0 + V((58, -5, 6)), P0)], lens=45, shake=0.2)
def plane_top(a, b): shot(a, b, [(P0 + V((5, -30, 60)), P0 + V((0, 10, 0))), (P0 + V((-5, -10, 70)), P0 + V((0, 20, 0)))], lens=30)
def plane_front(a, b): shot(a, b, [(P0 + V((12, 90, 8)), P0), (P0 + V((8, 80, 5)), P0)], lens=40, shake=0.2)
def birds(a, b): shot(a, b, [(P0 + V((34, -20, 8)), P0 + V((30, 20, 5))), (P0 + V((38, -10, 7)), P0 + V((30, 30, 5)))], lens=40, shake=0.3)
def down_city(a, b): shot(a, b, [(P0 + V((0, -8, -12)), P0 + V((150, 700, -170))), (P0 + V((0, -8, -12)), P0 + V((250, 900, -170)))], lens=30)
# wedding
WH = head(her_w, 110)
def wed_wide(a, b): shot(a, b, [(V((DXX - 14, -22, 6)), V((DXX, 3, 1.5))), (V((DXX - 11, -20, 5)), V((DXX, 3, 1.5)))], lens=30)
def wed_photo(a, b): shot(a, b, [(V((DXX, -12, 1.7)), V((DXX, 3, 1.4))), (V((DXX, -12, 1.7)), V((DXX, 3, 1.4)))], lens=35)
def wed_sea(a, b): shot(a, b, [(V((DXX + 8, 20, 4)), V((DXX - 30, -300, -20))), (V((DXX + 6, 18, 4)), V((DXX - 30, -300, -20)))], lens=28)
def wed_through(a, b): shot(a, b, [(V((DXX + 0.5, -4, 1.6)), WH), (V((DXX + 0.8, -3.5, 1.6)), WH)], lens=60, focus=her_w, fstop=2.0, shake=0.4)
def wed_her(a, b): shot(a, b, [(WH + V((-0.9, -1.4, 0)), WH), (WH + V((-0.85, -1.3, 0)), WH)], lens=85, focus=her_w, fstop=1.6)

sky_wide(0, 6.0); roof_wide(6.0, 12.0)
roof_back(12.0, 15.1); roof_two(15.1, 18.9); roof_up(18.9, 22.9, sky_planes[0]); roof_her(22.9, 26.9); roof_him(26.9, 29.5); roof_side(29.5, 33.0); roof_back(33.0, pre['start'])
cab_aisle(pre['start'], 38.4); cab_face(38.4, 40.3); cab_window(40.3, 42.3); cab_face(42.3, 44.2)
for k, (a, b) in enumerate(nd.cut_times(S, 44.2, pre['end'], 1)): [plane_side, down_city, plane_top][k % 3](a, b)
plane_chase(ch1['start'], 54.1); cab_face(54.1, 56.5); plane_front(56.5, 59.5); down_city(59.5, 61.7); plane_top(61.7, 63.5); plane_chase(63.5, ch1['end'])
def drop(d):
    pat = [plane_chase, birds, plane_side, roof_her, plane_top, plane_front, birds, roof_two, plane_chase, cab_face]
    k = 0
    for a, b in nd.cut_times(S, d['start'], d['end'], 2):
        pat[k % len(pat)](a, b); k += 1
drop(DROPS[0])
wed_wide(v2['start'], 101.8); wed_photo(101.8, 105.7); wed_sea(105.7, 109.7); wed_through(109.7, 114.1); wed_her(114.1, v2['end'])
roof_wide(br['start'], 124.0); roof_up(124.0, 126.4, None); roof_her(126.4, 128.4); roof_two(128.4, 130.3); cab_face(130.3, 132.6); plane_front(132.6, 134.0); cab_window(134.0, br['end'])
plane_chase(ch2['start'], 140.3)
for k, (a, b) in enumerate(nd.cut_times(S, 140.3, ch2['end'], 2)): [down_city, plane_side, cab_face, plane_top][k % 4](a, b)
d2 = DROPS[1]
pat2 = [plane_chase, birds, plane_side, plane_top, roof_her, plane_front]
k = 0
for a, b in nd.cut_times(S, d2['start'], 168.5, 2): pat2[k % len(pat2)](a, b); k += 1
cab_face(168.5, 172.0); plane_side(172.0, 176.4); down_city(176.4, 180.3); cab_face(180.3, d2['end'])
plane_front(out['start'], 188.0); shot(188.0, T_END, [(P0 + V((0, -40, 10)), P0 + V((0, 400, 60))), (P0 + V((0, -140, 40)), P0 + V((0, 800, 120)))], lens=35)
sh.build()
sc.view_settings.exposure = -10; sc.view_settings.keyframe_insert('exposure', frame=1)
sc.view_settings.exposure = 0; sc.view_settings.keyframe_insert('exposure', frame=F(1.5))
sc.view_settings.exposure = 0; sc.view_settings.keyframe_insert('exposure', frame=F(T_END - 3))
sc.view_settings.exposure = -10; sc.view_settings.keyframe_insert('exposure', frame=F(T_END))
nd.save(os.path.join(nd.ROOT, 'blender', 'still_think.blend'))
if PREVIEW:
    for t in [float(x) for x in sys.argv[sys.argv.index('--preview') + 1].split(',')]:
        sc.frame_set(F(t)); sc.render.filepath = f'/tmp/st_{t:06.2f}.jpg'; bpy.ops.render.render(write_still=True)
print('BUILD OK', len(sc.timeline_markers), 'cuts')
