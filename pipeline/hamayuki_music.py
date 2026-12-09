"""HAMAYUKI tracks + sunset mix: one shared player snippet for both the directory page and /hamayuki/."""
import html as _html, json

BASE = '/hamayuki/audio/'
# (file, title, bpm, kind) kind: new = made for HAMAYUKI, sol = SOLUNA original
# (file, title, measured BPM, kind)  kind: new = made for HAMAYUKI, voice = new + HAMAYUKI's synthesized voice, sol = made for SOLUNA
TRACKS = [
    ('first-ember', 'First Ember', 116, 'new'),
    ('sunset-drive', 'Sunset Drive', 116, 'sol'),
    ('horizon', 'Horizon', 118, 'sol'),
    ('rooftop-lagos', 'Rooftop Lagos', 118, 'sol'),
    ('desert-bloom', 'Desert Bloom', 118, 'sol'),
    ('snow-falls-voice', 'Snow Falls on the Beach (Voice)', 118, 'voice'),
    ('organic-afro-house', 'Organic Afro House', 118, 'vocal'),
    ('snow-on-the-beach', 'Snow on the Beach', 118, 'new'),
    ('sunset-terrace', 'Sunset Terrace', 119, 'sol'),
    ('log-drum-dawn', 'Log Drum Dawn', 111, 'sol'),
    ('trade-winds', 'Trade Winds', 120, 'sol'),
    ('shoreline-glow', 'Shoreline Glow', 120, 'new'),
    ('deep-house-afro-intro', 'Deep House (Afro Intro)', 122, 'vocal'),
    ('tidal-turn', 'Tidal Turn', 122, 'new'),
    ('kapolei-golden-hour', 'Kapolei Golden Hour', 123, 'new'),
    ('lantern-festival', 'Lantern Festival', 123, 'new'),
    ('blue-hour', 'Blue Hour', 123, 'new'),
    ('disco-ball-rise', 'Disco Ball Rise', 123, 'sol'),
    ('warm-rise', 'Warm Rise', 123, 'new'),
    ('night-tide', 'Night Tide', 123, 'new'),
    ('tribal-circuit', 'Tribal Circuit', 124, 'sol'),
    ('afro-tech', 'Afro Tech', 124, 'vocal'),
    ('ember-drive', 'Ember Drive', 123, 'new'),
    ('last-light', 'Last Light', 123, 'new'),
]
MIX00 = ['sunset-drive', 'desert-bloom', 'snow-on-the-beach', 'sunset-terrace', 'kapolei-golden-hour', 'uplift', 'handover']
MIX = ('sunset-mix-00', 'HAMAYUKI Sunset Mix #00')
import os as _os, json as _json
_META = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'master_report.json')

