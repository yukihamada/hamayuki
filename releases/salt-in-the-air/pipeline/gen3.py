"""Generate replacement second-half tracks for HAMAYUKI Sessions #01 (teai media API, MUREKA).
Targets the measured weakness of tracks 17-24: too bright (centroid 430-480 Hz),
too flat (spectral flux 0.71-0.78), too little dynamics (2.3-3.4), thinner sub bass.
Prompts aim for warm/dark timbre, strong evolving arrangement, big builds/breakdowns,
thick sub bass. Records request ids in a ledger before generating for safe retry."""
import json, os, time, pathlib, urllib.request

API = 'https://api.teai.io'
KEY = os.environ['TEAI_API_KEY']
OUT = pathlib.Path(__file__).parent / 'raw'
OUT.mkdir(exist_ok=True)
LEDGER = OUT / 'ledger.json'
H = {'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'}

# 4 replacements for the flattest second-half tracks (uplift, moonrise-run, handover, last-wave)
LY = "[Hook]\nSalt in the air, we come alive\nPacific light, don't say goodbye\n[Hook]\nSalt in the air, we come alive\nHold the night, hold the tide"
TRACKS = [
    ('r3-a', 'Melodic afro house, 123 BPM, Keinemusik style hypnotic groove, with a clear lead VOCAL hook. A breathy, soulful female singer sings the hook clearly and it repeats all through the track: "Salt in the air, we come alive / Pacific light, don\'t say goodbye". Lead motif: a bright ukulele riff, clearly audible, answered by Hawaiian slide steel guitar. Organic percussion up front: congas, bongos, shakers, rimshots, rolling toms. Rubbery mid bassline, dry punchy kick and a deep, heavy sub bass. The kick and congas play from the very first beat: 32-bar drums-and-percussion DJ intro, then the ukulele riff, then the vocal hook. Breakdown with only the vocal and ukulele and a big chord change, long build with toms, hard-hitting drop with a new counter-melody, small changes every 8 bars, 32-bar drums DJ outro. Sunset over the Pacific, euphoric, hypnotic.'),
    ('r3-b', 'Melodic afro house, 123 BPM, Keinemusik style hypnotic groove, with a clear lead VOCAL hook. A breathy, soulful female singer sings the hook clearly and it repeats all through the track: "Salt in the air, we come alive / Pacific light, don\'t say goodbye". Lead motif: a bright ukulele riff, clearly audible, answered by Hawaiian slide steel guitar. Organic percussion up front: congas, bongos, shakers, rimshots, rolling toms. Rubbery mid bassline, dry punchy kick and a deep, heavy sub bass. The kick and congas play from the very first beat: 32-bar drums-and-percussion DJ intro, then the ukulele riff, then the vocal hook. Breakdown with only the vocal and ukulele and a big chord change, long build with toms, hard-hitting drop with a new counter-melody, small changes every 8 bars, 32-bar drums DJ outro. Sunset over the Pacific, euphoric, hypnotic.'),
]

def post(path, body):
    r = urllib.request.Request(API + path, data=json.dumps(body).encode(), headers=H)
    return json.load(urllib.request.urlopen(r, timeout=30))

def get(path):
    return urllib.request.urlopen(urllib.request.Request(API + path, headers={'Authorization': 'Bearer ' + KEY}), timeout=30)

ledger = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}
for name, prompt in TRACKS:
    f = OUT / f'{name}.mp3'
    if f.exists() and f.stat().st_size > 10000:
        print(name, 'exists'); continue
    mid = ledger.get(name, {}).get('music_id')
    if not mid:
        g = post('/api/v1/media/music', {'prompt': prompt, 'type': 'music', 'duration': 60, 'lyrics': LY})
        mid = g['music_id']
        ledger[name] = {'music_id': mid, 'credits': g.get('credits_used'), 'prompt': prompt}
        LEDGER.write_text(json.dumps(ledger, ensure_ascii=False, indent=1))
        print(name, 'queued', mid, g.get('credits_used'), 'cr')
    for _ in range(120):
        g = json.load(get('/api/v1/media/music/' + mid))
        if g.get('status') in ('completed', 'complete', 'succeeded'): break
        if g.get('status') in ('failed', 'error'): raise SystemExit(f'{name} {g}')
        time.sleep(5)
    url = g.get('audio_url')
    if not url: raise SystemExit(f'{name} no audio_url {g}')
    data = get(url.replace(API, '') if url.startswith(API) else url) if False else urllib.request.urlopen(url, timeout=60).read()
    f.write_bytes(data); print(name, len(data), 'bytes', ledger[name]['credits'], 'cr')
print('done')
