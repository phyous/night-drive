"""LOUDER THAN THE MUSIC (Spider-Verse comic style: toon + ink, on twos, halftone print pass in post): a festival night. He leans in and says something the bass swallows; hours later,
on a quiet curb at 3:30am, he whispers it — and it's louder than the music."""
import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import bpy, ndlib as nd
from mathutils import Vector

random.seed(128)
S = nd.Song('louder-than-the-music')
OUT = os.path.join(nd.ROOT, 'renders', 'louder-than-the-music')
PREVIEW = '--preview' in sys.argv
sc = nd.reset()
nd.setup_render(S, OUT, res=(960, 540) if PREVIEW else (1920, 1080), samples=12 if PREVIEW else 24)
nd.compositor(bloom=0.8, threshold=1.0, dispersion=0.012, streaks=0.2, gain=(1.05, 1.0, 1.07))
F = S.f; T_END = S.duration; BAR = 240 / S.bpm
sec = lambda n, k=0: S.sec(n, k)
DROPS = [s for s in S.sections if s['type'] == 'drop']
def in_drop(t): return any(d['start'] <= t < d['end'] for d in DROPS)
def sect(t): return next((s for s in S.sections if s['start'] <= t < s['end']), S.sections[-1])

# ------------------------------------------------------------------ sky (night → first light in the outro)
w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
nt = w.node_tree; N, L = nt.nodes, nt.links
tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs[1].default_value = -0.05; mr.inputs[2].default_value = 0.6; L.new(sep.outputs['Z'], mr.inputs[0])
grad = N.new('ShaderNodeMix'); grad.data_type = 'RGBA'; L.new(mr.outputs[0], grad.inputs['Factor'])
vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 800; L.new(tc.outputs['Generated'], vor.inputs['Vector'])
st_ = N.new('ShaderNodeMath'); st_.operation = 'LESS_THAN'; st_.inputs[1].default_value = 0.03; L.new(vor.outputs['Distance'], st_.inputs[0])
stm = N.new('ShaderNodeMath'); stm.operation = 'MULTIPLY'; L.new(st_.outputs[0], stm.inputs[0])
add = N.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs['Factor'].default_value = 1
L.new(grad.outputs[2], add.inputs[6]); L.new(stm.outputs[0], add.inputs[7]); L.new(add.outputs[2], N['Background'].inputs[0])
for t, hor, zen, stars in [(0, (0.03, 0.015, 0.05), (0.002, 0.003, 0.012), 1.5), (184, (0.03, 0.015, 0.05), (0.002, 0.003, 0.012), 1.5),
                           (T_END, (0.35, 0.2, 0.35), (0.04, 0.06, 0.18), 0.2)]:
    grad.inputs[6].default_value = (*hor, 1); grad.inputs[6].keyframe_insert('default_value', frame=F(t))
    grad.inputs[7].default_value = (*zen, 1); grad.inputs[7].keyframe_insert('default_value', frame=F(t))
    stm.inputs[1].default_value = stars; stm.inputs[1].keyframe_insert('default_value', frame=F(t))

def fogbox(name, loc, size, density, color=(1, 1, 1), aniso=0.55):
    m = bpy.data.materials.new(name); m.use_nodes = True; t_ = m.node_tree; t_.nodes.remove(t_.nodes['Principled BSDF'])
    v = t_.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Density'].default_value = density; v.inputs['Anisotropy'].default_value = aniso; v.inputs['Color'].default_value = (*color, 1)
    t_.links.new(v.outputs[0], t_.nodes['Material Output'].inputs['Volume'])
    b = nd.box(name, size, loc, m); b.display_type = 'WIRE'; return b

def text(name, body, loc, size, mat, rot=(90, 0, 180), extrude=0.0):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = [math.radians(r) for r in rot]
    ob.data.materials.append(mat); return ob