T = {
    'ja': dict(
        tracks_h='オリジナル曲（{n}曲）',
        s01='HAMAYUKI Sessions #01',
        s01_sub='夕暮れの時間を想定して、AI作曲ツール（MUREKA）で作った下の{n}曲（1曲は濱田優貴の声をもとにした合成音声入り）から、自動の解析でそれぞれ展開の多い約2分を選んでつないだミックス（約{m}分）。116BPMから上げていき、中盤で声入りの曲とアマピアノでいったん落とし、終盤の124BPMへもう一度上げる流れ。つなぎ目ごとにキーを確かめ、キーが合う箇所はフィルターを使わずベースだけを入れ替える自然なクロスフェード、合わない箇所は短くつなぐかフィルターで場面を切り替え（1曲は半音上げて調整）、HAMAYUKIの声のタグ（合成音声）を始まり・盛り上がり・終わりに入れています。曲の並びはHAMAYUKIのセットの組み立てどおり。ファイルの大きさの都合で3つに分かれていて、続けて再生されます。',
        mix00_sub='最初の試作（AI作曲の7曲・約{m}分）。',
        tracks_sub='すべてAI作曲ツール（MUREKA）で作った曲。「NEW」はHAMAYUKIのために作った曲、「VOICE」はそれに濱田優貴の声をもとにした合成音声（KOE）を重ねた曲、「VOCAL」はSOLUNAのために作った曲のうち、AIが生成した歌声入りの曲、ほかはSOLUNAのために作った曲。',
        inmix='（ミックスでは124BPMに合わせて使用）', role='下の曲とミックスについて：作曲はAI（MUREKA）。HAMAYUKIの担当は、新曲11曲の方向づけ（どんな曲を作るか）と、24曲すべての選曲・曲順・テンポの上げ方・つなぎの組み立て。つなぎの処理（テンポ合わせ・クロスフェード）は自動。', chap='曲目と時間（押すとその曲から再生）', new='NEW', voice='VOICE', vocal='VOCAL', sol='SOLUNA', play='再生', pause='一時停止', part='パート', more='残りの{k}曲を表示',
    ),
    'en': dict(
        tracks_h='Original tracks ({n})',
        s01='HAMAYUKI Sessions #01',
        s01_sub='Built for sunset: the roughly two minutes an automatic analysis rated most eventful in each of the {n} tracks below, all made with the AI music tool MUREKA (one with a synthesized voice based on Yuki Hamada’s own), joined into about {m} min. It rises from 116 BPM, drops back mid-set with the voice track and an amapiano surprise, then climbs again to 124 BPM. Keys are checked at every change: where keys match, a natural bass-swap crossfade with no filter; where they clash, either a short blend (one track is shifted up a semitone) or a filter sweep. A few HAMAYUKI voice tags (synthesized) sit at the opening, a peak and the close. The order follows the HAMAYUKI set structure. It is split into three files because of file size and plays straight through.',
        mix00_sub='The first trial (7 AI-made tracks, about {m} min).',
        tracks_sub='All made with the AI music tool MUREKA. “NEW” tracks were made for HAMAYUKI, “VOICE” adds a synthesized voice based on Yuki Hamada’s own voice (KOE), “VOCAL” tracks were made for SOLUNA and have AI-generated vocals, and the others were made for SOLUNA.',
        inmix=' (played at 124 BPM in the mix)', role='About the tracks and mixes below: the music is composed by AI (MUREKA). HAMAYUKI directed the 11 new tracks (what to make) and handled the selection, order, tempo ramp and transitions for all 24. The transition processing itself (tempo matching, crossfades) is automatic.', chap='Tracklist with times (tap to jump)', new='NEW', voice='VOICE', vocal='VOCAL', sol='SOLUNA', play='Play', pause='Pause', part='Part', more='Show {k} more tracks',
    ),
}

# Featured new release (2026-12-09). Making-of: ~/workspace/tasks/hamayuki-apex-20261209 (build2.py, verify.py)
NEW = dict(file='salt-in-the-air', title='Salt in the Air (Extended Mix)', bpm=123, key='A major', date='2026-12-09')
# chapter times = build2_report.json marks (bar x 1.9513 s); vocal entries from the transcribed vocal stem
NEW_CH = [(0.0, 'intro'), (15.6, 'uke'), (31.2, 'groove'), (62.4, 'break1'), (75.9, 'hook1'), (85.9, 'build'), (93.7, 'drop1'),
          (123.3, 'hook2'), (140.5, 'break2'), (156.1, 'drop2'), (187.3, 'break3'), (202.9, 'drop3'), (226.4, 'outro')]
