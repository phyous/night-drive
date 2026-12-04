"""LAST TIME: anime / Ghibli-style. A house on a hill at dusk. He calls out from the doorway, keys in hand, and walks
down the hill; she doesn't look up. Then: running to the door too late, lanterns filling the valley, the porch light
left burning, headlights crossing her ceiling, and the first light of morning on the porch step."""
import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import bpy, ndlib as nd
from mathutils import Vector

random.seed(7)
S = nd.Song('last-time')
OUT = os.path.join(nd.ROOT, 'renders', 'last-time')
PREVIEW = '--preview' in sys.argv
sc = nd.reset()
nd.setup_render(S, OUT, res=(960, 540) if PREVIEW else (1920, 1080), samples=12 if PREVIEW else 20, look='AgX - Base Contrast')
nd.compositor(bloom=0.6, threshold=1.1, dispersion=0.004, kuwahara=4 if PREVIEW else 7, gain=(1.03, 1.0, 0.98))
F = S.f; T_END = S.duration; BAR = 240 / S.bpm * 2  # half-time feel: count a "bar" as 8 beats
sec = lambda n, k=0: S.sec(n, k)
DROPS = [s for s in S.sections if s['type'] == 'drop']

# ------------------------------------------------------------------ land
def H(x, y):
    h = 5.5 * math.sin(x * 0.021) * math.cos(y * 0.017) + 2.4 * math.sin(x * 0.05 + 1.3) * math.sin(y * 0.043)
    h += 9.0 * math.exp(-((x) ** 2 + (y) ** 2) / 1600)       # the house hill
    h -= 4.0 * math.exp(-((y + 75) ** 2) / 400)               # valley road
    return h
H0 = H(0, 0)
ground_m, ground_col = nd.toon_material('meadow', (0.22, 0.42, 0.14), shadow=(0.45, 0.55, 0.8))
land = nd.terrain('land', 420, 260, H, ground_m)
blade, (blo, bhi) = nd.grass_blade(h=0.9, color_lo=(0.05, 0.16, 0.05), color_hi=(0.5, 0.72, 0.22))
# keep grass off the house footprint and the path
vg = land.vertex_groups.new(name='grass')
for v in land.data.vertices:
    x, y = v.co.x, v.co.y
    w = 1.0
    if abs(x) < 7.5 and -7.5 < y < 6.5: w = 0.0
    if abs(x + 0.2 * math.sin(y * 0.1)) < 1.1 and -80 < y < -3: w = 0.0
    vg.add([v.index], w, 'REPLACE')
grass_mod, wind_node = nd.scatter(land, blade, 6.0 if not PREVIEW else 2.0, scale=(0.6, 1.4), wind=0.45, mask_attr='grass', name='grass')
path_m, _ = nd.toon_material('path', (0.45, 0.36, 0.25))
for i, y in enumerate(range(-4, -82, -2)):
    x = 0.2 * math.sin(y * 0.1)
    p = nd.plane(f'path{i}', (2.0, 2.1), (x, y, H(x, y) + 0.03), path_m)
road_m, _ = nd.toon_material('road', (0.2, 0.2, 0.22))
nd.plane('road', (400, 7), (0, -78, H(0, -78) + 0.05), road_m)
for i, (x, y, s) in enumerate([(14, 8, 1.3), (-16, 12, 1.1), (30, -20, 1.0), (-34, -8, 1.2), (48, 30, 1.4), (-60, 40, 1.3), (70, -40, 1.1), (-80, -30, 1.2), (22, 45, 1.0)]):
    nd.toon_tree(f'tree{i}', (x, y, H(x, y) - 0.3), s)
