"""Night Drive IV test: Ninety-Nine Miles 52.5–74.6s (chorus tail → build → drop).
3D world with real scanned assets (Poly Haven); people are real CC0 photo plates composited later (plates.py)."""
import sys, os, math, random, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
import bpy, ndlib as nd
from mathutils import Vector

random.seed(4)
S = nd.Song('ninety-nine-miles')
V4 = os.path.dirname(os.path.abspath(__file__))
PH = os.path.join(nd.ASSETS, 'ph')
OUT = os.path.join(V4, 'render')
PREVIEW = '--preview' in sys.argv
sc = nd.reset()
nd.setup_render(S, OUT, res=(1920, 1080), samples=8 if PREVIEW else 32, look='AgX - Medium High Contrast')
nd.compositor(bloom=0.55, threshold=1.0, size=8, dispersion=0.01, streaks=0.22, streak_count=2, gain=(1.0, 1.0, 1.03))
try: sc.eevee.motion_blur_steps = 4
except Exception as e: print('mb', e)
F = S.f
BAR = [b for b in S.bars if 52 < b < 76]            # 52.478, 53.858, ... 74.548
T0, T1 = BAR[0], BAR[16]
DROP = 71.789
sc.frame_start, sc.frame_end = F(T0), F(T1)

# ------------------------------------------------------------------ speed → car travel (car drives +Y in the right lane)
SPEED = [(T0, 31), (63.5, 32), (70.4, 44), (DROP, 47), (T1, 48)]
def speed(t):
    for (a, va), (b, vb) in zip(SPEED, SPEED[1:]):
        if a <= t <= b: return va + (vb - va) * (t - a) / (b - a)
    return SPEED[-1][1] if t > T1 else SPEED[0][1]
pos, y = {}, 0.0
for fr in range(F(T0) - 30, F(T1) + 30):
    pos[fr] = y; y += speed((fr - 1) / nd.FPS) / nd.FPS
Y = lambda t: pos[F(t)] + (t - (F(t) - 1) / nd.FPS) * speed(t)
LANE = 1.9
TUN0 = Y(DROP) + 2.0                                 # tunnel mouth: the car enters on the drop
TUN_LEN = 900

# ------------------------------------------------------------------ world: HDRI for light, painted night sky for camera rays
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
nt = w.node_tree; N, L = nt.nodes, nt.links
env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(PH, 'hdri', 'night_bridge_2k.hdr'))
hdr_bg = N.new('ShaderNodeBackground'); hdr_bg.inputs['Strength'].default_value = 0.3
htint = N.new('ShaderNodeMix'); htint.data_type = 'RGBA'; htint.blend_type = 'MULTIPLY'; htint.inputs['Factor'].default_value = 1
L.new(env.outputs[0], htint.inputs[6]); htint.inputs[7].default_value = (0.35, 0.75, 1.0, 1); L.new(htint.outputs[2], hdr_bg.inputs[0])
tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
# horizon glow toward the city (+Y) and a sodium haze band
mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -0.05; mr.inputs[2].default_value = 0.45; mr.interpolation_type = 'SMOOTHSTEP'
L.new(sep.outputs['Z'], mr.inputs[0])
grad = N.new('ShaderNodeMix'); grad.data_type = 'RGBA'; L.new(mr.outputs[0], grad.inputs['Factor'])
grad.inputs[6].default_value = (0.010, 0.030, 0.036, 1); grad.inputs[7].default_value = (0.001, 0.004, 0.010, 1)   # teal night
cityd = N.new('ShaderNodeMath'); cityd.operation = 'MAXIMUM'; cityd.inputs[1].default_value = 0; L.new(sep.outputs['Y'], cityd.inputs[0])
cityp = N.new('ShaderNodeMath'); cityp.operation = 'POWER'; cityp.inputs[1].default_value = 3; L.new(cityd.outputs[0], cityp.inputs[0])
lowz = N.new('ShaderNodeMapRange'); lowz.inputs[1].default_value = 0.18; lowz.inputs[2].default_value = 0.0; L.new(sep.outputs['Z'], lowz.inputs[0])
citym = N.new('ShaderNodeMath'); citym.operation = 'MULTIPLY'; L.new(cityp.outputs[0], citym.inputs[0]); L.new(lowz.outputs[0], citym.inputs[1])
cityc = N.new('ShaderNodeMix'); cityc.data_type = 'RGBA'; cityc.blend_type = 'ADD'; L.new(citym.outputs[0], cityc.inputs['Factor'])
L.new(grad.outputs[2], cityc.inputs[6]); cityc.inputs[7].default_value = (0.5, 0.2, 0.08, 1)
vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 700; L.new(tc.outputs['Generated'], vor.inputs['Vector'])
st = N.new('ShaderNodeMath'); st.operation = 'LESS_THAN'; st.inputs[1].default_value = 0.025; L.new(vor.outputs['Distance'], st.inputs[0])
stz = N.new('ShaderNodeMath'); stz.operation = 'MULTIPLY'; L.new(st.outputs[0], stz.inputs[0]); L.new(mr.outputs[0], stz.inputs[1])
sts = N.new('ShaderNodeMath'); sts.operation = 'MULTIPLY'; sts.inputs[1].default_value = 0.6; L.new(stz.outputs[0], sts.inputs[0])
skyadd = N.new('ShaderNodeMix'); skyadd.data_type = 'RGBA'; skyadd.blend_type = 'ADD'; skyadd.inputs['Factor'].default_value = 1
L.new(cityc.outputs[2], skyadd.inputs[6]); L.new(sts.outputs[0], skyadd.inputs[7])
sky_bg = N.new('ShaderNodeBackground'); L.new(skyadd.outputs[2], sky_bg.inputs[0])
lp = N.new('ShaderNodeLightPath'); mix = N.new('ShaderNodeMixShader')
camgl = N.new('ShaderNodeMath'); camgl.operation = 'MAXIMUM'; L.new(lp.outputs['Is Camera Ray'], camgl.inputs[0]); L.new(lp.outputs['Is Glossy Ray'], camgl.inputs[1])
L.new(camgl.outputs[0], mix.inputs[0]); L.new(hdr_bg.outputs[0], mix.inputs[1]); L.new(sky_bg.outputs[0], mix.inputs[2])
L.new(mix.outputs[0], N['World Output'].inputs[0])

