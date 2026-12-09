# Play the parts — HAMAYUKI stems player

Released 2026-12-09. All 25 HAMAYUKI tracks (the new single plus the 24 tracks of Sessions #01), each split into four parts — drums, bass, melody (Demucs's "other" stem: chords, keys, guitar and everything else) and vocals — that you can mute, solo, loop and download in the browser.
Play: https://pacifica.dance/hamayuki/stems/ ([日本語](#日本語))

<img src="docs/phone-ja.jpg" width="260" alt="The player at phone width (Japanese)"> <img src="docs/desktop-en.jpg" width="520" alt="The player at desktop width (English)">

## The brief
"Split all my tracks into parts, offer them, and let people do things with them while they play."

## What it does
- **Mute / solo / volume** per part, and one-tap combinations: all, no vocals, drums + bass, drums only, melody only, vocals only.
- **Loops** of 1, 4 or 8 bars that start on a bar line and repeat without a gap.
- **Filter** (one knob: left = darker, right = thinner, centre = off) and **tempo** ±8% (pitch moves with it, like a turntable).
- **Downloads**: each part as MP3, plus a JSON file with BPM, key and bar lines.
- **Keyboard**: Space = play/pause, 1–4 = parts, L = loop, ←/→ = one bar.
- Japanese / English.

## How it works
1. **Separation** ([`pipeline/separate_stems.py`](pipeline/separate_stems.py)): Demucs `htdemucs` (4 stems) on the mastered tracks. These are machine-separated parts, so a little of one part can bleed into another; tracks without singing have an empty vocal part.
2. **Web files and bar grid** ([`prep.py`](pipeline/prep.py), [`fix_grid.py`](pipeline/fix_grid.py), [`fix_grid2.py`](pipeline/fix_grid2.py)):
   - MP3 128k CBR per part. During development the decoded MP3 was compared with the WAV in Chromium and WebKit and lined up with 0 samples of lag (a one-off check, not kept as a script).
   - Tempo from a comb search on the drums part. Each bar line is placed on the **start of the kick** rather than its low-band energy peak, which sat about 12 ms later. Check: [`onset_check.py`](pipeline/onset_check.py) → [`data/onset_check.log`](data/onset_check.log) — kick onsets relative to the grid, median of the per-track medians −0.09 ms (per-track medians −0.3 to +0.4 ms; clear kick hits only, 213–464 per track). The `kick_resid_ms` field in `tracks.json` is different: the spread of individual kicks around the fitted grid from the first pass.
   - The first beat of the bar is chosen by a majority of three measures (where the beat pattern changes, bar-level novelty, first sound). On 9 tracks the measures disagree; the page says so and offers a "shift by one beat" button, saved per track on the device.
   - Key shown as "A major (11B)"; BPM and key are written into the MP3 tags.
   - Result: [`data/tracks.json`](data/tracks.json) (also waveform peaks, 400 per part).
3. **Player** ([`web/stems.js`](web/stems.js), [`web/index.html`](web/index.html)): Web Audio.
   - All four parts are decoded and started on the same clock tick, so they stay sample-locked.
   - Loops use the sources' own loop points.
   - Play, pause and seek fade over 12 ms, so there are no clicks.
   - The filter is a low-pass and a high-pass in series, so it never switches type mid-sound.
4. **Tests** ([`pipeline/test_stems.py`](pipeline/test_stems.py) → [`data/test_report.json`](data/test_report.json)):
   - Runs on Chromium and WebKit, at 390 and 1280 px, in Japanese and English.
   - Measured on the real output level: muting a part lowers it and solo works. It also checks seek, loops landing on bar lines (including near the start of a track), switching tracks while loading, Space on a slider, and no console errors or horizontal overflow.
   - Run against production too.

## Review: 67 → 86 → 95 → 98
An independent reviewer scored each version on five axes against fixed criteria: playability, accuracy and sound, ease of use, reliability, and offering/presentation. Main fixes along the way:
- Bar lines sat about 12 ms after the kick, so loops cut its attack → moved to the kick's onset.
- The first beat was off on some tracks → majority vote, plus the shift button.
- Tapping a part's name while another part was soloed did the opposite of what was expected.
- Switching tracks during loading froze the player.
- Clicks and dropouts on play, pause, seek and filter moves.
- The waveform blocked vertical scrolling on phones.
- Controls were smaller than 44 px.
- Loops at the very start of 3 tracks came out 7–30 ms short.

**Not 100.** What remains needs human ears or a real iPhone:
- the first beat on the 9 estimated tracks;
- loop seams where a bass or pad note rings across the loop point;
- whether four very quiet vocal parts are really singing;
- memory and playback on iOS: about 365 MB decoded for the longest track, the silent switch, and resuming after screen lock.

## Terms for the audio
The audio is not in this repository. On the page, the parts are free for personal practice, DJing and remix sketches; to release or sell something made with them, or to get uncompressed WAV, get in touch first via https://pacifica.dance/collab. The code here is MIT like the rest of the repository.

## Files and run order
| Step | File | What it does |
|---|---|---|
| 1 | [`pipeline/separate_stems.py`](pipeline/separate_stems.py) | Demucs separation → WAV parts per track |
| 2 | [`pipeline/prep.py`](pipeline/prep.py) | MP3 parts, first bar grid, waveform peaks → `tracks.json` |
| 3 | [`pipeline/fix_grid.py`](pipeline/fix_grid.py) | Bar lines moved to the kick onset, key names, MP3 tags. Log: [`data/fix_grid.log`](data/fix_grid.log) (per track: onset shift, beat-change votes, chosen shift, bar 1 time, vocal level, key) |
| 4 | [`pipeline/fix_grid2.py`](pipeline/fix_grid2.py) | First beat by majority of three measures, confidence, vocal classes. Log: [`data/fix_grid2.log`](data/fix_grid2.log) |
| 5 | [`pipeline/fix_r2.py`](pipeline/fix_r2.py) | One-off patch of the round-2 review fixes: bar 1 may start a few ms before 0 s (`first_bar` wraps below 0, bar count recounted), real file sizes, page text, keyboard, 44 px sliders |
| — | [`pipeline/onset_check.py`](pipeline/onset_check.py) | Accuracy check of the bar grid → [`data/onset_check.log`](data/onset_check.log) |
| — | [`pipeline/test_stems.py`](pipeline/test_stems.py) | Browser tests (Playwright) → [`data/test_report.json`](data/test_report.json) |
| — | [`web/`](web/) | The page and player as served |

The scripts are record-keeping code that assume the production folder layout (`~/workspace/pacifica-dance`, `~/workspace/hamayuki-stems`).

## 日本語

2026年12月9日公開。HAMAYUKIの全25曲（新曲＋Sessions #01の24曲）を、ドラム・ベース・上もの（コード・鍵盤・ギターなど、歌とリズム以外のすべて）・歌の4パートに分け、ブラウザで鳴らし分けられるようにしました。
https://pacifica.dance/hamayuki/stems/

**お題**：「僕の曲全部パート分けて提供して、再生の時に色々できないかな」

**できること**
- パートごとに消す・ソロ・音量。「全部／歌なし／ドラム＋ベース／ドラムだけ／上ものだけ／歌だけ」をワンタップで切り替え。
- 小節の区切りから始まる1・4・8小節ループ（継ぎ目なし）。
- フィルター（左＝こもらせる、右＝軽くする、真ん中＝オフ）とテンポ±8%（レコードと同じく音の高さも変わる）。
- 各パートのMP3と、BPM・キー・小節線のJSONをダウンロード。
- キーボード：スペース＝再生/停止、1〜4＝パート、L＝ループ、←→＝1小節移動。日本語・英語。

**作り方**
1. 分離（`separate_stems.py`）：Demucs（htdemucs）で4パートに分けた。機械で分けた音なので、パートどうしに少し音がにじむ。歌の無い曲は歌のパートが空。
2. 配信用ファイルと小節線（`prep.py` → `fix_grid.py` → `fix_grid2.py`）：
   - パートごとにMP3 128k。開発中に、ブラウザで戻したMP3とWAVのずれが0サンプルであることを一度確かめた（スクリプトとしては残していない）。
   - テンポはドラムのパートから測り、小節線はキックの鳴り始めに合わせた。以前は約12ms遅い低音の山に合わせていた。確認は `onset_check.py` で行い、結果は `data/onset_check.log` にある（曲ごとの中央値の中央値 −0.09ms、曲ごとの中央値は −0.3〜+0.4ms。はっきりしたキックだけを数えた。1曲あたり213〜464発）。
   - 小節の頭（1拍目）は3つの方法の多数決で決めた。9曲は意見が割れたので「推定」と表示し、「1拍ずらす」ボタンを付けた（曲ごとに端末へ保存）。
   - キーは「A major (11B)」の形で表示し、BPMとキーはMP3のタグにも書いた。
3. 再生（`web/stems.js`）：Web Audioで4パートを同じ時刻に始め、サンプル単位でそろえている。再生・停止・移動は12msでフェードし、プチッという音を消した。フィルターはローパスとハイパスを直列にしてあり、途中で種類を切り替えない。
4. テスト（`test_stems.py` → `data/test_report.json`）：Playwright の Chromium・WebKit × 390px・1280px × 日英の全組み合わせで、実際の出力音量を測って確認した。本番でも同じテストを実施。

**評価**：独立の評価担当が同じ5軸で採点し、67→86→95→98。途中で直した主な点：
- 小節線がキックより遅く、ループでキックの頭が欠けていた
- 小節の頭がずれる曲があった
- ソロ中にパート名を押すと逆の結果になった
- 読み込み中に曲を替えると固まった
- 再生・停止・移動・フィルターでプチッという音や音切れが出た
- スマホで波形の上をスクロールできなかった
- 押す部品が44pxより小さかった
- 3曲で、曲頭からのループが7〜30ms短かった

**100点でない理由**：人の耳での確認（推定9曲の小節の頭、ループの継ぎ目、ごく小さい歌4曲の中身）と、iPhone実機での確認（長い曲で約365MB使うメモリ、マナーモード、画面ロック後の再開）が残っている。

**音源の利用条件**：音源はこのリポジトリに含めていない。ページで配っているパートは、個人の練習・DJ・リミックスの試作には自由に使える。公開・販売する場合と、非圧縮のWAVが必要な場合は、https://pacifica.dance/collab から連絡してください。コードはMIT。

スクリプトは制作時のフォルダ構成（`~/workspace/pacifica-dance`、`~/workspace/hamayuki-stems`）を前提にした記録用。実行順と各ファイルの役割は上の「Files and run order」の表を参照。
