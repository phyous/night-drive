"""Window (key) masks for the photo plates: 1 = replace with the 3D world, 0 = keep the photo."""
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
def load(n):
    im = np.asarray(Image.open(f'{n}.jpg').convert('RGB')).astype(np.float32) / 255
    sub = np.asarray(Image.open(f'{n}_subject.png').convert('L').resize((im.shape[1], im.shape[0]))).astype(np.float32) / 255
    return im, sub
def poly(shape, polys):   # polygons in 640x427 preview coords
    m = Image.new('L', (shape[1], shape[0]), 0); d = ImageDraw.Draw(m); k = shape[1] / 640
    for p in polys: d.polygon([(x * k, y * k) for x, y in p], fill=255)
    return np.asarray(m).astype(np.float32) / 255
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
M = {}
im, sub = load('ots'); lum = im @ [0.3, 0.59, 0.11]
roi = poly(im.shape, [[(330, 70), (515, 60), (640, 18), (640, 175), (600, 200), (560, 214), (420, 224), (330, 228)],
                      [(60, 80), (165, 85), (165, 200), (100, 262), (60, 250)]])
M['ots'] = (im, roi * ss(lum, 0.28, 0.5) * (1 - ss(sub, 0.3, 0.7)))
im, sub = load('hand'); r, g, b = im[..., 0], im[..., 1], im[..., 2]
skin = ss(r - b, 0.08, 0.18) * ss(r - g, 0.02, 0.08)
yy = np.arange(im.shape[0])[:, None] / im.shape[0] * 427; skin = skin * (yy > 165)
roi = poly(im.shape, [[(25, 0), (640, 0), (640, 236), (480, 234), (300, 234), (120, 238), (70, 200), (35, 80)]])
M['hand'] = (im, roi * (1 - skin) * (1 - ss(sub, 0.3, 0.7)))
im, sub = load('back')
roi = poly(im.shape, [[(200, 18), (425, 18), (445, 120), (435, 216), (200, 216)], [(440, 0), (507, 0), (507, 216), (440, 216)]])
M['back'] = (im, roi * (1 - ss(sub, 0.3, 0.7)))
im, sub = load('ots2')
roi = poly(im.shape, [[(185, 88), (330, 92), (560, 82), (575, 95), (562, 250), (470, 250), (420, 246), (336, 236), (300, 229), (240, 229), (200, 236), (185, 200)]])
mirror = poly(im.shape, [[(362, 126), (476, 126), (476, 166), (430, 168), (418, 182), (404, 168), (362, 166)]])
M['ots2'] = (im, roi * (1 - ss(sub, 0.3, 0.7)))
np.save('ots2_dim.npy', poly(im.shape, [[(440, 280), (540, 262), (575, 300), (575, 427), (430, 427)]]))
if __name__ == '__main__':
    tiles = []
    for n, (im, win) in M.items():
        wb = np.asarray(Image.fromarray((win * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32) / 255
        np.save(f'{n}_win.npy', wb)
        vis = im * (1 - wb[..., None]) + np.array([0, 1, 0.3]) * wb[..., None]
        tiles.append(Image.fromarray((vis * 255).astype(np.uint8)).resize((640, 427)))
    s = Image.new("RGB", (640 * len(tiles), 427)); [s.paste(t, (i * 640, 0)) for i, t in enumerate(tiles)]; s.save('maskcheck.jpg')
