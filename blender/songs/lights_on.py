"""LIGHTS ON: 4am warehouse club. House lights slam on at every sung "lights" and the whole room freezes."""
import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import bpy, ndlib as nd
from mathutils import Vector

random.seed(4)
S = nd.Song('lights-on')
OUT = os.path.join(nd.ROOT, 'renders', 'lights-on')
PREVIEW = '--preview' in sys.argv
sc = nd.reset()
nd.setup_render(S, OUT, res=(960, 540) if PREVIEW else (1920, 1080), samples=12 if PREVIEW else 24)
nd.world((0.002, 0.002, 0.004), 1.0, fog=0.035, fog_color=(0.9, 0.9, 1.0), anisotropy=0.55)
nd.compositor(bloom=0.7, threshold=0.9, dispersion=0.012, streaks=0.25, gain=(1.05, 1.0, 1.08), lift=(0.98, 0.97, 1.02))

F = S.f
CUES = [w['s'] for w in S.words('^lights')]
LIGHTS = [(c - 0.05, c + 3.4) for c in CUES]
OUTRO = S.sec('outro')['start']
LIGHTS_ALL = LIGHTS + [(OUTRO + 2.0, S.duration + 1)]
DROPS = [s for s in S.sections if s['type'] == 'drop']
def in_drop(t): return any(d['start'] <= t < d['end'] for d in DROPS)
def lights_on(t): return any(a <= t < b for a, b in LIGHTS_ALL)

# ------------------------------------------------------------------ set
concrete = nd.mat_pbr('concrete', (0.035, 0.034, 0.036), rough=0.85)
floor_m = nd.mat_pbr('floor', (0.02, 0.02, 0.022), rough=0.16, metal=0.2)
steel = nd.mat_pbr('steel', (0.05, 0.05, 0.055), rough=0.4, metal=0.9)
black = nd.mat_pbr('black', (0.01, 0.01, 0.01), rough=0.5)
nd.plane('floor', (30, 60), (0, 18, 0), floor_m)
nd.box('ceiling', (30, 60, 0.4), (0, 18, 8.2), concrete)
for x in (-12.2, 12.2): nd.box(f'wall{x}', (0.4, 60, 8.4), (x, 18, 4.2), concrete)
nd.box('backwall', (25, 0.4, 8.4), (0, 40.2, 4.2), concrete)
nd.box('frontwall', (25, 0.4, 8.4), (0, -4.2, 4.2), concrete)
for y in range(0, 36, 8):
    for x in (-7, 7): nd.box(f'pillar{x}_{y}', (0.6, 0.6, 8), (x, y, 4), steel)
for y in range(-2, 40, 4): nd.box(f'truss{y}', (24, 0.25, 0.25), (0, y, 7.5), steel)

# neon: two keyed emission materials on pillar tubes + a wall strip
def neon_mat(name, rgb):
    m = nd.mat_emit(name, rgb, 18.0); return m, next(n for n in m.node_tree.nodes if n.type == 'EMISSION')
neonA, neA = neon_mat('neonA', (0.1, 1.0, 0.6)); neonB, neB = neon_mat('neonB', (1.0, 0.05, 0.5))
for y in range(0, 36, 8):
    for x, m in ((-6.62, neonA), (6.62, neonB)): nd.cyl(f'tube{x}_{y}', 0.045, 5.6, (x, y - 0.2, 3.4), m, verts=10)
for x, m in ((-11.95, neonB), (11.95, neonA)): nd.box(f'strip{x}', (0.06, 44, 0.06), (x, 18, 3.0), m)
PALETTES = [((0.1, 1.0, 0.6), (1.0, 0.05, 0.5)), ((0.2, 0.45, 1.0), (1.0, 0.35, 0.02)), ((0.75, 0.1, 1.0), (0.05, 1.0, 0.9)), ((1.0, 0.1, 0.15), (1.0, 0.8, 0.2))]
def set_neon(t, pal, level):
    for node, rgb in ((neA, pal[0]), (neB, pal[1])):
        node.inputs[0].default_value = (*rgb, 1); node.inputs[0].keyframe_insert('default_value', frame=F(t))
        node.inputs[1].default_value = level; node.inputs[1].keyframe_insert('default_value', frame=F(t))

