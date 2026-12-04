#!/usr/bin/env python3
"""Spider-Verse style print pass: vibrance, posterized tones, rotated halftone dots in the shadows,
off-register colour plates and ink edges. comic.py <in_dir> <out_dir>"""
import sys, os, numpy as np
from multiprocessing import Pool
from PIL import Image
SRC, DST = sys.argv[1], sys.argv[2]
os.makedirs(DST, exist_ok=True)
_grid = {}
def grid(h, w, spacing=7.0, ang=0.785):
    if (h, w) not in _grid:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        u = (x * np.cos(ang) - y * np.sin(ang)) / spacing; v = (x * np.sin(ang) + y * np.cos(ang)) / spacing
        _grid[(h, w)] = np.sqrt((u - np.round(u)) ** 2 + (v - np.round(v)) ** 2)  # 0..0.707 distance to dot centre (cells)
    return _grid[(h, w)]
def process(name):
    out = os.path.join(DST, name)
    if os.path.exists(out): return
    im = np.asarray(Image.open(os.path.join(SRC, name)).convert('RGB')).astype(np.float32) / 255
    h, w, _ = im.shape
    im = np.clip(im ** 0.72 * 1.12, 0, 1)                                   # lift into print range
    m = float((im @ np.array([0.3, 0.59, 0.11], np.float32)).mean())
    if m < 0.26: im = np.clip(im ** (np.log(0.3) / np.log(max(m, 0.02))), 0, 1)       # auto-expose dark frames
    elif m > 0.62: im = im * (0.62 / m) + (1 - 0.62 / m) * im ** 3                    # tame blown-out frames
    lum = im @ np.array([0.3, 0.59, 0.11], np.float32)
    mean = lum[..., None]; im = np.clip(mean + (im - mean) * 1.7, 0, 1)      # punchy saturation
    im = np.round(im * 4) / 4 * 0.65 + im * 0.35                             # 4-level posterize
    lum = im @ np.array([0.3, 0.59, 0.11], np.float32)
    big = grid(h, w, 10.0, 0.785); small = grid(h, w, 6.0, 0.26)
    r = 0.5 * np.sqrt(np.clip(1 - lum / 0.45, 0, 1))                         # shadow dots (magenta-black ink)
    dots = (big < r).astype(np.float32)[..., None]
    ink = np.array([0.18, 0.02, 0.2], np.float32)
    im = im * (1 - dots) + ink * dots
    mid = ((lum > 0.35) & (lum < 0.8)).astype(np.float32)[..., None] * (small < 0.22).astype(np.float32)[..., None]
    im = im * (1 - 0.18 * mid) + np.array([0.0, 0.55, 0.9], np.float32) * 0.18 * mid   # cyan Ben-Day in midtones
    l2 = im @ np.array([0.3, 0.59, 0.11], np.float32)
    gx = np.abs(np.diff(l2, axis=1, append=l2[:, -1:])); gy = np.abs(np.diff(l2, axis=0, append=l2[-1:, :]))
    edge = np.clip((gx + gy - 0.09) * 6, 0, 1)
    edge = np.maximum(edge, np.roll(edge, 1, axis=1))                        # thicker ink line
    im = im * (1 - 0.9 * edge[..., None])
    im[..., 0] = np.roll(im[..., 0], 4, axis=1); im[..., 2] = np.roll(im[..., 2], -3, axis=0)
    Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(out, quality=92)
if __name__ == '__main__':
    files = sorted(f for f in os.listdir(SRC) if f.endswith('.jpg'))
    with Pool(10) as p: p.map(process, files, chunksize=16)
    print('comic frames', len(files))
