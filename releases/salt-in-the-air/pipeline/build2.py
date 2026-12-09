"""Salt in the Air (Extended Mix) v2 — fixes from the independent review (47/100):
- r2-c is time-stretched (rubberband) to r3-a's tempo so the whole track sits on ONE constant grid.
- every part is cut with half a beat of margin on both sides and joined with a FULL 1-beat equal-power crossfade.
- r3-a is used only on bars where its source has no vocal at all (Demucs vocal stem <= -70 dB) -> no residue,
  and as the original mix there (no separation artefacts). Stems only for the intro/outro drums.
- 16-bar DJ intro (8 drums-only, then + ukulele + shakers) and 16-bar DJ outro (drums+bass: two different 4-bar patterns), no fade-out.
- builds: a shaker layer that grows every bar + a quiet automated riser. Drop 2 is 16 bars. Hook 2 sits on a 2.8 kHz-dipped instrumental.
- 4-bar noise risers before each drop.
Writes salt2.pre.wav and build2_report.json (section map in timeline seconds)."""
import json, os, subprocess
import numpy as np, librosa, soundfile as sf, scipy.signal as ss

SR = 44100
exec(open('build.py').read().split('A = {k: load(v)')[0].split('def bars_of(p):')[0])  # imports/SR
exec('def bars_of(p):' + open('build.py').read().split('def bars_of(p):')[1].split('A = {k: load(v)')[0])

MP3_DELAY = 1105  # LAME encoder delay: Demucs decoded the mp3 without trimming it -> stems lag the source by 25.06 ms
def load(p, stem=False):
    y, _ = librosa.load(p, sr=SR, mono=False)
    y = y if y.ndim == 2 else np.stack([y, y])
    return y[:, MP3_DELAY:] if stem else y

S4 = 'stems4/htdemucs'
def peq(y, f0, gain_db, q):
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A]); a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return ss.lfilter(b / a[0], a / a[0], y, axis=1)
def hp_perc(y):
    # shaker/hat layer only: drums stem high-passed at 2 kHz so it never masks the ukulele or the vocal
    sos = ss.butter(4, 2000, btype='high', fs=SR, output='sos'); return ss.sosfilt(sos, y, axis=1)
os.makedirs('work', exist_ok=True)
g3, beat3, off3 = bars_of('raw/r3-a.mp3')
g2raw, beat2, _ = bars_of('raw/r2-c.mp3')
ratio = beat2 / beat3  # rubberband tempo factor (<1 slows down)
for src, dst, trim in (('raw/r2-c.mp3', 'work/r2c.wav', ''), (f'{S4}/r2-c/other.wav', 'work/r2c_other_v2.wav', f'atrim=start_sample={MP3_DELAY},asetpts=N/SR/TB,'), (f'{S4}/r2-c/vocals.wav', 'work/r2c_vox.wav', f'atrim=start_sample={MP3_DELAY},asetpts=N/SR/TB,'), ('stems/htdemucs/r2-c/no_vocals.wav', 'work/r2c_nv.wav', f'atrim=start_sample={MP3_DELAY},asetpts=N/SR/TB,')):
    if not os.path.exists(dst):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af',
                        f'aresample={SR},{trim}rubberband=tempo={ratio:.7f}:transients=crisp:detector=percussive:phase=laminar:channels=together',
                        '-c:a', 'pcm_f32le', dst], check=True)
g2, beat2s, off2 = bars_of('work/r2c.wav')
print('r3a bpm %.3f off %.1fms | r2c %.3f -> stretched %.3f off %.1fms' % (60 / beat3, off3 * 1e3, 60 / beat2, 60 / beat2s, off2 * 1e3))
# stretched r2-c grid must start on the same downbeat as before: map original bar 0 time through the ratio
b0 = g2raw[0] / ratio
k = int(np.argmin(np.abs(g2 - b0))); g2 = g2[k:]
print('r2c bar0 orig %.3f -> stretched %.3f (grid %.3f)' % (g2raw[0], b0, g2[0]))

SRCS = {
    'r3a': (load('raw/r3-a.mp3'), g3),
    'r3a_dr': (load(f'{S4}/r3-a/drums.wav', True), g3),
    'r3a_pc': (hp_perc(load(f'{S4}/r3-a/drums.wav', True)), g3),
    'r3a_bs': (load(f'{S4}/r3-a/bass.wav', True), g3),
    'r2c': (load('work/r2c.wav'), g2),
    'r2c_uk': (load('work/r2c_other_v2.wav'), g2),
    'r2c_vx': (load('work/r2c_vox.wav'), g2),
    'r2c_nv': (load('work/r2c_nv.wav'), g2),
    'r2c_nvd': (peq(load('work/r2c_nv.wav'), 2800, -4.0, 1.0), g2),   # instrumental with a 2.8 kHz dip to open room for hook 2
}
def lvl(y, a, b):
    m = y.mean(0)[int(a * SR):int(b * SR)]; return np.sqrt((m ** 2).mean())