# painted sky + toon cumulus that change colour with the hour
w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
nt = w.node_tree; N, L = nt.nodes, nt.links
tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs[1].default_value = -0.05; mr.inputs[2].default_value = 0.6; L.new(sep.outputs['Z'], mr.inputs[0])
grad = N.new('ShaderNodeMix'); grad.data_type = 'RGBA'; L.new(mr.outputs[0], grad.inputs['Factor'])
vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 700; L.new(tc.outputs['Generated'], vor.inputs['Vector'])
stl = N.new('ShaderNodeMath'); stl.operation = 'LESS_THAN'; stl.inputs[1].default_value = 0.035; L.new(vor.outputs['Distance'], stl.inputs[0])
stm = N.new('ShaderNodeMath'); stm.operation = 'MULTIPLY'; L.new(stl.outputs[0], stm.inputs[0])
add = N.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs['Factor'].default_value = 1
L.new(grad.outputs[2], add.inputs[6]); L.new(stm.outputs[0], add.inputs[7]); L.new(add.outputs[2], N['Background'].inputs[0])
clouds = []
for i, (x, y, z, s) in enumerate([(-180, 260, 60, 34), (120, 300, 80, 44), (320, 120, 55, 30), (-320, 60, 70, 36), (40, -300, 60, 30), (-150, -260, 70, 34)]):
    parts, col = nd.cumulus(f'cloud{i}', (x, y, z), s, seed=i); clouds.append(col)
sun = nd.light('SUN', (0, 0, 50), 2.0, (1.0, 0.6, 0.4), rot=(80, 0, 200), name='sun')
moon = nd.light('SUN', (0, 0, 50), 0.0, (0.5, 0.6, 1.0), rot=(50, 0, 30), name='moon')
# hour of day keys: t, horizon, zenith, stars, sun energy, moon energy, cloud colour, grass tint
DUSK = ((1.0, 0.55, 0.38), (0.32, 0.3, 0.62), 0.0, 3.0, 0.0, (1.0, 0.75, 0.62), (0.9, 0.95, 0.85))
LATE = ((0.62, 0.3, 0.42), (0.1, 0.1, 0.32), 0.4, 1.2, 0.3, (0.75, 0.5, 0.65), (0.6, 0.62, 0.75))
NIGHT = ((0.08, 0.1, 0.25), (0.01, 0.015, 0.06), 2.0, 0.0, 1.0, (0.25, 0.3, 0.5), (0.3, 0.35, 0.6))
DAWN = ((0.95, 0.72, 0.6), (0.35, 0.45, 0.75), 0.2, 1.6, 0.2, (1.0, 0.85, 0.8), (0.85, 0.85, 0.85))
HOURS = [(0, DUSK), (36, DUSK), (48, LATE), (64, NIGHT), (178, NIGHT), (186, DAWN), (T_END, DAWN)]
for t, (hor, zen, stars, se, me, cc, gt) in HOURS:
    fr = F(t)
    grad.inputs[6].default_value = (*hor, 1); grad.inputs[6].keyframe_insert('default_value', frame=fr)
    grad.inputs[7].default_value = (*zen, 1); grad.inputs[7].keyframe_insert('default_value', frame=fr)
    stm.inputs[1].default_value = stars; stm.inputs[1].keyframe_insert('default_value', frame=fr)
    sun.data.energy = se; sun.data.keyframe_insert('energy', frame=fr)
    moon.data.energy = me; moon.data.keyframe_insert('energy', frame=fr)
    for col in clouds: col.default_value = (*cc, 1); col.keyframe_insert('default_value', frame=fr)
    ground_col.default_value = (0.22 * gt[0], 0.42 * gt[1], 0.14 * gt[2], 1); ground_col.keyframe_insert('default_value', frame=fr)
    bhi.color = (0.5 * gt[0], 0.72 * gt[1], 0.22 * gt[2], 1); bhi.keyframe_insert('color', frame=fr)

