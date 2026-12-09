#!/usr/bin/env python3
"""Browser tests for /hamayuki/stems/ — usage: test_stems.py BASE_URL [chromium,webkit]"""
import json, sys, time
from playwright.sync_api import sync_playwright

BASE = sys.argv[1].rstrip('/')
ENGINES = (sys.argv[2] if len(sys.argv) > 2 else 'chromium,webkit').split(',')
fails, report = [], []
import urllib.request
TR = json.load(urllib.request.urlopen(urllib.request.Request(BASE + '/hamayuki/stems/tracks.json', headers={'User-Agent': 'Mozilla/5.0'})))['tracks']

def check(cond, msg):
    if not cond: fails.append(msg)
    return cond

def run(pw, eng, w, lang):
    br = getattr(pw, eng).launch(args=['--autoplay-policy=no-user-gesture-required'] if eng == 'chromium' else [])
    pg = br.new_page(viewport={'width': w, 'height': 900})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    tag = f'{eng} {w} {lang}'
    pg.goto(f'{BASE}/hamayuki/stems/?t=salt-in-the-air&lang={lang}', wait_until='networkidle')
    S = lambda: pg.evaluate('window.__stems.state()')
    def RMS():
        v = pg.evaluate('(async()=>{let a=[];for(let i=0;i<20;i++){a.push(window.__stems.rms());await new Promise(r=>setTimeout(r,50))}return a})()')
        import math; return 10 * math.log10(sum(10 ** (x / 10) for x in v) / len(v))
    r = {'tag': tag}
    r['hscroll'] = pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1')
    check(not r['hscroll'], f'{tag}: horizontal scroll')
    r['options'] = pg.evaluate("document.querySelectorAll('#track option').length")
    check(r['options'] == 25, f'{tag}: {r["options"]} tracks')
    r['h1'] = pg.inner_text('h1')
    check((lang == 'ja') == ('パート' in r['h1']), f'{tag}: language {r["h1"]}')
    small = pg.evaluate("[...document.querySelectorAll('button,select,.lane input')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<32).map(e=>e.className||e.tagName)")
    check(not small, f'{tag}: small targets {small[:4]}')
    t0 = time.time(); pg.click('#play')
    pg.wait_for_function('window.__stems.state().playing', timeout=60000); r['load_s'] = round(time.time() - t0, 1)
    pg.wait_for_timeout(1200); a = S(); pg.wait_for_timeout(1000); b = S()
    r['advance'] = (round(a['pos'], 2), round(b['pos'], 2))
    check(0.7 < b['pos'] - a['pos'] < 1.4, f'{tag}: not advancing {r["advance"]}')
    rms_all = RMS()
    pg.click('[data-pre="vocals"]'); pg.wait_for_timeout(200)
    g = S()['gains']; check(g['drums'] == 0 and g['vocals'] > 0, f'{tag}: vocals preset gains {g}')
    rms_v = RMS()   # intro has no singing -> near silence
    pg.click('[data-pre="drums"]'); pg.wait_for_timeout(200); rms_d = RMS()
    pg.click('[data-pre="all"]'); pg.wait_for_timeout(300)
    pg.click('.lane[data-part="bass"] .so'); pg.wait_for_timeout(300); g = S()['gains']
    check(g['bass'] > 0 and g['drums'] == 0 and g['other'] == 0, f'{tag}: solo bass {g}')
    pg.click('.lane[data-part="bass"] .so')
    pg.click('.lane[data-part="drums"] .nm'); pg.wait_for_timeout(200); g = S()['gains']
    check(g['drums'] == 0 and g['bass'] > 0, f'{tag}: mute drums {g}')
    pg.click('.lane[data-part="drums"] .nm')
    r['rms'] = (round(rms_all, 1), round(rms_d, 1), round(rms_v, 1))
    check(rms_all > -30 and rms_d > -35 and rms_v < -55, f'{tag}: output levels all/drums/vocals-in-intro {r["rms"]}')
    # seek by tapping the middle of a lane
    box = pg.locator('.lane[data-part="drums"] canvas').bounding_box()
    pg.mouse.click(box['x'] + box['width'] * 0.5, box['y'] + box['height'] / 2); pg.wait_for_timeout(300)
    s = S(); dur = pg.evaluate('document.querySelector("#meta").textContent')
    r['seek'] = round(s['pos'], 1); check(110 < s['pos'] < 140, f'{tag}: seek {s["pos"]}')
    # 1-bar loop: position must stay inside [A,B) for > 2 bars and wrap
    pg.click('[data-loop="1"]'); s = S(); A, B = s['loopA'], s['loopB']
    seen = []
    for _ in range(14): pg.wait_for_timeout(330); seen.append(S()['pos'])
    r['loop'] = (round(A, 3), round(B, 3), round(B - A, 3))
    check(abs((B - A) - 240 / 122.995) < 0.01, f'{tag}: loop length {B-A}')
    b0 = S()['bar0']; check(abs(((A - b0) / (240 / 122.995)) - round((A - b0) / (240 / 122.995))) < 1e-3, f'{tag}: loop not on a bar line')
    check(all(A - 0.05 <= p < B + 0.05 for p in seen), f'{tag}: left loop {seen}')
    check(any(seen[i + 1] < seen[i] for i in range(len(seen) - 1)), f'{tag}: loop never wrapped')
    pg.click('[data-loop="0"]'); p1 = S()['pos']; pg.wait_for_timeout(500); p2 = S()['pos']
    check(0.3 < p2 - p1 < 0.7, f'{tag}: loop off should continue straight on {p1}->{p2}')
    # solo then name: drums solo + click bass -> drums+bass
    pg.click('.lane[data-part="drums"] .so'); pg.click('.lane[data-part="bass"] .nm'); g = S()['gains']
    check(g['drums'] > 0 and g['bass'] > 0 and g['other'] == 0 and g['vocals'] == 0, f'{tag}: solo->name {g}')
    pg.click('[data-pre="all"]')
    # nudge one beat moves the grid by one beat and back
    b0 = S()['bar0']; pg.click('#nr'); b1 = S()['bar0']; pg.click('#nl')
    check(abs(((b1 - b0) % (240 / 122.995)) - 60 / 122.995) < 1e-3, f'{tag}: nudge {b0}->{b1}')
    # tempo & filter
    pg.evaluate("const e=document.querySelector('#tempo');e.value=8;e.dispatchEvent(new Event('input'))")
    check(abs(S()['rate'] - 1.08) < 1e-6, f'{tag}: tempo')
    pg.evaluate("const e=document.querySelector('#filter');e.value=-100;e.dispatchEvent(new Event('input'))"); pg.wait_for_timeout(300)
    pg.evaluate("for(const id of ['tempo','filter']){const e=document.querySelector('#'+id);e.value=0;e.dispatchEvent(new Event('input'))}")
    # next track keeps playing
    pg.click('#next'); pg.wait_for_function("window.__stems.state().slug==='first-ember' && window.__stems.state().playing", timeout=60000)
    pg.wait_for_timeout(800); s = S(); check(s['pos'] > 0.3, f'{tag}: next track not playing {s}')
    g = s['gains']; check(g['vocals'] == 0, f'{tag}: empty vocal part should be silent {g}')
    r['dl'] = pg.evaluate("[...document.querySelectorAll('#dl a')].map(a=>a.getAttribute('href').split('/').pop())")
    # bar numbers on Salt: the chapter starts are bars 9/17/33/49 (known from the edit)
    pg.select_option('#track', 'salt-in-the-air'); pg.wait_for_timeout(200)
    bars = [pg.evaluate(f"(()=>{{const s=window.__stems.state();return Math.floor(({sec}-s.bar0)/(240/122.995))+1}})()") for sec in (15.70, 31.30, 62.50, 93.80)]
    check(bars == [9, 17, 33, 49], f'{tag}: salt bar numbers {bars}')
    # loops at the very start of the 3 tracks whose bar 1 begins before 0 s: exactly n bars long
    for slug in ('salt-in-the-air', 'desert-bloom', 'ember-drive'):
        pg.select_option('#track', slug)
        pg.wait_for_function(f"window.__stems.state().slug==='{slug}' && !window.__stems.state().loadingSlug", timeout=60000)
        if not S()['playing']:
            pg.click('#play'); pg.wait_for_function('window.__stems.state().playing', timeout=60000)
        bpm = pg.evaluate("parseFloat(document.querySelector('#meta').textContent)")
        bpm = next(t['bpm'] for t in TR if t['slug'] == slug)
        for n in (1, 4, 8):
            pg.click('[data-loop="0"]')
            c = pg.locator('.lane[data-part="drums"] canvas'); c.scroll_into_view_if_needed(); bx = c.bounding_box()
            pg.mouse.click(bx['x'] + 2, bx['y'] + 10); pg.wait_for_timeout(100)
            pg.click(f'[data-loop="{n}"]'); s = S(); L = s['loopB'] - s['loopA']; want = n * 240 / bpm
            check(s['loopA'] == 0 and abs(L - want) < 0.001, f'{tag}: {slug} {n}-bar loop at start {s["loopA"]:.4f}-{s["loopB"]:.4f} ({L:.4f} vs {want:.4f})')
        pg.click('[data-loop="0"]')
    pg.select_option('#track', 'first-ember'); pg.wait_for_timeout(200)
    check(len(r['dl']) == 4, f'{tag}: downloads {r["dl"]}')   # 3 parts (no vocals) + info
    # switching track while loading: must abort and be playable at once
    pg.route('**/stems/horizon/**', lambda route: (time.sleep(3), route.continue_()))
    pg.click('#play'); pg.wait_for_timeout(200)
    pg.select_option('#track', 'horizon'); pg.wait_for_timeout(300)
    pg.select_option('#track', 'trade-winds'); pg.wait_for_timeout(300)
    s = S(); check(s['slug'] == 'trade-winds' and not pg.is_disabled('#play') and pg.is_hidden('#loadbar'), f'{tag}: switch while loading {s}')
    pg.click('#play'); pg.wait_for_function('window.__stems.state().playing', timeout=60000)
    pg.focus('#tempo'); pg.keyboard.press('Space'); pg.wait_for_timeout(200); check(not S()['playing'], f'{tag}: space pause (focus on slider)')
    pg.screenshot(path=f'shot_{eng}_{w}_{lang}.png', full_page=True)
    errs = [e for e in errs if 'favicon' not in e]
    r['errors'] = errs; check(not errs, f'{tag}: errors {errs[:3]}')
    report.append(r); print(json.dumps(r, ensure_ascii=False)); br.close()

with sync_playwright() as pw:
    for eng in ENGINES:
        for w, lang in ((390, 'ja'), (1280, 'en'), (390, 'en'), (1280, 'ja')):
            try: run(pw, eng, w, lang)
            except Exception as e: fails.append(f'{eng} {w} {lang}: {type(e).__name__} {str(e)[:200]}')
print('PASS' if not fails else 'FAIL', json.dumps(fails, ensure_ascii=False, indent=1))
json.dump({'report': report, 'fails': fails}, open('test_report.json', 'w'), ensure_ascii=False, indent=1)
