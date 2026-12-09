"""usage: test_page.py BASE_URL  — checks /djs/hamayuki/ and /ja/djs/hamayuki/ at 390 and 1280."""
import sys, json
from playwright.sync_api import sync_playwright

BASE = sys.argv[1].rstrip('/')
fails = []
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    for path in ('/djs/hamayuki/', '/ja/djs/hamayuki/'):
        for w in (390, 1280):
            ctx = b.new_context(viewport={'width': w, 'height': 900}, user_agent='Mozilla/5.0 (Macintosh) pacifica-test')
            ctx.add_init_script("const _p=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){window.__wvAudio=this;return _p.apply(this,arguments)}")
            pg = ctx.new_page(); errs = []
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and not ('127.0.0.1' in BASE and ('501' in m.text)) else None)
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(BASE + path, wait_until='networkidle')
            pg.wait_for_timeout(1500)
            r = pg.evaluate('''() => {
              const box = document.querySelector('#new-release');
              const listen = [...document.querySelectorAll('h2')].find(h => /Listen|聴く/.test(h.textContent));
              const sec = listen && listen.closest('section');
              const firstBlock = sec && sec.querySelector('.hy-mix');
              const li = box;
              return {
                exists: !!box, firstInListen: firstBlock === box,
                wave: !!(box && box.classList.contains('hy-wv-on')), canvas: !!(box && box.querySelector('canvas')),
                hscroll: document.documentElement.scrollWidth > window.innerWidth + 1,
                title: box && box.querySelector('b').textContent,
                mapItems: box ? box.querySelectorAll('.hy-chap button[data-t]').length : 0,
                pillShown: !!(box && box.querySelector('.wv-pill') && getComputedStyle(box.querySelector('.wv-pill')).display !== 'none'),
                boxTop: box ? Math.round(box.getBoundingClientRect().top + scrollY) : -1,
              }}''')
            # play
            btn = pg.locator('#new-release .wv-play').first
            btn.scroll_into_view_if_needed(); btn.click(); pg.wait_for_timeout(3000)
            st = pg.evaluate('''() => { const a = [...document.querySelectorAll('audio')].concat(window.__wvAudio ? [window.__wvAudio] : []);
                 const playing = a.filter(x => !x.paused); const any = playing[0];
                 return {n: playing.length, src: any ? any.currentSrc : null, t: any ? any.currentTime : 0}; }''')
            pressed = None
            t1 = pg.evaluate('() => window.__wvAudio ? window.__wvAudio.currentTime : -1'); pg.wait_for_timeout(1500)
            t2 = pg.evaluate('() => window.__wvAudio ? window.__wvAudio.currentTime : -1')
            advancing = t2 > t1 + 0.8
            # chapter seek: open the list and press 1:33 (drop 1)
            pg.locator('#new-release .hy-chap summary').click()
            pg.locator('#new-release .hy-chap button[data-t="93.70"]').click(); pg.wait_for_timeout(1200)
            ts = pg.evaluate('() => window.__wvAudio ? window.__wvAudio.currentTime : -1')
            seek_ok = 93.2 <= ts <= 96.5
            print('   advancing', round(t1, 2), '->', round(t2, 2), 'seek ->', round(ts, 2))
            pg.screenshot(path=f'shot_{path.strip("/").replace("/", "_")}_{w}.png', full_page=False, clip=None)
            ok = r['exists'] and r['firstInListen'] and r['wave'] and not r['hscroll'] and r['mapItems'] == 13 and not r['pillShown'] and not errs
            playing_ok = st['n'] >= 1 and 'salt-in-the-air' in (st['src'] or '') and advancing and seek_ok
            print(path, w, json.dumps(r, ensure_ascii=False), 'play', st, 'pressed', pressed, 'errors', errs[:3])
            if not (ok and playing_ok): fails.append((path, w))
            ctx.close()
    b.close()
print('FAIL' if fails else 'PASS', fails)