# ------------------------------------------------------------------ SET F: festival (crowd faces +Y toward the stage)
black = nd.mat_pbr('black', (0.012, 0.012, 0.014), 0.5)
steel = nd.mat_pbr('steel', (0.06, 0.06, 0.065), 0.35, 0.9)
ground = nd.mat_pbr('ground', (0.03, 0.03, 0.028), 0.6)
nd.plane('field', (400, 400), (0, 20, 0), ground)
fogbox('haze', (0, 35, 16), (110, 100, 34), 0.018)
nd.box('deck', (54, 16, 2.6), (0, 68, 1.3), black)
nd.box('deckedge', (54, 0.12, 0.12), (0, 60.02, 2.6), nd.mat_emit('edgem', (1, 1, 1), 6))
for x in (-26, 26):
    nd.box(f'tower{x}', (2, 2, 24), (x, 62, 12), steel)
nd.box('roof', (56, 16, 1.4), (0, 68, 24.5), steel)
for x in range(-24, 25, 6): nd.box(f'trussbar{x}', (0.3, 16, 0.3), (x, 68, 23.6), steel)
# LED walls: scrolling pattern + the hook word
led = bpy.data.materials.new('led'); led.use_nodes = True
lt = led.node_tree; lt.nodes.clear()
ltc = lt.nodes.new('ShaderNodeTexCoord'); lmp = lt.nodes.new('ShaderNodeMapping'); lt.links.new(ltc.outputs['Generated'], lmp.inputs[0])
lwave = lt.nodes.new('ShaderNodeTexWave'); lwave.wave_profile = 'SAW'; lwave.inputs['Scale'].default_value = 2.5; lwave.inputs['Distortion'].default_value = 3
lt.links.new(lmp.outputs[0], lwave.inputs[0])
lramp = lt.nodes.new('ShaderNodeValToRGB'); lt.links.new(lwave.outputs['Fac'], lramp.inputs[0])
lramp.color_ramp.elements[0].color = (0.01, 0.0, 0.03, 1); lramp.color_ramp.elements[1].color = (1.0, 0.1, 0.55, 1)
lem = lt.nodes.new('ShaderNodeEmission'); lt.links.new(lramp.outputs[0], lem.inputs[0]); lem.inputs[1].default_value = 2.2
lo = lt.nodes.new('ShaderNodeOutputMaterial'); lt.links.new(lem.outputs[0], lo.inputs[0])
nd.box('ledmain', (32, 0.3, 14), (0, 75.5, 10), led)
for x in (-21, 21): nd.box(f'ledside{x}', (7, 0.3, 16), (x, 72, 11), led)
for fr in range(1, F(T_END) + 1, 12):
    lmp.inputs['Location'].default_value = (fr / 150, 0, fr / 400); lmp.inputs['Location'].keyframe_insert('default_value', frame=fr)
LEDC = [(1.0, 0.1, 0.55), (0.1, 0.5, 1.0), (1.0, 0.45, 0.05), (0.55, 0.1, 1.0), (0.1, 1.0, 0.7)]
for i, s_ in enumerate(S.sections):
    el = lramp.color_ramp.elements[1]; el.color = (*LEDC[i % len(LEDC)], 1); el.keyframe_insert('color', frame=F(s_['start']))
word = text('ledword', 'LOUDER', (0, 75.2, 10), 9, nd.mat_emit('wordm', (1, 1, 1), 18), rot=(90, 0, 0), extrude=0.05)
for s_ in S.sections:
    on = s_['type'] in ('chorus', 'drop')
    word.hide_render = not on; word.keyframe_insert('hide_render', frame=F(s_['start']))
# speaker stacks that pump on every kick
spk_m = nd.mat_pbr('spk', (0.02, 0.02, 0.02), 0.7)
cone_m = nd.mat_pbr('cone', (0.05, 0.05, 0.05), 0.3)
cones = []
for x in (-30, 30):
    for z in (1.5, 4.5, 7.5):
        nd.box(f'spk{x}{z}', (4, 2.4, 2.8), (x, 60, z), spk_m)
        c = nd.cyl(f'cone{x}{z}', 0.9, 0.2, (x, 58.75, z), cone_m, rot=(90, 0, 0)); cones.append(c)