# ------------------------------------------------------------------ scanned materials
def tex_mat(name, folder, scale=0.25, rough_mul=1.0, wet=0.0, tint=(1, 1, 1), normal=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; n, l = t.nodes, t.links; b = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale,) * 3
    l.new(tc.outputs['Object'], mp.inputs[0])
    def img(kind, non_color=True):
        p = os.path.join(PH, 'tex', folder, f'{folder}_{kind}.jpg')
        i = n.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(p)
        if non_color: i.image.colorspace_settings.name = 'Non-Color'
        l.new(mp.outputs[0], i.inputs[0]); return i
    dif = img('Diffuse', False); rgh = img('Rough'); nor = img('nor_gl')
    tintn = n.new('ShaderNodeMix'); tintn.data_type = 'RGBA'; tintn.blend_type = 'MULTIPLY'; tintn.inputs['Factor'].default_value = 1
    l.new(dif.outputs[0], tintn.inputs[6]); tintn.inputs[7].default_value = (*tint, 1)
    nm = n.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = normal; l.new(nor.outputs[0], nm.inputs['Color'])
    rm = n.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.inputs[1].default_value = rough_mul; l.new(rgh.outputs[0], rm.inputs[0])
    if wet:
        # puddles: large-scale noise → mirror-smooth, darker, flatter
        wn = n.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 0.16; wn.inputs['Detail'].default_value = 6
        l.new(tc.outputs['Object'], wn.inputs['Vector'])
        wr = n.new('ShaderNodeMapRange'); wr.inputs[1].default_value = 0.3; wr.inputs[2].default_value = 0.75
        l.new(wn.outputs['Fac'], wr.inputs[0])
        rmix = n.new('ShaderNodeMix'); l.new(wr.outputs[0], rmix.inputs['Factor']); l.new(rm.outputs[0], rmix.inputs[2]); rmix.inputs[3].default_value = 0.03
        l.new(rmix.outputs[0], b.inputs['Roughness'])
        cmix = n.new('ShaderNodeMix'); cmix.data_type = 'RGBA'; cmix.blend_type = 'MULTIPLY'; l.new(wr.outputs[0], cmix.inputs['Factor'])
        l.new(tintn.outputs[2], cmix.inputs[6]); cmix.inputs[7].default_value = (1.0, 1.0, 1.0, 1); l.new(cmix.outputs[2], b.inputs['Base Color'])
        nmix = n.new('ShaderNodeMath'); nmix.operation = 'SUBTRACT'; nmix.inputs[0].default_value = normal; l.new(wr.outputs[0], nmix.inputs[1])
        l.new(nmix.outputs[0], nm.inputs['Strength'])
    else:
        l.new(rm.outputs[0], b.inputs['Roughness']); l.new(tintn.outputs[2], b.inputs['Base Color'])
    l.new(nm.outputs[0], b.inputs['Normal'])
    return m

