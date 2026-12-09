"""AudioSet tagging (PANNs Cnn14) in 10 s windows. usage: tag.py out.json file...
Reports, per track, the share of windows where each instrument family is detected and the timestamps."""
import sys, json
import numpy as np, librosa
from panns_inference import AudioTagging, labels

FAM = {
    'pacific': ['Ukulele', 'Steel guitar, slide guitar', 'Acoustic guitar', 'Plucked string instrument', 'Guitar', 'Mandolin', 'Banjo', 'Sitar', 'Zither'],
    'percussion': ['Drum', 'Bongo', 'Conga', 'Tabla', 'Percussion', 'Hand drum'.title(), 'Shaker', 'Maraca', 'Cowbell', 'Marimba, xylophone', 'Timpani', 'Drum roll'],
    'voice': ['Singing', 'Chant', 'Choir', 'Vocal music', 'Female singing', 'Male singing', 'Speech', 'Humming', 'Yodeling'],
    'keys_pads': ['Synthesizer', 'Electronic organ', 'Piano', 'Electric piano', 'Keyboard (musical)', 'Strings'.title(), 'Orchestra', 'String section', 'Violin, fiddle'],
}
idx = {l: i for i, l in enumerate(labels)}
at = AudioTagging(checkpoint_path=None, device='cpu')
out = {}
for p in sys.argv[2:]:
    k = p.rsplit('/', 1)[-1].rsplit('.', 1)[0]
    y, _ = librosa.load(p, sr=32000, mono=True)
    W = 10 * 32000
    wins = [y[i:i + W] for i in range(0, len(y) - W // 2, W)]
    wins = [np.pad(w, (0, W - len(w))) for w in wins]
    probs, _ = at.inference(np.stack(wins))
    res = {}
    for fam, labs in FAM.items():
        ii = [idx[l] for l in labs if l in idx]
        best = probs[:, ii].max(axis=1)
        top = [labs[j] for j in probs[:, ii].argmax(axis=1)]
        hits = [f'{t * 10 // 60}:{t * 10 % 60:02d}({top[t]} {best[t]:.2f})' for t in range(len(best)) if best[t] > 0.12]
        res[fam] = {'share': round(float((best > 0.12).mean()), 2), 'max': round(float(best.max()), 2), 'hits': hits[:12]}
    mean = probs.mean(axis=0)
    res['top10'] = [(labels[i], round(float(mean[i]), 3)) for i in mean.argsort()[::-1][:10]]
    out[k] = res
    print(k, {f: (res[f]['share'], res[f]['max']) for f in FAM}, res['top10'][:6], flush=True)
json.dump(out, open(sys.argv[1], 'w'), indent=1, ensure_ascii=False)