# level-match r2-c drops to r3-a drops (r3-a bars 85-93, r2-c bars 16-24)
G2 = lvl(SRCS['r3a'][0], g3[85], g3[93]) / lvl(SRCS['r2c'][0], g2[16], g2[24])
print('r2c gain %.2f dB' % (20 * np.log10(G2)))

PERC = 10 ** (-6 / 20)
BRK = 10 ** (1.2 / 20)
UKI = 10 ** (4 / 20)

LB = 4 * beat3; H = int(round(beat3 * SR / 2)); X = 2 * H
# (timeline bar, source, src bar from, src bar to, gain, fade_in, fade_out)
BUILD = [0.45, 0.75, 1.15, 1.7]  # shaker layer grows bar by bar into each drop
def build_perc(tb, src0):
    return [(tb + i, 'r3a_pc', src0 + i, src0 + i + 1, PERC * g, True, True) for i, g in enumerate(BUILD)]
PLAN = [
    (0,   'r3a_dr', 13, 21, 1.0, False, True),            # DJ intro: drums only (8 bars)
    (8,   'r3a_dr', 13, 21, 1.0, True, True),
    (8,   'r2c_uk', 0, 8, G2 * UKI, True, True),          # + ukulele (+4 dB) from 0:15.6
    (8,   'r3a_pc', 21, 29, PERC, True, True),            # + shakers: the second 8 bars differ from the first
    (16,  'r3a',    19, 35, 1.0, True, True),             # groove (source bars without any vocal)
    (32,  'r2c_nv', 0, 4, G2 * BRK * 10 ** (1.5 / 20), True, True),          # ukulele break, instrumental (drops the source's ad-lib)
    (36,  'r2c',    4, 16, G2 * BRK, True, True),         # ukulele break + hook 1 (original mix: the mid dip did not help here)
    (32,  'r3a_pc', 13, 29, PERC, True, True),
    (38,  'r2c_vx', 6, 16, G2 * BRK * (10 ** (3 / 20) - 1), True, True),   # vocal ride: hook 1 +3 dB on top of the original mix
    *build_perc(44, 13),
    (48,  'r2c',    16, 30, G2, True, True),              # drop 1
    (62,  'r2c_nvd', 30, 40, G2, True, True),             # drop 1, hook 2: instrumental with mid dip ...
    (62,  'r2c_vx', 6, 16, G2 * 10 ** (3 / 20), True, True),         # ... + the CLEAN hook-1 vocal (+3 dB): the source's 2nd vocal is mis-heard in the mix
    (72,  'r2c',    40, 48, G2 * BRK, True, True),        # ukulele break 2
    (72,  'r3a_pc', 13, 17, PERC, True, True),
    *build_perc(76, 17),
    (80,  'r2c',    48, 56, G2, True, True),              # drop 2 (16 bars: two drops of the same song back to back)
    (88,  'r2c',    72, 80, G2, True, True),
    (96,  'r3a',    77, 85, BRK, True, True),             # break 3 (rising bass)
    (96,  'r3a_pc', 13, 17, PERC, True, True),
    *build_perc(100, 17),
    (104, 'r3a',    85, 97, 1.0, True, True),             # drop 3
    (116, 'r3a_dr', 85, 89, 1.0, True, True), (116, 'r3a_bs', 85, 89, 1.0, True, True),   # DJ outro A: drums+bass
    (120, 'r3a_dr', 85, 89, 1.0, True, True), (120, 'r3a_bs', 85, 89, 1.0, True, True),
    (124, 'r3a_dr', 93, 96, 1.0, True, True), (124, 'r3a_bs', 93, 96, 1.0, True, True),   # DJ outro B: a different pattern (bars 93-95 + 86; skips the bar-96 fill)
    (127, 'r3a_dr', 86, 87, 1.0, True, True), (127, 'r3a_bs', 86, 87, 1.0, True, True),
    (128, 'r3a_dr', 93, 96, 1.0, True, True), (128, 'r3a_bs', 93, 96, 1.0, True, True),
    (131, 'r3a_dr', 86, 87, 1.0, True, False), (131, 'r3a_bs', 86, 87, 1.0, True, False),
    (128, 'r3a_pc', 13, 17, PERC * 0.7, True, True),
]
TOTAL_BARS = 132
N = int((TOTAL_BARS * LB + 1.0) * SR)
out = np.zeros((2, N))
t = np.linspace(0, np.pi / 2, X); FI, FO = np.sin(t), np.cos(t)
for tb, name, s0, s1, g, fi, fo in PLAN:
    y, grid = SRCS[name]
    a = int(round(grid[s0] * SR)) - (H if fi else 0)
    b = int(round(grid[s1] * SR)) + (H if fo else 0)
    if not fo: b = int(round(grid[s1] * SR)) + int(0.25 * SR)  # natural tail of the last drum hit
    seg = y[:, a:b].copy() * g
    if fi: seg[:, :X] *= FI
    if fo: seg[:, -X:] *= FO
    else:
        n = int(0.25 * SR); seg[:, -n:] *= np.linspace(1, 0, n)
    p = int(round(tb * LB * SR)) - (H if fi else 0)
    out[:, p:p + seg.shape[1]] += seg[:, :max(0, min(seg.shape[1], N - p))]