asphalt = tex_mat('asphalt', 'asphalt_02', scale=0.22, rough_mul=0.8, wet=0.6, tint=(0.55, 0.55, 0.58))
concrete = tex_mat('concrete', 'concrete_wall_006', scale=0.3, tint=(0.6, 0.6, 0.62))
field = nd.mat_pbr('field', (0.03, 0.036, 0.03), 0.95)
paint = nd.mat_pbr('paint', (0.75, 0.72, 0.62), 0.35)
sodium = (1.0, 0.52, 0.2)
lampglow = nd.mat_emit('lampglow', sodium, 60)

def applied(o):
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.select_set(False); return o

Y0, Y1 = Y(T0) - 400, TUN0 + TUN_LEN + 200
L_ROAD = Y1 - Y0; YC = (Y0 + Y1) / 2
applied(nd.plane('road', (17, L_ROAD), (0.5, YC, 0), asphalt))
applied(nd.plane('field', (1600, L_ROAD + 2000), (0, YC, -0.05), field))
for x in (-7.6, 8.6): nd.box(f'edge{x}', (0.14, L_ROAD, 0.006), (x, YC, 0.003), paint)
dash = nd.box('dash', (0.14, 3.0, 0.006), (3.6, Y0, 0.003), paint)
a = dash.modifiers.new('a', 'ARRAY'); a.count = int(L_ROAD / 12); a.relative_offset_displace = (0, 4, 0)
dash2 = nd.box('dash2', (0.14, 3.0, 0.006), (-3.1, Y0, 0.003), paint)
a = dash2.modifiers.new('a', 'ARRAY'); a.count = int(L_ROAD / 12); a.relative_offset_displace = (0, 4, 0)

def import_gltf(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]

# median barrier (scanned concrete), one mesh instanced with an array along the whole road
bar_objs = import_gltf(os.path.join(PH, 'models', 'concrete_road_barrier', 'concrete_road_barrier.gltf'))
barrier = next(o for o in bar_objs if o.type == 'MESH')
dims = barrier.dimensions.copy(); print('barrier dims', dims)
long_axis = 0 if dims.x > dims.y else 1
barrier.rotation_euler = (0, 0, math.radians(90) if long_axis == 0 else 0)
barrier.location = (-0.25, Y0, 0)
a = barrier.modifiers.new('a', 'ARRAY'); a.count = int(min(L_ROAD, TUN0 - Y0) / max(dims.x, dims.y))
a.use_relative_offset = True; a.relative_offset_displace = (1, 0, 0) if long_axis == 0 else (0, 1, 0)

# highway lamps: tapered galvanised pole, long outreach arm, cobra head with a sodium lens (modelled; Poly Haven only has Victorian lanterns)
galv = nd.mat_pbr('galv', (0.32, 0.33, 0.34), 0.42, 1.0)
lens_m = nd.mat_emit('lens', sodium, 90)
def build_lamp():
    parts = []
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.16, radius2=0.075, depth=10.5, location=(0, 0, 5.25)); parts.append(bpy.context.active_object)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.06, depth=3.4, location=(-1.6, 0, 10.35), rotation=(0, math.radians(84), 0)); parts.append(bpy.context.active_object)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.05, depth=0.7, location=(-0.1, 0, 10.2), rotation=(0, math.radians(40), 0)); parts.append(bpy.context.active_object)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-3.45, 0, 10.5)); h = bpy.context.active_object; h.scale = (0.95, 0.42, 0.2); parts.append(h)
    for o in parts: o.data.materials.append(galv)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-3.5, 0, 10.39)); ln = bpy.context.active_object; ln.scale = (0.75, 0.32, 0.03); ln.data.materials.append(lens_m); parts.append(ln)
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = bpy.context.active_object; o.name = 'hwlamp'
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return o
lamp = build_lamp()
LAMP_SP = 42.0
lamp_ys = []
yy = Y(T0) - 120
while yy < TUN0 - 45:
    for side, x in ((1, 10.4), (-1, -9.4)):
        o = lamp.copy(); sc.collection.objects.link(o)
        ly = yy + (0 if side > 0 else LAMP_SP / 2)
        o.location = (x, ly, 0); o.rotation_euler = (0, 0, 0 if side > 0 else math.pi)
        head_x = x - side * 3.5
        l = nd.light('SPOT', (head_x, ly, 10.2), 5200, sodium, spot=125, blend=0.8, size=0.3, name=f'lamp{yy:.0f}{side}', volume=1.6)
        l.data.use_shadow = True
        lamp_ys.append((ly, head_x))
    yy += LAMP_SP
