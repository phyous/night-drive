#!/usr/bin/env python3
"""Audio → video timing data: 60fps band energies, kick envelope, beat grid, sections, timed lyric lines."""
import base64, json, re, subprocess, sys, numpy as np
from songs import SONGS

SR, FPS = 22050, 60
HOP = SR // FPS  # 367.5 -> use float hop via framing
def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32)

def bands(x):
    n = int(len(x) / SR * FPS); win = 2048; w = np.hanning(win)
    freqs = np.fft.rfftfreq(win, 1 / SR)
    edges = {'sub': (30, 110), 'low': (110, 400), 'mid': (400, 2500), 'high': (2500, 10000)}
    idx = {k: (freqs >= a) & (freqs < b) for k, (a, b) in edges.items()}
    xp = np.pad(x, (win, win)); out = {k: np.zeros(n) for k in edges}; spec_prev = None; flux = np.zeros(n)
    for i in range(n):
        c = int(i * SR / FPS) + win; seg = xp[c - win // 2:c + win // 2] * w
        mag = np.abs(np.fft.rfft(seg))
        for k in edges: out[k][i] = np.sqrt((mag[idx[k]] ** 2).mean())
        lm = np.log1p(mag[idx['sub']].sum())
        flux[i] = max(0, lm - spec_prev) if spec_prev is not None else 0; spec_prev = lm
    return out, flux

def norm(a, pct=98):
    a = a / (np.percentile(a, pct) + 1e-9); return np.clip(a, 0, 1)

def smooth(a, att, rel):
    y = np.zeros_like(a); v = 0
    for i, s in enumerate(a):
        v += (s - v) * (att if s > v else rel); y[i] = v
    return y

def beat_grid(onset, bpm, n):
    best = None
    for mult in (1.0,):
        for b in np.linspace(bpm * 0.96, bpm * 1.04, 161):
            P = FPS * 60 / (b * mult)
            k = np.arange(0, n / P)
            for ph in np.linspace(0, P, 48, endpoint=False):
                pos = (ph + k * P).astype(int); pos = pos[pos < n]
                sc = onset[pos].mean()
                if best is None or sc > best[0]: best = (sc, P, ph, b)
    _, P, ph, b = best
    beats = [(ph + k * P) / FPS for k in range(int((n - ph) / P) + 1)]
    return b, beats

TYPES = {'intro': 'intro', 'verse': 'verse', 'pre': 'build', 'build': 'build', 'chorus': 'chorus', 'hook': 'chorus',
         'drop': 'drop', 'bridge': 'bridge', 'breakdown': 'bridge', 'outro': 'outro'}

def sections_and_lines(song, words):
    secs, lines, t, wi = [], [], 0.0, 0
    words = list(words)
    for c in song['chunks']:
        head, *rest = c['text'].split('\n')
        name = head.strip('[]'); key = re.split(r'[\s-]', name.lower())[0]
        dur = c['duration_ms'] / 1000
        secs.append({'name': name, 'type': TYPES.get(key, 'verse'), 'start': round(t, 3), 'end': round(t + dur, 3)})
        for line in rest:
            toks = line.split()
            ws = words[wi:wi + len(toks)]; wi += len(toks)
            if line.startswith('{'): continue
            ws = [{'w': w['word'], 's': w['start_ms'] / 1000, 'e': w['end_ms'] / 1000} for w in ws if w['end_ms'] > 0]
            if ws: lines.append({'sec': len(secs) - 1, 'start': ws[0]['s'], 'end': ws[-1]['e'], 'words': ws})
        t += dur
    return secs, lines, wi

def b64(a): return base64.b64encode((np.clip(a, 0, 1) * 255).astype(np.uint8).tobytes()).decode()

if __name__ == '__main__':
    for s in SONGS:
        if len(sys.argv) > 1 and s['slug'] not in sys.argv[1:]: continue
        meta = json.load(open(f"media/{s['slug']}.json"))
        x = load(f"media/{s['slug']}.mp3"); dur = len(x) / SR
        bd, flux = bands(x)
        n = len(flux)
        kick = norm(flux, 99); kick_env = smooth(kick, 0.9, 0.12)
        e = {k: smooth(norm(v), 0.5, 0.08) for k, v in bd.items()}
        bpm, beats = beat_grid(norm(flux, 99), s['bpm'], n)
        secs, lines, used = sections_and_lines(s, meta['words_timestamps'])
        assert used == len(meta['words_timestamps']), f"{s['slug']}: token mismatch {used} vs {len(meta['words_timestamps'])}"
        out = dict(slug=s['slug'], title=s['title'], desc=s['desc'], story=s['story'], scene=s['scene'], chop=s['chop'],
                   duration=round(dur, 3), fps=FPS, bpm=round(bpm, 2), beats=[round(b, 3) for b in beats],
                   sections=secs, lines=lines, env={k: b64(v) for k, v in e.items()}, kick=b64(kick_env))
        json.dump(out, open(f"data/{s['slug']}.json", 'w'), separators=(',', ':'))
        drops = [f"{x['start']:.0f}s" for x in secs if x['type'] == 'drop']
        print(f"{s['slug']:20s} {dur:6.1f}s bpm {bpm:6.2f} beats {len(beats)} lines {len(lines)} drops at {drops}", flush=True)