NEW_T = {
    'ja': dict(
        kick='新曲（2026年12月9日）', len='4分17秒',
        lead='2026年12月上旬にBeatportで1位だった2曲に挑んだ曲です。Afro House 1位の ERAN, NOTHANKYOU & Aycond「Sambei」と、Melodic House & Techno 1位の Rampa, AN21 & Samm (BE)「Flexion」。2曲の強み（手で叩く打楽器の催眠的なノリ、短い歌のフック、DJがつなぎやすい長いイントロとアウトロ）を入れたうえで、太平洋の音として、ウクレレが主役になるブレイクを2回入れました。',
        ch_h='聴きどころ（押すとその位置から再生）',
        ch=dict(intro='ドラムだけのDJ用イントロ', uke='上もの（メロディ楽器）とシェイカー', groove='打楽器とベースのグルーヴ', break1='ウクレレのブレイク', hook1='歌（1回目）',
                build='ビルド', drop1='ドロップ', hook2='歌（2回目）', break2='ウクレレのブレイク（2回目）', drop2='ドロップ（2回目・16小節）',
                break3='ブレイク（ベースがせり上がる）', drop3='最後のドロップ', outro='ドラムとベースだけのDJ用アウトロ（16小節）'),
        lyr='歌詞（2回とも同じ）：「Salt in the air, we come alive / Pacific light, don’t say goodbye」',
        how='作曲はAI（MUREKA）。指示文を9通り書いて9回生成し、楽器の判定・文字起こし・音の測定で比べて、同じキー（A major）で良い所が違う2回分を選びました。片方のテンポをもう片方に合わせ（123BPM）、小節の頭でつないでいます。打楽器が強い回からは、歌の入っていない小節だけを使いました（その回の歌は崩れていたため）。歌は歌詞どおりに歌えていた回の1回目を、2回とも使っています。ビルド（小節ごとに増えるシェイカーと控えめな効果音）と、DJ用のイントロ・アウトロは編集で足しました。比べたのは機械による判定と測定で、人の耳による聴き比べではありません。HAMAYUKIの担当は、狙いと歌詞の方向づけ、比べ方、選曲、編集。',
        honest='1位の2曲より良いかどうかは、再生数もチャートもまだ無いので主張しません。聴いて判断してください。'),
    'en': dict(
        kick='New release (9 December 2026)', len='4:17',
        lead='A track made to take on the two Beatport #1s of early December 2026: ERAN, NOTHANKYOU & Aycond “Sambei” (Afro House) and Rampa, AN21 & Samm (BE) “Flexion” (Melodic House & Techno). It keeps their strengths — hypnotic hand percussion, a short vocal hook, and long intro and outro that DJs can mix — and adds a Pacific sound: two breaks led by the ukulele.',
        ch_h='Where to listen (tap to jump)',
        ch=dict(intro='Drums-only DJ intro', uke='Melodic layer and shakers', groove='Percussion and bass groove', break1='Ukulele break', hook1='Vocal (first time)',
                build='Build', drop1='Drop', hook2='Vocal (second time)', break2='Second ukulele break', drop2='Second drop (16 bars)',
                break3='Break (the bass climbs back)', drop3='Final drop', outro='Drums-and-bass DJ outro (16 bars)'),
        lyr='Lyrics (the same both times): “Salt in the air, we come alive / Pacific light, don’t say goodbye”',
        how='Composed with the AI music tool MUREKA. We wrote nine different prompts, generated nine takes, compared them with instrument detection, transcription and audio measurements, and chose two takes in the same key (A major) that were strong in different ways. One was time-stretched to the other’s tempo (123 BPM) and they are joined on the downbeat. From the take with the strongest percussion we used only bars without vocals (its vocal was garbled); the vocal is the first hook of the take that sang the lyrics cleanly, used both times. The builds (a shaker layer that grows every bar plus a quiet riser) and the DJ intro and outro were added in the edit. The comparison was done by machine detection and measurement, not by ear. HAMAYUKI set the brief and the lyric direction, the comparison method, the selection and the edit.',
        honest='Whether it beats those #1s, we don’t claim — there are no plays or chart numbers yet. Have a listen and decide.'),
}

def new_release(lang):
    x = NEW_T[lang]; e = _html.escape
    ch = ''.join(f'<li><button type="button" data-t="{t:.2f}"><span class="tm">{int(t // 60)}:{int(t % 60):02d}</span>{e(x["ch"][k])}</button></li>' for t, k in NEW_CH)
    return (f'<div class="hy-mix hy-new" id="new-release"><span class="hy-kick">{e(x["kick"])}</span><b>{e(NEW["title"])}</b>'
            f'<p class="hy-meta">{NEW["bpm"]} BPM · {e(NEW["key"])} · {e(x["len"])}</p>'
            f'<p class="hy-lead">{e(x["lead"])}</p>'
            f'<audio controls preload="none" src="{BASE}{NEW["file"]}.mp3"></audio>'
            f'<details class="hy-chap"><summary>{e(x["ch_h"])}</summary><ol>{ch}</ol></details>'
            f'<p>{e(x["lyr"])}</p><p>{e(x["how"])}</p><p>{e(x["honest"])}</p></div>')