# DJ booth + LED wall
nd.box('riser', (12, 6, 1.2), (0, 36, 0.6), black)
nd.box('desk', (5, 1.2, 1.1), (0, 34.2, 1.75), black)
screen = nd.mat_emit('cdj', (0.3, 0.6, 1.0), 6)
for x in (-1.4, 1.4): nd.box(f'cdj{x}', (0.8, 0.6, 0.06), (x, 34.2, 2.33), screen)
led = bpy.data.materials.new('led'); led.use_nodes = True
nt = led.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); nt.links.new(tc.outputs['Generated'], mp.inputs[0])
wave = nt.nodes.new('ShaderNodeTexWave'); wave.inputs['Scale'].default_value = 3; wave.inputs['Distortion'].default_value = 6
nt.links.new(mp.outputs[0], wave.inputs[0])
ramp = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(wave.outputs['Fac'], ramp.inputs[0])
ramp.color_ramp.elements[0].color = (0.02, 0, 0.05, 1); ramp.color_ramp.elements[1].color = (1, 0.1, 0.6, 1)
led_em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(ramp.outputs[0], led_em.inputs[0]); led_em.inputs[1].default_value = 4
o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(led_em.outputs[0], o.inputs[0])
nd.box('ledwall', (14, 0.2, 6), (0, 39.9, 4.2), led)
for fr in range(1, F(S.duration) + 1, 24):  # scroll the pattern
    mp.inputs['Location'].default_value = (fr / 240.0, fr / 700.0, 0); mp.inputs['Location'].keyframe_insert('default_value', frame=fr)

