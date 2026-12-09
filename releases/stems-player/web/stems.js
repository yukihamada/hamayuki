/* HAMAYUKI stem player — 4 parts (drums, bass, other, vocals) decoded into AudioBuffers and
   started on the same AudioContext tick, so the parts stay sample-locked. Loops use the
   sources' own loopStart/loopEnd (sample-exact). Seeks restart all sources at one scheduled
   time under a short transport fade (no clicks). Filter = lowpass + highpass in series, so the
   type never switches. Data: /hamayuki/stems/tracks.json (bar grid measured from the drums stem:
   bar line = kick attack start; downbeat by majority of 3 measures, `downbeat_conf`). */
(() => {
  'use strict';
  const PARTS = ['drums', 'bass', 'other', 'vocals'];
  const BASE = '/hamayuki/stems/';
  const T = {
    ja: {
      h1: 'パートで遊ぶ', back: '← HAMAYUKI',
      lead: 'HAMAYUKIの全25曲を、ドラム・ベース・上もの・歌の4つに分けました。パートを押すと消えます。重ねる、ループする、テンポを変える、ダウンロードする。',
      prev: '前の曲', next: '次の曲', pick: '曲を選ぶ', play: '再生', pause: '一時停止',
      presets: '組み合わせ', p_all: '全部', p_novox: '歌なし', p_db: 'ドラム＋ベース', p_drums: 'ドラムだけ', p_other: '上ものだけ', p_vocals: '歌だけ',
      loop: 'ループ（いまの位置を含む区切り）', off: 'オフ', l1: '1小節', l4: '4小節', l8: '8小節',
      nudge: '小節の頭', nl: '← 1拍', nr: '1拍 →',
      nudge_h: '小節の頭がずれて聞こえたら、1拍ずつ動かして直せます（この曲だけ・この端末に保存）。',
      lowconf: 'この曲の小節の頭は自動で推定したもので、確かではありません。',
      filter: 'フィルター', filter_h: '左＝こもらせる（低い音だけ）・右＝軽くする（高い音だけ）・真ん中＝オフ',
      tempo: 'テンポ', tempo_h: '±8%。レコードと同じく、速くすると音も高くなります。',
      reset: '戻す', off_v: 'オフ',
      keys: 'キーボード：スペース＝再生/停止、1〜4＝パートのオン/オフ、L＝ループ切替、←→＝1小節移動',
      dl_h: 'ダウンロード', dl_n: 'MP3内のBPMは整数に丸めてあります。正確な値・キー・小節線は下のJSONにあります。',
      license: '個人の練習・DJ・リミックスの試作には自由に使ってください。作ったものを公開・販売するときは、先に<a href="/collab/">共作の窓口</a>から連絡をお願いします（いっしょに出せる形を相談します）。非圧縮（WAV 24bit）が必要なときも同じ窓口からどうぞ。',
      how_h: 'この音について',
      how: '完成した曲をAI（Demucs）でパートに分けたものです。パートどうしに少し音がにじみます（例：歌のパートに上ものがかすかに入る）。歌の無い曲は「歌」が空です。BPMと小節線はドラムの音から測り、小節線はキックの鳴り始めに合わせています。小節の頭（1拍目）は自動推定で、曲によってはずれることがあります。作曲はAI（MUREKA）、選曲・方向づけ・編集はHAMAYUKI。',
      gh: '制作過程とコード（GitHub）',
      part: { drums: 'ドラム', bass: 'ベース', other: '上もの', vocals: '歌' },
      solo: 'ソロ', vol: '音量', empty: 'この曲は無し', quiet: 'ごく小さい', isnew: '新曲',
      loading: (p) => `読み込み中… ${p}%`, err: '読み込めませんでした。通信を確かめて、もう一度▶を押してください。',
      first: (mb) => `▶を押すと読み込みます（約${mb}MB）`, bar: '小節', info: 'BPM・キー・小節線（JSON）',
      unsupported: 'このブラウザでは再生できません（Web Audio非対応）。',
    },
    en: {
      h1: 'Play the parts', back: '← HAMAYUKI',
      lead: 'All 25 HAMAYUKI tracks, split into drums, bass, melody and vocals. Tap a part to mute it. Layer, loop, change the tempo, download.',
      prev: 'Previous track', next: 'Next track', pick: 'Choose a track', play: 'Play', pause: 'Pause',
      presets: 'Combinations', p_all: 'All', p_novox: 'No vocals', p_db: 'Drums + bass', p_drums: 'Drums only', p_other: 'Melody only', p_vocals: 'Vocals only',
      loop: 'Loop (the block you are in)', off: 'Off', l1: '1 bar', l4: '4 bars', l8: '8 bars',
      nudge: 'Bar start', nl: '← 1 beat', nr: '1 beat →',
      nudge_h: 'If the bar start sounds off, move it one beat at a time (this track only, saved on this device).',
      lowconf: 'The bar start of this track was estimated automatically and may be off.',
      filter: 'Filter', filter_h: 'Left = muffle (lows only) · right = thin out (highs only) · centre = off',
      tempo: 'Tempo', tempo_h: '±8%. Like a record, faster also means higher pitch.',
      reset: 'Reset', off_v: 'off',
      keys: 'Keyboard: space = play/pause, 1–4 = mute parts, L = cycle loop, ←→ = move one bar',
      dl_h: 'Download', dl_n: 'The BPM inside the MP3 tags is rounded to a whole number; the exact value, key and bar lines are in the JSON below.',
      license: 'Free to use for personal practice, DJ sets and remix sketches. If you want to release or sell what you make, please get in touch first via <a href="/collab/">collab</a> — we will find a way to put it out together. Need uncompressed files (WAV 24-bit)? Ask there too.',
      how_h: 'About the sound',
      how: 'The finished tracks were split into parts by AI (Demucs), so there is some bleed between parts (e.g. a little melody inside the vocal part). Tracks without singing have an empty vocal part. Tempo and bar lines were measured from the drums; bar lines sit on the start of the kick. Which beat is beat 1 is estimated automatically and can be off on some tracks. Composed with AI (MUREKA); selection, direction and editing by HAMAYUKI.',
      gh: 'Making-of and code (GitHub)',
      part: { drums: 'Drums', bass: 'Bass', other: 'Melody', vocals: 'Vocals' },
      solo: 'Solo', vol: 'Volume', empty: 'none in this track', quiet: 'very quiet', isnew: 'New',
      loading: (p) => `Loading… ${p}%`, err: 'Could not load. Check your connection and press ▶ again.',
      first: (mb) => `Press ▶ to load (about ${mb} MB)`, bar: 'bar', info: 'BPM, key and bar lines (JSON)',
      unsupported: 'This browser cannot play it (no Web Audio).',
    },
  };

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const qs = new URLSearchParams(location.search);
  let lang = qs.get('lang') || localStorage.getItem('hy-lang') || ((navigator.language || 'ja').startsWith('ja') ? 'ja' : 'en');
  if (!T[lang]) lang = 'ja';
  const t = (k) => T[lang][k];

  // ---------- state ----------
  let TRACKS = [], cur = null, idx = 0;
  let ctx = null, master = null, lp = null, hp = null, tg = null, ana = null;
  const gains = {}, bufs = {};
  let srcs = [];
  let playing = false, anchorCtx = 0, anchorPos = 0, rate = 1;
  let loopBars = 0, loopA = 0, loopB = 0;
  let loadAbort = null, loadingSlug = null, loaded = false, infoURL = null;
  const on = { drums: true, bass: true, other: true, vocals: true };
  const solo = { drums: false, bass: false, other: false, vocals: false };
  const vol = { drums: 1, bass: 1, other: 1, vocals: 1 };

  // ---------- helpers ----------
  const fmt = (s) => { s = Math.max(0, s); const m = Math.floor(s / 60); return `${m}:${String(Math.floor(s % 60)).padStart(2, '0')}`; };
  const beatLen = () => 60 / cur.bpm;
  const barLen = () => 4 * beatLen();
  const nudgeKey = () => `hy-nudge-${cur.slug}`;
  const nudge = () => +(localStorage.getItem(nudgeKey()) || 0);
  // first bar line at or just before 0 s (a bar line up to 50 ms before the file start counts as bar 1)
  const bar0 = () => { const L = barLen(); let f = ((cur.first_bar + nudge() * beatLen()) % L + L) % L; if (f > L - 0.05) f -= L; return f; };
  const barAt = (p) => Math.floor((p - bar0()) / barLen());
  const barStart = (b) => bar0() + b * barLen();
  const mb = () => Math.round(PARTS.reduce((a, p) => a + (cur.has[p] ? cur.size[p] || 0 : 0), 0) / 1e6);
  function status(msg, err) { const s = $('#status'); s.innerHTML = msg || ''; s.classList.toggle('err', !!err); }
  const anySolo = () => PARTS.some((q) => solo[q]);
  const audible = (p) => (anySolo() ? solo[p] : on[p]);

  function pos() {
    if (!playing) return anchorPos;
    let p = anchorPos + (ctx.currentTime - anchorCtx) * rate;
    if (loopBars && p >= loopB) p = loopA + ((p - loopA) % (loopB - loopA));
    return Math.min(p, cur.dur);
  }

  // ---------- i18n ----------
  function applyLang() {
    document.documentElement.lang = lang;
    $$('[data-i18n]').forEach((el) => { const v = t(el.dataset.i18n); if (typeof v === 'string') el.innerHTML = v; });
    $$('[data-i18n-aria]').forEach((el) => el.setAttribute('aria-label', t(el.dataset.i18nAria)));
    $$('.lang button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.lang === lang)));
    $('#back').href = lang === 'ja' ? '/ja/djs/hamayuki/' : '/djs/hamayuki/';
    $('#play').setAttribute('aria-label', playing ? t('pause') : t('play'));
    filterLabel();
    if (cur) {
      fillSelect(); buildLanes(); renderMeta(); buildDownloads(); setURL();
      if (!loaded && !loadingSlug) status(t('first')(mb()));
    }
  }
  $$('.lang button').forEach((b) => b.addEventListener('click', () => {
    lang = b.dataset.lang; localStorage.setItem('hy-lang', lang); applyLang();
  }));
  function setURL() { history.replaceState(null, '', `?t=${cur.slug}&lang=${lang}`); }

  // ---------- audio graph ----------
  function ensureCtx() {
    if (ctx) return true;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) { status(t('unsupported'), true); return false; }
    try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch (e) { /* iOS: play with the silent switch on */ }
    try { ctx = new AC({ sampleRate: 44100 }); } catch (e) { ctx = new AC(); }   // 44.1k = the files' rate: less memory than 48k
    lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = ctx.sampleRate / 2 - 100; lp.Q.value = 0.707;
    hp = ctx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 10; hp.Q.value = 0.707;
    tg = ctx.createGain(); tg.gain.value = 0;
    master = ctx.createGain(); master.gain.value = 0.9;
    ana = ctx.createAnalyser(); ana.fftSize = 2048;
    for (const p of PARTS) { gains[p] = ctx.createGain(); gains[p].connect(lp); }
    lp.connect(hp); hp.connect(tg); tg.connect(master); master.connect(ctx.destination); master.connect(ana);
    applyGains(true); applyFilter();
    return true;
  }
  function effGain(p) {
    if (!cur || !cur.has[p]) return 0;
    return audible(p) ? vol[p] : 0;
  }
  function applyGains(now) {
    if (!ctx) return;
    for (const p of PARTS) {
      const g = gains[p].gain, v = effGain(p);
      if (now) g.value = v; else { g.cancelScheduledValues(ctx.currentTime); g.setTargetAtTime(v, ctx.currentTime, 0.012); }
    }
  }
  function filterLabel() {
    const v = +$('#filter').value;
    $('#filter-o').textContent = v === 0 ? t('off_v') : (v < 0 ? 'LP ' : 'HP ') + Math.abs(v);
  }
  function applyFilter() {
    filterLabel();
    if (!ctx) return;
    const v = +$('#filter').value, nyq = ctx.sampleRate / 2 - 100, now = ctx.currentTime;
    const a = Math.max(0, (Math.abs(v) - 3) / 97);
    // both filters always present; the idle one rests at its edge, so moving across the centre never jumps
    lp.frequency.setTargetAtTime(v < 0 ? Math.min(nyq, 18000 * Math.pow(150 / 18000, a)) : nyq, now, 0.02);
    hp.frequency.setTargetAtTime(v > 0 ? 30 * Math.pow(5000 / 30, a) : 10, now, 0.02);
    const q = 0.707 + 1.3 * a; lp.Q.setTargetAtTime(v < 0 ? q : 0.707, now, 0.02); hp.Q.setTargetAtTime(v > 0 ? q : 0.707, now, 0.02);
  }

  const FADE = 0.012;
  function stopSources(when) {
    for (const s of srcs) { try { s.onended = null; s.stop(when); } catch (e) { /* already stopped */ } }
    srcs = [];
  }
  function startAt(p) {
    // restart every part at position p on one context tick (sample-locked), under a short fade
    const now = ctx.currentTime, when = now + 0.04;
    const pp = Math.min(Math.max(0, p), cur.dur - 0.01);
    const g = tg.gain; g.cancelScheduledValues(now);
    if (playing) { g.setValueAtTime(g.value, now); g.setValueAtTime(1, when - FADE); g.linearRampToValueAtTime(0, when); }
    else g.setValueAtTime(0, now);
    g.setValueAtTime(0, when); g.linearRampToValueAtTime(1, when + FADE);
    stopSources(when);
    const next = [];
    for (const part of PARTS) {
      if (!bufs[part]) continue;
      const s = ctx.createBufferSource(); s.buffer = bufs[part]; s.playbackRate.value = rate;
      if (loopBars) { s.loop = true; s.loopStart = loopA; s.loopEnd = loopB; }
      s.connect(gains[part]); s.start(when, pp); next.push(s);
    }
    next[0].onended = () => { if (srcs[0] === next[0] && playing && !loopBars) { playing = false; anchorPos = 0; uiPlay(); draw(); } };
    srcs = next; anchorCtx = when; anchorPos = pp; playing = true;
  }
  function pauseNow() {
    anchorPos = pos();
    const now = ctx.currentTime, g = tg.gain;
    g.cancelScheduledValues(now); g.setValueAtTime(g.value, now); g.linearRampToValueAtTime(0, now + FADE);
    stopSources(now + FADE + 0.005); playing = false; uiPlay();
  }
  function seek(p) {
    p = Math.min(Math.max(0, p), cur.dur - 0.05);
    if (loopBars) setLoopAround(p);
    if (playing) startAt(p); else anchorPos = p;
    draw();
  }

  // ---------- loading ----------
  function resetLoadUI() { $('#loadbar').hidden = true; $('#play').disabled = false; }
  function abortLoad() { if (loadAbort) loadAbort.abort(); loadAbort = null; loadingSlug = null; resetLoadUI(); }
  async function load(tr) {
    if (loaded && cur === tr) return true;
    if (loadingSlug === tr.slug) return false;
    abortLoad();
    const ac = new AbortController(); loadAbort = ac; loadingSlug = tr.slug; loaded = false;
    for (const p of PARTS) bufs[p] = null;
    const want = PARTS.filter((p) => tr.has[p]);
    const total = want.reduce((a, p) => a + (tr.size[p] || 1), 0);
    const got = {}; want.forEach((p) => (got[p] = 0));
    const bar = $('#loadbar'); bar.hidden = false; bar.firstElementChild.style.width = '0';
    $('#play').disabled = true;
    const upd = () => { const pct = Math.min(99, Math.round(100 * want.reduce((a, p) => a + got[p], 0) / total)); bar.firstElementChild.style.width = pct + '%'; status(t('loading')(pct)); };
    upd();
    try {
      const out = await Promise.all(want.map(async (p) => {
        const r = await fetch(`${BASE}${tr.slug}/${p}.mp3`, { signal: ac.signal });
        if (!r.ok) throw new Error(`${p} ${r.status}`);
        let ab;
        if (r.body && r.body.getReader) {
          const rd = r.body.getReader(), chunks = []; let n = 0;
          for (;;) { const { done, value } = await rd.read(); if (done) break; chunks.push(value); n += value.length; got[p] = n; upd(); }
          const u = new Uint8Array(n); let o = 0; for (const c of chunks) { u.set(c, o); o += c.length; } ab = u.buffer;
        } else { ab = await r.arrayBuffer(); got[p] = tr.size[p]; upd(); }
        if (ac.signal.aborted) throw new DOMException('aborted', 'AbortError');
        return await new Promise((res, rej) => ctx.decodeAudioData(ab, res, rej));
      }));
      if (ac.signal.aborted || cur !== tr) return false;
      want.forEach((p, i) => (bufs[p] = out[i]));
      tr.dur = Math.min(tr.dur, ...out.map((b) => b.duration));   // decoded lengths can differ by a frame
      loaded = true; status(''); return true;
    } catch (e) {
      if (ac.signal.aborted || cur !== tr) return false;
      status(t('err'), true); console.warn('stems load failed', e); return false;
    } finally {
      if (loadAbort === ac) { loadAbort = null; loadingSlug = null; resetLoadUI(); }
    }
  }

  // ---------- transport ----------
  function uiPlay() {
    $('#ico-play').hidden = playing; $('#ico-pause').hidden = !playing;
    $('#play').setAttribute('aria-label', playing ? t('pause') : t('play'));
  }
  async function toggle() {
    if (!ensureCtx()) return;
    if (ctx.state !== 'running') { try { await ctx.resume(); } catch (e) { /* resumed on next gesture */ } }
    if (playing) { pauseNow(); return; }
    const tr = cur;
    if (!loaded) { const ok = await load(tr); if (!ok || cur !== tr) return; }
    if (anchorPos >= cur.dur - 0.1) anchorPos = 0;
    startAt(anchorPos); uiPlay(); kick();
  }
  $('#play').addEventListener('click', toggle);

  // ---------- loop ----------
  function setLoopAround(p) {
    const b = barAt(Math.max(p, bar0()));
    const s = b - (((b % loopBars) + loopBars) % loopBars);
    loopA = barStart(s); loopB = barStart(s + loopBars);
    if (loopA < 0) { loopB -= loopA; loopA = 0; }      // bar 1 starts a few ms before the file: keep the loop exactly n bars long
    loopB = Math.min(cur.dur - 0.01, loopB);
  }
  function setLoop(n) {
    const p = pos();
    const was = loopBars; loopBars = n;
    $$('[data-loop]').forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.loop === n)));
    if (n) setLoopAround(p);
    if (playing) {
      if (!n && was) {                         // loop off: keep playing straight on, no restart
        for (const s of srcs) s.loop = false;
        anchorPos = p; anchorCtx = ctx.currentTime;
      } else if (n && p >= loopA && p < loopB) {
        for (const s of srcs) { s.loopStart = loopA; s.loopEnd = loopB; s.loop = true; }
        anchorPos = p; anchorCtx = ctx.currentTime;
      } else if (n) startAt(loopA);
    }
    draw();
  }
  $$('[data-loop]').forEach((b) => b.addEventListener('click', () => setLoop(+b.dataset.loop)));
  function setNudge(d) {
    const v = ((nudge() + d) % 4 + 4) % 4;
    if (v) localStorage.setItem(nudgeKey(), String(v)); else localStorage.removeItem(nudgeKey());
    if (loopBars) setLoop(loopBars);
    renderNudge(); draw();
  }
  function renderNudge() {
    const n = nudge();
    $('#nudge-o').textContent = n ? (lang === 'ja' ? `${n}拍ずらし中` : `moved ${n} beat${n > 1 ? 's' : ''}`) : '';
    $('#lowconf').hidden = cur.downbeat_conf !== 'low';
  }
  $('#nl').addEventListener('click', () => setNudge(-1));
  $('#nr').addEventListener('click', () => setNudge(1));

  // ---------- presets / parts ----------
  const PRE = {
    all: { drums: 1, bass: 1, other: 1, vocals: 1 }, novox: { drums: 1, bass: 1, other: 1, vocals: 0 },
    db: { drums: 1, bass: 1, other: 0, vocals: 0 }, drums: { drums: 1, bass: 0, other: 0, vocals: 0 },
    other: { drums: 0, bass: 0, other: 1, vocals: 0 }, vocals: { drums: 0, bass: 0, other: 0, vocals: 1 },
  };
  function togglePart(p) {
    // what you hear becomes the on/off state, then p is added or removed (works the same during solo)
    const was = audible(p);
    const now = Object.fromEntries(PARTS.map((q) => [q, audible(q)]));   // snapshot before clearing solo
    PARTS.forEach((q) => { on[q] = now[q]; solo[q] = false; });
    on[p] = !was;
    refreshLanes(); applyGains();
  }
  function syncPre() {
    let hit = false;                                   // only the first matching combination is shown as pressed
    $$('[data-pre]').forEach((b) => {
      const s = PRE[b.dataset.pre];
      const m = !hit && PARTS.every((p) => !!s[p] === audible(p) || !cur.has[p]);
      if (m) hit = true;
      b.setAttribute('aria-pressed', String(m));
      b.disabled = !!(s.vocals && !s.drums && cur && (!cur.has.vocals || (cur.quiet && cur.quiet.vocals)));
    });
  }
  $$('[data-pre]').forEach((b) => b.addEventListener('click', () => {
    const s = PRE[b.dataset.pre];
    PARTS.forEach((p) => { on[p] = !!s[p]; solo[p] = false; });
    refreshLanes(); applyGains();
  }));

  // ---------- lanes ----------
  function buildLanes() {
    const box = $('#lanes'); box.innerHTML = '';
    PARTS.forEach((p, i) => {
      const has = cur.has[p], quiet = cur.quiet && cur.quiet[p];
      const d = document.createElement('div'); d.className = 'lane' + (has ? '' : ' empty'); d.style.setProperty('--c', `var(--c-${p})`); d.dataset.part = p;
      const note = !has ? t('empty') : quiet ? t('quiet') : '';
      d.innerHTML = `<button class="nm" type="button" aria-pressed="${audible(p)}" aria-keyshortcuts="${i + 1}">${t('part')[p]}${note ? ` <small>${note}</small>` : ''}</button>` +
        `<button class="so" type="button" aria-pressed="${solo[p]}" aria-label="${t('solo')}: ${t('part')[p]}">${t('solo')}</button>` +
        `<canvas aria-hidden="true"></canvas>` +
        `<input type="range" min="0" max="1.5" step="0.01" value="${vol[p]}" aria-label="${t('vol')}: ${t('part')[p]}">`;
      if (!has) d.querySelectorAll('button,input').forEach((e) => { e.disabled = true; });
      d.querySelector('.nm').addEventListener('click', () => togglePart(p));
      d.querySelector('.so').addEventListener('click', () => { solo[p] = !solo[p]; refreshLanes(); applyGains(); });
      d.querySelector('input').addEventListener('input', (e) => { vol[p] = +e.target.value; applyGains(); });
      const cv = d.querySelector('canvas');
      // tap (not drag) to seek, so a vertical swipe over the waveform still scrolls the page
      let down = null;
      cv.addEventListener('pointerdown', (ev) => { down = { x: ev.clientX, y: ev.clientY, id: ev.pointerId }; });
      cv.addEventListener('pointerup', (ev) => {
        if (!down || ev.pointerId !== down.id) return;
        const moved = Math.hypot(ev.clientX - down.x, ev.clientY - down.y); down = null;
        if (moved > 10) return;
        const r = cv.getBoundingClientRect(); seek(((ev.clientX - r.left) / r.width) * cur.dur);
      });
      cv.addEventListener('pointercancel', () => { down = null; });
      box.appendChild(d);
    });
    refreshLanes();
  }
  function refreshLanes() {
    $$('.lane').forEach((d) => {
      const p = d.dataset.part;
      d.querySelector('.nm').setAttribute('aria-pressed', String(audible(p)));
      d.querySelector('.so').setAttribute('aria-pressed', String(solo[p]));
    });
    syncPre(); draw();
  }

  // ---------- drawing ----------
  let raf = 0;
  function draw() {
    if (!cur) return;
    const p = pos();
    const css = getComputedStyle(document.documentElement);
    $$('.lane').forEach((d) => {
      const part = d.dataset.part, cv = d.querySelector('canvas');
      const w = cv.clientWidth, h = cv.clientHeight, dpr = Math.min(2, window.devicePixelRatio || 1);
      if (!w) return;
      if (cv.width !== Math.round(w * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
      const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
      const pk = cur.peaks[part], n = pk.length, col = css.getPropertyValue(`--c-${part}`).trim();
      const aud = effGain(part) > 0;
      if (loopBars) { g.fillStyle = 'rgba(255,255,255,.08)'; g.fillRect((loopA / cur.dur) * w, 0, ((loopB - loopA) / cur.dur) * w, h); }
      const bw = w / n;
      for (let i = 0; i < n; i++) {
        const x = i * bw, a = Math.max(0.03, Math.min(1, pk[i] * 1.6)) * (h / 2 - 1);
        g.globalAlpha = (x / w < p / cur.dur ? 1 : 0.55) * (aud ? 1 : 0.25);
        g.fillStyle = col; g.fillRect(x, h / 2 - a, Math.max(1, bw - 0.6), a * 2);
      }
      g.globalAlpha = 1; g.fillStyle = css.getPropertyValue('--ink').trim(); g.fillRect(Math.round((p / cur.dur) * w) - 1, 0, 2, h);
    });
    $('#pos').textContent = `${fmt(p)} / ${fmt(cur.dur)} · ${t('bar')} ${Math.max(1, barAt(p) + 1)}`;
  }
  function frame() { draw(); raf = playing ? requestAnimationFrame(frame) : 0; }
  function kick() { if (!raf) raf = requestAnimationFrame(frame); }
  window.addEventListener('resize', draw);

  // ---------- tempo & filter ----------
  function setTempo(pct) {
    const p = pos();
    rate = 1 + pct / 100;
    $('#tempo-o').textContent = `${(cur.bpm * rate).toFixed(1)} BPM`;
    if (playing) { anchorPos = p; anchorCtx = ctx.currentTime; for (const s of srcs) s.playbackRate.setValueAtTime(rate, ctx.currentTime); }
  }
  $('#tempo').addEventListener('input', (e) => setTempo(+e.target.value));
  $('#filter').addEventListener('input', applyFilter);
  $('#tempo-r').addEventListener('click', () => { $('#tempo').value = 0; setTempo(0); });
  $('#filter-r').addEventListener('click', () => { $('#filter').value = 0; applyFilter(); });

  // ---------- tracks ----------
  function fillSelect() {
    const sel = $('#track'); sel.innerHTML = '';
    TRACKS.forEach((tr, i) => { const o = document.createElement('option'); o.value = tr.slug; o.textContent = `${i + 1}. ${tr.title}${tr.new ? ` — ${t('isnew')}` : ''}`; sel.appendChild(o); });
    sel.value = cur.slug;
  }
  function renderMeta() {
    $('#title').textContent = cur.title;
    $('#meta').textContent = `${cur.bpm.toFixed(1)} BPM · ${cur.key}${cur.camelot ? ` (${cur.camelot})` : ''} · ${fmt(cur.dur)}`;
    $('#tempo-o').textContent = `${(cur.bpm * rate).toFixed(1)} BPM`;
    $('#prev').disabled = idx === 0; $('#next').disabled = idx === TRACKS.length - 1;
    renderNudge();
  }
  function buildDownloads() {
    const box = $('#dl'); box.innerHTML = '';
    PARTS.forEach((p) => {
      if (!cur.has[p]) return;
      const a = document.createElement('a'); a.href = `${BASE}${cur.slug}/${p}.mp3`; a.download = `HAMAYUKI - ${cur.title} (${p}).mp3`;
      a.textContent = `${t('part')[p]} (MP3 128k, ${(cur.size[p] / 1e6).toFixed(1)} MB)`; box.appendChild(a);
    });
    const info = { title: cur.title, artist: 'HAMAYUKI', bpm: cur.bpm, key: cur.key, camelot: cur.camelot || null,
      first_bar_sec: cur.first_bar, bar_start_confidence: cur.downbeat_conf || null, bars: cur.bars, duration_sec: cur.dur,
      note: 'first_bar_sec = start of the kick on beat 1 of bar 1; it can be a few ms below 0 when bar 1 starts just before the file. Bar lines repeat every 240/bpm seconds. The BPM tag inside the MP3 files is rounded to a whole number (ID3 TBPM); the exact value is bpm here.',
      parts: PARTS.filter((p) => cur.has[p]), source: `https://pacifica.dance/hamayuki/stems/?t=${cur.slug}` };
    if (infoURL) URL.revokeObjectURL(infoURL);
    infoURL = URL.createObjectURL(new Blob([JSON.stringify(info, null, 1)], { type: 'application/json' }));
    const a = document.createElement('a'); a.href = infoURL; a.download = `HAMAYUKI - ${cur.title} (info).json`; a.textContent = t('info'); box.appendChild(a);
  }
  function select(i, keepPlaying) {
    const wasPlaying = playing;
    if (playing) pauseNow();
    abortLoad();                                     // stop downloading the previous track
    idx = Math.max(0, Math.min(TRACKS.length - 1, i)); cur = TRACKS[idx];
    loaded = false; anchorPos = 0; rate = 1 + (+$('#tempo').value) / 100;
    for (const p of PARTS) bufs[p] = null;          // drop the previous track's decoded audio
    if (loopBars) setLoop(0);
    $('#track').value = cur.slug; setURL();
    renderMeta(); buildLanes(); buildDownloads(); applyGains();
    status(t('first')(mb()));
    if (keepPlaying && wasPlaying) toggle();
  }
  $('#track').addEventListener('change', (e) => select(TRACKS.findIndex((x) => x.slug === e.target.value), true));
  $('#prev').addEventListener('click', () => select(idx - 1, true));
  $('#next').addEventListener('click', () => select(idx + 1, true));

  // ---------- keyboard ----------
  // a button last pressed with the mouse/finger should not swallow the space key
  let ptrButton = null, spaceEaten = false;
  document.addEventListener('pointerdown', (e) => { ptrButton = e.target.closest ? e.target.closest('button') : null; }, true);
  document.addEventListener('keyup', (e) => { if (e.key === ' ' && spaceEaten) { e.preventDefault(); spaceEaten = false; } }, true);
  document.addEventListener('keydown', (e) => { if (e.key === 'Tab') ptrButton = null; }, true);
  document.addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey || !cur) return;
    const el = e.target, onRange = el.matches && el.matches('input[type=range]');
    if (el.closest && el.closest('select,textarea,input:not([type=range])')) return;
    // space = play/pause, except on a button reached with Tab (there it presses the button)
    if (e.key === ' ') {
      if (el.matches && el.matches('button') && el !== ptrButton) return;
      e.preventDefault(); spaceEaten = true; if (!e.repeat) toggle(); return;
    }
    if (onRange) return;                              // arrows move the slider
    if (/^[1-4]$/.test(e.key)) { const p = PARTS[+e.key - 1]; if (cur.has[p]) togglePart(p); }
    else if (e.key === 'l' || e.key === 'L') { const seq = [0, 1, 4, 8]; setLoop(seq[(seq.indexOf(loopBars) + 1) % seq.length]); }
    else if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); const b = Math.max(0, barAt(pos()) + (e.key === 'ArrowRight' ? 1 : -1)); seek(barStart(b)); }
  });

  // ---------- test hook (read-only) ----------
  window.__stems = {
    state: () => ({ slug: cur && cur.slug, playing, pos: pos(), loaded, loadingSlug, loopBars, loopA, loopB, rate, nudge: cur ? nudge() : 0,
      bar0: cur ? bar0() : 0, gains: Object.fromEntries(PARTS.map((p) => [p, effGain(p)])), ctx: ctx && ctx.state, sr: ctx && ctx.sampleRate }),
    rms: () => { if (!ana) return -120; const a = new Float32Array(ana.fftSize); ana.getFloatTimeDomainData(a); let s = 0; for (const v of a) s += v * v; return 10 * Math.log10(s / a.length + 1e-12); },
  };

  // ---------- boot ----------
  fetch(`${BASE}tracks.json?v=3`).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((d) => {
    TRACKS = d.tracks;
    const want = qs.get('t'); idx = Math.max(0, TRACKS.findIndex((x) => x.slug === want)); cur = TRACKS[idx];
    applyLang(); setTempo(0);
  }).catch((e) => { status(t('err'), true); console.warn(e); });
  applyLang();
})();