lamp.hide_render = True; lamp.hide_viewport = True

# power-line poles far right (scanned wood, preset assembly), silhouettes against the sky glow
pole_objs = import_gltf(os.path.join(PH, 'models', 'modular_electricity_poles', 'modular_electricity_poles.gltf'))
keep = [o for o in pole_objs if o.type == 'MESH' and o.name.startswith('preset_01')]
if not keep: keep = [o for o in pole_objs if o.type == 'MESH' and o.name.startswith('preset_')]
for o in pole_objs:
    if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
for o in keep: o.select_set(True); o.parent = None
bpy.context.view_layer.objects.active = keep[0]; bpy.ops.object.join(); pole_src = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bb = [Vector(c) for c in pole_src.bound_box]; cx = sum(v.x for v in bb) / 8; cy = sum(v.y for v in bb) / 8; z0 = min(v.z for v in bb)
pole_src.data.transform(__import__('mathutils').Matrix.Translation((-cx, -cy, -z0)))
ph_ = pole_src.dimensions.z; print('pole preset height', ph_)
pole_src.scale = [11.0 / ph_] * 3; pole_src.rotation_euler = (0, 0, math.radians(90))
for i, py in enumerate(range(int(Y(T0) - 200), int(TUN0), 55)):
    p = pole_src.copy(); sc.collection.objects.link(p); p.location = (34, py, 0)
pole_src.hide_render = True; pole_src.hide_viewport = True

# ------------------------------------------------------------------ towns: clusters of tiny warm lights on the dark plain
def light_cloud(name, centers, per, spread, size=0.35, color=(1.0, 0.62, 0.3), strength=25, zmax=6):
    me = bpy.data.meshes.new(name); verts = []
    for cx, cy, n in centers:
        for _ in range(int(n)):
            r = random.random() ** 0.6 * spread; th = random.random() * 6.283
            verts.append((cx + r * math.cos(th), cy + r * math.sin(th), random.random() * zmax))
    me.from_pydata(verts, [], []); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=size); dot = bpy.context.active_object; dot.name = name + '_dot'
    dot.data.materials.append(nd.mat_emit(name + '_m', color, strength)); dot.parent = ob
    ob.instance_type = 'VERTS'; return ob
yb = Y(T0)
light_cloud('town_behind', [(-60, yb - 900, 500), (80, yb - 1300, 350), (-250, yb - 1600, 200)], 1, 260)
light_cloud('farms', [(random.uniform(-700, 700), yb + random.uniform(-1500, 2500), random.randint(3, 12)) for _ in range(70)], 1, 25, strength=18)
light_cloud('city_ahead', [(0, TUN0 + 3200, 3500), (-600, TUN0 + 3600, 1500), (700, TUN0 + 3400, 1500)], 1, 900, size=1.2, strength=30, zmax=120)
light_cloud('towers_red', [(random.uniform(-900, 900), TUN0 + random.uniform(2600, 3800), 1) for _ in range(40)], 1, 0, size=1.4, color=(1, 0.05, 0.03), strength=40, zmax=180)

light_cloud('towns_cyan', [(random.uniform(-900, 900), yb + random.uniform(-600, 2600), random.randint(20, 80)) for _ in range(14)], 1, 45, size=0.45, color=(0.55, 0.9, 1.0), strength=30)
hillm = nd.mat_pbr('hills', (0.006, 0.008, 0.008), 0.9)
for i in range(26):
    ang = random.uniform(-1, 1) * math.pi; r = random.uniform(1500, 2600)
    hx, hy = math.sin(ang) * r, yb + 400 + math.cos(ang) * r
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(hx, hy, -10))
    h = bpy.context.active_object; h.name = f'hill{i}'; h.scale = (random.uniform(300, 700), random.uniform(300, 700), random.uniform(50, 130)); h.data.materials.append(hillm)
# ------------------------------------------------------------------ fog volume along the road (lamp cones)
fogm = bpy.data.materials.new('fog'); fogm.use_nodes = True; fnt = fogm.node_tree; fnt.nodes.remove(fnt.nodes['Principled BSDF'])
fv = fnt.nodes.new('ShaderNodeVolumePrincipled'); fv.inputs['Density'].default_value = 0.0032; fv.inputs['Anisotropy'].default_value = 0.55
fnt.links.new(fv.outputs[0], fnt.nodes['Material Output'].inputs['Volume'])
nd.box('fogbox', (1600, L_ROAD, 60), (0, YC, 29.9), fogm)