for b in S.beats:
    for c in cones:
        c.scale = (1, 1, 1); c.keyframe_insert('scale', frame=F(b))
        c.scale = (1.06, 1.06, 2.2); c.keyframe_insert('scale', frame=F(b) + 1)
        c.scale = (1, 1, 1); c.keyframe_insert('scale', frame=F(b) + 4)

# moving heads, lasers, pyro, strobes
movers = [nd.light('SPOT', (x, 64, 23), 0, (1, 1, 1), spot=10, blend=0.35, size=0.05, name=f'mv{x}', volume=2.0) for x in range(-24, 25, 4)]
lasm = nd.mat_emit('laser', (0.1, 1.0, 0.3), 80); las_em = next(n for n in lasm.node_tree.nodes if n.type == 'EMISSION')
lasers = []
for i in range(12):
    c = nd.cyl(f'laser{i}', 0.02, 140, (0, 0, 0), lasm, verts=6); c.data.transform(__import__('mathutils').Matrix.Translation((0, 0, 70)))
    c.location = ((i - 5.5) * 3.5, 60.3, 3.0); lasers.append(c)
flame_m = nd.mat_emit('flame', (1.0, 0.45, 0.08), 60)
flames = []
for x in (-20, -12, -4, 4, 12, 20):
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.9, depth=6, location=(x, 60.6, 5.6))
    f_ = bpy.context.active_object; f_.name = f'flame{x}'; f_.data.materials.append(flame_m)
    li = nd.light('POINT', (x, 58, 6), 0, (1.0, 0.5, 0.15), size=1.5, name=f'flamel{x}', volume=0.5)
    flames.append((f_, li))
