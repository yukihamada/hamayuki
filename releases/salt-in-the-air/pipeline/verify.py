"""Automated re-test of the reviewer's conditions. usage: verify.py final.mp3 build2_report.json"""
import sys, json, subprocess, os
import numpy as np, librosa

P, R = sys.argv[1], json.load(open(sys.argv[2]))
SR = 22050
y, _ = librosa.load(P, sr=SR, mono=True)
LB = R['bar_s']; beat = LB / 4; nb = int(len(y) / SR / LB)
res, fails = {}, []

# 1 phase: kick onsets vs ONE global grid (grid origin = 0, the track starts on bar 0)
hop = 64; fps = SR / hop
S = np.abs(librosa.stft(y, n_fft=1024, hop_length=hop)); fr = librosa.fft_frequencies(sr=SR, n_fft=1024)
low = S[fr < 120].sum(0); env = np.maximum(0, np.diff(low, prepend=low[0])); env /= env.max()
phase = []
for w0 in range(0, nb, 8):
    offs = []
    for k in range(w0 * 4, min(nb, w0 + 8) * 4):
        i = int(k * beat * fps); w = int(0.08 * fps)
        if i - w < 0 or i + w >= len(env): continue
        seg = env[i - w:i + w]
        if seg.max() > 0.2: offs.append((np.argmax(seg) - w) / fps * 1000)
    if len(offs) >= 8: phase.append((w0, round(float(np.median(offs)), 1), len(offs)))
res['phase_ms_per_8bars'] = phase
worst = max(abs(p[1]) for p in phase)
if worst > 15: fails.append(f'phase {worst}ms')

# per-bar levels
bars = []
H = S ** 2
for i in range(nb):
    a, b = int(i * LB * fps), int((i + 1) * LB * fps)
    seg = y[int(i * LB * SR):int((i + 1) * LB * SR)]
    bars.append(dict(bar=i, db=round(20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9), 1),
                     low=float(H[fr < 150, a:b].sum(0).mean()), hi=float(H[fr > 4000, a:b].sum(0).mean())))
ml, mh = np.mean([b['low'] for b in bars]), np.mean([b['hi'] for b in bars])
for b in bars: b['low'] = round(b['low'] / ml, 2); b['hi'] = round(b['hi'] / mh, 2)
res['bars'] = bars
# 2 outro: last 16 full bars keep a beat (low >= 1.0 x mean) — DJ-mixable, no fade
last = bars[-16:]
res['outro_low_min'] = min(b['low'] for b in last); res['outro_db_min'] = min(b['db'] for b in last)
if res['outro_low_min'] < 1.0: fails.append(f'outro low {res["outro_low_min"]}')
# intro: first 16 bars carry a kick from bar 0
res['intro_low_min'] = min(b['low'] for b in bars[:16])
if res['intro_low_min'] < 0.8: fails.append(f'intro low {res["intro_low_min"]}')
# 3 build: highs rise across the 4 bars before each drop
drops = [m['bar'] for m in R['marks'] if m['name'].startswith('drop')]
res['builds'] = {d: [bars[d - 4 + i]['hi'] for i in range(4)] for d in drops}
for d, hs in res['builds'].items():
    if not all(hs[i + 1] > hs[i] for i in range(3)): fails.append(f'build before {d} not rising {hs}')
# 4 holes: no bar below -20 dB
holes = [b['bar'] for b in bars if b['db'] < -20]
res['holes'] = holes
if holes: fails.append(f'holes {holes}')
print(json.dumps({k: v for k, v in res.items() if k != 'bars'}, ensure_ascii=False, default=float))
print('bars db/low/hi:', ' '.join(f"{b['bar']}:{b['db']}/{b['low']}/{b['hi']}" for b in bars))
print('FAIL' if fails else 'PASS', fails)
json.dump(res, open('verify_report.json', 'w'), indent=1, default=float)
