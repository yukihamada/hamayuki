# HAMAYUKI — ISHITSUBU (石つぶ)

日本語: [制作・マスタリング手順](#日本語) · [HAMAYUKI artist page](https://pacifica.dance/hamayuki/)

ISHITSUBU starts from a sound: small stones hitting, skipping, scattering and rubbing. The four mixes are programmed instrumental tracks. Each sound is synthesized with Python and NumPy; no recorded samples, vocalist, or external music-generation API is needed. Synthesized pebbles with the same sound engine run through all four versions, while drums, bass and harmony change in 8-bar phrases.

| Mix | Tempo | Bars | Length | Render | What changes |
|---|---:|---:|---:|---|---|
| Afro House | 122 BPM | 112 | 3:40 | `render_new.py afro` | Swung shakers, tuned hand drums with timed variation, a four-note mallet hook and deep syncopated bass |
| Melodic House | 124 BPM | 112 | 3:37 | `render_new.py melodic` | Sustained ducked pads, an arpeggio and a brighter chord lift over a steady four-on-the-floor |
| Deep House | 126 BPM | 96 | 3:03 | `render_house.py` | Syncopated bass, electric-piano-style voicings and swung percussion |
| Extended Club Techno | 134 BPM | 144 | 4:18 | `render.py --club` | 16-bar DJ intro and outro; three pebble fills leading into a kick-only first beat |

### Rebuild all four mixes

Tested with Python 3.15.2, NumPy 2.5.5 and FFmpeg 9.0.2. Install FFmpeg/FFprobe with `libmp3lame` support (on macOS with Homebrew: `brew install ffmpeg`). Run these commands **from this directory**; allow about 650 MB for the premasters, mastered WAV and MP3 files. No API credentials are required.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install 'numpy==2.5.5'
ffmpeg -hide_banner -h encoder=libmp3lame
python3 render_new.py afro
sh master_club.sh ISHITSUBU_Afro_House 'ISHITSUBU (Afro House Mix)' 3.3 0.8
python3 render_new.py melodic
sh master_club.sh ISHITSUBU_Melodic_House 'ISHITSUBU (Melodic House Mix)' 3.3 1.0
python3 render_house.py
sh master_club.sh ISHITSUBU_House 'ISHITSUBU (Deep House Mix)' 3.35 0.75
python3 render.py --club
sh master_club.sh ISHITSUBU_Club_Techno 'ISHITSUBU (Extended Club Techno)'
```

Each render writes a stereo 48 kHz, 32-bit integer PCM premaster and a JSON cue sheet. A pebble hit blends a short burst of band-shaped noise with four inharmonic resonances; the scraping variation uses staggered micro-grains. Kick, tuned skin drums, bass, FM/additive tones and pads are generated independently, placed on the beat grid with explicit accents and timed offsets, then panned and summed. The tempo, cue points and random seed are in the source. All four rebuilt premasters matched the original renders byte for byte in the tested environment. Exact dithered samples and codec bytes can vary with tools and versions.

### Mastering and verification

48 kHz premaster → 26 Hz high-pass → mild cuts around 53 Hz and 310 Hz → a small 2.35 kHz presence lift → gain → 4× oversampling and a short lookahead limiter → triangular dither to 24-bit WAV / 320 kbps MP3. We checked the decoded output of both formats rather than treating the limiter setting as the final true peak.

| Mix | WAV integrated / true peak | MP3 integrated / true peak |
|---|---|---|
| Afro House | −12.6 LUFS / −1.6 dBTP | −12.6 LUFS / −1.0 dBTP |
| Melodic House | −12.7 LUFS / −1.6 dBTP | −12.7 LUFS / −1.3 dBTP |
| Deep House | −12.7 LUFS / −1.6 dBTP | −12.7 LUFS / −1.0 dBTP |
| Extended Club Techno | −13.5 LUFS / −1.5 dBTP | −13.6 LUFS / −1.1 dBTP |

```sh
ffprobe -v error -show_entries stream=codec_name,sample_rate,channels,duration,bits_per_sample ISHITSUBU_Afro_House.wav
ffmpeg -hide_banner -nostats -i ISHITSUBU_Afro_House.mp3 -af ebur128=peak=true -f null -
```

Genre reference: [Beatportal’s 2026 chart recap](https://www.beatportal.com/articles/1739708-chart-toppers-beatports-best-selling-tracks-artists-and-labels-of-2026) (checked 11 Dec 2026). The charts informed genre selection; no work on the charts was sampled or recreated.

## 日本語

[English ↑](#hamayuki--ishitsubu-石つぶ) · [再現コマンド](#rebuild-all-four-mixes) · [ラウドネス実測値](#mastering-and-verification)

小石が当たる・跳ねる・擦れる音を、短いノイズと互いに倍音関係にない共鳴を組み合わせて合成しました。同じ礫の音源を4つのミックスで使い、8小節ごとに打楽器・ベース・上ものを入れ替えています。声や外部サンプルは使っていません。

- **Afro House**：122 BPM。タイミングを少しずらした皮の打楽器とシェイカー、木琴風の4音モチーフ。16小節ずつのDJ用イントロ・アウトロ。
- **Melodic House**：124 BPM。キックに合わせて引っ込むパッド、アルペジオ、後半の和音の変化。16小節ずつのDJ用イントロ・アウトロ。
- **Deep House**：126 BPM。跳ねるベースとエレピ風の和音。
- **Extended Club Techno**：134 BPM。前後16小節はDJ用。3箇所で礫だけを一瞬残し、最初の1拍をキックだけにしました。

上のコマンドでアレンジ、ミックス、マスタリングまで再現できます。マスタリングでは、26 Hz以下の帯域を整理し、53 Hzと310 Hz付近を軽く引き、2.35 kHz付近で礫の輪郭を補いました。4倍にオーバーサンプリングしてピークを整え、24bit WAVと320 kbps MP3を出力します。上表はエンコード後の実測値です。クラブPAでの確認は行っていません。