# ------------------------------------------------------------------ the house (front door faces -Y, down the hill)
wall_m, _ = nd.toon_material('wall', (0.93, 0.86, 0.72))
roof_m, _ = nd.toon_material('roof', (0.62, 0.22, 0.18))
wood_m, _ = nd.toon_material('wood', (0.45, 0.3, 0.2))
floor_m, _ = nd.toon_material('floorw', (0.55, 0.4, 0.28))
Z = H0 + 0.4
house = []
def hb(name, size, loc, mat): o = nd.box(name, size, (loc[0], loc[1], Z + loc[2]), mat); house.append(o); return o
hb('floor', (8, 6, 0.3), (0, 0, -0.15), floor_m)
hb('ceil', (8, 6, 0.2), (0, 0, 3.1), wall_m)
# front wall with a door (x -0.6..0.6) and a window (x 1.6..3.0, z 1..2)
hb('fw_l', (3.4, 0.2, 3.0), (-2.3, -3, 1.5), wall_m); hb('fw_mid', (1.0, 0.2, 3.0), (1.1, -3, 1.5), wall_m)
hb('fw_r', (1.0, 0.2, 3.0), (3.5, -3, 1.5), wall_m); hb('fw_top', (1.4, 0.2, 1.0), (2.3, -3, 2.5), wall_m); hb('fw_bot', (1.4, 0.2, 1.0), (2.3, -3, 0.5), wall_m)
hb('fw_door_top', (1.2, 0.2, 0.8), (0, -3, 2.6), wall_m)
hb('bw', (8, 0.2, 3.0), (0, 3, 1.5), wall_m)
hb('lw_a', (0.2, 2.2, 3.0), (-4, -1.9, 1.5), wall_m); hb('lw_b', (0.2, 2.2, 3.0), (-4, 1.9, 1.5), wall_m); hb('lw_top', (0.2, 1.6, 1.0), (-4, 0, 2.5), wall_m); hb('lw_bot', (0.2, 1.6, 1.0), (-4, 0, 0.5), wall_m)
hb('rw_a', (0.2, 2.2, 3.0), (4, -1.9, 1.5), wall_m); hb('rw_b', (0.2, 2.2, 3.0), (4, 1.9, 1.5), wall_m); hb('rw_top', (0.2, 1.6, 0.9), (4, 0, 2.55), wall_m); hb('rw_bot', (0.2, 1.6, 1.1), (4, 0, 0.55), wall_m)
tri = bpy.data.curves.new('rooftri', 'CURVE')
import bmesh
me = bpy.data.meshes.new('roof'); bm = bmesh.new()
pts = [(-4.6, -3.6, 0), (4.6, -3.6, 0), (0, -3.6, 2.4), (-4.6, 3.6, 0), (4.6, 3.6, 0), (0, 3.6, 2.4)]
vs = [bm.verts.new(p) for p in pts]
for f in [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)]: bm.faces.new([vs[i] for i in f])
bm.to_mesh(me); bm.free()
roof = bpy.data.objects.new('roof', me); sc.collection.objects.link(roof); roof.location = (0, 0, Z + 3.1); me.materials.append(roof_m); house.append(roof)
hb('chimney', (0.7, 0.7, 2.0), (2.2, 1.0, 4.4), nd.toon_material('brick', (0.55, 0.3, 0.25))[0])
hb('porch', (4, 2.2, 0.3), (0, -4.2, -0.15), wood_m)
hb('step', (1.6, 0.6, 0.25), (0, -5.5, -0.35), wood_m)
for x in (-1.9, 1.9): hb(f'post{x}', (0.15, 0.15, 2.6), (x, -5.2, 1.3), wood_m)
hb('awning', (4.2, 2.4, 0.12), (0, -4.2, 2.65), roof_m)
table = hb('table', (1.4, 0.9, 0.08), (-2.2, 1.0, 0.66), wood_m); hb('tleg', (0.12, 0.12, 0.62), (-2.2, 1.0, 0.31), wood_m)
hb('bed', (1.8, 2.4, 0.5), (2.6, 1.6, 0.25), nd.toon_material('sheets', (0.85, 0.85, 0.95))[0])
hb('pillow', (1.2, 0.5, 0.18), (2.6, 2.6, 0.58), nd.toon_material('pillow', (0.97, 0.97, 1.0))[0])
for o in house: nd.add_outline(o, 0.02)
lamp_in = nd.light('POINT', (-2.2, 1.0, Z + 2.5), 45, (1.0, 0.7, 0.4), size=0.3, name='lamp_in')
for t, e in [(0, 45), (109.8, 45), (110.0, 0), (v2e := 118.0, 0), (118.1, 45)]: lamp_in.data.energy = e; lamp_in.data.keyframe_insert('energy', frame=F(t))
porch_glow = nd.mat_emit('porchglow', (1.0, 0.72, 0.35), 0)
pem = next(n for n in porch_glow.node_tree.nodes if n.type == 'EMISSION')
bulb = nd.box('bulb', (0.25, 0.25, 0.3), (1.3, -3.25, Z + 2.3), porch_glow)
porch = nd.light('POINT', (1.3, -3.6, Z + 2.2), 0, (1.0, 0.7, 0.35), size=0.1, name='porchlight', volume=1.0)
for t, v in [(0, 0), (6.4, 0), (6.5, 1), (6.7, 0.2), (6.8, 1), (T_END, 1)]:
    porch.data.energy = 120 * v; porch.data.keyframe_insert('energy', frame=F(t))
    pem.inputs[1].default_value = 8 * v; pem.inputs[1].keyframe_insert('default_value', frame=F(t))