# ------------------------------------------------------------------ tunnel (drop): rows of sodium strips spaced to the beat
BEAT = 60 / S.bpm
tun_mat = concrete
TW, TH = 17.5, 7.0
for nm_, sz, lc in (('t_roof', (TW + 1, TUN_LEN, 0.4), (0.5, TUN0 + TUN_LEN / 2, TH + 0.2)),
                    ('t_wl', (0.4, TUN_LEN, TH), (-8.6, TUN0 + TUN_LEN / 2, TH / 2)),
                    ('t_wr', (0.4, TUN_LEN, TH), (9.6, TUN0 + TUN_LEN / 2, TH / 2))):
    applied(nd.box(nm_, sz, lc, tun_mat))
wall = nd.box('t_face', (700, 2.0, 38), (0.5, TUN0 - 1.0, 19), tun_mat)
hole = nd.box('t_hole', (TW, 6, TH), (0.5, TUN0 - 1.0, TH / 2), None)
bm = wall.modifiers.new('bore', 'BOOLEAN'); bm.object = hole; bm.operation = 'DIFFERENCE'; hole.hide_render = True; hole.hide_viewport = True
hill = nd.box('t_hill', (700, TUN_LEN, 36), (0.5, TUN0 + TUN_LEN / 2, TH + 18.2), nd.mat_pbr('hill', (0.01, 0.012, 0.01), 0.95))
lip = applied(nd.box('t_lip', (TW + 2.4, 1.2, 1.4), (0.5, TUN0 - 2.3, TH + 0.7), concrete))
for sx_ in (-1, 1): applied(nd.box(f't_jamb{sx_}', (1.2, 1.2, TH + 1.4), (0.5 + sx_ * (TW / 2 + 0.6), TUN0 - 2.3, (TH + 1.4) / 2), concrete))
signm = nd.mat_pbr('sign', (0.0, 0.16, 0.07), 0.35, emit=(0.0, 0.3, 0.12), emit_strength=0.6)
sign = nd.box('sign', (7.5, 0.15, 2.4), (3.4, TUN0 - 3.2, TH + 3.2), signm)
cu = bpy.data.curves.new('signtxt', 'FONT'); cu.body = 'EXIT 99\nCITY  ↑'; cu.size = 0.78; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
st_ = bpy.data.objects.new('signtxt', cu); sc.collection.objects.link(st_); st_.location = (3.4, TUN0 - 3.3, TH + 3.2); st_.rotation_euler = (math.radians(90), 0, 0)
cu.materials.append(nd.mat_emit('signw', (0.95, 0.97, 1.0), 5))
nd.light('SPOT', (3.4, TUN0 - 7, TH + 0.8), 900, (0.8, 0.9, 1.0), rot=(-60, 0, 0), spot=60, name='signlight').data.use_shadow = False
strip_m = nd.mat_emit('strip', (0.62, 0.95, 1.0), 40)             # drop flips the palette: sodium outside, cold fluorescent inside
STRIP_SP = 47 * BEAT / 2                                       # two lamp passes per beat at drop speed
strip = nd.box('strip', (0.35, 1.6, 0.1), (5.8, TUN0 + 3, TH - 0.1), strip_m)
a = strip.modifiers.new('a', 'ARRAY'); a.use_relative_offset = False; a.use_constant_offset = True
a.constant_offset_displace = (0, STRIP_SP, 0); a.count = int(TUN_LEN / STRIP_SP)
strip2 = strip.copy(); strip2.data = strip.data; sc.collection.objects.link(strip2); strip2.location.x = -4.8
for i in range(0, 40):
    l = nd.light('AREA', (0.5, TUN0 + 4 + i * STRIP_SP * 2, TH - 0.3), 900, (0.62, 0.95, 1.0), rot=(0, 0, 0), size=3, name=f'tl{i}')
    l.data.use_shadow = False

# ------------------------------------------------------------------ the car
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(nd.ASSETS, 'ferrari.glb'))
carobjs = [o for o in bpy.data.objects if o not in before]
for o in list(carobjs):
    if o.type in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o, do_unlink=True); carobjs.remove(o)
