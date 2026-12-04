"""Night Drive III: shared Blender toolkit.

Characters (Mixamo-rigged glTF/FBX) with a retargeted action library, NLA clip sequencing with
freeze/hold, procedural poses, look-at, lip sync from word timestamps; a multi-camera shot system
cut on the song's beat grid (timeline markers bound to cameras); render + compositor setup.
"""
import bpy, json, math, os, random
from mathutils import Vector, Euler, Quaternion, Matrix

ROOT = os.environ.get('ND_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
ASSETS = os.path.join(ROOT, 'blender', 'assets')
FPS = 24

# ---------------------------------------------------------------- song timing
class Song:
    def __init__(self, slug):
        d = json.load(open(os.path.join(ROOT, 'data', f'{slug}.json')))
        self.__dict__.update(d)
        self.slug = slug
        self.bars = self.beats[::4]
    def f(self, t):
        return int(round(t * FPS)) + 1
    def sec(self, name_or_type, n=0):
        hits = [s for s in self.sections if s['name'] == name_or_type or s['type'] == name_or_type]
        return hits[n] if n < len(hits) else None
    def bars_in(self, t0, t1):
        return [b for b in self.bars if t0 - 1e-3 <= b < t1 - 1e-3]
    def beats_in(self, t0, t1):
        return [b for b in self.beats if t0 - 1e-3 <= b < t1 - 1e-3]
    def words(self, pattern=None):
        import re
        ws = [w for L in self.lines for w in L['words']]
        return [w for w in ws if not pattern or re.search(pattern, w['w'], re.I)]
    def line_at(self, t):
        for L in self.lines:
            if L['start'] - 0.2 <= t <= L['end'] + 0.2:
                return L

# ---------------------------------------------------------------- scene / render
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene

def setup_render(song, out_dir, res=(1920, 1080), samples=24, blur=True, look='AgX - Punchy', exposure=0.0):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.fps = FPS
    sc.frame_start = 1
    sc.frame_end = song.f(song.duration)
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    ee = sc.eevee
    ee.taa_render_samples = samples
    for k, v in dict(volumetric_tile_size='8', volumetric_samples=64, use_volumetric_shadows=True, volumetric_end=250.0,
                     volumetric_light_clamp=12.0, use_fast_gi=True, clamp_surface_indirect=10.0, shadow_pool_size='1024').items():
        try: setattr(ee, k, v)
        except Exception as e: print('eevee', k, e)
    try: ee.use_raytracing = True
    except Exception: pass
    sc.render.use_motion_blur = blur
    sc.render.motion_blur_shutter = 0.45
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = look
    except Exception as e: print('colour', e)
    sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 95
    sc.render.filepath = os.path.join(out_dir, 'f_')
    sc.render.use_file_extension = True
    return sc

def compositor(bloom=0.5, threshold=1.0, size=7, dispersion=0.006, kuwahara=0, gain=(1, 1, 1), lift=(1, 1, 1), gamma=(1, 1, 1), streaks=0.0, streak_count=4):
    sc = bpy.context.scene
    ng = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    N, L = ng.nodes, ng.links
    rl = N.new('CompositorNodeRLayers'); prev = rl.outputs['Image']
    if kuwahara:
        k = N.new('CompositorNodeKuwahara'); k.inputs['Size'].default_value = kuwahara
        try: k.inputs['Type'].default_value = 'Anisotropic'
        except Exception: pass
        L.new(prev, k.inputs['Image']); prev = k.outputs[0]
    g = N.new('CompositorNodeGlare')
    for name, val in [('Type', 'Bloom'), ('Quality', 'High'), ('Threshold', threshold), ('Strength', bloom), ('Size', size / 10 if size > 1 else size)]:
        try: g.inputs[name].default_value = val
        except Exception as e: print('glare', name, e)
    L.new(prev, g.inputs['Image']); prev = g.outputs[0]
    if streaks:
        s = N.new('CompositorNodeGlare')
        for name, val in [('Type', 'Streaks'), ('Threshold', threshold * 2.5), ('Strength', streaks), ('Streaks', streak_count), ('Streaks Angle', 0.0), ('Fade', 0.93)]:
            try: s.inputs[name].default_value = val
            except Exception as e: print('streaks', name, e)
        L.new(prev, s.inputs['Image']); prev = s.outputs[0]
    ld = N.new('CompositorNodeLensdist'); ld.inputs['Dispersion'].default_value = dispersion
    L.new(prev, ld.inputs['Image']); prev = ld.outputs[0]
    cb = N.new('CompositorNodeColorBalance')
    try:
        ins = [i for i in cb.inputs]
        for i in ins:
            if i.name == 'Lift' and i.type == 'RGBA': i.default_value = (*lift, 1)
            if i.name == 'Gamma' and i.type == 'RGBA': i.default_value = (*gamma, 1)
            if i.name == 'Gain' and i.type == 'RGBA': i.default_value = (*gain, 1)
    except Exception as e: print('cb', e)
    L.new(prev, cb.inputs['Image']); prev = cb.outputs[0]
    out = N.new('NodeGroupOutput'); L.new(prev, out.inputs[0])
    sc.compositing_node_group = ng
    return ng

def world(color=(0.005, 0.004, 0.01), strength=1.0, fog=0.0, fog_color=(1, 1, 1), anisotropy=0.3):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('World'); sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']; bg.inputs[0].default_value = (*color, 1); bg.inputs[1].default_value = strength
    if fog > 0:
        v = nt.nodes.new('ShaderNodeVolumePrincipled')
        v.inputs['Density'].default_value = fog; v.inputs['Color'].default_value = (*fog_color, 1); v.inputs['Anisotropy'].default_value = anisotropy
        nt.links.new(v.outputs[0], nt.nodes['World Output'].inputs['Volume'])
    return w

# ---------------------------------------------------------------- materials
def mat_emit(name, color, strength=5.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    return m

def mat_pbr(name, color, rough=0.5, metal=0.0, emit=None, emit_strength=0.0, alpha=1.0, transmission=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_strength
    if transmission: b.inputs['Transmission Weight'].default_value = transmission
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    return m

def mat_toon(name, color, shade=(0.35, 0.4, 0.6), steps=(0.35, 0.6), rim=0.15):
    """Cel shading: Diffuse → Shader to RGB → 3-step colour ramp (works in EEVEE)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links
    d = N.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(d.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); L.new(bw.outputs[0], ramp.inputs[0])
    cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    c = Vector(color); sh = Vector(shade)
    cr.elements[0].position = 0.0; cr.elements[0].color = (*(c * sh * 0.9), 1)
    cr.elements[1].position = steps[0]; cr.elements[1].color = (*(c * (sh * 0.5 + Vector((0.5, 0.5, 0.5)))), 1)
    e3 = cr.elements.new(steps[1]); e3.color = (*c, 1)
    em = N.new('ShaderNodeEmission'); L.new(ramp.outputs[0], em.inputs[0]); em.inputs[1].default_value = 1.0
    o = N.new('ShaderNodeOutputMaterial'); L.new(em.outputs[0], o.inputs[0])
    return m

# ---------------------------------------------------------------- action library / retarget
def channelbags(action):
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.append(cb)
    return out

def fcurves(action):
    return [fc for cb in channelbags(action) for fc in cb.fcurves]

_LIB = {}
def _import(path):
    before_obj, before_act = set(bpy.data.objects), set(bpy.data.actions)
    if path.endswith('.glb'): bpy.ops.import_scene.gltf(filepath=path)
    else: bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in before_obj], [a for a in bpy.data.actions if a not in before_act]

def hip_height(arm):
    b = arm.data.bones.get('mixamorig:Hips') or arm.data.bones.get('Hips')
    return b.head_local.length if b else 1.0

def load_actions():
    """Import clip sources once and keep their actions (renamed) + the source hip height for retargeting."""
    if _LIB: return _LIB
    sources = [('Michelle.glb', {'SambaDance': 'samba'}), ('Samba_Dancing.fbx', {'*': 'samba2'}), ('mixamo.fbx', {'*': 'dance3'}),
               ('Soldier.glb', {'Walk': 'walk', 'Run': 'run', 'Idle': 'idle'}),
               ('Xbot.glb', {'idle': 'idle2', 'agree': 'agree', 'headShake': 'headshake', 'sad_pose': 'sad', 'sneak_pose': 'sneak', 'walk': 'walk2', 'run': 'run2'})]
    for f, names in sources:
        objs, acts = _import(os.path.join(ASSETS, f))
        arm = next(o for o in objs if o.type == 'ARMATURE')
        hh = hip_height(arm)
        for a in acts:
            key = names.get(a.name) or names.get('*')
            if not key: continue
            a.name = 'CLIP_' + key; a.use_fake_user = True; a['hip_h'] = hh
            _LIB[key] = a
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)
    print('actions:', sorted(_LIB))
    return _LIB

def retarget(clip, char):
    """Return a copy of a library clip adapted to a character's bone naming + hip scale (cached)."""
    key = f'{clip}@{char.kind}'
    if key in bpy.data.actions: return bpy.data.actions[key]
    src = load_actions()[clip]
    a = src.copy(); a.name = key; a.use_fake_user = True
    ratio = char.hip_h / (src.get('hip_h') or char.hip_h)
    for fc in fcurves(a):
        if not char.prefixed: fc.data_path = fc.data_path.replace('mixamorig:', '')
        if 'Hips' in fc.data_path and fc.data_path.endswith('location'):
            for kp in fc.keyframe_points:
                kp.co.y *= ratio; kp.handle_left.y *= ratio; kp.handle_right.y *= ratio
    return a

# ---------------------------------------------------------------- characters
class Char:
    def __init__(self, file, name, loc=(0, 0, 0), rot=0.0, scale=1.0, hide=()):
        objs, acts = _import(os.path.join(ASSETS, file))
        for a in acts: bpy.data.actions.remove(a)
        self.objs = objs
        self.rig = next(o for o in objs if o.type == 'ARMATURE')
        self.meshes = [o for o in objs if o.type == 'MESH']
        self.root = next(o for o in objs if o.parent is None)
        self.name = name
        self.prefixed = any(b.name.startswith('mixamorig:') for b in self.rig.data.bones)
        self.kind = file.split('.')[0]
        self.hip_h = hip_height(self.rig)
        if self.rig.animation_data:
            self.rig.animation_data.action = None
            for tr in list(self.rig.animation_data.nla_tracks): self.rig.animation_data.nla_tracks.remove(tr)
        for m in self.meshes:
            if any(h in m.name.lower() for h in hide): m.hide_render = True; m.hide_viewport = True
        # normalise to ~1.7m tall at `scale`
        self.root.location = loc; self.root.rotation_mode = 'XYZ'; self.root.rotation_euler = (self.root.rotation_euler.x, self.root.rotation_euler.y, rot)
        base = self.root.scale.copy(); self.root.scale = base * scale
        self.rig.animation_data_create()
        self.track = None; self._pose_i = 0

    def bone(self, name):
        pb = self.rig.pose.bones
        return pb.get(('mixamorig:' if self.prefixed else '') + name)

    def clip(self, clip, t0, t1, song, speed=1.0, offset=0.0, blend=0.25, track=None, influence=None):
        """Place a looping clip on the NLA from t0..t1 (seconds)."""
        act = retarget(clip, self)
        ad = self.rig.animation_data
        tr = track or ad.nla_tracks.new(); self.track = tr
        f0, f1 = song.f(t0), song.f(t1)
        start_in = act.frame_range[0] + offset * FPS
        strip = tr.strips.new(f'{clip}_{f0}', f0, act)
        try: strip.action_slot = act.slots[0]
        except Exception: pass
        strip.action_frame_start = start_in; strip.action_frame_end = act.frame_range[1]
        strip.scale = 1.0 / speed
        length = (strip.action_frame_end - strip.action_frame_start) * strip.scale
        strip.repeat = max(0.01, (f1 - f0) / max(length, 1))
        strip.blend_in = strip.blend_out = blend * FPS
        strip.extrapolation = 'NOTHING'
        return strip

    def timeline(self, clip, t0, t1, song, speed=1.0, offset=0.0, freeze=(), track=None):
        """Play a looping clip t0..t1 as plain NLA strips; freeze=[(ta, tb), ...] holds the current pose (nobody moved)."""
        act = retarget(clip, self)
        ad = self.rig.animation_data
        tr = track or ad.nla_tracks.new(); self.track = tr
        a0, a1 = act.frame_range; L = max(1.0, a1 - a0)
        edges = sorted({t0, t1, *[x for r in freeze for x in r if t0 < x < t1]})
        clock = offset * FPS  # frames into the clip
        strips = []
        for prev, t in zip(edges, edges[1:]):
            fa, fb = song.f(prev), song.f(t)
            if fb <= fa: continue
            frozen = any(x <= prev and t <= y for x, y in freeze)
            if frozen:
                fr = a0 + (clock % L)
                st = tr.strips.new(f'{clip}_hold_{fa}', fa, act)
                st.action_frame_start = fr; st.action_frame_end = fr + 1
                st.scale = float(fb - fa); st.frame_end = fb; strips.append(st)
                continue
            cur = fa
            while cur < fb:
                pos = a0 + (clock % L)
                dur = int(min(fb - cur, max(1, math.floor((a1 - pos) / speed))))
                span = dur * speed
                st = tr.strips.new(f'{clip}_{cur}', cur, act)
                st.action_frame_start = pos; st.action_frame_end = pos + span
                st.scale = 1.0 / speed; st.frame_end = cur + dur; strips.append(st)
                clock += span; cur += dur
        for st in strips:
            try: st.action_slot = act.slots[0]
            except Exception: pass
            st.extrapolation = 'NOTHING'; st.blend_in = st.blend_out = 0
        if strips: strips[-1].extrapolation = 'HOLD_FORWARD'
        return strips

    def clone(self, name, loc=(0, 0, 0), rot=0.0):
        """Cheap duplicate: new armature object + linked mesh data re-bound to it."""
        new = Char.__new__(Char)
        mapping = {}
        for o in self.objs:
            c = o.copy(); mapping[o] = c
            if o.type == 'ARMATURE': c.data = o.data  # share armature data, own pose
            bpy.context.scene.collection.objects.link(c)
        for o, c in mapping.items():
            if o.parent in mapping: c.parent = mapping[o.parent]
            for mod in getattr(c, 'modifiers', []):
                if mod.type == 'ARMATURE' and mod.object in mapping: mod.object = mapping[mod.object]
        new.objs = list(mapping.values()); new.rig = mapping[self.rig]; new.meshes = [mapping[m] for m in self.meshes]
        new.root = mapping[self.root]; new.name = name; new.prefixed = self.prefixed; new.kind = self.kind; new.hip_h = self.hip_h
        new.root.location = loc; new.root.rotation_euler = (new.root.rotation_euler.x, new.root.rotation_euler.y, rot)
        new.rig.animation_data_create()
        for tr in list(new.rig.animation_data.nla_tracks): new.rig.animation_data.nla_tracks.remove(tr)
        new.rig.animation_data.action = None
        new.track = None
        return new

    def overlay(self, pose_key, t0, t1, song, fade=0.4):
        """Layer a pose on top of whatever is playing (COMBINE blend, eased in/out) — leans, head turns."""
        act = _LIB.get(pose_key) or bpy.data.actions[pose_key]
        tr = self.rig.animation_data.nla_tracks.new()
        f0, f1 = song.f(t0), song.f(t1)
        st = tr.strips.new(f'ov_{pose_key}_{f0}', f0, act)
        try: st.action_slot = act.slots[0]
        except Exception: pass
        st.blend_type = 'COMBINE'
        st.action_frame_start, st.action_frame_end = 1, 2
        st.scale = float(f1 - f0); st.frame_end = f1
        st.blend_in = st.blend_out = min(fade * FPS, (f1 - f0) / 2.1)
        st.extrapolation = 'NOTHING'
        return st

    def pose_action(self, name, rotations):
        """Static pose from {bone: (x, y, z) degrees Euler} as an action, usable with clip()."""
        key = f'{name}@{self.kind}'
        if key in bpy.data.actions: return key
        a = bpy.data.actions.new(key); a.use_fake_user = True
        ad = self.rig.animation_data; old = ad.action; ad.action = a
        for bname, eul in rotations.items():
            pb = self.bone(bname)
            if not pb: print('no bone', bname); continue
            pb.rotation_mode = 'QUATERNION'
            q = Euler([math.radians(v) for v in eul], 'XYZ').to_quaternion()
            pb.rotation_quaternion = q
            pb.keyframe_insert('rotation_quaternion', frame=1); pb.keyframe_insert('rotation_quaternion', frame=24)
            pb.rotation_quaternion = (1, 0, 0, 0)
        ad.action = old
        _LIB[key] = a; a['hip_h'] = self.hip_h
        return key

    def look_at(self, target, song, keys, bone='Head', axis='TRACK_Z'):
        """Damped-track the head at `target`; keys = [(t, influence), ...]."""
        pb = self.bone(bone)
        c = pb.constraints.new('DAMPED_TRACK'); c.target = target; c.track_axis = axis
        for t, inf in keys:
            c.influence = inf; c.keyframe_insert('influence', frame=song.f(t))
        return c

    def lipsync(self, song, t0=0, t1=1e9, key='mouthOpen', amount=0.9):
        m = next((m for m in self.meshes if m.data.shape_keys and key in m.data.shape_keys.key_blocks), None)
        if not m: return
        targets = [mm for mm in self.meshes if mm.data.shape_keys and key in mm.data.shape_keys.key_blocks]
        for w in song.words():
            if not (t0 <= w['s'] <= t1): continue
            dur = max(0.12, w['e'] - w['s'])
            n = max(1, int(dur / 0.16))
            pts = [(w['s'] - 0.05, 0.0)] + [(w['s'] + dur * (i + 0.5) / n, amount * (0.55 + 0.45 * ((i % 2) == 0))) for i in range(n)] + [(w['e'] + 0.06, 0.0)]
            for mm in targets:
                kb = mm.data.shape_keys.key_blocks[key]
                for t, v in pts:
                    kb.value = v; kb.keyframe_insert('value', frame=song.f(t))

    def head_empty(self, name=None, bone='Head', head_tail=0.5):
        """Empty that follows a bone in world space (camera focus / look targets)."""
        e = bpy.data.objects.new(name or f'{self.name}_head', None); bpy.context.scene.collection.objects.link(e)
        c = e.constraints.new('COPY_LOCATION'); c.target = self.rig; c.subtarget = self.bone(bone).name; c.head_tail = head_tail
        return e

    def tint(self, rgb, match=None):
        for m in self.meshes:
            if match and not any(k in m.name.lower() for k in match): continue
            for slot in m.material_slots:
                if not slot.material or not slot.material.use_nodes: continue
                mat = slot.material.copy(); slot.material = mat
                b = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if not b: continue
                src = b.inputs['Base Color']
                mix = mat.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
                mix.inputs['Factor'].default_value = 1.0; mix.inputs[7].default_value = (*rgb, 1)
                if src.links:
                    mat.node_tree.links.new(src.links[0].from_socket, mix.inputs[6])
                else:
                    mix.inputs[6].default_value = src.default_value
                mat.node_tree.links.new(mix.outputs[2], src)

    def material_override(self, mat):
        for m in self.meshes:
            for slot in m.material_slots: slot.material = mat

# ---------------------------------------------------------------- cameras & editing
_CAMS = []
def camera(name, lens=35, sensor=36, dof=None, fstop=2.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = sensor; cd.clip_end = 2000; cd.clip_start = 0.05
    o = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(o)
    if dof is not None:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
        if isinstance(dof, bpy.types.Object): cd.dof.focus_object = dof
        else: cd.dof.focus_distance = dof
    o.rotation_mode = 'QUATERNION'
    _CAMS.append(o)
    return o

def aim(cam, pos, target, roll=0.0):
    cam.location = Vector(pos)
    d = (Vector(target) - Vector(pos)).normalized()
    q = d.to_track_quat('-Z', 'Y')
    if roll: q = q @ Quaternion((0, 0, 1), math.radians(roll))
    cam.rotation_quaternion = q

def key_cam(cam, frame, pos, target, lens=None, roll=0.0):
    aim(cam, pos, target, roll)
    cam.keyframe_insert('location', frame=frame); cam.keyframe_insert('rotation_quaternion', frame=frame)
    if lens:
        cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=frame)

def focus_track(cam, char, song, t0, t1, n=3, bone='Head', fstop=None):
    """Key the camera's focus distance on a character's head bone, sampled across the shot."""
    sc = bpy.context.scene
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = None
    if fstop: cam.data.dof.aperture_fstop = fstop
    pb = char.bone(bone)
    for k in range(n):
        t = t0 + (t1 - t0) * k / max(1, n - 1)
        sc.frame_set(song.f(t))
        head = char.rig.matrix_world @ pb.head
        m = cam.matrix_world
        fwd = m.to_quaternion() @ Vector((0, 0, -1))
        d = max(0.2, (head - m.translation).dot(fwd))
        cam.data.dof.focus_distance = d; cam.data.dof.keyframe_insert('focus_distance', frame=song.f(t))

def handheld(cam, amount=1.0, speed=1.0):
    """Organic camera shake: noise modifiers on location + rotation curves."""
    ad = cam.animation_data
    if not ad or not ad.action: return
    for fc in fcurves(ad.action):
        if fc.data_path not in ('location', 'rotation_quaternion'): continue
        if fc.data_path == 'rotation_quaternion' and fc.array_index == 0: continue
        n = fc.modifiers.new('NOISE')
        n.scale = 30 / speed; n.phase = random.random() * 100
        n.strength = (0.03 if fc.data_path == 'location' else 0.006) * amount

def linear(cam):
    ad = cam.animation_data
    if ad and ad.action:
        for fc in fcurves(ad.action):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

def ease(cam, kind='BEZIER'):
    ad = cam.animation_data
    if ad and ad.action:
        for fc in fcurves(ad.action):
            for kp in fc.keyframe_points: kp.interpolation = kind

def cut(song, t, cam):
    """Timeline marker bound to a camera = a hard cut at time t."""
    sc = bpy.context.scene
    m = sc.timeline_markers.new(f'cut_{cam.name}_{t:.2f}', frame=song.f(t)); m.camera = cam
    if sc.camera is None: sc.camera = cam
    return m

class Shots:
    """Collects shots [(t0, t1, builder)] and turns each into its own camera + cut marker."""
    def __init__(self, song): self.song = song; self.list = []
    def add(self, t0, t1, fn, **kw): self.list.append((t0, t1, fn, kw))
    def build(self):
        s = self.song
        for i, (t0, t1, fn, kw) in enumerate(sorted(self.list, key=lambda x: x[0])):
            cam = fn(i, t0, t1, s, **kw)
            cut(s, t0, cam)
        print(f'{len(self.list)} shots')

def cut_times(song, t0, t1, every_bars=2.0):
    """Cut points from the bar grid: every N bars (N may be 0.5 for half-bar cuts in drops)."""
    if every_bars >= 1:
        bars = song.bars_in(t0, t1)
        pts = [t0] + [b for i, b in enumerate(bars) if i and i % int(every_bars) == 0]
    else:
        step = int(round(every_bars * 4))
        beats = song.beats_in(t0, t1)
        pts = [t0] + [b for i, b in enumerate(beats) if i and i % step == 0]
    pts = sorted(set([p for p in pts if p < t1 - 0.3]))
    return list(zip(pts, pts[1:] + [t1]))

# ---------------------------------------------------------------- lights & helpers
def light(kind, loc, energy, color=(1, 1, 1), rot=(0, 0, 0), size=1.0, spot=45, blend=0.3, name=None, volume=1.0):
    ld = bpy.data.lights.new(name or kind, kind); ld.energy = energy; ld.color = color
    if kind == 'SPOT': ld.spot_size = math.radians(spot); ld.spot_blend = blend
    if kind in ('AREA',): ld.size = size
    if kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    try: ld.volume_factor = volume
    except Exception: pass
    o = bpy.data.objects.new(name or kind, ld); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = [math.radians(r) for r in rot]
    return o

def point_at(obj, target):
    d = (Vector(target) - obj.location).normalized()
    obj.rotation_mode = 'QUATERNION'; obj.rotation_quaternion = d.to_track_quat('-Z', 'Y')

def box(name, size, loc, mat=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=[math.radians(r) for r in rot])
    o = bpy.context.active_object; o.name = name; o.scale = size
    if mat: o.data.materials.append(mat)
    return o

def plane(name, size, loc, mat=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=[math.radians(r) for r in rot])
    o = bpy.context.active_object; o.name = name; o.scale = (size[0], size[1], 1)
    if mat: o.data.materials.append(mat)
    return o

def cyl(name, r, depth, loc, mat=None, rot=(0, 0, 0), verts=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=[math.radians(x) for x in rot])
    o = bpy.context.active_object; o.name = name
    if mat: o.data.materials.append(mat)
    return o

def key(obj, path, frame, value, index=-1):
    setattr(obj, path, value) if index < 0 else getattr(obj, path).__setitem__(index, value)
    obj.keyframe_insert(path, frame=frame, index=index)

def save(path):
    bpy.ops.wm.save_as_mainfile(filepath=path)

# ================================================================ Ghibli / anime toolkit
def _toon_core(nt, ramp_pos=(0.28, 0.55), shadow=(0.55, 0.6, 0.85), mid=(0.85, 0.85, 0.95)):
    N, L = nt.nodes, nt.links
    d = N.new('ShaderNodeBsdfDiffuse'); s2r = N.new('ShaderNodeShaderToRGB'); L.new(d.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); L.new(bw.outputs[0], ramp.inputs[0]); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0; cr.elements[0].color = (*shadow, 1)
    cr.elements[1].position = ramp_pos[0]; cr.elements[1].color = (*mid, 1)
    e = cr.elements.new(ramp_pos[1]); e.color = (1.08, 1.05, 1.0, 1)
    lvl = N.new('ShaderNodeMapRange'); lvl.clamp = True
    lvl.inputs[1].default_value = 0.0; lvl.inputs[2].default_value = 1.2; lvl.inputs[3].default_value = 0.22; lvl.inputs[4].default_value = 1.08
    L.new(bw.outputs[0], lvl.inputs[0])
    gain = N.new('ShaderNodeMix'); gain.data_type = 'RGBA'; gain.blend_type = 'MULTIPLY'; gain.inputs['Factor'].default_value = 1
    L.new(ramp.outputs[0], gain.inputs[6]); L.new(lvl.outputs[0], gain.inputs[7])
    class _R: pass
    r = _R(); r.outputs = [gain.outputs[2]]
    return r

def toon_material(name, color=None, color_socket=None, shadow=(0.5, 0.55, 0.85), emit=0.0, emit_color=None):
    """Anime cel material: 3-band light ramp × base colour (value or an existing texture socket)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links
    ramp = _toon_core(nt, shadow=shadow)
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    L.new(ramp.outputs[0], mul.inputs[6])
    if color is not None: mul.inputs[7].default_value = (*color, 1)
    em = N.new('ShaderNodeEmission'); L.new(mul.outputs[2], em.inputs[0]); em.inputs[1].default_value = 1.0
    out = N.new('ShaderNodeOutputMaterial')
    if emit:
        e2 = N.new('ShaderNodeEmission'); e2.inputs[0].default_value = (*(emit_color or color), 1); e2.inputs[1].default_value = emit
        ad = N.new('ShaderNodeAddShader'); L.new(em.outputs[0], ad.inputs[0]); L.new(e2.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0])
    else:
        L.new(em.outputs[0], out.inputs[0])
    return m, mul.inputs[7]

_OUTLINE = None
def outline_material():
    global _OUTLINE
    if _OUTLINE: return _OUTLINE
    m = bpy.data.materials.new('ink'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (0.02, 0.015, 0.03, 1)
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    m.use_backface_culling = True
    _OUTLINE = m; return m

def add_outline(obj, thickness=0.012):
    """Inverted-hull ink line (solidify with flipped normals + back-face-culled dark material)."""
    if obj.type != 'MESH': return
    ink = outline_material()
    obj.data.materials.append(ink)
    mod = obj.modifiers.new('outline', 'SOLIDIFY')
    mod.thickness = thickness; mod.offset = 1.0; mod.use_flip_normals = True; mod.use_rim = False
    mod.material_offset = len(obj.data.materials) - 1
    for i, sl in enumerate(obj.material_slots):
        if sl.material and sl.material != ink: sl.material.use_backface_culling = False

def toonify(char, outline=0.008, shadow=(0.55, 0.55, 0.85), skip=()):
    """Swap a character's PBR materials for cel shading that keeps their textures, plus ink outlines."""
    for mesh in char.meshes:
        if mesh.hide_render or any(k in mesh.name.lower() for k in skip): continue
        for slot in mesh.material_slots:
            src = slot.material
            if not src or not src.use_nodes: continue
            key = f'toon_{src.name}'
            if key in bpy.data.materials: slot.material = bpy.data.materials[key]; continue
            b = next((n for n in src.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            m, col_in = toon_material(key, color=(1, 1, 1), shadow=shadow)
            if b:
                bc = b.inputs['Base Color']
                if bc.links:
                    tex = bc.links[0].from_node
                    if tex.type == 'TEX_IMAGE':
                        t2 = m.node_tree.nodes.new('ShaderNodeTexImage'); t2.image = tex.image
                        m.node_tree.links.new(t2.outputs['Color'], col_in)
                        # carry alpha cut-outs (hair cards, lashes)
                        if b.inputs['Alpha'].links:
                            pass
                else:
                    col_in.default_value = bc.default_value
            slot.material = m
        if outline: add_outline(mesh, outline)

def terrain(name, size, res, height_fn, mat, loc=(0, 0, 0)):
    """Grid mesh displaced by a python height function (same fn used to place props on the ground)."""
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=res, y_segments=res, size=size / 2)
    for v in bm.verts: v.co.z = height_fn(v.co.x + loc[0], v.co.y + loc[1])
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); ob.location = loc
    ob.data.materials.append(mat)
    return ob

def grass_blade(name='blade', h=1.0, w=0.06, color_lo=(0.05, 0.2, 0.05), color_hi=(0.45, 0.75, 0.2)):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new(p) for p in [(-w / 2, 0, 0), (w / 2, 0, 0), (w * 0.35, 0, h * 0.55), (-w * 0.35, 0, h * 0.55), (0, 0.04, h)]]
    bm.faces.new(vs[:4]); bm.faces.new([vs[3], vs[2], vs[4]])
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); ob.location = (0, 0, -1000)
    m = bpy.data.materials.new(name + 'm'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    grad = N.new('ShaderNodeValToRGB'); L.new(sep.outputs['Z'], grad.inputs[0])
    grad.color_ramp.elements[0].color = (*color_lo, 1); grad.color_ramp.elements[1].color = (*color_hi, 1)
    ramp = _toon_core(nt, shadow=(0.6, 0.65, 0.85))
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    L.new(ramp.outputs[0], mul.inputs[6]); L.new(grad.outputs[0], mul.inputs[7])
    em = N.new('ShaderNodeEmission'); L.new(mul.outputs[2], em.inputs[0])
    o = N.new('ShaderNodeOutputMaterial'); L.new(em.outputs[0], o.inputs[0])
    m.use_backface_culling = False
    me.materials.append(m)
    return ob, (grad.color_ramp.elements[0], grad.color_ramp.elements[1])

def scatter(ground, inst_obj, density, scale=(0.7, 1.3), wind=0.35, wind_speed=0.6, tilt=0.15, name='scatter', mask_attr=None, keep_ground=True):
    """Geometry-nodes scatter of an object over a mesh with per-instance random yaw/scale and animated wind sway."""
    if tuple(ground.scale) != (1.0, 1.0, 1.0):  # bake object scale so density is per real square metre
        ground.data.transform(Matrix.Diagonal((*ground.scale, 1.0))); ground.scale = (1, 1, 1)
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    dist = N.new('GeometryNodeDistributePointsOnFaces'); dist.distribute_method = 'RANDOM'
    dist.inputs['Density'].default_value = density
    L.new(gi.outputs[0], dist.inputs['Mesh'])
    if mask_attr:
        na = N.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT'; na.inputs['Name'].default_value = mask_attr
        dfac = next(x for x in dist.inputs if x.name == 'Density Factor')
        L.new(na.outputs[0], dfac)
    oi = N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = inst_obj
    iop = N.new('GeometryNodeInstanceOnPoints')
    L.new(dist.outputs['Points'], iop.inputs['Points']); L.new(oi.outputs['Geometry'], iop.inputs['Instance'])
    ryaw = N.new('FunctionNodeRandomValue'); ryaw.data_type = 'FLOAT'; ryaw.inputs['Min'].default_value = 0; ryaw.inputs['Max'].default_value = 6.283
    rsc = N.new('FunctionNodeRandomValue'); rsc.data_type = 'FLOAT'; rsc.inputs['Min'].default_value = scale[0]; rsc.inputs['Max'].default_value = scale[1]
    # wind: noise(position*0.08 + time) drives a tilt around X/Y
    pos = N.new('GeometryNodeInputPosition'); tm = N.new('GeometryNodeInputSceneTime')
    sc_ = N.new('ShaderNodeVectorMath'); sc_.operation = 'SCALE'; sc_.inputs['Scale'].default_value = 0.08; L.new(pos.outputs[0], sc_.inputs[0])
    tmul = N.new('ShaderNodeMath'); tmul.operation = 'MULTIPLY'; tmul.inputs[1].default_value = wind_speed; L.new(tm.outputs['Seconds'], tmul.inputs[0])
    off = N.new('ShaderNodeCombineXYZ'); L.new(tmul.outputs[0], off.inputs['X']); L.new(tmul.outputs[0], off.inputs['Y'])
    addv = N.new('ShaderNodeVectorMath'); addv.operation = 'ADD'; L.new(sc_.outputs[0], addv.inputs[0]); L.new(off.outputs[0], addv.inputs[1])
    noi = N.new('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 1.5; L.new(addv.outputs[0], noi.inputs['Vector'])
    sub = N.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = 0.5; L.new(noi.outputs['Fac'], sub.inputs[0])
    wmul = N.new('ShaderNodeMath'); wmul.operation = 'MULTIPLY'; wmul.inputs[1].default_value = wind * 2; L.new(sub.outputs[0], wmul.inputs[0])
    wadd = N.new('ShaderNodeMath'); wadd.operation = 'ADD'; wadd.inputs[1].default_value = tilt; L.new(wmul.outputs[0], wadd.inputs[0])
    rot = N.new('ShaderNodeCombineXYZ'); L.new(wadd.outputs[0], rot.inputs['X']); L.new(ryaw.outputs[1], rot.inputs['Z'])
    L.new(rot.outputs[0], iop.inputs['Rotation']); L.new(rsc.outputs[1], iop.inputs['Scale'])
    join = N.new('GeometryNodeJoinGeometry')
    if keep_ground: L.new(gi.outputs[0], join.inputs[0])
    L.new(iop.outputs['Instances'], join.inputs[0])
    L.new(join.outputs[0], go.inputs[0])
    mod = ground.modifiers.new(name, 'NODES'); mod.node_group = ng
    return mod, wmul

def toon_tree(name, loc, scale=1.0, leaf=(0.25, 0.5, 0.18), trunk=(0.25, 0.16, 0.1), outline=0.03):
    tm, _ = toon_material(f'{name}_trunk', trunk)
    lm, _ = toon_material(f'{name}_leaf', leaf, shadow=(0.45, 0.6, 0.75))
    parts = []
    t = cyl(f'{name}_t', 0.35 * scale, 5 * scale, (loc[0], loc[1], loc[2] + 2.5 * scale), tm, verts=10); parts.append(t)
    rnd = random.Random(hash(name) & 0xffff)
    for i in range(7):
        r = (1.6 + rnd.random() * 1.2) * scale
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(loc[0] + rnd.uniform(-1.8, 1.8) * scale, loc[1] + rnd.uniform(-1.8, 1.8) * scale, loc[2] + (5 + rnd.uniform(0, 3)) * scale))
        b = bpy.context.active_object; b.name = f'{name}_l{i}'; b.data.materials.append(lm)
        d = b.modifiers.new('bumps', 'DISPLACE'); tex = bpy.data.textures.new(f'{name}_n{i}', 'CLOUDS'); tex.noise_scale = 0.6 * scale; d.texture = tex; d.strength = 0.5 * scale
        for p in b.data.polygons: p.use_smooth = True
        parts.append(b)
    for p in parts: add_outline(p, outline * scale)
    return parts

def cumulus(name, loc, scale=20.0, lit=(1.0, 0.98, 0.95), shade=(0.62, 0.68, 0.9), puffs=12, seed=0, mat=None):
    m, col = mat if mat else toon_material(f'{name}_m', lit, shadow=shade)
    rnd = random.Random(seed); parts = []
    for i in range(puffs):
        r = scale * rnd.uniform(0.35, 0.7)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(loc[0] + rnd.uniform(-1.2, 1.2) * scale, loc[1] + rnd.uniform(-0.4, 0.4) * scale, loc[2] + rnd.uniform(0, 0.9) * scale * (1 - abs(i - puffs / 2) / puffs)))
        b = bpy.context.active_object; b.name = f'{name}_{i}'; b.data.materials.append(m)
        for p in b.data.polygons: p.use_smooth = True
        parts.append(b)
    return parts, col

def schedule(char, song, segs, hide_outside=True):
    """Blocking for one character across scenes. segs: dicts t0,t1,clip, path=[(t,x,y,z,rot)], speed, offset.
    Holds position until each cut, teleports between scenes, and hides the character outside its segments."""
    root = char.root; root.rotation_mode = 'XYZ'
    last = None
    for sg in segs:
        t0, t1 = sg['t0'], sg['t1']
        char.clip(sg['clip'], t0, t1, song, speed=sg.get('speed', 1.0), offset=sg.get('offset', 0.0), blend=sg.get('blend', 0.05))
        path = sg['path']
        if last is not None:
            x, y, z, r = last
            root.location = (x, y, z); root.keyframe_insert('location', frame=song.f(path[0][0]) - 1)
            root.rotation_euler = (root.rotation_euler.x, 0, r); root.keyframe_insert('rotation_euler', frame=song.f(path[0][0]) - 1)
        for t, x, y, z, r in path:
            root.location = (x, y, z); root.keyframe_insert('location', frame=song.f(t))
            root.rotation_euler = (root.rotation_euler.x, 0, r); root.keyframe_insert('rotation_euler', frame=song.f(t))
        last = path[-1][1:]
    if root.animation_data and root.animation_data.action:
        for fc in fcurves(root.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    if hide_outside:
        for m in char.meshes:
            if m.hide_render and not m.animation_data: continue
            m.hide_render = True; m.keyframe_insert('hide_render', frame=1)
            for sg in segs:
                m.hide_render = False; m.keyframe_insert('hide_render', frame=song.f(sg['t0']))
                m.hide_render = True; m.keyframe_insert('hide_render', frame=song.f(sg['t1']))

def mat_paper(name, color, rough=0.88, bump=0.25, fiber=60.0, sss=0.0):
    """Handmade-miniature material: matte paper/card with fibre bump (stop-motion diorama look)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; N, L = nt.nodes, nt.links
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (0.3, 0.3, 0.3)
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = fiber; n.inputs['Detail'].default_value = 8
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.02
    L.new(n.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m, b.inputs['Base Color']
