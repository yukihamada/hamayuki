"""Measure candidates vs existing HAMAYUKI tracks. usage: analyze.py out.json file...
Per file: duration, tempo, LUFS/TP/LRA, low share (<120 Hz), spectral centroid,
spectral flux, section contrast (dB spread of 8-bar block RMS), intro/outro beat share,
count of 'flat' stretches (consecutive 8-bar blocks with near-identical spectrum > 3 min)."""
import sys, json, re, subprocess
import numpy as np, librosa

def ebu(p):
    o = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    f = lambda pat: float(re.findall(pat, o)[-1])
    return f(r'I:\s+(-?[\d.]+) LUFS'), f(r'Peak:\s+(-?[\d.]+) dBFS'), f(r'LRA:\s+(-?[\d.]+) LU')

def feat(p):
    y, sr = librosa.load(p, sr=22050, mono=True)
    dur = len(y) / sr
    oenv = librosa.onset.onset_strength(y=y, sr=sr)
    tempo = float(np.atleast_1d(librosa.feature.tempo(onset_envelope=oenv, sr=sr, start_bpm=122))[0])
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512))
    fr = librosa.fft_frequencies(sr=sr, n_fft=2048)
    P = S ** 2
    low = float(P[fr < 120].sum() / P.sum())
    cent = float(np.median(librosa.feature.spectral_centroid(S=S, sr=sr)))
    flux = float(np.mean(oenv))
    # 8-bar blocks
    blk = 8 * 4 * 60 / tempo
    hop_s = 512 / sr
    n = int(dur // blk)
    rms, spec = [], []
    for i in range(n):
        a, b = int(i * blk / hop_s), int((i + 1) * blk / hop_s)
        seg = P[:, a:b]
        rms.append(10 * np.log10(seg.sum(axis=0).mean() + 1e-12))
        v = np.log10(seg.mean(axis=1) + 1e-12); spec.append(v - v.mean())
    rms = np.array(rms)
    contrast = float(np.percentile(rms, 90) - np.percentile(rms, 10)) if n > 3 else 0
    sims = [float(np.corrcoef(spec[i], spec[i + 1])[0, 1]) for i in range(n - 1)]
    run, longest = 0, 0
    for s in sims:
        run = run + 1 if s > 0.995 else 0; longest = max(longest, run)
    flat_min = (longest + 1) * blk / 60 if longest else 0
    # kick presence in first/last 32 bars: low-band (<120Hz) onset regularity
    lowb = P[fr < 150].sum(axis=0)
    def beat_share(a_s, b_s):
        a, b = int(a_s / hop_s), int(b_s / hop_s)
        seg = lowb[a:b]
        return float(seg.mean() / (lowb.mean() + 1e-12))
    i32 = 32 * 4 * 60 / tempo
    I, TP, LRA = ebu(p)
    return dict(dur=round(dur, 1), tempo=round(tempo, 1), lufs=I, tp=TP, lra=LRA, low=round(low, 3), cent=round(cent),
                flux=round(flux, 3), contrast_db=round(contrast, 1), flat_min=round(flat_min, 1),
                intro_low=round(beat_share(0, min(i32, dur / 4)), 2), outro_low=round(beat_share(max(dur - i32, dur * .75), dur), 2))

out = {}
for p in sys.argv[2:]:
    k = p.rsplit('/', 1)[-1].rsplit('.', 1)[0]
    try: out[k] = feat(p); print(k, out[k], flush=True)
    except Exception as e: print(k, 'ERR', e)
json.dump(out, open(sys.argv[1], 'w'), indent=1)