CSS = """<style>
.hy-mix{border:1px solid var(--line,#2a2a2e);border-radius:12px;padding:16px;display:grid;gap:10px;margin:4px 0 14px}
.hy-mix b{font-size:16px}
.hy-mix p,.hy-sub{font-size:13.5px;line-height:1.75;color:var(--dim,#9a9a9f);margin:0}
.hy-mix audio{width:100%;height:44px;color-scheme:dark}
.hy-parts{display:flex;gap:8px;flex-wrap:wrap}
.hy-parts button{min-height:44px;padding:0 14px;border-radius:999px;border:1px solid var(--line,#2a2a2e);background:none;color:inherit;font:inherit;font-size:13px;cursor:pointer}
.hy-parts button[aria-current="true"]{border-color:var(--gold,#c9a962);color:var(--gold,#c9a962)}
.hy-h{font-size:13px!important;color:var(--dim,#9a9a9f)!important;font-weight:600!important;letter-spacing:.06em;margin:18px 0 8px!important;line-height:1.5}
.hy-tr{list-style:none;padding:0;margin:10px 0 0;display:grid;gap:8px}
.hy-tr li{display:flex;align-items:center;gap:12px;border:1px solid var(--line,#2a2a2e);border-radius:10px;padding:8px 12px 8px 8px}
.hy-tr button{flex:0 0 44px;width:44px;height:44px;border-radius:50%;border:1px solid var(--gold,#c9a962);background:none;color:var(--gold,#c9a962);font-size:15px;cursor:pointer}
.hy-tr button[aria-pressed="true"]{background:var(--gold,#c9a962);color:#0a0a0c}
.hy-tr .t{flex:1;min-width:0;display:flex;flex-direction:column}
.hy-tr .t small{color:var(--dim,#9a9a9f);font-size:12px;font-variant-numeric:tabular-nums}
.hy-tag{font-size:10.5px;letter-spacing:.08em;border:1px solid var(--line,#2a2a2e);border-radius:999px;padding:2px 8px;color:var(--dim,#9a9a9f);white-space:nowrap}
.hy-tag.new,.hy-tag.voice{border-color:var(--gold,#c9a962);color:var(--gold,#c9a962)}
.hy-chap summary{cursor:pointer;min-height:44px;display:flex;align-items:center;color:var(--gold,#c9a962);font-size:13.5px}
.hy-chap ol{list-style:none;padding:0;margin:4px 0 0;display:grid;gap:2px}
.hy-chap button{width:100%;min-height:44px;display:flex;gap:12px;align-items:center;background:none;border:0;border-bottom:1px dashed var(--line,#2a2a2e);color:inherit;font:inherit;font-size:13.5px;text-align:left;cursor:pointer;padding:6px 2px}
.hy-chap button[data-wait]::after{content:'…';margin-left:auto;color:var(--gold,#c9a962)}
.hy-chap .tm{font-variant-numeric:tabular-nums;color:var(--dim,#9a9a9f);min-width:3.2em}
.hy-more summary{cursor:pointer;min-height:44px;display:flex;align-items:center;color:var(--gold,#c9a962);font-size:13.5px;list-style:none}
.hy-more summary::-webkit-details-marker{display:none}
.hy-new{border-color:var(--gold,#c9a962)}
.hy-new .hy-lead{color:inherit;font-size:14.5px}
.hy-new .hy-kick{font-size:12px;letter-spacing:.08em;color:var(--gold,#c9a962);font-weight:600}
.hy-new b{font-size:19px}
.hy-new .hy-meta{font-variant-numeric:tabular-nums;margin-top:-6px}
.hy-new .wv-pill{display:none!important}
.hy-new>*,.hy-new .wv,.hy-new .wv-row,.hy-new .wv-meta{min-width:0;max-width:100%}
.hy-new .wv-meta{flex-wrap:wrap}
.hy-new .wv-now,.hy-new .wv-nx{white-space:normal;overflow-wrap:anywhere;text-align:left}
.hy-gh a{color:var(--gold,var(--sun,#c9a962));text-decoration:underline;text-underline-offset:3px;display:inline-flex;align-items:center;min-height:44px;margin:-12px 0}
</style>"""

