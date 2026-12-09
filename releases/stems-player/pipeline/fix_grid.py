#!/usr/bin/env python3
"""Second pass on tracks.json (after the 67-point review):
1. bar line = kick ATTACK START (median over clear kicks), not the low-band energy peak (~12 ms late)
2. downbeat (which of the 4 beats is beat 1) from where parts enter/leave: beat-wise level changes
   of the 4 stems, voted mod 4 (two measures; margin reported)
3. vocal part present = loud enough somewhere (95th pct of 1-s RMS), not on average
4. key as 'F minor · 4A'
5. ID3 tags on the stems: TBPM, TKEY (stream copy, no re-encode)
"""
import json, os, subprocess, numpy as np, soundfile as sf
H = os.path.expanduser('~'); S = f'{H}/workspace/hamayuki-stems'; OUT = f'{H}/workspace/pacifica-dance/hamayuki/stems'
P = ['drums', 'bass', 'other', 'vocals']; SR = 44100
CAM = {'Ab': '4B', 'Fm': '4A', 'Eb': '5B', 'Cm': '5A', 'Bb': '6B', 'Gm': '6A', 'F': '7B', 'Dm': '7A', 'C': '8B', 'Am': '8A',
       'G': '9B', 'Em': '9A', 'D': '10B', 'Bm': '10A', 'A': '11B', 'F#m': '11A', 'E': '12B', 'C#m': '12A', 'B': '1B', 'G#m': '1A',
       'F#': '2B', 'D#m': '2A', 'Db': '3B', 'Bbm': '3A'}

def onset_offset(y, fb, beat):
    offs = []
    for k in range(int((len(y) / SR - fb) / beat)):
        i = int(round((fb + k * beat) * SR)); a, b = i - int(.045 * SR), i + int(.035 * SR)
        if a < 0 or b > len(y): continue
        e = y[a:b]; e = e[:len(e) // 22 * 22].reshape(-1, 22).max(1)
        base = np.median(e[:10]); top = e.max()
        if top < 0.15 or top < 6 * max(base, 1e-4): continue
        j = np.argmax(e > base + 0.25 * (top - base)); offs.append((j * 22 + a - i) / SR)
    return float(np.median(offs)), len(offs)

def votes(X, fb, beat, dur):
    k0 = -int(fb / beat); ks = np.arange(k0, int((dur - fb) / beat))
    def br(x): return np.array([np.sqrt(np.mean(x[max(0, int((fb + k * beat) * SR)):max(1, int((fb + (k + 1) * beat) * SR))] ** 2) + 1e-12) for k in ks])
    F = np.stack([20 * np.log10(br(X[p])) for p in P])
    d1 = np.abs(np.diff(F, axis=1)).sum(0); kk1 = ks[1:][np.argsort(d1)[-32:]]           # beat-to-beat change
    v1 = np.bincount(kk1 % 4, minlength=4)
    c = np.convolve(np.ones(4) / 4, np.ones(1), 'full')
    nxt = np.array([F[:, i:i + 4].mean(1) for i in range(len(ks))]); prv = np.array([F[:, max(0, i - 4):max(1, i)].mean(1) for i in range(len(ks))])
    d2 = np.abs(nxt - prv).sum(1); d2[:4] = 0; kk2 = ks[np.argsort(d2)[-32:]]                 # 4-beat window change
    v2 = np.bincount(kk2 % 4, minlength=4)
    return v1, v2

def main():
    D = json.load(open(f'{OUT}/tracks.json')); rows = []
    for t in D['tracks']:
        slug = t['slug']; beat = 60 / t['bpm']
        X = {p: sf.read(f'{S}/{slug}/{p}.wav', dtype='float32', always_2d=True)[0].mean(1) for p in P}
        dur = len(X['drums']) / SR
        off, n = onset_offset(np.abs(X['drums']), t['first_bar'], beat)
        fb = t['first_bar'] + off
        v1, v2 = votes(X, fb, beat, dur); v = v1 + v2; ph = int(np.argmax(v)); srt = np.sort(v)
        margin = (srt[-1] - srt[-2]) / max(1, v.sum())
        fb2 = fb + ph * beat
        while fb2 - 4 * beat > -0.001: fb2 -= 4 * beat
        while fb2 < -0.001: fb2 += 4 * beat
        # vocals present?
        y = X['vocals']; w = SR; r = np.sqrt(np.array([np.mean(y[i:i + w] ** 2) for i in range(0, len(y) - w, w)]) + 1e-12)
        p95 = float(20 * np.log10(np.percentile(r, 95)))
        has = dict(t['has']); has['vocals'] = p95 > -40
        k = t['key']; key = f"{k[:-1]} minor" if k.endswith('m') else f"{k} major"
        t.update(first_bar=round(fb2, 4), bars=int((dur - fb2) / (4 * beat)), key=key, camelot=CAM.get(k, ''),
                 onset_fix_ms=round(off * 1000, 1), downbeat_shift_beats=ph, downbeat_votes=v.tolist(), downbeat_margin=round(margin, 2),
                 vocals_p95_db=round(p95, 1), has=has)
        rows.append(t)
        print(f"{slug:22s} onset {off*1000:+6.1f}ms/{n}  votes {v1.tolist()}+{v2.tolist()} -> shift {ph} beats (margin {margin:.2f})  bar1 {fb2:6.3f}s  vox p95 {p95:6.1f} {'Y' if has['vocals'] else '-'}  {key} {CAM.get(k,'')}", flush=True)
        for p in P:
            src = f'{OUT}/{slug}/{p}.mp3'; tmp = src + '.tmp.mp3'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-c', 'copy', '-id3v2_version', '3',
                            '-metadata', f'title={t["title"]} ({p})', '-metadata', 'artist=HAMAYUKI',
                            '-metadata', f'TBPM={round(t["bpm"])}', '-metadata', f'TKEY={k}', tmp], check=True)
            os.replace(tmp, src)
    json.dump(D, open(f'{OUT}/tracks.json', 'w'), separators=(',', ':'), ensure_ascii=False)

main()
