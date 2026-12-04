#!/usr/bin/env python3
"""Generate songs via ElevenLabs /v1/music/detailed (audio + word timestamps). Key read from the ELEVENLABS_API_KEY environment variable."""
import email, json, os, sys, time, urllib.request, urllib.error
from songs import SONGS

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "media")
os.makedirs(OUT, exist_ok=True)
KEY = os.environ.get('ELEVENLABS_API_KEY') or sys.exit('set ELEVENLABS_API_KEY')

def generate(song, take=1, seed=None):
    body = {'model_id': 'music_v2_5', 'composition_plan': {'chunks': song['chunks']}, 'with_timestamps': True}
    if seed is not None: body['seed'] = seed
    req = urllib.request.Request('https://api.elevenlabs.io/v1/music/detailed?output_format=mp3_44100_192', method='POST',
                                 data=json.dumps(body).encode(), headers={'xi-api-key': KEY, 'Content-Type': 'application/json'})
    for attempt in range(4):
        try:
            r = urllib.request.urlopen(req, timeout=600); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:400]
            if e.code == 429 and attempt < 3: time.sleep(20); continue
            raise SystemExit(f"{song['slug']}: HTTP {e.code} {msg}")
    raw = r.read()
    msg = email.message_from_bytes(b'Content-Type: ' + r.headers['Content-Type'].encode() + b'\r\n\r\n' + raw)
    meta, audio = None, None
    for part in msg.walk():
        ct = part.get_content_type()
        if ct == 'application/json': meta = json.loads(part.get_payload(decode=True))
        elif ct.startswith('audio/'): audio = part.get_payload(decode=True)
    base = os.path.join(OUT, f"{song['slug']}-take{take}")
    open(base + '.mp3', 'wb').write(audio)
    meta['song_id'] = r.headers.get('song-id')
    json.dump(meta, open(base + '.json', 'w'), indent=1)
    return base, len(meta.get('words_timestamps') or [])

if __name__ == '__main__':
    take = int(os.environ.get('TAKE', 1)); seed = os.environ.get('SEED')
    for s in SONGS:
        if s['slug'] in sys.argv[1:]:
            print(generate(s, take, int(seed) if seed else None), flush=True)
