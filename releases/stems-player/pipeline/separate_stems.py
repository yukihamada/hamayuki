#!/usr/bin/env python3
"""Separate HAMAYUKI tracks into stems so keyboard / horn / guitar / vocal can be
recorded on top later.

For every track in the published set it writes, under OUT/<slug>/:
  drums.wav  bass.wav  other.wav  vocals.wav    (24-bit, 44.1 kHz, same length)
  instrumental.wav                               (drums+bass+other, the bed to play over)
  countin.wav                                    (one bar of click at the track tempo)
  session.json                                   (bpm, key, beats, bars, files, notes)

Separation: Demucs htdemucs (4 stems) on Apple MPS. Decoding via soundfile/ffmpeg
(torchcodec is broken on this box). Idempotent: skips a track whose stems exist.

Run:  python3 separate_stems.py [slug ...]
"""
import json, os, subprocess, sys, time
import numpy as np
import soundfile as sf
import torch
from demucs.pretrained import get_model
from demucs.apply import apply_model

AUDIO = os.path.expanduser("~/workspace/pacifica-dance/hamayuki/audio")
REPO = os.path.expanduser("~/workspace/hamayuki-repo")
OUT = os.path.expanduser("~/workspace/hamayuki-stems")
SR = 44100
TMP = os.path.join(OUT, "_tmp")

# The 24 tracks of HAMAYUKI Sessions #01, in set order, with the mix tempo and key
# measured during mastering (tx.json + hamayuki_keys2.json). `native` is the track's
# own tempo before the set's pitch/tempo ramp — record against `native`.
SET = json.load(open(os.path.expanduser("~/workspace/pacifica-dance/hamayuki/tx/tx.json")))["ramp"]
KEYS = json.load(open(os.path.join(REPO, "data/hamayuki_keys2.json")))
BEATS = json.load(open(os.path.join(REPO, "data/hamayuki_beats.json")))
MASTER = json.load(open(os.path.join(REPO, "data/master_report.json")))["tracks"]


def decode(src, dst):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src,
                    "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le", dst], check=True)


def countin(bpm, bars=1, beats_per_bar=4):
    """A clean one-bar click at `bpm`: a bright tick on each beat, accent on beat 1."""
    spb = 60.0 / bpm
    n = int(round(SR * spb * beats_per_bar)) + int(0.05 * SR)
    out = np.zeros((n, 2), np.float32)
    for b in range(beats_per_bar):
        start = int(round(b * spb * SR))
        dur = int(0.03 * SR)
        t = np.arange(dur) / SR
        f = 1600.0 if b == 0 else 1000.0
        amp = 0.6 if b == 0 else 0.4
        env = np.exp(-t * 60)
        click = (np.sin(2 * np.pi * f * t) * env * amp).astype(np.float32)
        out[start:start + dur, 0] += click
        out[start:start + dur, 1] += click
    return out


def main(only):
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    model = get_model("htdemucs"); model.eval()
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    model.to(dev)
    sources = model.sources  # ['drums','bass','other','vocals']

    log = []
    for r in SET:
        slug = r["f"]
        if only and slug not in only:
            continue
        d = os.path.join(OUT, slug)
        os.makedirs(d, exist_ok=True)
        if all(os.path.exists(os.path.join(d, s + ".wav")) for s in sources):
            print(f"skip {slug} (stems exist)"); continue
        src = os.path.join(AUDIO, slug + ".mp3")
        if not os.path.exists(src):
            print(f"MISSING {src}"); continue
        t0 = time.time()
        wav_path = os.path.join(TMP, slug + ".wav")
        decode(src, wav_path)
        x, sr = sf.read(wav_path, dtype="float32", always_2d=True)
        wav = torch.from_numpy(x.T.copy())
        ref = wav.mean(0); wavn = (wav - ref.mean()) / (ref.std() + 1e-9)
        try:
            out = apply_model(model, wavn[None].to(dev), device=dev, progress=False)[0]
        except Exception as e:
            print(f"  {slug}: {dev} failed ({e}); retry cpu"); model.to("cpu")
            out = apply_model(model, wavn[None], device="cpu", progress=False)[0]
            model.to(dev)
        out = out * ref.std() + ref.mean()
        stems = {}
        for i, s in enumerate(sources):
            arr = out[i].cpu().numpy().T
            sf.write(os.path.join(d, s + ".wav"), arr, sr, subtype="PCM_24")
            stems[s] = arr
        # instrumental bed = everything but the lead vocal
        inst = stems["drums"] + stems["bass"] + stems["other"]
        sf.write(os.path.join(d, "instrumental.wav"), inst, sr, subtype="PCM_24")
        # count-in at the track's native tempo
        bpm = r.get("native") or r.get("bpm") or 120.0
        sf.write(os.path.join(d, "countin.wav"), countin(bpm), sr, subtype="PCM_24")

        b = BEATS.get(slug, {})
        beat_list = b.get("beats") or []
        dur = x.shape[0] / sr
        bars = int(len(beat_list) // 4) if beat_list else int(dur / (60.0 / bpm) / 4)
        k = KEYS.get(slug, {})
        session = {
            "slug": slug,
            "title": r.get("t"),
            "bpm_native": round(float(bpm), 2),
            "bpm_in_set": r.get("bpm"),
            "key": k.get("key") or r.get("key"),
            "camelot": k.get("camelot"),
            "beats_per_bar": 4,
            "bars": bars,
            "duration_sec": round(dur, 2),
            "first_beat_sec": round(beat_list[0], 4) if beat_list else None,
            "kick_offset_ms": b.get("kick_offset_ms"),
            "loudness_lufs": MASTER.get(slug, {}).get("mp3_320", {}).get("lufs"),
            "files": {s: s + ".wav" for s in sources} | {"instrumental": "instrumental.wav", "countin": "countin.wav"},
            "note": "Record over instrumental.wav (no lead vocal). tempo = bpm_native; "
                    "first_beat_sec is where bar 1 starts. Stems are 24-bit/44.1k, sample-aligned.",
        }
        json.dump(session, open(os.path.join(d, "session.json"), "w"), ensure_ascii=False, indent=1)
        os.remove(wav_path)
        dt = time.time() - t0
        print(f"done {slug} ({dt:.0f}s) bpm={bpm} key={session['key']} bars={bars}")
        log.append({"slug": slug, "sec": round(dt, 1)})
    json.dump(log, open(os.path.join(OUT, "_run_log.json"), "w"), indent=1)


if __name__ == "__main__":
    main(set(sys.argv[1:]))
