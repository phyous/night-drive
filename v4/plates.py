#!/usr/bin/env python3
"""Rear-projection compositor: real CC0 car-interior photos in front, the rendered 3D highway through the windshield.
The photo is graded to night and relit per frame: sodium lamp sweeps timed to the 3D lamp positions, oncoming headlight flashes,
light wrap from the window, slow push + handheld drift.  usage: plates.py <frames_dir> [frame ...]"""
import sys, os, json, math, glob
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

V4 = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(V4, 'timing.json')))
POS = {int(k): v for k, v in T['pos'].items()}
LAMPS = np.array(T['lamps'])
W, H = 1920, 1080
FPS = 24
# framing: zoom (1 = cover-fit), centre offset in plate px fraction, sweep direction (image-space unit vector the light travels)
CFG = dict(ots2=dict(zoom=1.05, cx=0.47, cy=0.47, push=0.035, sweep=(0.1, 1.0), onc=(-1.0, -0.2), dash=(0.66, 0.66, 0.5)),
           ots=dict(zoom=1.06, cx=0.50, cy=0.46, push=0.035, sweep=(0.25, 1.0), onc=(-1.0, -0.2), dash=(0.7, 0.7, 0.3)),
           hand=dict(zoom=1.04, cx=0.52, cy=0.50, push=0.03, sweep=(0.0, 1.0), onc=(-1.0, 0.0), dash=(0.62, 0.95, 0.9)),
           back=dict(zoom=1.08, cx=0.50, cy=0.44, push=0.04, sweep=(0.35, 1.0), onc=(-1.0, -0.3), dash=(0.72, 0.85, 0.5)))
DASH = np.array([0.25, 0.7, 1.0])
FEATHER = dict(back=5.0, ots2=2.0, hand=1.5, ots=1.5)
_rng = np.random.default_rng(7)
DIM = {}
if os.path.exists(os.path.join(V4, 'plates', 'ots2_dim.npy')): DIM['ots2'] = gaussian_filter(np.load(os.path.join(V4, 'plates', 'ots2_dim.npy')).astype(np.float32), 12)
SMUDGE = gaussian_filter(_rng.random((H, W)).astype(np.float32), 3.0); SMUDGE = np.clip((SMUDGE - SMUDGE.mean()) / SMUDGE.std() * 0.5 + 0.5, 0, 1) ** 2
SODIUM = np.array([1.0, 0.5, 0.18])
COOL = np.array([0.55, 0.72, 1.0])

