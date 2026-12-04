#!/usr/bin/env python3
"""Assemble the Night Drive III site: captions (WebVTT from sung-word timestamps), MP3s, track manifest, index.html."""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
TRACKS = [
    ('louder-than-the-music', 'Comic book', 'Spider-Verse halftone, ink lines, animated on twos', '#ff2e88'),
    ('still-think-about-it', 'Stop-motion diorama', 'Tilt-shift miniature, papercraft sets, toy plane on a rod', '#ffb347'),
    ('last-time', 'Ghibli anime', 'Hand-painted skies, cel shading, lanterns', '#8fd3ff'),
    ('lights-on', 'Neon club', 'Volumetric haze, lasers, the house lights freeze the room', '#39ffb0'),
    ('ninety-nine-miles', 'Anamorphic cinema', '2.39:1, teal & orange, midnight to sunrise', '#ff6a3d'),
]

def ts(t):
    h, r = divmod(max(0.0, t), 3600); m, s = divmod(r, 60)
    return f'{int(h):02d}:{int(m):02d}:{s:06.3f}'

manifest = []
for slug, style, blurb, color in TRACKS:
    d = json.load(open(os.path.join(ROOT, 'data', f'{slug}.json')))
    vtt = ['WEBVTT', '']
    for i, L in enumerate(d['lines']):
        nxt = d['lines'][i + 1]['start'] if i + 1 < len(d['lines']) else L['end'] + 2
        vtt += [f"{ts(L['start'] - 0.15)} --> {ts(min(L['end'] + 1.0, nxt - 0.05))}", ' '.join(w['w'] for w in L['words']), '']
    open(os.path.join(SITE, 'captions', f'{slug}.vtt'), 'w').write('\n'.join(vtt))
    shutil.copy(os.path.join(ROOT, 'media', f'{slug}.mp3'), os.path.join(SITE, 'media', f'{slug}.mp3'))
    ready = os.path.exists(os.path.join(SITE, 'video', slug, 'index.m3u8'))
    manifest.append(dict(slug=slug, title=d['title'], desc=d['desc'], story=d['story'], style=style, blurb=blurb, color=color,
                         duration=round(d['duration']), ready=ready))
json.dump(manifest, open(os.path.join(SITE, 'tracks.json'), 'w'), indent=1)
print('\n'.join(f"{m['title']:24s} {'ready' if m['ready'] else 'rendering'}" for m in manifest))