for fc in nd.fcurves(porch.data.animation_data.action):
    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

# ------------------------------------------------------------------ cast
nd.load_actions()
her = nd.Char('Michelle.glb', 'her'); him = nd.Char('readyplayer.me.glb', 'him')
nd.toonify(her, 0.006); nd.toonify(him, 0.006)
sit = her.pose_action('sit', {'LeftUpLeg': (-85, 0, 0), 'RightUpLeg': (-85, 0, 0), 'LeftLeg': (85, 0, 0), 'RightLeg': (85, 0, 0), 'LeftArm': (60, 0, 10), 'RightArm': (60, 0, -10),
                                'LeftForeArm': (0, 0, 40), 'RightForeArm': (0, 0, -40), 'Spine': (10, 0, 0), 'Neck': (20, 0, 0), 'Head': (22, 0, 0)})
lie = her.pose_action('lie', {'LeftArm': (60, 0, 10), 'RightArm': (60, 0, -10), 'LeftForeArm': (0, 0, 30), 'RightForeArm': (0, 0, -30)})
stepsit = her.pose_action('stepsit', {'LeftUpLeg': (-80, 0, 0), 'RightUpLeg': (-80, 0, 0), 'LeftLeg': (75, 0, 0), 'RightLeg': (75, 0, 0), 'LeftArm': (62, 0, 8), 'RightArm': (62, 0, -8),
                                     'LeftForeArm': (0, 0, 30), 'RightForeArm': (0, 0, -30), 'Spine': (8, 0, 0)})