def lin(a): return np.power(np.clip(a, 0, 1), 2.2)
def srgb(a): return np.power(np.clip(a, 0, 1), 1 / 2.2)
def ss(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

_cache = {}
def plate(name):
    if name not in _cache:
        im = np.asarray(Image.open(os.path.join(V4, 'plates', f'{name}.jpg')).convert('RGB')).astype(np.float32) / 255
        win = gaussian_filter(np.load(os.path.join(V4, 'plates', f'{name}_win.npy')).astype(np.float32), FEATHER.get(name, 1.5))
        _cache[name] = (im, win)
    return _cache[name]

def warp(img, name, f, shot):
    """cover-fit + slow push + smooth handheld drift, sampled with bilinear interpolation."""
    c = CFG[name]; ph, pw = img.shape[:2]
    k = (f - shot['f0']) / max(1, shot['f1'] - shot['f0'])
    zoom = c['zoom'] * (1 + c['push'] * k)
    scale = max(W / pw, H / ph) * zoom                          # output px per plate px
    t = f / FPS
    jx = 3.0 * math.sin(t * 2.3 + 1.1) + 1.6 * math.sin(t * 5.9) + 0.9 * math.sin(t * 13.1)
    jy = 2.2 * math.sin(t * 2.9 + 0.4) + 1.4 * math.sin(t * 7.3 + 2) + 1.2 * math.sin(t * 17.0)   # road buzz
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sx = (xx - W / 2 + jx) / scale + c['cx'] * pw
    sy = (yy - H / 2 + jy) / scale + c['cy'] * ph
    chans = [map_coordinates(img[..., i], [sy, sx], order=1, mode='nearest') for i in range(img.shape[2])] if img.ndim == 3 else \
            [map_coordinates(img, [sy, sx], order=1, mode='nearest')]
    return np.stack(chans, -1)

def lamp_light(f):
    """0..1 intensity of overhead sodium light in the cabin + where the pool sits (-1 ahead .. +1 behind)."""
    y = POS.get(f, 0.0)
    d = LAMPS - y                                               # metres ahead of the car
    near = d[(d > -12) & (d < 22)]
    out = []
    for di in near:
        inten = math.exp(-((di - 1.5) / 7.0) ** 2)
        out.append((inten, np.clip(-di / 10.0, -1.4, 1.4)))
    return out

def oncoming(t):
    v = 0.0
    for tp in T['oncoming']:
        dt = tp - t                                             # seconds until it passes
        if -0.15 < dt < 1.6: v = max(v, (1 - dt / 1.6) ** 2.2 if dt > 0 else 1 - (-dt / 0.15))
    return v

def comp(bg_path, f, shot):
    name = shot['plate']; img, win = plate(name)
    rgbw = np.concatenate([img, win[..., None]], -1)
    pw_ = warp(rgbw, name, f, shot); p, a = pw_[..., :3], np.clip(pw_[..., 3], 0, 1)
    bg = lin(np.asarray(Image.open(bg_path).convert('RGB')).astype(np.float32) / 255)
    bg = np.stack([gaussian_filter(bg[..., i], 2.2) for i in range(3)], -1)        # windshield world slightly soft: focus is on her
    L = lin(p); L = L / (1 + L * 1.6); lum = L @ np.array([0.3, 0.59, 0.11])      # roll off the daylight highlights
    L = lum[..., None] + (L - lum[..., None]) * 0.55                            # daylight saturation → night
    if name in DIM: L = L * (1 - 0.85 * warp(DIM[name][..., None], name, f, shot))
    c = CFG[name]
    # night grade: ~3.5 stops down, cool ambient, keep a trace of the original highlights as rim
    night = L * 0.06 * COOL + L * ss(lum, 0.35, 0.9)[..., None] * 0.07 * np.array([1.0, 0.86, 0.72])
    # sodium sweeps
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = c['sweep']; nrm = math.hypot(dx, dy); dx, dy = dx / nrm, dy / nrm
    coord = ((xx - W / 2) * dx + (yy - H / 2) * dy) / (H / 2)                   # -1 (front) .. 1 (back)
    light = np.zeros((H, W), np.float32)
    for inten, where in lamp_light(f):
        light += inten * np.exp(-((coord - where) / 0.55) ** 2)
    night += L * light[..., None] * SODIUM * 0.9
    # oncoming headlights: cold flash from the left/front
    o = oncoming(f / FPS)
    if o > 0:
        ox, oy = c['onc']; g = ss(((xx - W / 2) * ox + (yy - H / 2) * oy) / (W / 2), -0.6, 1.0)
        night += L * (o * 1.3 * g)[..., None] * np.array([0.85, 0.92, 1.0])
    # instrument glow: cyan underlight from the dash
    dxp, dyp, dr = c['dash']; dd = ((xx / W - dxp) ** 2 + ((yy / H - dyp) * H / W) ** 2) / (dr * 0.5) ** 2
    night += L * (np.exp(-dd) * 0.55)[..., None] * DASH
    # light wrap: the bright world bleeds over the edges of the interior
    wrap = np.stack([gaussian_filter(bg[..., i] * a, 28) for i in range(3)], -1) * (1 - a)[..., None] * 0.9
    night = np.maximum(night - 0.0025, 0) * 1.03                                  # true black floor
    out = bg * a[..., None] + (night + wrap) * (1 - a)[..., None]
    # faint windshield reflection of the dash glow on the glass
    lamp_now = sum(i for i, _ in lamp_light(f))
    out += a[..., None] * (0.02 * lamp_now) * np.array([1.0, 0.62, 0.3])   # glass catching the sodium
    out += a[..., None] * 0.01 * np.array([0.3, 0.6, 1.0])
    return Image.fromarray((srgb(out) * 255 + np.random.rand(H, W, 1) * 1.0).clip(0, 255).astype(np.uint8))

def run(frames_dir, frames=None):
    for shot in T['shots']:
        if shot['kind'] != 'plate': continue
        for f in range(shot['f0'], shot['f1'] + 1):
            if frames and f not in frames: continue
            for pat in (f'f_{f:04d}.jpg', f's_{f:04d}.jpg'):
                src = os.path.join(frames_dir, pat)
                if os.path.exists(src):
                    raw = src.replace('.jpg', '.bg.jpg')
                    if not os.path.exists(raw): os.rename(src, raw)
                    comp(raw, f, shot).save(src, quality=95); print('plate', name_ := shot['plate'], f, flush=True)

if __name__ == '__main__':
    d = sys.argv[1]; fr = [int(x) for x in sys.argv[2:]] or None
    run(d, fr)