# risers: 4 bars before each drop (timeline bars)
rng = np.random.default_rng(7)
HB = ss.butter(4, [4000, 11000], btype='band', fs=SR, output='sos')  # same band verify.py sees (22.05 kHz analysis)
def bar_hi(x, s0, n):  # high-band (>4 kHz) mean power per bar
    h = ss.sosfilt(HB, x.mean(0)[s0:s0 + 4 * n]); return np.array([(h[i * n:(i + 1) * n] ** 2).mean() for i in range(4)])
def riser(end_bar, bars=4):
    """noise riser whose level is automated per bar so the >4 kHz energy of (music + riser) rises every bar into the drop"""
    n1 = int(round(LB * SR)); n = bars * n1; e = int(round(end_bar * LB * SR)); s = e - n
    noise = rng.standard_normal((2, n)); blk = 1024; outn = np.zeros_like(noise); zi = None
    for i in range(0, n, blk):
        f = 2500 * (7000 / 2500) ** (i / n)
        sos = ss.butter(2, [f, 11000], btype='band', fs=SR, output='sos')
        if zi is None: zi = np.zeros((sos.shape[0], 2, 2))
        for c in range(2):
            outn[c, i:i + blk], zi[:, c] = ss.sosfilt(sos, noise[c, i:i + blk], zi=zi[:, c])
    outn /= np.sqrt((outn ** 2).mean())
    music = bar_hi(out, s, n1); unit = bar_hi(outn, 0, n1)
    target = music.max() * np.array([1.0, 1.3, 1.7, 2.2])
    target[0] = max(target[0], music[0] * 1.05)
    gains = np.sqrt(np.maximum(0, target - music) / unit)
    step = np.repeat(gains, n1)[:n]; step = np.pad(step, (0, n - len(step)), mode='edge')
    k = n1 // 4; ker = np.ones(k) / k
    env = np.convolve(np.pad(step, (k // 2, k - k // 2 - 1), mode='edge'), ker, mode='valid')[:n]  # 1/4-bar smoothing between steps
    env *= np.minimum(1, np.arange(n) / (0.5 * n1))  # fade in over half a bar
    out[:, s:e] += outn * env
    print('riser into bar', end_bar, 'music hi', np.round(music / music.max(), 2), 'gains', np.round(gains, 4))
DROPS = [48, 80, 104]
for d in DROPS: riser(d)

end = int(round(TOTAL_BARS * LB * SR)) + int(0.25 * SR)
out = out[:, :end]
out *= 0.89 / max(1.0, np.abs(out).max())
sf.write('salt2.pre.wav', out.T, SR, subtype='FLOAT')
MARK = [(0, 'intro'), (8, 'uke_in'), (16, 'groove'), (32, 'uke_break_hook'), (44, 'build'), (48, 'drop1'),
        (32 + 31, 'hook2'), (72, 'break2'), (80, 'drop2'), (96, 'break3'), (104, 'drop3'), (116, 'outro'), (124, 'outro_b')]
json.dump({'bpm': float(60 / beat3), 'bar_s': float(LB), 'duration': out.shape[1] / SR, 'r2c_gain_db': float(20 * np.log10(G2)),
           'marks': [{'bar': b, 'name': n, 't': round(float(b * LB), 2)} for b, n in MARK]}, open('build2_report.json', 'w'), indent=1)
print('duration %.1f s' % (out.shape[1] / SR), [(n, '%d:%04.1f' % divmod(b * LB, 60)) for b, n in MARK])