v1, pre, ch1, v2, br, ch2, out = sec('Verse 1'), sec('Pre-Chorus'), sec('Chorus'), sec('Verse 2'), sec('Bridge'), sec('Chorus', 1), sec('Outro')
PX = lambda y: 0.2 * math.sin(y * 0.1)
nd.schedule(her, S, [
    dict(t0=0, t1=ch1['start'] + 0.2, clip=sit, path=[(0, -2.2, 1.75, Z - 0.3, 0.0)]),
    dict(t0=ch1['start'] + 0.2, t1=ch1['start'] + 3.0, clip='run', path=[(ch1['start'] + 0.2, -2.2, 1.2, Z, 0.0), (ch1['start'] + 1.6, 0, -1.8, Z, 0.0), (ch1['start'] + 3.0, 0, -4.4, Z, 0.0)]),
    dict(t0=ch1['start'] + 3.0, t1=ch1['end'], clip='idle2', path=[(ch1['start'] + 3.0, 0, -4.6, Z, 0.0)]),
    dict(t0=DROPS[0]['start'], t1=DROPS[0]['end'], clip='idle2', path=[(DROPS[0]['start'], 3.0, -9.0, H(3, -9), 0.3)]),
    dict(t0=v2['start'], t1=v2['end'], clip='idle2', path=[(v2['start'], 2.3, -2.2, Z, 0.0)]),
    dict(t0=br['start'], t1=br['end'], clip='idle2', path=[(br['start'], -9.0, -26.0, H(-9, -26), 0.4)]),
    dict(t0=ch2['start'], t1=ch2['end'], clip='run', path=[(ch2['start'], PX(-6), -6, H(0, -6), 0.0), (ch2['end'], PX(-60), -60, H(0, -60), 0.0)]),
    dict(t0=DROPS[1]['start'], t1=DROPS[1]['end'], clip='idle2', path=[(DROPS[1]['start'], 1.5, -66, H(1.5, -66), 0.0)]),
    dict(t0=out['start'], t1=T_END, clip=stepsit, path=[(out['start'], 0, -5.1, Z - 0.75, 0.0)]),
])
nd.schedule(him, S, [
    dict(t0=0, t1=23.9, clip='idle2', path=[(0, 0, -3.3, Z, math.pi)]),
    dict(t0=23.9, t1=v1['end'] + 4, clip='walk', path=[(23.9, 0, -3.8, Z, 0.0), (25.5, PX(-6), -6, H(0, -6), 0.0), (v1['end'] + 4, PX(-40), -40, H(0, -40), 0.0)]),
])
line1 = S.line_at(13.0); him.lipsync(S, line1['start'], line1['end'])
headdown = her.pose_action('headdown', {'Neck': (25, 0, 0), 'Head': (20, 0, 0)})
# lanterns: two releases, each ~220 lanterns lifting off the hills around the house
lan_m = nd.mat_emit('lantern', (1.0, 0.55, 0.18), 18)
lan_src = nd.cyl('lan_src', 0.22, 0.4, (0, 0, -500), lan_m, verts=8)
lights_on = 0
for batch, d in enumerate(DROPS):
    for i in range(240):
        a, r = random.uniform(0, math.tau), random.uniform(4, 90) ** 1.0
        x, y = math.cos(a) * r, math.sin(a) * r - 15
        t0 = d['start'] + random.uniform(-1.0, 16.0); rise = random.uniform(1.6, 3.2); life = 45
        o = lan_src.copy(); o.data = lan_src.data; sc.collection.objects.link(o)
        o.location = (x, y, H(x, y) + 1.2); o.keyframe_insert('location', frame=F(t0))
        o.location = (x + random.uniform(-10, 10), y + random.uniform(-10, 10) - 8, H(x, y) + 1.2 + rise * life); o.keyframe_insert('location', frame=F(t0 + life))
        nd.linear(o) if False else None
        for fc in nd.fcurves(o.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
            n = fc.modifiers.new('NOISE'); n.scale = 60; n.strength = 0.8; n.phase = random.uniform(0, 100)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=F(t0))
        o.hide_render = True; o.keyframe_insert('hide_render', frame=F(t0 + life))
        if i % 14 == 0:
            li = nd.light('POINT', (0, 0, 0), 40, (1.0, 0.55, 0.2), size=0.2, name=f'lanl{batch}{i}', volume=0.3); li.parent = o
lan_src.hide_render = True
# fireflies around the house at night
ff_m = nd.mat_emit('firefly', (0.8, 1.0, 0.35), 30)
for i in range(90):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=4, radius=0.035, location=(random.uniform(-14, 14), random.uniform(-22, 8), 0))
    f_ = bpy.context.active_object; f_.data.materials.append(ff_m); f_.location.z = H(f_.location.x, f_.location.y) + random.uniform(0.4, 2.2)
    f_.keyframe_insert('location', frame=1); f_.keyframe_insert('location', frame=F(T_END))
    for fc in nd.fcurves(f_.animation_data.action):
        n = fc.modifiers.new('NOISE'); n.scale = 40; n.strength = 1.2; n.phase = random.uniform(0, 100)
    f_.hide_render = True; f_.keyframe_insert('hide_render', frame=1)
    f_.hide_render = False; f_.keyframe_insert('hide_render', frame=F(ch1['end']))
# headlights sweeping across the bedroom ceiling (a car on the valley road)
car_l = nd.light('SPOT', (-60, -40, H0 + 2), 0, (1.0, 0.95, 0.85), spot=10, blend=0.3, size=0.05, name='headlight', volume=0.3)
car_l.data.spot_size = math.radians(28)
for t, x, e in [(109.5, -30, 0), (110.1, -20, 90000), (113.2, 25, 90000), (116.0, 45, 0)]:
    car_l.location = (x, -30, H0 + 1.5); car_l.keyframe_insert('location', frame=F(t))
    nd.point_at(car_l, (2.3, -2.2, Z + 1.6)); car_l.keyframe_insert('rotation_quaternion', frame=F(t))
    car_l.data.energy = e; car_l.data.keyframe_insert('energy', frame=F(t))