key_perf = nd.light('SPOT', (0, 50, 14), 5000, (1, 0.9, 0.95), spot=12, blend=0.4, size=0.2, name='perfspot', volume=1.2); nd.point_at(key_perf, (0, 66, 4))
washes = [nd.light('AREA', (x, y, 18), 0, (1, 1, 1), rot=(0, 0, 0), size=14, name=f'wash{x}{y}', volume=0.4) for x in (-12, 12) for y in (14, 34)]
ckey = nd.light('SPOT', (1.5, 26, 5.5), 1800, (1.0, 0.7, 0.8), spot=22, blend=0.9, size=0.5, name='couplekey', volume=0.15); nd.point_at(ckey, (-2.3, 15.7, 1.5))
crim = nd.light('SPOT', (-4.5, 9.5, 4.5), 2500, (0.3, 0.8, 1.0), spot=25, blend=0.9, size=0.4, name='couplerim', volume=0.15); nd.point_at(crim, (-2.3, 15.7, 1.5))
PAL = [((1, 0.1, 0.5), (0.2, 0.4, 1)), ((1, 0.5, 0.05), (1, 0.1, 0.5)), ((0.3, 0.1, 1), (0.1, 1, 0.8)), ((1, 1, 1), (1, 0.2, 0.2))]
for bi, b in enumerate(S.beats):
    fr = F(b); s_ = sect(b); drop = in_drop(b); chorus = s_['type'] == 'chorus'; bar = bi // 4
    pal = PAL[(bar // 2) % len(PAL)] if drop else PAL[0]
    lvl = 16000 if drop else (9000 if chorus else (5000 if s_['type'] == 'build' else 2500))
    for i, m in enumerate(movers):
        tgt = Vector((math.sin(bi * 0.45 + i * 0.9) * (24 if drop else 14), 28 + 14 * math.cos(bi * 0.3 + i), 0))
        nd.point_at(m, tgt); m.keyframe_insert('rotation_quaternion', frame=fr)
        m.data.energy = lvl; m.data.keyframe_insert('energy', frame=fr)
        m.data.color = pal[i % 2]; m.data.keyframe_insert('color', frame=fr)
    for i, c in enumerate(lasers):
        a = (i - 5.5) * 0.14 + math.sin(bi / 4 * math.pi + i * 0.5) * 0.35
        c.rotation_euler = (math.radians(-88 + 10 * math.sin(bi * 0.25)), 0, math.pi + a); c.keyframe_insert('rotation_euler', frame=fr)
    las_em.inputs[1].default_value = 80 if (drop or chorus) else 0; las_em.inputs[1].keyframe_insert('default_value', frame=fr)
    las_em.inputs[0].default_value = (*pal[(bar + 1) % 2], 1); las_em.inputs[0].keyframe_insert('default_value', frame=fr)
    for j, w_ in enumerate(washes):
        w_.data.energy = (9000 if bi % 2 == 0 else 3500) if drop else (4000 if chorus else 1500); w_.data.keyframe_insert('energy', frame=fr)
        w_.data.color = pal[j % 2]; w_.data.keyframe_insert('color', frame=fr)
    if drop and bi % 4 == 0:  # pyro on every bar downbeat
        for j, (f_, li) in enumerate(flames):
            if (bar + j) % 2 and bar % 4 != 0: continue
            f_.scale = (0.01, 0.01, 0.01); f_.keyframe_insert('scale', frame=fr - 1)
            f_.scale = (1, 1, 1.3); f_.keyframe_insert('scale', frame=fr + 2)
            f_.scale = (0.01, 0.01, 0.01); f_.keyframe_insert('scale', frame=fr + 16)
            li.data.energy = 0; li.data.keyframe_insert('energy', frame=fr - 1)
            li.data.energy = 90000; li.data.keyframe_insert('energy', frame=fr + 2)
            li.data.energy = 0; li.data.keyframe_insert('energy', frame=fr + 16)
for f_, li in flames:
    if not f_.animation_data: f_.scale = (0.01, 0.01, 0.01)
# confetti for the final drop: 1400 paper flakes tumbling down (looping fall cycles)
conf_mats = [nd.mat_pbr(f'conf{i}', c, 0.4, emit=c, emit_strength=0.6) for i, c in enumerate([(1, 0.2, 0.5), (0.2, 0.6, 1), (1, 0.85, 0.2), (0.6, 0.2, 1), (1, 1, 1)])]
bpy.ops.mesh.primitive_plane_add(size=0.12, location=(0, 0, -50)); flake = bpy.context.active_object
final = DROPS[-1]
for i in range(1400):
    d = flake.copy(); d.data = flake.data.copy(); d.data.materials.append(conf_mats[i % 5]); sc.collection.objects.link(d)
    x, y = random.uniform(-26, 26), random.uniform(4, 50); per = random.uniform(5, 8); ph = random.uniform(0, per)
    d.location = (x, y, 26); d.keyframe_insert('location', index=2, frame=F(final['start']) - int(ph * 24))
    d.location = (x, y, -1); d.keyframe_insert('location', index=2, frame=F(final['start']) - int(ph * 24) + int(per * 24))
    d.rotation_euler = (0, 0, 0); d.keyframe_insert('rotation_euler', frame=1)
    d.rotation_euler = (random.uniform(20, 60), random.uniform(20, 60), 0); d.keyframe_insert('rotation_euler', frame=F(T_END))
    for fc in nd.fcurves(d.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        if fc.data_path == 'location': fc.modifiers.new('CYCLES')
    d.hide_render = True; d.keyframe_insert('hide_render', frame=1)
    d.hide_render = False; d.keyframe_insert('hide_render', frame=F(final['start']) + 2)
    d.hide_render = True; d.keyframe_insert('hide_render', frame=F(final['end']) + 48)
flake.hide_render = True

# ------------------------------------------------------------------ SET C: the curb at 3:30am (x = +400)
CX = 400
asphalt = nd.mat_pbr('asph', (0.025, 0.025, 0.027), 0.18)
nd.plane('c_road', (60, 200), (CX, 0, 0), asphalt)
nd.box('c_curb', (60, 0.3, 0.16), (CX, 4.15, 0.08), nd.mat_pbr('curbm', (0.3, 0.3, 0.3), 0.8))
nd.box('c_walk', (60, 5, 0.16), (CX, 6.8, 0.08), nd.mat_pbr('walkm', (0.2, 0.2, 0.2), 0.7))
nd.box('c_bldg', (60, 4, 14), (CX, 11.5, 7), nd.mat_pbr('bldg', (0.08, 0.07, 0.07), 0.8))
for x in range(-26, 27, 5):
    for z in (3, 6.5, 10):
        if random.random() < 0.35: nd.box(f'cw{x}{z}', (1.6, 0.1, 1.4), (CX + x, 9.45, z), nd.mat_emit('cwm', (1, 0.7, 0.4), 3))
nd.cyl('c_pole', 0.08, 6, (CX + 3.5, 5.2, 3), nd.mat_pbr('polem', (0.05, 0.05, 0.05), 0.5), verts=10)
nd.box('c_lamp', (0.6, 0.3, 0.12), (CX + 3.0, 5.0, 6.0), nd.mat_emit('lampm', (1, 0.7, 0.4), 30))
lamp = nd.light('SPOT', (CX + 3.0, 5.0, 5.9), 2500, (1, 0.72, 0.42), spot=75, blend=0.7, size=0.2, name='c_lampl', volume=1.5); nd.point_at(lamp, (CX + 2.5, 4, 0))
text('c_clock', '3:30', (CX - 4, 9.4, 5.2), 1.0, nd.mat_emit('bankclock', (0.2, 1, 0.5), 12), rot=(90, 0, 0))
cfill = nd.light('AREA', (CX + 2.3, -2.5, 1.6), 120, (0.6, 0.7, 1.0), rot=(90, 0, 0), size=2.5, name='c_fill')
fogbox('c_haze', (CX, 0, 8), (70, 60, 18), 0.01)
nd.light('AREA', (CX, -30, 20), 0, (1.0, 0.6, 0.5), rot=(-60, 0, 0), size=30, name='c_dawn')
# distant festival glow on the horizon behind them
for i in range(5):
    l = nd.light('SPOT', (CX - 40 + i * 20, -120, 2), 30000, [(1, 0.1, 0.5), (0.2, 0.4, 1), (1, 0.5, 0.1)][i % 3], spot=6, blend=0.3, size=0.1, name=f'farbeam{i}', volume=3)
    l.rotation_euler = (math.radians(15), math.radians(-10 + i * 5), 0)
fogbox('c_farhaze', (CX, -120, 30), (160, 60, 70), 0.004)

# ------------------------------------------------------------------ cast
nd.load_actions()
HER, HIM = Vector((-2.6, 16.0, 0)), Vector((-1.9, 15.4, 0))
her = nd.Char('Michelle.glb', 'her', loc=tuple(HER), rot=math.pi)
him = nd.Char('readyplayer.me.glb', 'him', loc=tuple(HIM), rot=math.pi + 0.5)
COMIC = (0.72, 0.55, 0.95)
for c_ in (her, him): nd.toonify(c_, 0.01, shadow=COMIC)
her.timeline('samba', 0, T_END, S, speed=0.9)
him.timeline('idle2', 0, T_END, S)
lean = him.pose_action('lean_to_her2', {'Spine': (8, -8, -12), 'Spine1': (8, -10, -14), 'Spine2': (6, -10, -8), 'Neck': (6, -14, -6), 'Head': (4, -16, 0)})
v1, pre, pre2 = sec('Verse 1'), sec('Pre-Chorus'), sec('Pre-Chorus', 1)
for L_ in S.lines:
    if v1['start'] <= L_['start'] < v1['end'] and ('said' in ' '.join(w['w'] for w in L_['words']) or 'shape' in ' '.join(w['w'] for w in L_['words'])):
        him.overlay(lean, L_['start'] - 0.6, L_['end'] + 0.6, S)
        him.lipsync(S, L_['start'], L_['end'])
herhead_pt = bpy.data.objects.new('herpt', None); sc.collection.objects.link(herhead_pt); herhead_pt.location = HER + Vector((0, 0, 1.5))
himhead_pt = bpy.data.objects.new('himpt', None); sc.collection.objects.link(himhead_pt); himhead_pt.location = HIM + Vector((0, 0, 1.62))

her.look_at(himhead_pt, S, [(0, 0), (44.2, 0), (44.7, 0.75), (51.5, 0.75), (52.0, 0)])
# the crowd
mann = nd.Char('Xbot.glb', 'mann'); robo = nd.Char('Samba_Dancing.fbx', 'robo'); dandy = nd.Char('readyplayer.me.glb', 'dandy')
for c_ in (mann, robo, dandy): nd.toonify(c_, 0.01, shadow=COMIC)
crowd = []
spots = []
for gy in range(3, 50, 2):
    for gx in range(-24, 25, 2):
        x = gx + random.uniform(-0.7, 0.7); y = gy + random.uniform(-0.6, 0.6)
        if (Vector((x, y, 0)) - HER).length < 1.8 or (Vector((x, y, 0)) - HIM).length < 1.4: continue
        spots.append((x, y))
random.shuffle(spots)
for i, (x, y) in enumerate(spots[:150]):
    base = robo if i % 6 == 0 else (dandy if i % 11 == 0 else mann)
    c = base.clone(f'c{i}', loc=(x, y, 0), rot=math.pi + random.uniform(-0.35, 0.35))
    c.timeline(random.choice(['dance3', 'dance3', 'samba', 'samba2']), 0, T_END, S, speed=random.uniform(0.9, 1.1), offset=random.uniform(0, 10))
    crowd.append(c)
for b in (mann, robo, dandy): b.root.location = (0, -500, 0)
perf = robo.clone('performer', loc=(0, 66, 2.6), rot=0.0)
perf.timeline('dance3', 0, T_END, S)
# curb couple (sitting), a second pair of the same leads
sit = {'LeftUpLeg': (-80, 0, 0), 'RightUpLeg': (-80, 0, 0), 'LeftLeg': (70, 0, 0), 'RightLeg': (70, 0, 0), 'LeftArm': (62, 0, 8), 'RightArm': (62, 0, -8), 'LeftForeArm': (0, 0, 30), 'RightForeArm': (0, 0, -30), 'Spine': (-12, 0, 0)}
her2 = nd.Char('Michelle.glb', 'her2', loc=(CX + 1.9, 4.55, -0.28), rot=0.0)
him2 = nd.Char('readyplayer.me.glb', 'him2', loc=(CX + 2.75, 4.55, -0.28), rot=0.0)
for c_ in (her2, him2): nd.toonify(c_, 0.01, shadow=COMIC)
her2.clip(her2.pose_action('sitcurb', sit), 0, T_END, S)
him2.clip(him2.pose_action('sitcurb', sit), 0, T_END, S)
lean2 = him2.pose_action('lean2c', {'Spine1': (6, -8, 10), 'Spine2': (6, -10, 8), 'Neck': (6, -14, 6), 'Head': (4, -18, 0)})
for L_ in S.lines:
    if pre2['start'] <= L_['start'] < pre2['end']:
        him2.overlay(lean2, L_['start'] - 0.8, L_['end'] + 0.5, S); him2.lipsync(S, L_['start'], L_['end'], amount=0.5)
her2pt = bpy.data.objects.new('her2pt', None); sc.collection.objects.link(her2pt); her2pt.location = (CX + 1.9, 4.5, 1.0)


# ------------------------------------------------------------------ shots
sh = nd.Shots(S)
def cam_keys(i, t0, t1, s, keys, lens=35, focus=None, fstop=2.2, shake=0.0, linear=False):
    c = nd.camera(f'cam{i}', lens)
    for k, (p, g, *rest) in enumerate(keys):
        t = t0 + (t1 - t0) * k / max(1, len(keys) - 1)
        nd.key_cam(c, F(t), p, g, roll=rest[0] if rest else 0)
    if linear: nd.linear(c)
    if isinstance(focus, nd.Char): nd.focus_track(c, focus, S, t0, t1, fstop=fstop)
    elif focus: c.data.dof.use_dof = True; c.data.dof.focus_distance = focus; c.data.dof.aperture_fstop = fstop
    if shake: nd.handheld(c, shake)
    return c
def shot(t0, t1, keys, **kw): sh.add(t0, t1, cam_keys, keys=keys, **kw)
H = HER + Vector((0, 0, 1.5)); M = HIM + Vector((0, 0, 1.6))
def her_cu(a, b): shot(a, b, [(H + Vector((0.6, 2.2, 0.05)), H), (H + Vector((0.4, 2.0, 0.05)), H)], lens=85, focus=her, fstop=1.6, shake=0.7)
def two_shot(a, b): shot(a, b, [(H + Vector((2.6, 2.4, 0.1)), (H + M) / 2), (H + Vector((2.2, 2.0, 0.05)), (H + M) / 2)], lens=50, focus=him, fstop=2.0, shake=0.6)
def over_shoulder(a, b): shot(a, b, [(H + Vector((-0.35, -0.5, 0.15)), M), (H + Vector((-0.3, -0.45, 0.15)), M)], lens=70, focus=him, fstop=1.6, shake=0.5)
def crowd_wide(a, b): shot(a, b, [((18, 2, 9), (0, 40, 4)), ((14, 4, 8), (0, 45, 4))], lens=24, shake=0.3)
def stage_low(a, b): shot(a, b, [((6, 55, 1.2), (0, 66, 5)), ((4, 55.5, 1.1), (0, 66, 5))], lens=20, shake=0.6)
def perf_cu(a, b): shot(a, b, [((3, 60.5, 3.8), (0, 66, 3.9)), ((2.4, 61, 3.8), (0, 66, 3.9))], lens=70, focus=perf, fstop=2.0, shake=0.6)
def aerial(a, b): shot(a, b, [((-30, -20, 38), (0, 50, 4)), ((-22, -8, 30), (0, 55, 4))], lens=28)
def crowd_pov(a, b): shot(a, b, [((-6, 22, 1.6), (0, 60, 6)), ((-5.5, 24, 1.7), (0, 60, 6))], lens=24, shake=1.0)
def overhead(a, b): shot(a, b, [((-2, 20, 22), (-2, 20.1, 0)), ((-2, 18, 20), (-2, 18.1, 0))], lens=24)
def speakers(a, b): shot(a, b, [((25, 55, 3), (30, 58.8, 4.5)), ((24.5, 55.5, 3.2), (30, 58.8, 4.5))], lens=35, shake=0.8)
def pyro_wide(a, b): shot(a, b, [((-16, 40, 2.5), (-4, 60, 7)), ((-15, 42, 2.5), (-4, 60, 7))], lens=20, shake=1.0)
def her_jump(a, b): shot(a, b, [(H + Vector((0.8, 3.0, -0.9)), H), (H + Vector((0.5, 2.6, -1.0)), H)], lens=28, focus=her, fstop=2.0, shake=1.2)
sc.frame_set(F(112)); HH2 = him2.rig.matrix_world @ him2.bone('Head').head; SH2 = her2.rig.matrix_world @ her2.bone('Head').head
print('CURB HEADS', [round(x, 2) for x in HH2], [round(x, 2) for x in SH2])
C2 = (HH2 + SH2) / 2
def curb_wide(a, b, dawn=False): shot(a, b, [(C2 + Vector((-9, -12, 3)), C2), (C2 + Vector((-8, -11, 3.2)), C2)], lens=35)
def curb_two(a, b): shot(a, b, [(C2 + Vector((0, -3.4, 0.1)), C2 - Vector((0, 0, 0.2))), (C2 + Vector((0, -3.1, 0.1)), C2 - Vector((0, 0, 0.2)))], lens=45, focus=her2, fstop=2.0, shake=0.4)
def curb_back(a, b): shot(a, b, [(C2 + Vector((0.2, 2.6, 0.5)), C2 + Vector((0, -10, -0.4))), (C2 + Vector((0.1, 2.4, 0.45)), C2 + Vector((0, -10, -0.4)))], lens=35, focus=2.5, fstop=2.8)
def curb_him(a, b): shot(a, b, [(HH2 + Vector((-0.75, -1.5, 0.02)), HH2), (HH2 + Vector((-0.7, -1.4, 0.02)), HH2)], lens=85, focus=him2, fstop=1.6, shake=0.3)
def curb_her(a, b): shot(a, b, [(SH2 + Vector((-1.1, -1.5, 0.05)), SH2), (SH2 + Vector((-1.0, -1.4, 0.05)), SH2)], lens=85, focus=her2, fstop=1.6, shake=0.3)
def clock_cu(a, b): shot(a, b, [((CX - 4, 4, 5.0), (CX - 4, 9.4, 5.2)), ((CX - 4, 4.4, 5.0), (CX - 4, 9.4, 5.2))], lens=70)
def curb_crane(a, b): shot(a, b, [(C2 + Vector((0, -4, 0.6)), C2), (C2 + Vector((0, -14, 12)), C2)], lens=28)

intro = sec('Intro')
aerial(0, 7.5); crowd_pov(7.5, 14.0)
# verse 1: story beats locked to the lyric
her_cu(14.0, 15.7); two_shot(15.7, 19.7); her_cu(19.7, 23.2); speakers(23.2, 27.2); stage_low(27.2, 30.8)
over_shoulder(30.8, 34.7); crowd_wide(34.7, 37.9); her_cu(37.9, v1['end'])
# pre: she turns to him, then the build tightens to 1-bar cuts
two_shot(pre['start'], 44.5); her_cu(44.5, 48.5); over_shoulder(48.5, 50.2)
bp = [stage_low, crowd_pov, perf_cu]
for k, (a, b) in enumerate(nd.cut_times(S, 50.2, pre['end'], 1)): bp[k % 3](a, b)
def chorus(c):
    pat = [crowd_wide, her_jump, stage_low, aerial, two_shot, perf_cu, crowd_pov, her_cu]
    for k, (a, b) in enumerate(nd.cut_times(S, c['start'], c['end'], 2)): pat[k % len(pat)](a, b)
def drop(d, tail=True):
    pat = [pyro_wide, overhead, her_jump, stage_low, crowd_pov, perf_cu, aerial, speakers, crowd_wide, two_shot]
    k = 0
    for a, b in nd.cut_times(S, d['start'], d['end'], 1):
        if tail and a >= d['end'] - 4 * BAR:
            for a2, b2 in nd.cut_times(S, a, b, 0.5): pat[k % len(pat)](a2, b2); k += 1
        else: pat[k % len(pat)](a, b); k += 1
chorus(sec('Chorus')); drop(DROPS[0])
v2 = sec('Verse 2')
curb_wide(v2['start'], 105.7); clock_cu(105.7, 108.9); curb_two(108.9, 110.4); curb_him(110.4, 113.3); curb_back(113.3, 117.9); curb_wide(117.9, v2['end'])
curb_two(pre2['start'], 127.3); curb_him(127.3, 131.2); curb_her(131.2, 134.2)
for k, (a, b) in enumerate(nd.cut_times(S, 134.2, pre2['end'], 1)): [stage_low, crowd_pov, perf_cu][k % 3](a, b)
chorus(sec('Chorus', 1)); drop(DROPS[1])
out = sec('Outro')
curb_back(out['start'], 186.8); curb_her(186.8, 188.7); curb_crane(188.7, T_END)
sh.build()
sc.view_settings.exposure = -10; sc.view_settings.keyframe_insert('exposure', frame=1)
sc.view_settings.exposure = 0.7; sc.view_settings.keyframe_insert('exposure', frame=F(1.5))
sc.view_settings.exposure = 0.7; sc.view_settings.keyframe_insert('exposure', frame=F(T_END - 3))
sc.view_settings.exposure = -10; sc.view_settings.keyframe_insert('exposure', frame=F(T_END))

nd.save(os.path.join(nd.ROOT, 'blender', 'louder.blend'))
if PREVIEW:
    for t in [float(x) for x in sys.argv[sys.argv.index('--preview') + 1].split(',')]:
        sc.frame_set(F(t)); sc.render.filepath = f'/tmp/ld_{t:06.2f}.jpg'; bpy.ops.render.render(write_still=True)
print('BUILD OK', len(sc.timeline_markers), 'cuts')
