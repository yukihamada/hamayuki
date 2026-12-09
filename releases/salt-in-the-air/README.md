# Salt in the Air (Extended Mix) — making-of

A HAMAYUKI single, released 2026-12-09. 4:17 · 123 BPM · A major · -14.1 LUFS.
Listen: https://pacifica.dance/djs/hamayuki/ · https://pacifica.dance/ja/djs/hamayuki/ ([日本語](#日本語))

## The brief
"Research today's strongest music and release something that goes beyond it."
We took the Beatport genre #1s in early December 2026 as the reference:
Afro House #1 ERAN, NOTHANKYOU & Aycond "Sambei" and Melodic House & Techno #1 Rampa, AN21 & Samm (BE) "Flexion".
The target was to keep their strengths (hypnotic hand percussion, a short vocal hook, long DJ-friendly intro and outro) and add something of our own: ukulele-led breaks, the sound of the Pacific.
**We do not claim it beats them** — there are no plays or chart data yet.

## How it was made
1. **9 takes** with MUREKA (via the teai.io media API, 40 credits each, 360 in total). Prompts and lyrics: [`prompts.json`](prompts.json), scripts `pipeline/gen*.py`.
2. **Machine comparison, not ears**: AudioSet tagging (PANNs) for instruments, Demucs + Whisper for vocals, loudness/contrast/key measurements ([`analyze.py`](pipeline/analyze.py), [`tag.py`](pipeline/tag.py), [`key.py`](pipeline/key.py), results in [`data/`](data/)). Two A-major takes with different strengths were picked: **r3-a** (percussion) and **r2-c** (ukulele + the vocal sung as written).
3. **Edit** ([`build2.py`](pipeline/build2.py)): a constant 122.995 BPM grid from a comb search on the low-band onsets, r2-c time-stretched to it, joins on bar lines with full one-beat equal-power crossfades. Only r3-a bars without any vocal were used. 16-bar drums-first intro and 16-bar drums+bass outro from stems, per-bar shaker builds, and the cleanly sung first hook used both times.
4. **Master**: 25 Hz high-pass → -14 LUFS → 4× oversampled limiter (ceiling -2.0) → MP3 320k (repo [`pipeline/hamayuki_master.py`](../../pipeline/hamayuki_master.py)).
5. **Checks** ([`verify.py`](pipeline/verify.py) → [`data/verify_report.json`](data/verify_report.json)): kick phase within ±15 ms in every 8 bars, enough low end in intro/outro, highs rising every bar into each drop, no bar below -20 dB. Page tests ([`test_page.py`](pipeline/test_page.py)): EN/JA × 390/1280 px, playback, chapter seek, no overflow, no console errors — run in production too.

## Review: 47 → 73 → 80 → 82 → 86
An independent reviewer scored each version on five axes (hook, groove/DJ use, arrangement, sound, page) against fixed criteria. Main fixes along the way:
- crossfades that were half a beat off; Demucs stems lagging 1105 samples (25 ms) because the MP3 encoder delay is not trimmed
- a real DJ outro; leftover vocal fragments; near-silent bars; weak builds
- the second vocal was mis-heard in the mix → replaced by the first, cleanly sung hook (both now transcribe as written)

Not 100: what remains needs human ears (vocal quality, kick/bass feel, whether the ukulele reads as the lead, the join at 2:51, the build effects), and there is no memorable hook in the first 30 s because the DJ intro came first.

`build2.py` and friends are record-keeping code that assume the production folder layout. The audio is not in this repository.

## 日本語

2026年12月9日公開のHAMAYUKIの新曲。4分17秒・123BPM・A major。

- **お題**：「現時点の最強の音楽をリサーチして、その上をいくものを」。2026年12月上旬のBeatportジャンル1位（Afro House「Sambei」、Melodic House & Techno「Flexion」）を基準にし、その強み（手で叩く打楽器の催眠的なノリ・短い歌のフック・DJ用の長いイントロとアウトロ）に、ウクレレが主役のブレイク（太平洋の音）を足した。勝ったとは主張しない。
- **作り方**：MUREKAで9テイク（360クレジット）→ 楽器判定・分離＋文字起こし・音の測定で比べて2本を選ぶ → 1本のテンポ格子に合わせて小節の頭でつなぐ（歌の無い小節だけ使用）→ DJ用イントロ・アウトロ、小節ごとに増えるシェイカーのビルド、歌詞どおりに歌えた1回目の歌を2回とも使用 → -14 LUFSにマスタリング。
- **評価**：独立の評価担当が同じ5軸で採点し 47→73→80→82→86。残りは人の耳での確認（歌声の質、キックとベースのノリ、ウクレレが主役に聞こえるか、2:51のつなぎ目）と、最初の30秒にフックが無い点（DJ用イントロを優先）。
- コードは制作時のフォルダ構成を前提にした記録用。音源は含めていない。