# ------------------------------------------------------------------ shots
sh = nd.Shots(S)
def cam_keys(i, t0, t1, s, keys, lens=35, focus=None, fstop=2.2, shake=0.0):
    c = nd.camera(f'cam{i}', lens)
    for k, (p, g, *rest) in enumerate(keys):
        t = t0 + (t1 - t0) * k / max(1, len(keys) - 1)
        nd.key_cam(c, F(t), p, g, roll=rest[0] if rest else 0)
    if isinstance(focus, nd.Char): nd.focus_track(c, focus, S, t0, t1, fstop=fstop)
    elif focus: c.data.dof.use_dof = True; c.data.dof.focus_distance = focus; c.data.dof.aperture_fstop = fstop
    if shake: nd.handheld(c, shake)
    return c
def shot(t0, t1, keys, **kw): sh.add(t0, t1, cam_keys, keys=keys, **kw)
HZ = Z
def head_of(ch, t):
    sc.frame_set(F(t)); return ch.rig.matrix_world @ ch.bone('Head').head + Vector((0, 0, 0.1))
# intro
shot(0, 6.2, [((-40, -95, H(-40, -95) + 9), (0, 0, HZ + 3)), ((-32, -80, H(-32, -80) + 8), (0, 0, HZ + 3))], lens=40)
shot(6.2, 12.4, [((6, -18, H(6, -18) + 2.0), (0, -3.5, HZ + 1.8)), ((5, -15, H(5, -15) + 2.0), (0, -3.5, HZ + 1.8))], lens=35)
# verse 1
hh = head_of(him, 13); sh_ = head_of(her, 13)
shot(12.4, 15.8, [((1.8, -6.5, HZ + 1.7), hh), ((1.6, -6.2, HZ + 1.7), hh)], lens=50, focus=him, fstop=2.0, shake=0.3)
shot(15.8, 17.5, [(sh_ + Vector((0.3, -1.5, 0.12)), sh_ - Vector((0, 0, 0.1))), (sh_ + Vector((0.25, -1.4, 0.1)), sh_ - Vector((0, 0, 0.1)))], lens=60, focus=her, fstop=1.8)
shot(17.5, 19.8, [(hh + Vector((0.3, 2.2, 0.0)), hh), (hh + Vector((0.25, 2.0, 0.0)), hh)], lens=60, focus=him, fstop=1.8, shake=0.3)
shot(19.8, 23.9, [((-3.4, 2.7, HZ + 1.5), (0, -3.3, HZ + 1.4)), ((-3.3, 2.6, HZ + 1.5), (0, -3.3, HZ + 1.4))], lens=28, focus=him, fstop=2.8)
shot(23.9, 27.6, [((6, -30, H(6, -30) + 1.5), (0, -8, H(0, -8) + 1.5)), ((5, -28, H(5, -28) + 1.5), (0, -14, H(0, -14) + 1.3))], lens=40, focus=him, fstop=4.0)
shot(27.6, 30.3, [(sh_ + Vector((-0.5, -1.5, 0.12)), sh_ - Vector((0, 0, 0.1))), (sh_ + Vector((-0.45, -1.4, 0.1)), sh_ - Vector((0, 0, 0.1)))], lens=70, focus=her, fstop=1.6)
shot(30.3, 32.7, [((0.6, -6.2, HZ + 2.2), (0, -40, H(0, -40) + 1)), ((0.5, -6.6, HZ + 2.1), (0, -40, H(0, -40) + 1))], lens=45)
shot(32.7, 36.4, [((-12, -9, H(-12, -9) + 1.6), (-4, 0, HZ + 1.5)), ((-11, -8.5, H(-11, -8.5) + 1.6), (-4, 0, HZ + 1.5))], lens=35)
# pre: "I didn't look up" — hold on her, then the wind builds
shot(36.4, 39.6, [(sh_ + Vector((0.3, -1.5, 0.12)), sh_ - Vector((0, 0, 0.1))), (sh_ + Vector((0.25, -1.4, 0.1)), sh_ - Vector((0, 0, 0.1)))], lens=85, focus=her, fstop=1.6)
shot(39.6, 45.0, [(sh_ + Vector((1.9, 0.9, 0.6)), sh_), (sh_ + Vector((1.3, 0.6, 0.4)), sh_)], lens=50, focus=her, fstop=1.8)
for k, (a, b) in enumerate(nd.cut_times(S, 45.0, pre['end'], 1)):
    [lambda a, b: shot(a, b, [((3, -12, H(3, -12) + 0.3), (0, -40, H(0, -40) + 2)), ((3, -11, H(3, -11) + 0.3), (0, -40, H(0, -40) + 2))], lens=24),
     lambda a, b: shot(a, b, [((1.6, -5.8, HZ + 2.0), (1.3, -3.25, HZ + 2.3)), ((1.5, -5.6, HZ + 2.0), (1.3, -3.25, HZ + 2.3))], lens=60),
     lambda a, b: shot(a, b, [((0, -20, H(0, -20) + 6), (0, 20, 30)), ((0, -20, H(0, -20) + 7), (0, 20, 40))], lens=24)][k % 3](a, b)
