"""[v1 — superseded by build2.py after the 47-point review] Build "Salt in the Air (Extended Mix)" from two same-key (A major), same-tempo (123.05 BPM) MUREKA takes.

A  r3-a instrumental (Demucs no_vocals)  bars [0, 32)   kick+conga DJ intro, groove
B  r2-c original                        bars [0, 40)   ukulele break + clean vocal hook x2, drop
   r2-c instrumental                    bars [40, 56)  ukulele break, drop  (drops a stray 'amen' ad-lib)
C  r3-a instrumental                    bars [56, end) breakdown, drop, break, drop, outro
r3-a's own vocal is not used (garbled lines: 'I say fake bye', 'So in the end').
Every cut is on a detected downbeat of the source's own grid, joined with a 1-beat equal-power crossfade.
Segments are level-matched on their loud (drop) bars before joining."""
import json, sys, subprocess
import numpy as np, librosa, soundfile as sf

SR = 44100
D = 'stems/htdemucs'
SRC = {'r3a': 'raw/r3-a.mp3', 'r3a_nv': f'{D}/r3-a/no_vocals.wav', 'r2c': 'raw/r2-c.mp3', 'r2c_nv': f'{D}/r2-c/no_vocals.wav'}

def load(p):
    y, _ = librosa.load(p, sr=SR, mono=False)
    return y if y.ndim == 2 else np.stack([y, y])

def bars_of(p):
    """constant-tempo grid: comb search over period/phase on the low-band onset envelope (2.9 ms resolution)"""
    y, sr = librosa.load(p, sr=22050, mono=True)
    hop = 64
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=hop)); fr = librosa.fft_frequencies(sr=sr, n_fft=1024)
    low = S[fr < 150].sum(0); env = np.maximum(0, np.diff(low, prepend=low[0]))
    env = env / (env.max() + 1e-9); fps = sr / hop
    best = (-1, 0, 0)
    for bpm in np.arange(122.6, 123.6, 0.005):
        per = 60 / bpm * fps
        idx = np.arange(0, len(env) - 1, per)
        for ph in np.arange(0, per, 1.0):
            sc = env[np.minimum((idx + ph).astype(int), len(env) - 1)].sum()
            if sc > best[0]: best = (sc, bpm, ph)
    _, bpm, ph = best
    beat = 60 / bpm; t0 = ph / fps
    beats = t0 + beat * np.arange(int((len(y) / sr - t0) / beat))
    # downbeat: which of 4 phases carries most low energy
    lvb = np.interp(beats * fps, np.arange(len(low)), low)
    d = int(np.argmax([lvb[i::4].mean() for i in range(4)]))
    bars = beats[d::4]
    # residual: kick peak offset within +-60 ms of grid beats that have a clear kick
    offs = []
    for t in beats:
        i = int(t * fps); w = int(0.06 * fps)
        if i - w < 0 or i + w >= len(env): continue
        seg = env[i - w:i + w]
        if seg.max() > 0.25: offs.append((np.argmax(seg) - w) / fps)
    offs = np.abs(np.array(offs))
    return np.append(bars, bars[-1] + 4 * beat * np.arange(1, 4)), beat, float(np.median(offs)) if len(offs) else -1

A = {k: load(v) for k, v in SRC.items()}
G = {}
for k in ('r3a', 'r2c'):
    bars, beat, resid = bars_of(SRC[k]); G[k] = (bars, beat)
    print(k, 'bpm', round(60 / beat, 3), 'first bar', round(bars[0], 3), 'median kick offset ms', round(resid * 1000, 1))

def seg(src, grid, b0, b1):
    bars, beat = G[grid]; y = A[src]
    s = int(round(bars[b0] * SR)); e = len(y[0]) if b1 is None else int(round(bars[b1] * SR))
    return y[:, s:e]

def loud_rms(y):
    # RMS of the loudest 40 % of 1-s windows = level of the drops
    m = y.mean(0); w = SR
    r = np.array([np.sqrt((m[i:i + w] ** 2).mean()) for i in range(0, len(m) - w, w)])
    return float(np.mean(np.sort(r)[-max(1, int(len(r) * .4)):]))

parts = [
    ('A r3-a inst [5,45)', seg('r3a_nv', 'r3a', 5, 45)),
    ('B r2-c full [0,40)', seg('r2c', 'r2c', 0, 40)),
    ('B r2-c inst [40,56)', seg('r2c_nv', 'r2c', 40, 56)),
    ('C r3-a inst [61,end)', seg('r3a_nv', 'r3a', 61, None)),
]
ref = loud_rms(parts[0][1])
lv = {}
for i, (n, y) in enumerate(parts):
    g = ref / loud_rms(y) if i in (1, 3) else 1.0
    if i == 2: g = lv[1]  # same source and level as the part before it
    lv[i] = g; parts[i] = (n, y * g)
    print(n, 'len', round(y.shape[1] / SR, 2), 's gain', round(20 * np.log10(g), 2), 'dB')

beat = G['r3a'][1]; X = int(round(beat * SR))  # 1-beat crossfade
out = parts[0][1]
for n, y in parts[1:]:
    h = X // 2
    t = np.linspace(0, np.pi / 2, X)
    fo, fi = np.cos(t), np.sin(t)
    # extend the outgoing part by half a beat of its own tail is not available, so overlap symmetric around the cut:
    a_tail = out[:, -h:]; b_head = y[:, :X - h]
    # outgoing: last h samples fade out over first half; incoming starts at the cut and fades in
    mixed = np.concatenate([out[:, :-h], a_tail * fo[:h] + y[:, :h] * fi[:h], y[:, h:]], axis=1)
    out = mixed
# lead-in of the first part (before bar 0) is kept? no: start exactly on bar 0 for DJ grid; short fade-in 5 ms, fade-out on outro 4 bars
fi_n = int(0.005 * SR); out[:, :fi_n] *= np.linspace(0, 1, fi_n)
fo_n = int(4 * 4 * beat * SR); out[:, -fo_n:] *= np.linspace(1, 0, fo_n) ** 1.5
peak = np.abs(out).max(); out = out / max(peak, 1) * 0.89
sf.write('salt-in-the-air-ext.pre.wav', out.T, SR, subtype='FLOAT')
total = out.shape[1] / SR
# section map for the page/notes
bpar = [p[1].shape[1] / SR for p in parts]
starts = np.cumsum([0] + bpar[:-1])
json.dump({'duration': total, 'bpm': 60 / beat, 'parts': [{'name': n, 'start': round(float(s), 2)} for (n, _), s in zip(parts, starts)]},
          open('build_report.json', 'w'), indent=1)
print('total', round(total, 1), 's', [round(float(s), 1) for s in starts])
