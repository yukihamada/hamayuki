#!/usr/bin/env python3
"""Round-2 fixes after the 86-point review: bar0 may sit a few ms before 0 s, real file sizes,
space on mouse-clicked buttons, single pressed preset, quiet-vocals preset, 44px sliders, BPM tag note."""
import json, os
S = os.path.expanduser('~/workspace/pacifica-dance/hamayuki/stems')

# --- data ---
p = f'{S}/tracks.json'; D = json.load(open(p))
for t in D['tracks']:
    L = 240 / t['bpm']; f = t['first_bar'] % L
    if f > L - 0.05: f -= L
    t['first_bar'] = round(f, 4); t['bars'] = int((t['dur'] - f) / L)
    t['size'] = {k: os.path.getsize(f"{S}/{t['slug']}/{k}.mp3") for k in t['size']}
    if f < 0: print('bar 1 starts before the file:', t['slug'], round(f, 4))
tmp = p + '.tmp'; json.dump(D, open(tmp, 'w'), separators=(',', ':'), ensure_ascii=False); os.replace(tmp, p)

# --- stems.js ---
js = f'{S}/stems.js'; s = open(js).read()
R = [
("const bar0 = () => { let f = cur.first_bar + nudge() * beatLen(); while (f - barLen() > -0.001) f -= barLen(); while (f < -0.001) f += barLen(); return f; };",
 "// first bar line at or just before 0 s (a bar line up to 50 ms before the file start counts as bar 1)\n  const bar0 = () => { const L = barLen(); let f = ((cur.first_bar + nudge() * beatLen()) % L + L) % L; if (f > L - 0.05) f -= L; return f; };"),
("    if (e.key === ' ') { if (el.matches && el.matches('button')) return; e.preventDefault(); toggle(); return; }",
 "    // space = play/pause, except on a button focused from the keyboard (there it presses the button)\n    if (e.key === ' ') { if (el.matches && el.matches('button') && el.matches(':focus-visible')) return; e.preventDefault(); toggle(); return; }"),
("""    $$('[data-pre]').forEach((b) => {
      const s = PRE[b.dataset.pre];
      b.setAttribute('aria-pressed', String(PARTS.every((p) => !!s[p] === audible(p) || !cur.has[p])));
      b.disabled = !!(s.vocals && !s.drums && cur && !cur.has.vocals);
    });""", """    let hit = false;                                   // only the first matching combination is shown as pressed
    $$('[data-pre]').forEach((b) => {
      const s = PRE[b.dataset.pre];
      const m = !hit && PARTS.every((p) => !!s[p] === audible(p) || !cur.has[p]);
      if (m) hit = true;
      b.setAttribute('aria-pressed', String(m));
      b.disabled = !!(s.vocals && !s.drums && cur && (!cur.has.vocals || (cur.quiet && cur.quiet.vocals)));
    });"""),
("      note: 'first_bar_sec = start of the kick on beat 1 of the first full bar. Bar lines repeat every 240/bpm seconds.',",
 "      note: 'first_bar_sec = start of the kick on beat 1 of bar 1; it can be a few ms below 0 when bar 1 starts just before the file. Bar lines repeat every 240/bpm seconds. The BPM tag inside the MP3 files is rounded to a whole number (ID3 TBPM); the exact value is bpm here.',"),
("tracks.json?v=2", "tracks.json?v=3"),
("dl_h: 'ダウンロード',", "dl_h: 'ダウンロード', dl_n: 'MP3内のBPMは整数に丸めてあります。正確な値・キー・小節線は下のJSONにあります。',"),
("dl_h: 'Download',", "dl_h: 'Download', dl_n: 'The BPM inside the MP3 tags is rounded to a whole number; the exact value, key and bar lines are in the JSON below.',"),
]
for a, b in R:
    assert s.count(a) == 1, a[:60]; s = s.replace(a, b)
open(js, 'w').write(s)

# --- index.html ---
h = f'{S}/index.html'; t = open(h).read()
R = [
(".sl input{width:100%;accent-color:var(--sun);min-height:36px}", ".sl input{width:100%;accent-color:var(--sun);min-height:44px;margin:0}"),
("stems.js?v=4", "stems.js?v=5"),
('    <div class="row" id="dl"></div>', '    <p class="note" data-i18n="dl_n">MP3内のBPMは整数に丸めてあります。正確な値・キー・小節線は下のJSONにあります。</p>\n    <div class="row" id="dl"></div>'),
]
for a, b in R:
    assert t.count(a) == 1, a[:60]; t = t.replace(a, b)
open(h, 'w').write(t)

# --- test: Salt bar numbers ---
tp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test_stems.py'); s = open(tp).read()
a = "    check(len(r['dl']) == 4,"
if 'salt bar numbers' not in s:
    s = s.replace(a, """    # bar numbers on Salt: the chapter starts are bars 9/17/33/49 (known from the edit)
    pg.select_option('#track', 'salt-in-the-air'); pg.wait_for_timeout(200)
    bars = [pg.evaluate(f"(()=>{{const s=window.__stems.state();return Math.floor(({sec}-s.bar0)/(240/122.995))+1}})()") for sec in (15.70, 31.30, 62.50, 93.80)]
    check(bars == [9, 17, 33, 49], f'{tag}: salt bar numbers {bars}')
    pg.select_option('#track', 'first-ember'); pg.wait_for_timeout(200)
""" + a, 1)
    open(tp, 'w').write(s)
print('ok')