car = next(o for o in carobjs if o.parent is None); car.name = 'car'
mats = sorted({s.material.name for o in carobjs for s in getattr(o, 'material_slots', []) if s.material})
print('car mats', mats)
for o in carobjs:
    for s in getattr(o, 'material_slots', []):
        m = s.material
        if not m or not m.use_nodes: continue
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b: continue
        if m.name.lower().startswith('body') or 'paint' in m.name.lower():         # graphite paint w/ clearcoat
            for ln in list(b.inputs['Base Color'].links): m.node_tree.links.remove(ln)
            b.inputs['Base Color'].default_value = (0.018, 0.019, 0.022, 1); b.inputs['Metallic'].default_value = 0.6
            b.inputs['Roughness'].default_value = 0.28; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.02
        if 'glass' in m.name.lower():
            b.inputs['Alpha'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.02
            for ln in list(b.inputs['Base Color'].links): m.node_tree.links.remove(ln)
            b.inputs['Base Color'].default_value = (0.004, 0.005, 0.006, 1)
            for ln in list(b.inputs['Alpha'].links): m.node_tree.links.remove(ln)
            m.surface_render_method = 'BLENDED' if hasattr(m, 'surface_render_method') else None
for x in (-0.6, 0.6):
    l = nd.light('SPOT', (0, 0, 0), 1600, (1.0, 0.93, 0.82), spot=50, blend=0.4, size=0.05, name=f'head{x}', volume=0.6); l.parent = car
    l.location = (x, 2.1, 0.62); l.rotation_euler = (math.radians(-86), 0, 0)
for x in (-0.55, 0.55):
    l = nd.light('POINT', (0, 0, 0), 30, (1, 0.02, 0.02), size=0.1, name=f'tail{x}', volume=0.2); l.parent = car; l.location = (x, -2.3, 0.8)
car.rotation_euler = (car.rotation_euler.x, car.rotation_euler.y, 0)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=(0, -0.3, 0.8))
canopy = bpy.context.active_object; canopy.name = 'canopy'; canopy.scale = (0.74, 1.3, 0.42); canopy.parent = car
cm = bpy.data.materials.new('canopy'); cm.use_nodes = True; cb_ = cm.node_tree.nodes['Principled BSDF']
cb_.inputs['Base Color'].default_value = (0.006, 0.008, 0.01, 1); cb_.inputs['Roughness'].default_value = 0.06; cb_.inputs['Coat Weight'].default_value = 1.0; cb_.inputs['Metallic'].default_value = 0.0; cb_.inputs['Specular IOR Level'].default_value = 1.0
canopy.data.materials.append(cm); bpy.ops.object.shade_smooth(); carobjs.append(canopy)
for o in carobjs:
    for sl in getattr(o, 'material_slots', []):
        m = sl.material
        if m and m.use_nodes and m.name.split('.')[0] in ('Interior_light', 'Interior_dark', 'Leather', 'Carpet', 'Leather_red'):
            ib = m.node_tree.nodes.get('Principled BSDF')
            if ib:
                for ln in list(ib.inputs['Base Color'].links): m.node_tree.links.remove(ln)
                ib.inputs['Base Color'].default_value = (0.012, 0.012, 0.014, 1)
kick_l = nd.light('AREA', (0, 0, 0), 110, (0.45, 0.85, 1.0), size=3.0, name='car_kicker'); kick_l.parent = car
kick_l.location = (3.2, -3.5, 3.2); nd.point_at(kick_l, (0.6, 0.3, 0.7)); kick_l.data.use_shadow = False; kick_l.data.specular_factor = 0.0
kick_2 = nd.light('AREA', (0, 0, 0), 90, (0.45, 0.85, 1.0), size=3.0, name='car_kicker2'); kick_2.parent = car
kick_2.location = (-3.2, -3.0, 3.0); nd.point_at(kick_2, (-0.6, 0.3, 0.7)); kick_2.data.use_shadow = False; kick_2.data.specular_factor = 0.0
for o in carobjs:
    for sl in getattr(o, 'material_slots', []):
        if sl.material and sl.material.name.startswith('Tires') and sl.material.use_nodes:
            tb = sl.material.node_tree.nodes.get('Principled BSDF')
            if tb:
                for ln in list(tb.inputs['Base Color'].links): sl.material.node_tree.links.remove(ln)
                tb.inputs['Base Color'].default_value = (0.02, 0.02, 0.022, 1); tb.inputs['Roughness'].default_value = 0.7
car.animation_data_clear()
for fr in range(F(T0) - 4, F(T1) + 5):
    car.location = (LANE, pos[fr], 0); car.keyframe_insert('location', frame=fr)
for fc in nd.fcurves(car.animation_data.action):
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
wheels = [o for o in carobjs if o.name.startswith('wheel_')]
for wobj in wheels:
    for ch in [wobj] + list(wobj.children_recursive):
        for sl in getattr(ch, 'material_slots', []):
            m = sl.material
            if m and m.use_nodes and not m.name.startswith('Tires') and not m.name.startswith('gr_'):
                m2 = m.copy(); m2.name = 'gr_' + m.name; sl.material = m2
                bb_ = m2.node_tree.nodes.get('Principled BSDF')
                if bb_:
                    for ln in list(bb_.inputs['Base Color'].links): m2.node_tree.links.remove(ln)
                    bb_.inputs['Base Color'].default_value = (0.035, 0.037, 0.04, 1); bb_.inputs['Roughness'].default_value = 0.35
