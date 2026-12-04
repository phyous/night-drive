import sys, glob
from PIL import Image, ImageDraw
pat, out, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3
fs = sorted(glob.glob(pat)); W, H = 480, 270
s = Image.new('RGB', (W * cols, H * ((len(fs) + cols - 1) // cols)))
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGB').resize((W, H)); d = ImageDraw.Draw(im)
    lab = f.split('_')[-1].replace('.jpg', '').lstrip('0') + 's'; d.rectangle((0, 0, 60, 16), fill=(0, 0, 0)); d.text((4, 2), lab, fill=(255, 255, 0))
    s.paste(im, ((i % cols) * W, (i // cols) * H))
s.save(out, quality=85)