def snippet(lang, mix_minutes=None, h='h3', show=8):
    x = T[lang]; e = _html.escape
    M = _json.load(open(_META))['mixes']
    s01 = dict(M['sessions-01'], minutes=int(M['sessions-01']['minutes'] + 0.5)); TT = {a: b for a, b, c, d in TRACKS}
    ch = s01.get('chapters') or []; od = s01.get('order') or []; dur = s01.get('duration') or 0
    chap_li = ''.join(f'<li><button type="button" data-t="{t:.2f}"><span class="tm">{int(t // 60)}:{int(t % 60):02d}</span>{e(TT.get(f, f))}</button></li>' for t, f in zip(ch, od))
    chap = f'<details class="hy-chap"><summary>{e(x["chap"])}</summary><ol>{chap_li}</ol></details>' if chap_li else ''
    m00 = int(M['sunset-mix-00']['minutes'] + 0.5); f00 = M['sunset-mix-00']['files'][0]
    def li(f, t, b, k):
        return (f'<li><button type="button" data-src="{BASE}{f}.mp3" aria-pressed="false" aria-label="{e(x["play"])}: {e(t)}">▶</button>'
                f'<span class="t">{e(t)}<small>{b} BPM' + (e(x['inmix']) if b > 124 else '') + f'</small></span><span class="hy-tag {k}">{e(x[k])}</span></li>')
    first = ''.join(li(*tr) for tr in TRACKS[:show]); rest = ''.join(li(*tr) for tr in TRACKS[show:])
    parts = ''.join(f'<button type="button" data-part="{i}" aria-current="{"true" if i == 0 else "false"}">{e(x["part"])} {i + 1}</button>' for i in range(len(s01['files'])))
    files = _json.dumps([BASE + f for f in s01['files']])
    # waveform player: /hamayuki/wave.js (+ /hamayuki/peaks.json from
    # pacifica-dance/scripts/build-hamayuki-peaks.py). Native <audio> stays as no-JS fallback.
    js = '<script src="/hamayuki/wave.js?v=3" defer></script>'
    n = len(TRACKS)
    gh = {'ja': '制作過程（曲の指示文・マスタリングとミックスのコード・波形プレーヤー）は <a href="https://github.com/yukihamada/hamayuki" target="_blank" rel="noopener noreferrer">GitHub</a> で公開しています。全部のつなぎ目の音・波形・技の解説は<a href="/djs/hamayuki/transitions/?lang=ja">つなぎ方ノート</a>にまとめています。',
          'en': 'The full making-of (track prompts, mastering and mix code, the waveform player) is public on <a href="https://github.com/yukihamada/hamayuki" target="_blank" rel="noopener noreferrer">GitHub</a>. How every transition is built — samples, waveforms and techniques: <a href="/djs/hamayuki/transitions/">mix notes</a>.'}[lang]
    return (CSS + new_release(lang) + f'<p class="hy-sub" style="margin:0 0 12px">{e(x["role"])}</p>' +
            f'<p class="hy-sub hy-gh" style="margin:-4px 0 14px">{gh}</p>' +
            f'<div class="hy-mix hy-s01"><b>{e(x["s01"])}</b><p>{e(x["s01_sub"].format(n=n, m=s01["minutes"]))}</p>'
            f'<audio controls preload="none" src="{BASE}{s01["files"][0]}"></audio><div class="hy-parts">{parts}</div>' + chap + '</div>'
            f'<div class="hy-mix"><b>{e(MIX[1])}</b><p>{e(x["mix00_sub"].format(m=m00))}</p>'
            f'<audio controls preload="none" src="{BASE}{f00}"></audio></div>'
            f'<{h} class="hy-h">{e(x["tracks_h"].format(n=n))}</{h}><p class="hy-sub">{e(x["tracks_sub"])}</p>'
            f'<ul class="hy-tr">{first}</ul>'
            f'<details class="hy-more"><summary>{e(x["more"].format(k=n - show))}</summary><ul class="hy-tr">{rest}</ul></details>' + js)