for wobj in wheels:
    wobj.rotation_mode = 'XYZ'
    for fr in (F(T0) - 4, F(T1) + 4):
        wobj.rotation_euler.x = -pos[fr] / 0.34; wobj.keyframe_insert('rotation_euler', index=0, frame=fr)
    for fc in nd.fcurves(wobj.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ------------------------------------------------------------------ oncoming traffic (headlight pairs in the far lanes)
def oncoming(name, t_pass, x=-4.5, spd=30):
    """A pair of headlights that passes our car at t_pass."""
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    for dx in (-0.65, 0.65):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(dx, 0, 0.7)); s_ = bpy.context.active_object; s_.parent = root
        s_.data.materials.append(nd.mat_emit(f'{name}hm', (1, 0.95, 0.85), 400))
        l = nd.light('SPOT', (dx, 0, 0.7), 1400, (1, 0.95, 0.85), spot=55, blend=0.5, size=0.05, name=f'{name}l{dx}', volume=1.0)
        l.parent = root; l.rotation_euler = (math.radians(-86), 0, math.radians(180))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.3, 0.65)); body = bpy.context.active_object; body.scale = (1.8, 4.4, 1.1); body.parent = root
    body.data.materials.append(nd.mat_pbr(f'{name}b', (0.01, 0.01, 0.012), 0.3, 0.5)); body.hide_render = True
    for t in (T0 - 1, T1 + 1):
        root.location = (x, Y(t_pass) - (t - t_pass) * spd + 1.0, 0); root.keyframe_insert('location', frame=F(t))
    for fc in nd.fcurves(root.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    return root
ONCOMING = [57.3, 59.2, 62.0, 65.3, 68.2, 69.6]
for i, t in enumerate(ONCOMING): oncoming(f'onc{i}', t, x=random.choice((-2.4, -5.6)))

# ------------------------------------------------------------------ shots
BL = BAR[1] - BAR[0]
def at(i): return BAR[0] + i * BL                    # fractional bar index → time
def anamorphic(c):
    c.data.dof.aperture_ratio = 2.0; c.data.dof.aperture_blades = 0
def kicks(obj, t0, t1, amt):
    """Jolt on every kick in [t0, t1): drop 4 cm + tiny pitch, recover over 3 frames."""
    obj.rotation_mode = 'XYZ'
    for bt in S.beats_in(t0, t1):
        f0 = F(bt)
        for df, k in ((-1, 0), (0, 1), (1, 0.55), (3, 0)):
            obj.location = (0, 0, -0.04 * amt * k); obj.keyframe_insert('location', frame=f0 + df)
            obj.rotation_euler = (math.radians(0.6 * amt * k), 0, 0); obj.keyframe_insert('rotation_euler', frame=f0 + df)

def cam_on_car(name, local, look_local, lens, t0, t1, drift=(0, 0, 0), fstop=2.8, focus=None, shake=0.4, kick=0.0, roll=0.0):
    c = nd.camera(name, lens=lens, dof=focus if focus is not None else None, fstop=fstop)
    rig = bpy.data.objects.new(name + '_rig', None); sc.collection.objects.link(rig); rig.parent = car; c.parent = rig
    for t, k in ((t0, 0), (t1, 1)):
        nd.key_cam(c, F(t), Vector(local) + Vector(drift) * k, Vector(look_local) + Vector(drift) * k * 0.3, roll=roll)
    nd.linear(c); nd.handheld(c, shake, 1.2)
    if kick: kicks(rig, t0, t1, kick)
    anamorphic(c); return c

def cam_world(name, fn, lens, t0, t1, fstop=4, focus=None, n=6, shake=0.2, roll=0.0):
    """fn(t) → (pos, target) in world space; keyed n times through the shot."""
    c = nd.camera(name, lens=lens, dof=focus, fstop=fstop)
    for k in range(n):
        t = t0 + (t1 - t0) * k / (n - 1); p, tg = fn(t); nd.key_cam(c, F(t), p, tg, roll=roll)
    nd.linear(c); nd.handheld(c, shake, 1.0); anamorphic(c); return c

SH = []
def shot(i0, i1, cam, kind='3d', plate=None):
    t0, t1 = at(i0), at(i1); nd.cut(S, t0, cam); SH.append(dict(t0=t0, t1=t1, f0=F(t0), f1=F(t1) - 1, cam=cam.name, kind=kind, plate=plate))

car_at = lambda t, dx=0, dy=0, dz=0: Vector((LANE + dx, Y(t) + dy, dz))
POV = dict(ots2=((-0.36, -0.55, 1.12), (0.0, 40, 0.95), 30), hand=((-0.36, -0.2, 1.1), (-0.36, 60, 1.0), 30), back=((-0.2, -0.9, 1.2), (-0.8, 50, 0.9), 35))
def plate_shot(i0, i1, name, shake=0.6):
    pos_, look, lens = POV[name]
    c = cam_on_car(f'c_pov_{name}_{i0}', pos_, look, lens, at(i0), at(i1), shake=shake); shot(i0, i1, c, 'plate', name)

# chorus tail — "And I'm not slowing down / Ninety-nine miles / From a small, small town"
c = cam_world('c1_aerial', lambda t: (car_at(t, -14 + (t - at(0)) * 1.2, -40 + (t - at(0)) * 4.5, 30 - (t - at(0)) * 2.2), car_at(t, 0, 22, 0)), 28, at(0), at(2)); shot(0, 2, c)
plate_shot(2, 4, 'ots2', 0.5)
c = cam_on_car('c3_low34', (-1.9, 5.2, 0.32), (0.1, 0.4, 0.55), 24, at(4), at(6), drift=(0.2, -0.9, 0.02), fstop=2.2, shake=0.35); shot(4, 6, c)
c = cam_world('c4_top', lambda t: (car_at(t, 0.2, 1.0, 13), car_at(t, 0, 1.0, 0)), 35, at(6), at(8), shake=0.12, roll=35); shot(6, 8, c)
# build — shots get shorter, closer, lower
plate_shot(8, 10, 'hand', 0.6)
c = cam_on_car('c6_side', (7.2, 0.9, 0.85), (0, 0.1, 0.55), 38, at(10), at(11), drift=(0, -0.6, 0), fstop=1.8, shake=0.3); shot(10, 11, c)
plate_shot(11, 12, 'back', 0.8)
c = cam_on_car('c8_wheel', (1.75, 2.6, 0.3), (0.9, 1.3, 0.33), 45, at(12), at(12.5), fstop=2.0, shake=0.7); shot(12, 12.5, c)
plate_shot(12.5, 13, 'hand', 1.0)
c = cam_on_car('c9_mouth', (-0.75, -7.4, 0.95), (0.3, 40, 3.9), 28, at(13), at(14), drift=(0, 2.8, 0), fstop=5.6, shake=0.6); shot(13, 14, c)
# DROP — most extreme angles of the sequence, camera kicks on every beat
c = cam_on_car('c10_bumper', (-1.3, 0.55, 0.3), (-1.1, 30, 0.7), 14, at(14), at(15), fstop=4, shake=1.0, kick=1.0); shot(14, 15, c)
c = cam_on_car('c11_over', (0.0, -3.6, 1.7), (0.0, 12, 3.4), 16, at(15), at(16), drift=(0, 0.4, 0), fstop=5.6, shake=1.0, kick=0.8); shot(15, 16, c)
sc.camera = bpy.data.objects['c1_aerial']
moon = nd.light('SUN', (0, 0, 50), 0.4, (0.4, 0.72, 1.0), rot=(55, 0, 150), name='moon'); moon.data.angle = math.radians(1)
car_meshes = [o for o in carobjs if o.type == 'MESH']
for o in car_meshes:
    o.hide_render = False; o.keyframe_insert('hide_render', frame=sc.frame_start - 5)
    for s_ in SH:
        if s_['kind'] == 'plate':
            o.hide_render = True; o.keyframe_insert('hide_render', frame=s_['f0'])
            o.hide_render = False; o.keyframe_insert('hide_render', frame=s_['f1'] + 1)

# hide the car from the plate POV cameras (the photo supplies the interior)
for o in carobjs: o.hide_render = False
json.dump(dict(shots=SH, lamp_sp=LAMP_SP, lamps=[l[0] for l in lamp_ys], pos={str(k): v for k, v in pos.items()}, beat=BEAT, drop=DROP,
               oncoming=ONCOMING, tun0=TUN0, strip_sp=STRIP_SP), open(os.path.join(V4, 'timing.json'), 'w'))
nd.save(os.path.join(V4, 'nn_test.blend'))
print('SHOTS', [(s['cam'], s['f0'], s['f1']) for s in SH])