# chorus: she runs to the door — too late
c0 = ch1['start']
shot(c0, c0 + 3.0, [((-3.2, -1.0, HZ + 1.4), (-2.2, 1.4, HZ + 1.0)), ((-1.0, -2.2, HZ + 1.4), (0, -4.2, HZ + 1.3))], lens=24, shake=1.2)
shot(c0 + 3.0, c0 + 6.4, [((0.3, -3.0, HZ + 1.6), (0, -60, H(0, -60) + 1)), ((0.2, -3.2, HZ + 1.6), (0, -60, H(0, -60) + 1))], lens=35, focus=her, fstop=4.0)
hf = head_of(her, c0 + 8)
shot(c0 + 6.4, c0 + 10.0, [(hf + Vector((0.5, -1.6, 0)), hf), (hf + Vector((0.4, -1.4, 0)), hf)], lens=85, focus=her, fstop=1.6, shake=0.3)
shot(c0 + 10.0, c0 + 13.2, [((2, -7, HZ + 1.5), hf), ((6, -16, HZ + 12), hf)], lens=35)
shot(c0 + 13.2, ch1['end'], [((-30, -40, H(-30, -40) + 10), (0, -4, HZ + 2)), ((-26, -36, H(-26, -36) + 9), (0, -4, HZ + 2))], lens=45)
# drops: lanterns
def drop(d, standing):
    hx = head_of(her, d['start'] + 4)
    pat = [lambda a, b: shot(a, b, [(hx + Vector((0.6, -1.5, -0.1)), hx), (hx + Vector((0.5, -1.4, -0.1)), hx)], lens=70, focus=her, fstop=1.6, shake=0.3),
           lambda a, b: shot(a, b, [(hx + Vector((2, 3, -0.3)), hx + Vector((-10, -30, 25))), (hx + Vector((2, 3, 1.4)), hx + Vector((-10, -30, 35)))], lens=24),
           lambda a, b: shot(a, b, [(hx + Vector((-20, 25, 25)), hx), (hx + Vector((-16, 20, 32)), hx)], lens=35),
           lambda a, b: shot(a, b, [(hx + Vector((0, -6, 2)), hx + Vector((0, 30, 20))), (hx + Vector((0, -6, 8)), hx + Vector((0, 30, 34)))], lens=20),
           lambda a, b: shot(a, b, [(hx + Vector((-1.5, -1.5, -0.7)), hx + Vector((0, 0, 3))), (hx + Vector((-1.3, -1.4, -0.7)), hx + Vector((0, 0, 3)))], lens=18, shake=0.5),
           lambda a, b: shot(a, b, [(Vector((60, -120, 30)), Vector((0, -20, 20))), (Vector((50, -110, 40)), Vector((0, -20, 30)))], lens=35)]
    k = 0
    for a, b in nd.cut_times(S, d['start'], d['end'], 2):
        pat[k % len(pat)](a, b); k += 1
