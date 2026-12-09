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
TRACKS = [
    ('apex-a', 'Afro house, 122 BPM. Hypnotic organic percussion: congas, djembe, shakers, a rolling log drum, '
        'disco-influenced bassline with octave jumps, deep warm sub. A short chanted vocal hook, wordless "ah-ey-oh" call and response, '
        'repeated like a crowd chant. Pacific island colour: slack-key guitar plucks and a soft ukulele riff as the main motif. '
        'DJ friendly: 32-bar percussive intro, groove locks, hook enters, emotional breakdown with only pads, chant and slack-key, '
        'a long tension build with rising toms, then a massive warm drop where the bass and full percussion return with a new counter-melody. '
        'Switch-ups every 8 bars, never a flat loop. 32-bar percussive outro. Sunset on the beach, euphoric but deep.'),
    ('apex-b', 'Melodic house and techno, 123 BPM, Keinemusik style hypnotic groove. Dry punchy kick, rubbery mid bassline, '
        'swung percussion, a haunting breathy vocal chop hook, warm analog arpeggio that slowly opens its filter. '
        'Pacific ocean atmosphere: distant waves, a steel guitar slide motif. Long DJ intro and outro of 32 bars. '
        'Breakdown with a big emotional chord change and the vocal hook alone, then a hard-hitting drop. '
        'Hypnotic, sexy, late sunset, constant small evolutions every 8 bars. No cheesy EDM risers.'),
    ('apex-c', 'Groovy house, 124 BPM, ANOTR-style infectious groove. Bouncy swung drums, funky disco bassline, '
        'chopped soulful wordless vocal hook that everyone can sing, bright Rhodes stabs, cowbell and conga. '
        'Island twist: marimba and ukulele call-and-response melody. 16-bar drum intro and outro for DJs. '
        'Short breakdown with a cappella vocal chop, filter build, then the groove slams back with extra percussion and a new bass variation. '
        'Feel-good, summery, dancefloor energy, very catchy.'),
    ('apex-d', 'Afro melodic house, 121 BPM. Deep, emotional, cinematic. Rolling tribal percussion and log drums, '
        'warm sub bass, lush strings and a soaring wordless female vocal melody as the hook, '
        'a Polynesian pahu drum and nose-flute-like airy lead. Strong arc: 32-bar percussion intro, hook enters, '
        'big breakdown with strings and vocal, slow build, euphoric drop with a new counter-melody, 32-bar outro. '
        'Changes every 8 bars. Spiritual, sunset over the Pacific, goosebumps.'),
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
        g = post('/api/v1/media/music', {'prompt': prompt, 'type': 'music', 'duration': 60})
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
