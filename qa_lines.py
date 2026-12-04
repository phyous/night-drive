"""Line-level check using the API's word timestamps as windows."""
import sys, re, json, difflib, subprocess, numpy as np, mlx_whisper
NUM = {'99': 'ninety nine', '31': 'thirty one', '47': 'forty seven', '214': 'two fourteen', '2:14': 'two fourteen', '815': 'eight fifteen', '8:15': 'eight fifteen', '9%': 'nine percent', '9': 'nine'}
def words(s):
    s = s.lower().replace('-', ' ')
    for k, v in NUM.items(): s = re.sub(rf'(?<![\w:]){re.escape(k)}(?![\w%])' if k[-1] != '%' else re.escape(k), v, s)
    return re.findall(r"[a-z']+", s)
for slug in sys.argv[1:]:
    f = next((a for a in sys.argv if a.endswith('.mp3') and slug in a), f'media/{slug}.mp3')
    d = json.load(open(f'data/{slug}.json'))
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'quiet', '-i', f, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    bad = 0
    for L in d['lines']:
        text = ' '.join(w['w'] for w in L['words'])
        seg = x[int((L['start'] - 0.6) * 16000):int((L['end'] + 0.6) * 16000)]
        r = mlx_whisper.transcribe(seg, path_or_hf_repo='mlx-community/whisper-large-v3-turbo', language='en', condition_on_previous_text=False)
        heard = ' '.join(g['text'] for g in r['segments']).strip()
        a, b = words(text), words(heard)
        sc = sum(m.size for m in difflib.SequenceMatcher(None, a, b).get_matching_blocks()) / max(1, len(a))
        bad += sc < 0.6
        print(f"{'!!' if sc < 0.6 else '  '} {int(L['start']//60)}:{int(L['start']%60):02d} {sc:4.0%} {text[:60]:60s} | {heard[:60]}", flush=True)
    print(f'== {slug}: {bad} unclear lines of {len(d["lines"])}\n', flush=True)