drop(DROPS[0], True)
# verse 2: night
shot(v2['start'], 99.0, [((-30, -45, H(-30, -45) + 4), (0, 0, HZ + 2)), ((-27, -42, H(-27, -42) + 4), (0, 0, HZ + 2))], lens=40)
shot(99.0, 103.6, [((8, -12, H(8, -12) + 1.2), (0, -3, HZ + 1.5)), ((7.5, -11, H(7.5, -11) + 1.2), (0, -3, HZ + 1.5))], lens=35)
shot(103.6, 106.8, [((2.6, -7.0, HZ + 1.8), (1.3, -3.25, HZ + 2.3)), ((2.4, -6.6, HZ + 1.85), (1.3, -3.25, HZ + 2.3))], lens=50, focus=4.0, fstop=1.8)
hw = head_of(her, 108)
shot(106.8, 110.1, [((2.4, -7.5, HZ + 1.6), hw), ((2.35, -7.0, HZ + 1.6), hw)], lens=60, focus=her, fstop=2.0)
shot(110.1, 113.2, [(hw + Vector((0.15, -1.3, 0.0)), hw), (hw + Vector((0.12, -1.2, 0.0)), hw)], lens=70, focus=her, fstop=1.8)
hb_ = head_of(her, 114)
shot(113.2, v2['end'], [(hb_ + Vector((0.4, 1.6, 0.1)), hb_), (hb_ + Vector((0.35, 1.4, 0.1)), hb_)], lens=60, focus=her, fstop=1.8)
# bridge: alone in the field
hbr = head_of(her, br['start'] + 4); print('HBR', [round(x, 2) for x in hbr], 'H', round(H(-9, -26), 2))
shot(br['start'], 123.6, [(hbr + Vector((-25, -30, 8)), hbr), (hbr + Vector((-22, -27, 7)), hbr)], lens=35)
shot(123.6, 127.2, [(hbr + Vector((0.8, 4, 0.2)), hbr + Vector((0, -20, 0))), (hbr + Vector((0.7, 3.5, 0.2)), hbr + Vector((0, -20, 0)))], lens=35, focus=her, fstop=2.0)
shot(127.2, 130.3, [(hbr + Vector((0.4, -1.3, 0)), hbr), (hbr + Vector((0.35, -1.2, 0)), hbr)], lens=85, focus=her, fstop=1.6)
shot(130.3, br['end'], [(hbr + Vector((0, -3, 0)), hbr), (hbr + Vector((0, -30, 25)), hbr)], lens=35)
# chorus 2: she runs down the hill
def run_cam(a, b, side):
    c_keys = []
    for k in range(5):
        t = a + (b - a) * k / 4; hp = head_of(her, t)
        c_keys.append((hp + Vector((side * 2.2, -3.0, 0.2)), hp))
    shot(a, b, c_keys, lens=35, shake=1.0)
cuts = nd.cut_times(S, ch2['start'], ch2['end'], 2)
for k, (a, b) in enumerate(cuts):
    if k % 3 == 2: shot(a, b, [((-20, -70, H(-20, -70) + 3), head_of(her, a)), ((-18, -68, H(-18, -68) + 3), head_of(her, b))], lens=50)
    else: run_cam(a, b, 1 if k % 2 else -1)
drop(DROPS[1], True)
ho = head_of(her, out['start'] + 4)
shot(out['start'], 184.6, [((0.5, -8.5, HZ + 0.8), ho), ((0.4, -8.0, HZ + 0.8), ho)], lens=50, focus=her, fstop=2.0)
shot(184.6, 187.5, [(ho + Vector((0.4, -1.3, 0.05)), ho), (ho + Vector((0.35, -1.2, 0.05)), ho)], lens=85, focus=her, fstop=1.6)
shot(187.5, T_END, [((0, -12, HZ + 1.5), (0, -4, HZ + 1.5)), ((0, -45, H(0, -45) + 18), (0, -4, HZ + 2))], lens=35)
sh.build()
sc.view_settings.exposure = -10; sc.view_settings.keyframe_insert('exposure', frame=1)
sc.view_settings.exposure = 0; sc.view_settings.keyframe_insert('exposure', frame=F(2.0))
sc.view_settings.exposure = 0; sc.view_settings.keyframe_insert('exposure', frame=F(T_END - 3))
sc.view_settings.exposure = -10; sc.view_settings.keyframe_insert('exposure', frame=F(T_END))
nd.save(os.path.join(nd.ROOT, 'blender', 'last_time.blend'))
if PREVIEW:
    for t in [float(x) for x in sys.argv[sys.argv.index('--preview') + 1].split(',')]:
        sc.frame_set(F(t)); sc.render.filepath = f'/tmp/lt_{t:06.2f}.jpg'; bpy.ops.render.render(write_still=True)
print('BUILD OK', len(sc.timeline_markers), 'cuts')