def text(name, body, loc, size, mat, rot=(90, 0, 180), extrude=0.02, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = align; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = [math.radians(r) for r in rot]
    ob.data.materials.append(mat); return ob

# countdown on the LED wall, timed to the sung "three, two, one"
white = nd.mat_emit('white', (1, 1, 1), 25)
for w in S.words(r'^(three|two|one)'):
    if not (S.sec('build')['start'] - 1 <= w['s'] <= S.sec('build')['end'] + 1): continue
    n = {'three': '3', 'two': '2', 'one': '1'}[w['w'].strip(',.').lower()]
    ob = text(f'count{n}', n, (0, 39.7, 4.2), 5.5, white)
    ob.hide_render = True; ob.keyframe_insert('hide_render', frame=F(w['s']) - 1)
    ob.hide_render = False; ob.keyframe_insert('hide_render', frame=F(w['s']))
    ob.hide_render = True; ob.keyframe_insert('hide_render', frame=F(w['s'] + 1.0))
sign = text('sign', 'LIGHTS ON', (0, -3.95, 5.2), 1.4, nd.mat_emit('signm', (1.0, 0.1, 0.5), 7), rot=(90, 0, 180), extrude=0.06)
clock = text('clock', '4:12', (-11.95, 6, 5.0), 0.9, nd.mat_emit('red', (1, 0.05, 0.03), 7), rot=(90, 0, 90))
exit_s = text('exit', 'EXIT', (0, -3.95, 7.1), 0.5, nd.mat_emit('green', (0.1, 1, 0.3), 20), rot=(90, 0, 180))

# bar + phone on 1%
nd.box('bar', (1.2, 10, 1.1), (-10, 9, 0.55), nd.mat_pbr('wood', (0.08, 0.04, 0.02), 0.3))
nd.box('bartop', (1.3, 10.2, 0.06), (-10, 9, 1.13), nd.mat_pbr('bartop', (0.02, 0.02, 0.02), 0.08, 0.5))
nd.box('phone', (0.075, 0.15, 0.008), (-9.85, 7.6, 1.17), black)
nd.box('phonescreen', (0.068, 0.14, 0.002), (-9.85, 7.6, 1.176), nd.mat_emit('phoneglow', (0.05, 0.06, 0.09), 1.0))
text('battery', '1%', (-9.85, 7.6, 1.18), 0.035, nd.mat_emit('batt', (1, 0.1, 0.1), 8), rot=(0, 0, 90), extrude=0.0)
for i in range(7): nd.cyl(f'bottle{i}', 0.04, 0.3, (-11.6, 5.5 + i * 0.35, 1.9), nd.mat_pbr(f'glass{i}', (0.2, 0.5, 0.3), 0.05, transmission=1.0), verts=10)

# ------------------------------------------------------------------ lights
movers = []
for i in range(6):
    l = nd.light('SPOT', ((i - 2.5) * 3.2, 33.5, 7.3), 9000, spot=14, blend=0.4, size=0.05, name=f'mover{i}', volume=1.6)
    movers.append(l)
strobes = [nd.light('POINT', (x, y, 7.0), 0, (1, 1, 1), size=0.2, name=f'strobe{x}{y}', volume=0.5) for x in (-6, 6) for y in (10, 24)]
house_panels = []
housem = nd.mat_emit('house', (0.9, 0.95, 1.0), 0.0); house_em = next(n for n in housem.node_tree.nodes if n.type == 'EMISSION')
for y in range(0, 38, 6):
    for x in (-5, 0, 5): nd.box(f'fluoro{x}_{y}', (0.25, 2.4, 0.05), (x, y, 7.95), housem)
house = [nd.light('AREA', (x, y, 7.6), 0, (0.92, 0.96, 1.0), rot=(0, 0, 0), size=6, name=f'house{x}{y}', volume=0.3) for x in (-6, 6) for y in (4, 16, 28)]
lasers = []
lasm = nd.mat_emit('laser', (0.1, 1.0, 0.3), 60); las_em = next(n for n in lasm.node_tree.nodes if n.type == 'EMISSION')
for i in range(8):
    c = nd.cyl(f'laser{i}', 0.012, 60, (0, 0, 0), lasm, verts=6)
    c.data.transform(__import__('mathutils').Matrix.Translation((0, 0, 30)))
    c.location = ((i - 3.5) * 0.35, 39.6, 6.8); lasers.append(c)
key_back = nd.light('AREA', (0, 30, 6), 900, (0.6, 0.3, 1.0), rot=(-60, 0, 0), size=10, name='backwash')
hero_key = nd.light('SPOT', (1.6, 20.4, 3.6), 2600, (1.0, 0.55, 0.75), spot=28, blend=0.9, size=0.6, name='herokey', volume=0.2); nd.point_at(hero_key, (0.3, 17.5, 1.3))
hero_rim = nd.light('SPOT', (-1.2, 14.6, 3.4), 1800, (0.2, 0.9, 1.0), spot=30, blend=0.9, size=0.4, name='herorim', volume=0.2); nd.point_at(hero_rim, (0.3, 17.5, 1.4))
dj_key = nd.light('SPOT', (0.4, 32.6, 3.4), 350, (1.0, 0.75, 0.6), spot=25, blend=0.9, size=0.3, name='djkey', volume=0.1); nd.point_at(dj_key, (0, 35.3, 2.8))
bar_key = nd.light('POINT', (-9.3, 8.5, 2.6), 450, (1.0, 0.6, 0.3), size=0.3, name='barkey', volume=0.1)

washes = [nd.light('AREA', (x, 20, 7.2), 0, (1, 1, 1), rot=(0, 0, 0), size=7, name=f'wash{x}', volume=0.6) for x in (-4, 4)]
LEDCOLS = [(1, 0.1, 0.6), (0.1, 0.5, 1.0), (0.6, 0.1, 1.0), (1.0, 0.35, 0.05), (0.1, 1.0, 0.6)]
for si, sec in enumerate(S.sections):
    el = ramp.color_ramp.elements[1]; el.color = (*LEDCOLS[si % len(LEDCOLS)], 1); el.keyframe_insert('color', frame=F(sec['start']))
# keyframe lighting per beat
pal_i = 0
for si, sec in enumerate(S.sections):
    pal = PALETTES[(si // 2) % len(PALETTES)]
    set_neon(sec['start'], pal, 18.0)
for b in S.beats:
    fr = F(b); t = b
    on = lights_on(t)
    drop = in_drop(t)
    bn = S.beats.index(b); bar = bn // 4
    pal = PALETTES[(bar // 4) % len(PALETTES)] if drop else PALETTES[0]
    # movers: sweep with the bar, tighter in the build, dark when house lights are on
    for i, l in enumerate(movers):
        sw = math.sin((bn % 8) / 8 * math.tau + i * 0.9) * (0.55 if drop else 0.3)
        tilt = -0.95 + 0.25 * math.cos(bn * 0.7 + i)
        l.rotation_euler = (tilt, 0, sw); l.keyframe_insert('rotation_euler', frame=fr)
        l.data.energy = 0 if on else (14000 if drop else 6000); l.data.keyframe_insert('energy', frame=fr)
        l.data.color = pal[i % 2]; l.data.keyframe_insert('color', frame=fr)
    for s_ in strobes:  # kick strobes in drops only
        s_.data.energy = 60000 if (drop and not on and bn % 2 == 0) else 0; s_.data.keyframe_insert('energy', frame=fr)
        s_.data.energy = 0; s_.data.keyframe_insert('energy', frame=fr + 2)
    for w_ in washes:
        w_.data.energy = 0 if (on or not drop) else (2500 if bn % 4 == 0 else 900); w_.data.keyframe_insert('energy', frame=fr)
        w_.data.color = pal[(bar + (1 if w_ is washes[1] else 0)) % 2]; w_.data.keyframe_insert('color', frame=fr)
    for i, c in enumerate(lasers):
        a = (i - 3.5) * 0.12 + math.sin(bn / 4 * math.pi + i) * 0.25
        c.rotation_euler = (math.radians(92) + 0.08 * math.sin(bn * 0.5), 0, a); c.keyframe_insert('rotation_euler', frame=fr)
    las_em.inputs[1].default_value = 60 if (drop and not on) else 0; las_em.inputs[1].keyframe_insert('default_value', frame=fr)
    for fc in []: pass
# house lights: slam on/off (constant interpolation)
def house_level(t, v):
    for h in house: h.data.energy = v * 2500; h.data.keyframe_insert('energy', frame=F(t))
    house_em.inputs[1].default_value = v * 12; house_em.inputs[1].keyframe_insert('default_value', frame=F(t))
house_level(0, 0)
for a, b in LIGHTS_ALL:
    house_level(a - 0.05, 0); house_level(a, 1); house_level(b - 0.05, 1); house_level(min(b, S.duration), 0)
    set_neon(a - 0.05, PALETTES[0], 18); set_neon(a, PALETTES[0], 1.5); set_neon(b - 0.05, PALETTES[0], 1.5); set_neon(b, PALETTES[0], 18)
for ob in [o for o in bpy.data.objects]:
    ad = ob.animation_data
    if ob.name.startswith(('house', 'strobe')) and ob.data and ob.data.animation_data and ob.data.animation_data.action:
        for fc in nd.fcurves(ob.data.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
for m in (housem,):
    for fc in nd.fcurves(m.node_tree.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

# ------------------------------------------------------------------ cast
nd.load_actions()
FREEZE = LIGHTS
hero = nd.Char('Michelle.glb', 'hero', loc=(0.3, 17.5, 0), rot=math.pi)
BREAK = S.sec('bridge')
hero.timeline('samba', 0, BREAK['start'], S, freeze=FREEZE)
hero.clip('walk', BREAK['start'], BREAK['end'], S)
hero.timeline('samba2', BREAK['end'], S.duration, S, offset=3, freeze=FREEZE)
# she wanders through the crowd in the breakdown ("can't find my friends")
for t, (x, y) in [(BREAK['start'] - 0.1, (0.3, 17.5)), (BREAK['start'], (0.3, 17.5)), (BREAK['end'], (-2.5, 25.5)), (BREAK['end'] + 0.1, (0.3, 17.5))]:
    hero.root.location = (x, y, 0); hero.root.keyframe_insert('location', frame=F(t))
dj = nd.Char('readyplayer.me.glb', 'dj', loc=(0, 35.3, 1.2), rot=0.0)
dj.timeline('agree', 0, S.duration, S, freeze=FREEZE)
dj.lipsync(S, 0, 0)
djhead = dj.head_empty('djhead')
crowd_look = bpy.data.objects.new('crowdpoint', None); sc.collection.objects.link(crowd_look); crowd_look.location = (0, 20, 4.5)
v2 = S.sec('Verse 2')
look = dj.look_at(crowd_look, S, [(0, 0), (v2['start'] + 3.0, 0), (v2['start'] + 3.6, 0.7), (v2['start'] + 9, 0.7), (v2['start'] + 9.8, 0)], bone='Head')
barkeep = nd.Char('readyplayer.me.glb', 'barkeep', loc=(-10.9, 9.2, 0), rot=math.pi / 2)
barkeep.timeline('idle', 0, S.duration, S, freeze=FREEZE)

mannequin = nd.Char('Xbot.glb', 'm0', loc=(0, 0, 0))
robot = nd.Char('Samba_Dancing.fbx', 'r0', loc=(0, 0, 0))
dancers = []
spots = []
for gy in range(9, 31, 2):
    for gx in range(-5, 6, 2):
        x = gx + random.uniform(-0.6, 0.6); y = gy + random.uniform(-0.5, 0.5)
        if abs(x - 0.3) < 1.3 and abs(y - 17.5) < 1.3: continue
        spots.append((x, y))
random.shuffle(spots)
for i, (x, y) in enumerate(spots[:46]):
    base = robot if i % 5 == 0 else mannequin
    c = base.clone(f'd{i}', loc=(x, y, 0), rot=math.pi + random.uniform(-0.6, 0.6))
    clip = random.choice(['samba', 'samba2', 'dance3', 'dance3'])
    c.timeline(clip, 0, S.duration, S, speed=random.uniform(0.92, 1.08), offset=random.uniform(0, 8), freeze=FREEZE)
    dancers.append(c)
mannequin.root.location = (40, 0, 0); robot.root.location = (40, 0, 0)  # templates off-stage
herohead = hero.head_empty('herohead')

# ------------------------------------------------------------------ shots
sh = nd.Shots(S)
V = Vector
def static(i, t0, t1, s, pos, tgt, lens=35, focus=None, fstop=2.0, shake=0.0, roll=0.0):
    c = nd.camera(f'cam{i}', lens)
    nd.key_cam(c, F(t0), pos, tgt, roll=roll); nd.key_cam(c, F(t1), pos, tgt, roll=roll)
    if focus: nd.focus_track(c, focus, S, t0, t1, fstop=fstop)
    if shake: nd.handheld(c, shake)
    return c
def move(i, t0, t1, s, p0, p1, g0, g1, lens=35, focus=None, fstop=2.8, shake=0.0, roll=(0, 0), ease=True):
    c = nd.camera(f'cam{i}', lens)
    nd.key_cam(c, F(t0), p0, g0, roll=roll[0]); nd.key_cam(c, F(t1), p1, g1, roll=roll[1])
    if not ease: nd.linear(c)
    if focus: nd.focus_track(c, focus, S, t0, t1, fstop=fstop)
    if shake: nd.handheld(c, shake)
    return c
def orbit(i, t0, t1, s, center, r, h, a0, a1, lens=28, tgt_h=None, shake=0.0):
    c = nd.camera(f'cam{i}', lens)
    n = 6
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n); t = t0 + (t1 - t0) * k / n
        nd.key_cam(c, F(t), (center[0] + math.cos(a) * r, center[1] + math.sin(a) * r, h), (center[0], center[1], tgt_h if tgt_h is not None else center[2]))
    nd.linear(c)
    if shake: nd.handheld(c, shake)
    return c

H = V((0.3, 17.5, 1.5))   # hero chest height
DJ = V((0, 35.3, 2.9))
# Intro: neon sign flickers on, then glide in over the crowd
sh.add(0, 6.8, move, p0=(0.5, 2.5, 4.6), p1=(0.2, 0.2, 5.0), g0=(0, -4, 5.2), g1=(0, -4, 5.2), lens=40)
sh.add(6.8, 14.0, move, p0=(0, -2.5, 5.5), p1=(0, 10, 3.6), g0=(0, 30, 2.5), g1=(0, 34, 2.8), lens=24, shake=0.3)
# Verse: intimate, 2-bar cuts
verse = S.sec('Verse')
vshots = [
    dict(fn=static, pos=(1.0, 19.6, 1.55), tgt=(0.3, 17.5, 1.45), lens=85, focus=hero, fstop=1.6, shake=0.8),
    dict(fn=static, pos=(-8.4, 6.8, 4.6), tgt=(-11.95, 6, 5.0), lens=45, shake=0.4),
    dict(fn=move, p0=(0, 33.2, 4.5), p1=(0.6, 33.2, 4.8), g0=(0, 15, 1.4), g1=(0.3, 15, 1.4), lens=24),
    dict(fn=static, pos=(-9.62, 7.45, 1.45), tgt=(-9.85, 7.6, 1.17), lens=100, shake=0.3),
    dict(fn=move, p0=(-1.5, 19.8, 0.4), p1=(-0.8, 19.4, 0.5), g0=(0.3, 17.5, 1.6), g1=(0.3, 17.5, 1.6), lens=28, roll=(8, 12)),
    dict(fn=static, pos=(1.2, 32.2, 3.0), tgt=(0, 35.3, 2.85), lens=70, focus=dj, fstop=2.0, shake=0.5),
]
for k, (a, b) in enumerate(nd.cut_times(S, verse['start'], verse['end'], 2)):
    spec = dict(vshots[k % len(vshots)]); fn = spec.pop('fn'); sh.add(a, b, fn, **spec)
# Build: 1-bar cuts, then LED countdown hits
build = S.sec('build')
bshots = [dict(fn=move, p0=(0, 12, 2), p1=(0, 22, 3), g0=(0, 40, 4), g1=(0, 40, 4.2), lens=35),
          dict(fn=move, p0=(3, 20, 1.4), p1=(3, 20, 5.5), g0=H, g1=H, lens=35, focus=hero),
          dict(fn=static, pos=(0, 30, 3.8), tgt=(0, 40, 4.2), lens=50)]
bcuts = nd.cut_times(S, build['start'], build['end'], 1)
for k, (a, b) in enumerate(bcuts):
    spec = dict(bshots[k % len(bshots)]); fn = spec.pop('fn'); sh.add(a, b, fn, **spec)
# Hook: wide groove, then the lights slam on → bullet-time glide through the frozen crowd
def frozen_glide(i, t0, t1, s, side=1):
    return move(i, t0, t1, s, p0=(-6 * side, 12, 1.7), p1=(6 * side, 21, 2.0), g0=(0, 19, 1.3), g1=(0, 25, 1.3), lens=28, ease=False)
def hook(sec):
    cues = [a for a, b in LIGHTS if sec['start'] - 1 <= a < sec['end'] + 4]
    t = sec['start']
    shots = [dict(fn=orbit, center=(0, 18, 1.2), r=9, h=5.5, a0=200, a1=240, tgt_h=1.2),
             dict(fn=static, pos=(0.6, 20.2, 0.6), tgt=(0.3, 17.5, 1.7), lens=24, shake=0.6)]
    for k, (a, b) in enumerate(nd.cut_times(S, t, cues[0] if cues else sec['end'], 2)):
        spec = dict(shots[k % 2]); fn = spec.pop('fn'); sh.add(a, b, fn, **spec)
    return cues
# Drop: every bar, cycling six angles, frozen glides at any mid-drop "lights" cue
def drop(sec, fast_tail=False):
    shots = [dict(fn=move, p0=(0, 33.5, 5.5), p1=(0, 32, 6.2), g0=(0, 14, 0.8), g1=(0, 14, 1.2), lens=20, shake=0.6),
             dict(fn=static, pos=(0.9, 18.9, 0.35), tgt=(0.3, 17.5, 1.6), lens=18, shake=1.2, roll=-12),
             dict(fn=move, p0=(0.3, 19.6, 6.9), p1=(0.35, 19.6, 6.9), g0=(0.3, 19.61, 0), g1=(0.35, 19.62, 0), lens=16),
             dict(fn=static, pos=(0.6, 38.2, 3.6), tgt=(0, 12, 1.2), lens=18, shake=0.4),
             dict(fn=orbit, center=(0.3, 17.5, 1.3), r=3.2, h=1.6, a0=40, a1=110, lens=24, shake=0.8),
             dict(fn=static, pos=(-1.3, 33.0, 3.2), tgt=(0, 35.3, 2.8), lens=50, focus=dj, shake=0.8, roll=6)]
    cues = [(a, b) for a, b in LIGHTS if sec['start'] <= a < sec['end']]
    segs, t = [], sec['start']
    for a, b in cues: segs.append((t, a)); t = b
    segs.append((t, sec['end']))
    k = 0
    for s0, s1 in segs:
        every = 1
        for a, b in nd.cut_times(S, s0, s1, every):
            if fast_tail and a > sec['end'] - 8 * 60 / S.bpm * 4 / 2:
                for a2, b2 in nd.cut_times(S, a, b, 0.5):
                    spec = dict(shots[k % len(shots)]); fn = spec.pop('fn'); sh.add(a2, b2, fn, **spec); k += 1
            else:
                spec = dict(shots[k % len(shots)]); fn = spec.pop('fn'); sh.add(a, b, fn, **spec); k += 1
    for j, (a, b) in enumerate(cues): sh.add(a, b, frozen_glide, side=1 if j % 2 == 0 else -1)
    return cues

h1 = S.sec('chorus', 0); cues1 = hook(h1)
for j, a in enumerate(cues1):
    end = min([b for a2, b in LIGHTS if a2 == a][0], S.sec('drop', 0)['start'])
    sh.add(a, end, frozen_glide, side=1)
d1 = S.sec('drop', 0)
fl = [(a, b) for a, b in LIGHTS if a < d1['start'] < b]
if fl: d1 = dict(d1, start=fl[0][1])
drop(d1)
# Verse 2: bartender, DJ looks up, "one more", crowd
vshots2 = [dict(fn=static, pos=(-8.4, 9.0, 1.9), tgt=(-10.9, 9.2, 1.5), lens=60, shake=0.5),
           dict(fn=static, pos=(0.9, 32.0, 2.4), tgt=(0, 35.3, 2.95), lens=85, focus=dj, fstop=1.8, shake=0.4),
           dict(fn=move, p0=(0, 34, 5), p1=(0, 32, 6), g0=(0, 15, 1.6), g1=(0, 15, 2.0), lens=22),
           dict(fn=static, pos=(2.0, 20.4, 1.2), tgt=(0.3, 17.5, 1.5), lens=50, focus=hero, shake=0.6)]
for k, (a, b) in enumerate(nd.cut_times(S, v2['start'], v2['end'], 2)):
    spec = dict(vshots2[k % len(vshots2)]); fn = spec.pop('fn'); sh.add(a, b, fn, **spec)
# Breakdown: follow her through the crowd, long handheld takes
def follow(i, t0, t1, s):
    c = nd.camera(f'cam{i}', 35)
    for k in range(5):
        t = t0 + (t1 - t0) * k / 4
        x = 0.3 + (-2.5 - 0.3) * k / 4; y = 17.5 + (25.5 - 17.5) * k / 4
        nd.key_cam(c, F(t), (x + 0.8, y - 2.4, 1.75), (x, y + 1.0, 1.5))
    nd.focus_track(c, hero, S, t0, t1, n=5, fstop=1.8)
    nd.handheld(c, 1.0); return c
sh.add(BREAK['start'], BREAK['start'] + (BREAK['end'] - BREAK['start']) / 2, follow)
sh.add(BREAK['start'] + (BREAK['end'] - BREAK['start']) / 2, BREAK['end'], move, p0=(-6, 30, 6.5), p1=(-4, 28, 5.5), g0=(-2, 22, 0.8), g1=(-2.5, 25, 1.0), lens=35)
h2 = S.sec('chorus', 1)
t = h2['start']
for j, (a, b) in enumerate([(a, b) for a, b in LIGHTS if h2['start'] - 1 <= a < h2['end']]):
    if a > t + 0.5: sh.add(t, a, orbit, center=(0, 18, 1.2), r=9, h=5.5, a0=300, a1=340, tgt_h=1.2)
    sh.add(a, min(b, S.sec('drop', 1)['start']), frozen_glide, side=-1 if j % 2 else 1); t = min(b, S.sec('drop', 1)['start'])
d2 = S.sec('drop', 1)
if t > d2['start']: d2 = dict(d2, start=t)
drop(d2, fast_tail=True)
# Outro: the lights stay on; slow pull back from the booth
out = S.sec('outro')
sh.add(out['start'], out['start'] + 6, static, pos=(1.0, 19.3, 1.55), tgt=(0.3, 17.5, 1.45), lens=85, focus=hero, fstop=1.6, shake=0.5)
sh.add(out['start'] + 6, S.duration, move, p0=(0, 34, 4.5), p1=(0, 36.5, 6.5), g0=(0, 15, 1.2), g1=(0, 12, 1.0), lens=22)
sh.build()

# fade to black at the very end
for l in [o for o in bpy.data.objects if o.type == 'LIGHT']:
    pass
sc.view_settings.exposure = 0.0; sc.view_settings.keyframe_insert('exposure', frame=F(S.duration - 2.5))
sc.view_settings.exposure = -10.0; sc.view_settings.keyframe_insert('exposure', frame=F(S.duration))
sc.view_settings.exposure = -10.0; sc.view_settings.keyframe_insert('exposure', frame=1)
sc.view_settings.exposure = 0.0; sc.view_settings.keyframe_insert('exposure', frame=F(1.2))

nd.save(os.path.join(nd.ROOT, 'blender', 'lights_on.blend'))
if PREVIEW:
    times = [float(x) for x in sys.argv[sys.argv.index('--preview') + 1].split(',')]
    for t in times:
        sc.frame_set(F(t)); sc.render.filepath = f'/tmp/lo_{t:06.2f}.jpg'; bpy.ops.render.render(write_still=True)
print('BUILD OK', len(sc.timeline_markers), 'cuts')
