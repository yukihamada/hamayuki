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
    ('r2-a', 'Melodic afro house, 123 BPM, Keinemusik style hypnotic groove, with a clear lead VOCAL hook. '
        'A breathy, soulful female singer sings the hook clearly and it repeats all through the track: '
        '"Salt in the air, we come alive / Pacific light, don\'t say goodbye". '
        'Organic percussion up front: congas, bongos, shakers, rimshots, rolling toms. Rubbery mid bassline, dry punchy kick, deep sub. '
        'Signature motif: Hawaiian steel guitar slides and slack-key guitar plucks answering the vocal. Distant ocean waves. '
        '32-bar percussion-only DJ intro, vocal hook enters, breakdown with the vocal and steel guitar alone and a big chord change, '
        'long build, hard-hitting drop with a new counter-melody, small changes every 8 bars, 32-bar percussion DJ outro. Sunset, euphoric, hypnotic.'),
    ('r2-b', 'Afro house, 122 BPM, chant-driven like a current Beatport number one. Hypnotic organic percussion (djembe, congas, '
        'shakers, log drum), disco-leaning bassline with octave jumps. A strong male lead vocal and crowd call-and-response chant, '
        'sung clearly in English: lead "Salt in the air", crowd "we come alive"; lead "Pacific light", crowd "don\'t say goodbye". '
        'Slack-key guitar riff and ukulele strums as the melodic motif. 32-bar percussive intro and outro for DJs, '
        'breakdown with only chant and slack-key guitar, tension build with toms, massive warm drop. Evolves every 8 bars. Sunset on the beach.'),
    ('r2-c', 'Melodic house, 123 BPM, deep and hypnotic, sunset over the Pacific. Clear female vocal hook sung softly and repeated: '
        '"Salt in the air, we come alive / Pacific light, don\'t say goodbye". Ukulele riff and slide steel guitar as the lead motif, '
        'congas and shakers, warm analog arpeggio slowly opening, rubbery bass, deep kick. Long DJ intro and outro with drums only. '
        'Emotional breakdown with vocal and ukulele, then a powerful drop. No cheesy EDM risers. Changes every 8 bars.'),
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
