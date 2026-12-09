#!/usr/bin/env python3
"""Prepare the web stem player data for all HAMAYUKI tracks.

1. Separate the new single (salt-in-the-air) with Demucs htdemucs (the 24 set tracks were
   separated on 2026-11-28 by ~/workspace/hamayuki-stems/separate_stems.py).
2. For each track: constant-tempo bar grid from the drums stem (comb search), vocal
   presence, per-stem waveform peaks, and 4 web stems (MP3 128k CBR) under
   pacifica-dance/hamayuki/stems/<slug>/.
3. Write pacifica-dance/hamayuki/stems/tracks.json (used by the player page).
"""
import json, os, subprocess, sys
import numpy as np, soundfile as sf, librosa

H = os.path.expanduser('~')
STEMS = f'{H}/workspace/hamayuki-stems'
SITE = f'{H}/workspace/pacifica-dance'
OUT = f'{SITE}/hamayuki/stems'
PARTS = ['drums', 'bass', 'other', 'vocals']
NEW = {'slug': 'salt-in-the-air', 'title': 'Salt in the Air (Extended Mix)', 'bpm': 122.995, 'key': 'A'}


def separate_new():
    d = f'{STEMS}/{NEW["slug"]}'
    if all(os.path.exists(f'{d}/{p}.wav') for p in PARTS): return
    import torch
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    os.makedirs(d, exist_ok=True)
    tmp = f'{d}/_src.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{SITE}/hamayuki/audio/{NEW["slug"]}.mp3', '-ac', '2', '-ar', '44100', tmp], check=True)
    x, sr = sf.read(tmp, dtype='float32', always_2d=True)
    m = get_model('htdemucs'); m.eval(); dev = 'mps' if torch.backends.mps.is_available() else 'cpu'; m.to(dev)
    w = torch.from_numpy(x.T.copy()); ref = w.mean(0)
    out = apply_model(m, ((w - ref.mean()) / (ref.std() + 1e-9))[None].to(dev), device=dev, progress=False)[0]
    out = out * ref.std() + ref.mean()
    for i, s in enumerate(m.sources):
        sf.write(f'{d}/{s}.wav', out[i].cpu().numpy().T, sr, subtype='PCM_24')
    os.remove(tmp)


def grid(drums_wav, bpm0):
    """constant-tempo grid on the drums stem: comb search over tempo and phase, then downbeat."""
    y, sr = librosa.load(drums_wav, sr=22050, mono=True)
    hop = 64; fps = sr / hop
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=hop)); fr = librosa.fft_frequencies(sr=sr, n_fft=1024)
    low = S[fr < 150].sum(0); env = np.maximum(0, np.diff(low, prepend=low[0])); env /= env.max() + 1e-9
    n = len(env); best = (-1, 0, 0)
    for bpm in np.arange(bpm0 - 1.5, bpm0 + 1.5, 0.005):
        per = 60 / bpm * fps; idx = np.arange(0, n - per - 1, per)
        ph = np.arange(0, per, 1.0)
        sc = env[(idx[None, :] + ph[:, None]).astype(int)].sum(1)
        j = int(np.argmax(sc))
        if sc[j] > best[0]: best = (sc[j], bpm, ph[j])
    _, bpm, ph = best; beat = 60 / bpm; t0 = ph / fps
    beats = t0 + beat * np.arange(int((len(y) / sr - t0) / beat))
    lvb = np.interp(beats * fps, np.arange(len(low)), low)
    d = int(np.argmax([lvb[i::4].mean() for i in range(4)]))
    first_bar = beats[d]
    offs = []
    for t in beats:
        i = int(t * fps); w = int(0.06 * fps)
        if i - w < 0 or i + w >= n: continue
        seg = env[i - w:i + w]
        if seg.max() > 0.25: offs.append(abs(np.argmax(seg) - w) / fps)
    while first_bar - 4 * beat > -0.001: first_bar -= 4 * beat   # earliest bar line (may be before the kick starts)
    return float(bpm), float(first_bar), float(np.median(offs) * 1000) if offs else -1.0, len(offs)


def peaks(x, n=400):
    m = np.abs(x).max(1) if x.ndim == 2 else np.abs(x)
    k = len(m) // n
    p = m[:k * n].reshape(n, k).max(1)
    return p


def main(only):
    separate_new()
    os.makedirs(OUT, exist_ok=True)
    man = json.load(open(f'{STEMS}/manifest.json'))['tracks']
    tracks = []
    for t in man:
        slug = t['slug'] if isinstance(t, dict) else t
        sj = json.load(open(f'{STEMS}/{slug}/session.json'))
        tracks.append({'slug': slug, 'title': sj['title'], 'bpm0': sj['bpm_native'], 'key': sj['key']})
    tracks.insert(0, {'slug': NEW['slug'], 'title': NEW['title'], 'bpm0': NEW['bpm'], 'key': NEW['key'], 'new': True})
    old = {}
    if os.path.exists(f'{OUT}/tracks.json'):
        old = {t['slug']: t for t in json.load(open(f'{OUT}/tracks.json'))['tracks']}
    res = []
    for t in tracks:
        slug = t['slug']
        if only and slug not in only and slug in old:
            res.append(old[slug]); continue
        d = f'{STEMS}/{slug}'; od = f'{OUT}/{slug}'; os.makedirs(od, exist_ok=True)
        X = {p: sf.read(f'{d}/{p}.wav', dtype='float32', always_2d=True)[0] for p in PARTS}
        dur = len(X['drums']) / 44100
        bpm, fb, resid, nk = grid(f'{d}/drums.wav', t['bpm0'])
        rms = {p: float(20 * np.log10(np.sqrt((X[p] ** 2).mean()) + 1e-9)) for p in PARTS}
        mix = sum(X.values()); peak_all = np.abs(mix).max()
        pk = {p: [round(float(v), 3) for v in peaks(X[p]) / (peak_all + 1e-9)] for p in PARTS}
        for p in PARTS:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{d}/{p}.wav', '-c:a', 'libmp3lame', '-b:a', '128k',
                            '-id3v2_version', '3', '-metadata', f'title={t["title"]} ({p})', '-metadata', 'artist=HAMAYUKI',
                            f'{od}/{p}.mp3'], check=True)
        sizes = {p: os.path.getsize(f'{od}/{p}.mp3') for p in PARTS}
        r = {'slug': slug, 'title': t['title'], 'new': bool(t.get('new')), 'bpm': round(bpm, 3), 'key': t['key'],
             'first_bar': round(fb, 4), 'dur': round(dur, 2), 'bars': int((dur - fb) / (240 / bpm)),
             'kick_resid_ms': round(resid, 1), 'kicks': nk, 'rms_db': {p: round(v, 1) for p, v in rms.items()},
             'has': {p: rms[p] > -45 for p in PARTS}, 'size': sizes, 'peaks': pk}
        print(f"{slug:24s} bpm {bpm:7.3f} (was {t['bpm0']}) bar1 {fb:6.3f}s resid {resid:5.1f}ms/{nk} kicks  rms " +
              ' '.join(f"{p[0]}{v:6.1f}" for p, v in rms.items()) + f"  {sum(sizes.values())/1e6:.1f}MB", flush=True)
        res.append(r)
    json.dump({'v': 1, 'tracks': res}, open(f'{OUT}/tracks.json', 'w'), separators=(',', ':'), ensure_ascii=False)


if __name__ == '__main__':
    main(set(sys.argv[1:]))
