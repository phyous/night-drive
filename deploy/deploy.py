#!/usr/bin/env python3
"""Deploy the site to Cloudflare in small batches (large single uploads EPIPE on this network).
Uploads are content-addressed, so each step only sends the newly allowed files."""
import os, subprocess, glob
DEP = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(os.path.dirname(DEP), 'site')
IGN = os.path.join(SITE, '.assetsignore'); BASE = ['build_site.py', '.DS_Store']
songs = sorted(os.path.basename(p) for p in glob.glob(os.path.join(SITE, 'video', '*')) if os.path.isdir(p))
batches = [(s, d) for s in songs for d in range(10) if glob.glob(os.path.join(SITE, 'video', s, f's_0{d}*.ts'))]
def run(allowed):
    pats = [f'video/{s}/s_0{d}*.ts' for s, d in batches if (s, d) not in allowed]
    open(IGN, 'w').write('\n'.join(BASE + pats) + '\n')
    out = subprocess.run(['npx', 'wrangler', 'deploy'], cwd=DEP, capture_output=True, text=True).stdout
    return next((l for l in out.splitlines() if 'Success' in l or 'ERROR' in l), out[-300:])
allowed = set()
print('base:', run(allowed))
for b in batches:
    allowed.add(b)
    for attempt in range(3):
        r = run(allowed)
        if 'Success' in r: break
    print(b, r)
open(IGN, 'w').write('\n'.join(BASE) + '\n')
