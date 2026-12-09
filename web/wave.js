/* HAMAYUKI waveform player (progressive enhancement).
   Upgrades the plain <audio> mixes (.hy-mix) and track rows (.hy-tr li) into
   one shared player with waveforms drawn from /hamayuki/peaks.json
   (built by scripts/build-hamayuki-peaks.py). Without JS the native players
   still work. Source: https://github.com/yukihamada/hamayuki */
(function () {
  'use strict';
  if (window.__hyWave) return; window.__hyWave = 1;
  var BASE = '/hamayuki/audio/';
  var root = document.documentElement;
  var A = new Audio();
  A.preload = 'none';
  /* ---------- spatial audio (Web Audio HRTF) ----------
     Off by default: the <audio> element plays straight to the speakers.
     When the listener turns it on we route the same element through a
     PannerNode (head-related transfer function) and let the mix drift in a
     slow circle around the head. Headphones recommended. Falls back to the
     plain stereo element if Web Audio or HRTF is unavailable. */
  var AC = null, SRC = null, PAN = null, GAIN = null;
  var spatial = false, orbitRaf = 0, orbitT = 0, orbitLast = 0;
  var reduceMotion = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
  function audioGraph() {
    if (AC) return true;
    var Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return false;
    try {
      AC = new Ctx();
      SRC = AC.createMediaElementSource(A);
      GAIN = AC.createGain();
      GAIN.gain.value = 1;
      PAN = AC.createPanner();
      PAN.panningModel = 'HRTF';
      PAN.distanceModel = 'inverse';
      PAN.refDistance = 1;
      PAN.maxDistance = 10000;
      PAN.rolloffFactor = 0;      // no volume falloff: pure direction
      PAN.coneInnerAngle = 360;   // omnidirectional source
      PAN.connect(GAIN);
      GAIN.connect(AC.destination);
      SRC.connect(GAIN);          // default: bypass the panner
      return true;
    } catch (e) { AC = null; SRC = PAN = GAIN = null; return false; }
  }
  function place(az, r) {
    if (!PAN) return;
    var x = Math.sin(az) * r, z = Math.cos(az) * r;
    if (PAN.positionX) { PAN.positionX.value = x; PAN.positionZ.value = z; PAN.positionY.value = 0; }
    else if (PAN.setPosition) PAN.setPosition(x, 0, z);
  }
  function orbit(ts) {
    if (!spatial) return;
    if (!orbitLast) orbitLast = ts;
    orbitT += (ts - orbitLast) / 1000; orbitLast = ts;
    // one full, slow revolution every ~72s, radius ~2m
    place((orbitT / 72) * Math.PI * 2, 2);
    orbitRaf = requestAnimationFrame(orbit);
  }
  function orbitStart() {
    orbitStop();
    if (reduceMotion) { place(0, 2); return; }   // static, front-centre
    orbitLast = 0;
    orbitRaf = requestAnimationFrame(orbit);
  }
  function orbitStop() { if (orbitRaf) cancelAnimationFrame(orbitRaf); orbitRaf = 0; }
  function setSpatial(on) {
    if (on && !audioGraph()) return false;
    if (!AC) return false;
    if (AC.state === 'suspended' && AC.resume) AC.resume();
    spatial = !!on;
    try { SRC.disconnect(); } catch (e) {}
    if (spatial) { SRC.connect(PAN); orbitStart(); } else { SRC.connect(GAIN); orbitStop(); }
    try { localStorage.setItem('hy-spatial', spatial ? '1' : '0'); } catch (e) {}
    updateSpatial();
    return true;
  }
  function updateSpatial() {
    document.querySelectorAll('.wv-sp').forEach(function (b) {
      var l = L(b);
      b.setAttribute('aria-pressed', spatial ? 'true' : 'false');
      b.setAttribute('aria-label', (spatial ? TX[l].spatialOff : TX[l].spatialOn));
      b.classList.toggle('on', spatial);
      var t = b.querySelector('.wv-spt');
      if (t) t.textContent = spatial ? TX[l].spatialOn2 : TX[l].spatialOff2;
    });
  }
  var PEAKS = {};
  var items = [];          // every playable item
  var cur = null;          // active item
  var part = 0;            // active file index of cur
  var pending = null;      // seek target waiting for metadata
  var raf = 0;

  function L(el) {
    var x = el && el.closest && el.closest('[data-l]');
    var l = x ? x.getAttribute('data-l') : (root.lang || 'ja');
    return l.indexOf('ja') === 0 ? 'ja' : 'en';
  }
  var TX = {
    ja: { play: '再生', pause: '一時停止', seek: '再生位置', now: '再生中', close: '閉じる', load: '読み込み中',
          spatialOn: '空間オーディオをオンにする（ヘッドホン推奨）', spatialOff: '空間オーディオをオフにする',
          spatialOn2: '空間オーディオ：オン', spatialOff2: '空間オーディオ：オフ',
          syncStart: 'みんなで同時に聴く', syncStop: '同時再生を終了', syncLeave: '退出する', syncLive: '同期中',
          syncPaused: '一時停止中（再開で同期します）', syncHostGone: 'ホストが退出しました — そのままソロで再生します',
          syncEnded: 'このセッションは終了しました', syncDismiss: '閉じる',
          syncHostName: 'HAMAYUKI', syncWith: function (n, name) { var who = name ? ' · ' + name : ''; return (n > 1 ? n + '人で一緒に聴いています' : '一緒に聴いています') + who; },
          syncListeners: function (n) { return n + '人が参加中'; },
          syncWaiting: '参加者を待っています…',
          syncConnecting: '接続中…',
          syncError: '接続できませんでした。もう一度お試しください',
          syncJoined: function (n) { return n + '人が一緒に聴いています'; },
          syncReconnect: '再接続中…',
          syncHint: '一時停止しても、再開すればまた同期します。',
          syncUnverified: 'ホストの在席を確認できません（同期は継続）',
          syncPanelTitle: 'このQRをスマホで読み取ると、同じ位置から一緒に聴けます。',
          syncPanelHint: 'ヘッドホンだと立体的に広がります。',
          syncLink: '同期再生リンク', syncCopy: 'リンクをコピー', syncCopied: 'コピーしました',
          syncParty: '同時再生できます', syncPreview: '単体プレビュー（同時再生は上の Sessions #01 で）',
          syncRetryJoin: '再参加する',
          joinText: function (name) { return (name || 'HAMAYUKI') + 'の同時再生に参加しますか？'; }, joinBtn: '参加する' },
    en: { play: 'Play', pause: 'Pause', seek: 'Position', now: 'Now playing', close: 'Close', load: 'Loading',
          spatialOn: 'Turn on spatial audio (headphones recommended)', spatialOff: 'Turn off spatial audio',
          spatialOn2: 'Spatial audio: on', spatialOff2: 'Spatial audio: off',
          syncStart: 'Listen together', syncStop: 'End sync', syncLeave: 'Leave', syncLive: 'In sync',
          syncPaused: 'Paused (resumes in sync)', syncHostGone: 'Host left — continuing solo',
          syncEnded: 'This session has ended', syncDismiss: 'Dismiss',
          syncHostName: 'HAMAYUKI', syncWith: function (n, name) { var who = name ? ' · ' + name : ''; return (n > 1 ? 'Listening with ' + n + ' people' : 'Listening together') + who; },
          syncListeners: function (n) { return n + (n === 1 ? ' listener' : ' listeners'); },
          syncWaiting: 'Waiting for listeners…',
          syncConnecting: 'Connecting…',
          syncError: "Couldn't connect — please try again",
          syncJoined: function (n) { return (n === 1 ? '1 person is listening now' : n + ' people are listening now'); },
          syncReconnect: 'Reconnecting…',
          syncHint: 'Pause anytime — you re-sync when you resume.',
          syncUnverified: "Can't confirm the host is here (sync continues)",
          syncPanelTitle: 'Scan this QR on your phone to listen from the same spot.',
          syncPanelHint: 'Headphones make it feel spatial.',
          syncLink: 'Sync link', syncCopy: 'Copy link', syncCopied: 'Copied',
          syncParty: 'Listen together here', syncPreview: 'Preview only — join sync on Sessions #01 above',
          syncRetryJoin: 'Retry join',
          joinText: function (name) { return 'Join ' + (name || 'HAMAYUKI') + "'s listening session?"; }, joinBtn: 'Join' }
  };
  function fmt(s) {
    s = Math.max(0, Math.floor(s || 0));
    var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60;
    return (h ? h + ':' + (m < 10 ? '0' : '') : '') + m + ':' + (x < 10 ? '0' : '') + x;
  }
  function key(src) { return (src || '').split('/').pop().replace(/\.mp3.*$/, ''); }
  function cssv(el, n) { return getComputedStyle(el).getPropertyValue(n).trim(); }
  function accent(el) { return cssv(el, '--gold') || cssv(el, '--sun') || '#c9a962'; }

  /* ---------- styles ---------- */
  var st = document.createElement('style');
  st.textContent = [
    '.hy-wv-on>audio,.hy-wv-on .hy-parts{display:none!important}',
    '.wv{display:grid;gap:8px;margin-top:2px}',
    '.wv-row{display:flex;align-items:center;gap:14px}',
    '.wv-play{flex:0 0 52px;width:52px;height:52px;border-radius:50%;border:0;background:var(--gold,var(--sun,#c9a962));color:#0a0a0c;cursor:pointer;display:grid;place-items:center;position:relative}',
    '.wv-play svg,.wv-mp svg,.wv-bar button svg{width:20px;height:20px;fill:currentColor}',
    '.wv-play:focus-visible,.wv-c:focus-visible,.wv-mp:focus-visible,.wv-bar button:focus-visible{outline:2px solid var(--gold,var(--sun,#c9a962));outline-offset:3px}',
    '.wv-busy::after{content:"";position:absolute;inset:-4px;border-radius:50%;border:2px solid transparent;border-top-color:var(--gold,var(--sun,#c9a962));animation:wvspin .8s linear infinite}',
    '@keyframes wvspin{to{transform:rotate(360deg)}}',
    '@media (prefers-reduced-motion:reduce){.wv-busy::after{animation:none;border-color:var(--gold,var(--sun,#c9a962));opacity:.5}}',
    '.wv-meta{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}',
    '.wv-now{font-size:14.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '.wv-now small{color:var(--dim,var(--mute,#9a9a9f));font-size:12px;margin-right:6px;letter-spacing:.04em}',
    '.wv-nx{align-self:flex-start;font:inherit;font-size:12.5px;color:var(--dim,var(--mute,#9a9a9f));background:none;border:0;padding:4px 0 10px;margin:0 0 -20px;min-height:44px;cursor:pointer;text-align:left;max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '.wv-nx:focus-visible{outline:2px solid var(--gold,var(--sun,#c9a962));outline-offset:0;border-radius:4px}',
    '.wv-nx:hover{color:var(--gold,var(--sun,#c9a962))}',
    '.wv-time{font-size:12.5px;color:var(--dim,var(--mute,#9a9a9f));font-variant-numeric:tabular-nums}',
    '.wv-c{position:relative;height:96px;cursor:pointer;touch-action:pan-y;border-radius:8px;-webkit-tap-highlight-color:transparent}',
    '.wv-c canvas{display:block;width:100%;height:100%}',
    '.wv-tip{position:absolute;top:4px;transform:translate(-50%,0);background:var(--bg-2,var(--bg,#111));border:1px solid var(--line,#2a2a2e);border-radius:6px;padding:3px 8px;font-size:12px;white-space:nowrap;pointer-events:none;opacity:0;transition:opacity .12s;font-variant-numeric:tabular-nums;max-width:70vw;overflow:hidden;text-overflow:ellipsis;z-index:2}',
    '.wv-c.hov .wv-tip{opacity:1}',
    '.wv-mc.hov .wv-tip{opacity:1}',
    '.hy-tr li.wv-li button[aria-pressed="true"]{color:#0a0a0c!important}',
    '@media (min-width:561px){.hy-tr li.wv-li{display:grid!important;grid-template-columns:44px minmax(150px,1fr) minmax(0,2fr) 5.2em 5.6em;align-items:center}.hy-tr li.wv-li .wv-mc{min-width:0}.hy-tr li.wv-li .hy-tag{justify-self:end}}',
    '.wv-ax{display:flex;justify-content:space-between;font-size:12px;color:var(--dim,var(--mute,#9a9a9f));font-variant-numeric:tabular-nums;margin-top:-2px}',
    '.wv-sp{display:inline-flex;align-items:center;gap:8px;justify-self:start;align-self:start;min-height:44px;margin-top:2px;padding:0 14px;border-radius:999px;border:1px solid var(--line,#2a2a2e);background:none;color:var(--dim,var(--mute,#9a9a9f));font:inherit;font-size:12.5px;cursor:pointer}',
    '.wv-sp:hover{color:var(--ink,#f4f1ea);border-color:var(--gold,var(--sun,#c9a962))}',
    '.wv-sp.on{color:var(--gold,var(--sun,#c9a962));border-color:var(--gold,var(--sun,#c9a962))}',
    '.wv-sp:focus-visible{outline:2px solid var(--gold,var(--sun,#c9a962));outline-offset:2px}',
    '.wv-sp svg{width:16px;height:16px;fill:currentColor;flex:0 0 auto}',
    '.wv-sp .wv-spt{white-space:nowrap}',
    '.hy-chap button[aria-current="true"]{color:var(--gold,var(--sun,#c9a962))}',
    '.hy-chap button[aria-current="true"] .tm{color:var(--gold,var(--sun,#c9a962))}',
    /* track rows */
    '.hy-tr li.wv-li{flex-wrap:wrap;row-gap:6px}',
    '.hy-tr li.wv-li .t{flex:1 1 140px}',
    '.wv-mc{flex:2 1 220px;min-width:160px;height:40px;position:relative;cursor:pointer;touch-action:pan-y;-webkit-tap-highlight-color:transparent}',
    '.wv-mc canvas{display:block;width:100%;height:100%}',
    '.wv-mt{font-size:12.5px;color:var(--dim,var(--mute,#9a9a9f));font-variant-numeric:tabular-nums;min-width:4.6em;text-align:right}',
    '.hy-tr li.wv-act{border-color:var(--gold,var(--sun,#c9a962))!important}',
    '.hy-tr li.wv-li button svg{width:16px;height:16px;fill:currentColor;display:block;margin:auto}',
    '@media (max-width:560px){.hy-tr li.wv-li{column-gap:12px}.hy-tr li.wv-li .t{order:1;flex:1 1 0}.hy-tr li.wv-li .hy-tag{order:2}.hy-tr li.wv-li::after{content:"";order:3;flex-basis:100%;height:0}.wv-mc{order:4;flex:1 1 0;min-width:0;margin-left:56px;height:36px}.wv-mt{order:5;min-width:0}.wv-c{height:80px}}',
    /* sticky bar */
    '.wv-bar{position:fixed;left:50%;bottom:max(12px,env(safe-area-inset-bottom));transform:translate(-50%,140%);width:min(720px,calc(100% - 24px));z-index:60;display:flex;align-items:center;gap:12px;padding:8px 10px 8px 8px;border-radius:14px;background:var(--bg-2,var(--bg,#111));border:1px solid var(--line,#2a2a2e);box-shadow:0 10px 30px rgba(0,0,0,.35);transition:transform .25s ease;color:var(--ink,#f4f1ea)}',
    '.wv-bar.on{transform:translate(-50%,0)}',
    '.wv-bar button{flex:0 0 44px;width:44px;height:44px;border-radius:50%;border:0;cursor:pointer;display:grid;place-items:center}',
    '.wv-bar .wv-mp{background:var(--gold,var(--sun,#c9a962));color:#0a0a0c}',
    '.wv-bar .wv-x{background:none;color:var(--dim,var(--mute,#9a9a9f))}',
    '.wv-bar .wv-bt{flex:1;min-width:0;display:flex;flex-direction:column;gap:4px}',
    '.wv-bar .wv-bn{font-size:13.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '.wv-bar .wv-bp{height:3px;border-radius:2px;background:var(--line,#2a2a2e);overflow:hidden}',
    '.wv-bar .wv-bp i{display:block;height:100%;width:0;background:var(--gold,var(--sun,#c9a962))}',
    '.wv-bar .wv-btm{font-size:11.5px;color:var(--dim,var(--mute,#9a9a9f));font-variant-numeric:tabular-nums}',
    '@media (prefers-reduced-motion:reduce){.wv-bar{transition:none}}',
    /* synchronized listening */
    '.wv-sync{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:4px}',
    '.wv-syncb{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 16px;border-radius:999px;border:1px solid var(--line,#2a2a2e);background:none;color:var(--ink,#f4f1ea);font:inherit;font-size:13px;cursor:pointer}',
    '.wv-syncb:hover{border-color:var(--gold,var(--sun,#c9a962));color:var(--gold,var(--sun,#c9a962))}',
    '.wv-syncb.on{background:var(--gold,var(--sun,#c9a962));color:#0a0a0c;border-color:var(--gold,var(--sun,#c9a962))}',
    '.wv-syncb:focus-visible{outline:2px solid var(--gold,var(--sun,#c9a962));outline-offset:2px}',
    '.wv-syncb svg{width:16px;height:16px;fill:currentColor;flex:0 0 auto}',
    '.wv-syncs{font-size:12.5px;color:var(--dim,var(--mute,#9a9a9f))}',
    '.wv-pill{display:inline-flex;align-items:center;gap:6px;align-self:flex-start;font-size:11.5px;font-weight:600;letter-spacing:.02em;padding:3px 10px;border-radius:999px;border:1px solid var(--gold,var(--sun,#c9a962));color:var(--gold,var(--sun,#c9a962))}',
    '.wv-pill.wv-pill-preview{border-color:var(--line,#2a2a2e);color:var(--dim,var(--mute,#9a9a9f));font-weight:400}',
    '.wv-synch{display:block;font-size:11.5px;color:var(--dim,var(--mute,#9a9a9f));opacity:.85;margin-top:2px}',
    '.wv-syncp{margin-top:8px;width:100%;display:grid;gap:12px;justify-items:center;padding:16px;border:1px solid var(--line,#2a2a2e);border-radius:12px;background:var(--bg-2,var(--bg,#111))}',
    '.wv-qr{background:#fff;padding:8px;border-radius:8px;line-height:0}',
    '.wv-qr svg{width:min(220px,60vw);height:auto;display:block}',
    '.wv-synct{font-size:13px;line-height:1.6;color:var(--ink,#f4f1ea);text-align:center;max-width:34em}',
    '.wv-synct small{display:block;color:var(--dim,var(--mute,#9a9a9f));font-size:12px;margin-top:4px}',
    '.wv-syncl{width:100%;max-width:420px;font:inherit;font-size:12px;padding:8px 10px;border-radius:8px;border:1px solid var(--line,#2a2a2e);background:var(--bg,#0a0a0c);color:var(--dim,var(--mute,#9a9a9f))}',
    '.wv-syncr{display:flex;gap:10px;flex-wrap:wrap;justify-content:center}',
    '.wv-syncc,.wv-syncx{min-height:44px;padding:0 16px;border-radius:999px;font:inherit;font-size:13px;cursor:pointer;border:1px solid var(--line,#2a2a2e);background:none;color:var(--ink,#f4f1ea)}',
    '.wv-syncc:hover,.wv-syncx:hover{border-color:var(--gold,var(--sun,#c9a962))}',
    '.wv-syncc:focus-visible,.wv-syncx:focus-visible{outline:2px solid var(--gold,var(--sun,#c9a962));outline-offset:2px}',
    '.wv-syncc{background:var(--gold,var(--sun,#c9a962));color:#0a0a0c;border-color:var(--gold,var(--sun,#c9a962))}',
    '.wv-join{position:fixed;left:50%;top:max(12px,env(safe-area-inset-top));transform:translateX(-50%);z-index:70;display:flex;align-items:center;gap:10px;padding:10px 10px 10px 16px;border-radius:12px;background:var(--bg-2,var(--bg,#111));border:1px solid var(--gold,var(--sun,#c9a962));box-shadow:0 10px 30px rgba(0,0,0,.35);color:var(--ink,#f4f1ea);max-width:calc(100% - 24px)}',
    '.wv-join span{font-size:13.5px;line-height:1.4}',
    '.wv-join .wv-joinb{flex:0 0 auto;min-height:44px;padding:0 16px;border-radius:999px;border:0;background:var(--gold,var(--sun,#c9a962));color:#0a0a0c;font:inherit;font-size:13px;cursor:pointer}',
    '.wv-join .wv-joinx{flex:0 0 44px;width:44px;height:44px;display:grid;place-items:center;border-radius:50%;border:0;background:none;color:var(--dim,var(--mute,#9a9a9f));cursor:pointer}',
    '.wv-join .wv-joinx svg{width:18px;height:18px;fill:currentColor}',
    '.wv-join .wv-joinb:focus-visible,.wv-join .wv-joinx:focus-visible{outline:2px solid var(--ink,#f4f1ea);outline-offset:2px}',
    '.wv-toast{position:fixed;left:50%;top:max(12px,env(safe-area-inset-top));transform:translate(-50%,-16px);z-index:69;padding:10px 16px;border-radius:999px;background:var(--gold,var(--sun,#c9a962));color:#0a0a0c;font-size:13.5px;font-weight:600;box-shadow:0 8px 24px rgba(0,0,0,.3);opacity:0;transition:opacity .25s,transform .25s;pointer-events:none}',
    '.wv-toast.on{opacity:1;transform:translate(-50%,0)}',
    '@media (prefers-reduced-motion:reduce){.wv-toast{transition:opacity .25s}}'
  ].join('\n');
  document.head.appendChild(st);

  var ICON = {
    play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z"/></svg>',
    pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z"/></svg>',
    x: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.4 5 5 6.4 10.6 12 5 17.6 6.4 19l5.6-5.6 5.6 5.6 1.4-1.4-5.6-5.6L19 6.4 17.6 5 12 10.6z"/></svg>',
    spatial: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zm0 2a7 7 0 0 1 6.9 5.8l-4.2.6a3 3 0 0 0-1.1-1.9L15.4 5A7 7 0 0 1 19 9.4l-4.2.6a3 3 0 0 0-.9-.9zM12 19a7 7 0 0 1-6.9-5.8l4.2-.6a3 3 0 0 0 1.1 1.9L8.6 19A7 7 0 0 1 5 14.6l4.2-.6a3 3 0 0 0 .9.9z"/></svg>',
    sync: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4a8 8 0 0 1 7.4 5H17a1 1 0 1 0 0 2h4.6a1 1 0 0 0 1-1V5.4a1 1 0 1 0-2 0v1.6A10 10 0 0 0 12 2a1 1 0 0 0 0 2zm-7.4 5H7a1 1 0 1 0 0 2H2.4a1 1 0 0 0-1 1v4.6a1 1 0 1 0 2 0v-1.6A10 10 0 0 0 12 22a1 1 0 0 0 0-2 8 8 0 0 1-7.4-5z"/></svg>'
  };

  /* ---------- drawing ---------- */
  function draw(it) {
    var c = it.canvas; if (!c) return;
    var w = c.clientWidth, h = c.clientHeight; if (!w || !h) return;
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
    var x = c.getContext('2d');
    x.setTransform(dpr, 0, 0, dpr, 0, 0);
    x.clearRect(0, 0, w, h);
    var gold = accent(c), ink = getComputedStyle(c).color;
    var rgb = (ink.match(/\d+(\.\d+)?/g) || [200, 200, 200]).map(Number);
    var light = (rgb[0] * 0.299 + rgb[1] * 0.587 + rgb[2] * 0.114) < 128; // dark ink = light theme
    var dimA = light ? 0.5 : 0.42, bandA = light ? 0.06 : 0.045;
    var bw = it.mini ? 2 : 2.5, gap = it.mini ? 1.5 : 1.5, step = bw + gap;
    var n = Math.max(8, Math.floor((w + gap) / step));
    var p = it.peaks, total = it.total || 1;
    var t = (cur === it) ? now() : (it.last || 0);
    var prog = Math.min(1, t / total);
    var hov = it.hover;
    var base = Math.round(h * (it.mini ? 0.72 : 0.7));
    if (it.chapters && it.chapters.length > 1) {
      var ci = chapterAt(it, hov != null ? hov * total : t);
      it.chapters.forEach(function (ch, j) {
        var x0 = ch.t / total * w, x1 = (j + 1 < it.chapters.length ? it.chapters[j + 1].t : total) / total * w;
        var hi = j === ci && (cur === it || hov != null || it.last);
        if (!hi && j % 2) { x.fillStyle = ink; x.globalAlpha = bandA; x.fillRect(x0, 0, x1 - x0, h); }
        if (hi) { x.fillStyle = gold; x.globalAlpha = 0.12; x.fillRect(x0, 0, x1 - x0, h); }
        if (j) { x.fillStyle = ink; x.globalAlpha = 0.18; x.fillRect(Math.round(x0), 0, 1, h); }
      });
      x.globalAlpha = 1;
    }
    for (var i = 0; i < n; i++) {
      var v = 0.18;
      if (p && p.length) {
        var a = Math.floor(i * p.length / n), b = Math.max(a + 1, Math.floor((i + 1) * p.length / n)), m = 0;
        for (var k = a; k < b && k < p.length; k++) if (p[k] > m) m = p[k];
        v = Math.pow(m / 99, it.mini ? 1.2 : 1.6);
      }
      var bh = Math.max(1.5, v * (base - 2));
      var px = i * step, f = (i + 0.5) / n;
      var played = f <= prog;
      x.fillStyle = played ? gold : ink;
      x.globalAlpha = played ? 1 : (hov != null && f <= hov ? Math.min(1, dimA + 0.22) : dimA);
      x.fillRect(px, base - bh, bw, bh);
      x.globalAlpha *= light ? 0.45 : 0.4;
      x.fillRect(px, base + 1.5, bw, bh * (1 - (it.mini ? 0.72 : 0.7)) / (it.mini ? 0.72 : 0.7) );
    }
    x.globalAlpha = 1;
    // playhead
    if (cur === it || it.last) {
      x.fillStyle = gold;
      x.fillRect(Math.min(w - 1.5, prog * w), 0, 1.5, h);
    }
    if (hov != null) {
      x.fillStyle = ink; x.globalAlpha = 0.6;
      x.fillRect(Math.round(hov * w), 0, 1, h);
      x.globalAlpha = 1;
    }
  }
  function drawAll() { items.forEach(draw); }

  /* ---------- engine ---------- */
  function offset(it, k) { var s = 0; for (var i = 0; i < k; i++) s += it.durs[i]; return s; }
  function now() { return cur ? offset(cur, part) + (pending != null ? pending : (A.currentTime || 0)) : 0; }
  function chapterAt(it, t) {
    if (!it.chapters) return -1;
    var r = -1; for (var i = 0; i < it.chapters.length; i++) if (t + 0.25 >= it.chapters[i].t) r = i; return r;
  }
  function load(it, k, t, play) {
    part = k;
    var src = BASE + it.files[k] + '.mp3';
    if (A.src.indexOf(src) < 0) { A.src = src; pending = t; A.load(); }
    else if (A.readyState < 1 || pending != null) pending = t;
    else { try { A.currentTime = t; } catch (e) { pending = t; } }
    if (play) A.play().catch(function () { busy(false); ui(); });
  }
  function seek(it, t, play) {
    t = Math.max(0, Math.min(it.total - 0.25, t));
    if (play === undefined) play = true;
    cur = it; it.last = t;
    var k = 0; while (k < it.files.length - 1 && t >= offset(it, k + 1)) k++;
    load(it, k, t - offset(it, k), play);
    if (!play && !A.paused) A.pause();
    reveal(it);
    ui(); meta();
  }
  function reveal(it) {
    var d = it.li && it.li.closest('details');
    if (d && !d.open && !A.paused) d.open = true;
  }
  function toggle(it) {
    if (cur === it && !A.paused) { A.pause(); return; }
    if (cur === it && A.src && !A.ended) { A.play().catch(function () {}); return; }
    seek(it, it.last && it.last < it.total - 1 ? it.last : 0, true);
  }
  A.addEventListener('loadedmetadata', function () {
    if (pending != null) { try { A.currentTime = pending; } catch (e) {} pending = null; }
    ui();
  });
  A.addEventListener('ended', function () {
    if (!cur) return;
    if (part + 1 < cur.files.length) { load(cur, part + 1, 0, true); return; }
    var it = cur; it.last = 0;
    if (it.next) { seek(it.next, 0, true); return; }
    seek(it, 0, false);
    ui();
  });
  function busy(on) { items.forEach(function (it) { if (it.btn) it.btn.classList.toggle('wv-busy', !!on && it === cur); }); }
  A.addEventListener('waiting', function () { busy(true); });
  A.addEventListener('playing', function () { busy(false); releaseUnmute(); if (spatial && AC && AC.state === 'suspended' && AC.resume) AC.resume(); ui(); loop(); if (sync.on) renderSyncStatus(); });
  A.addEventListener('pause', function () { busy(false); if (cur) cur.last = now(); ui(); if (sync.on) renderSyncStatus(); });
  A.addEventListener('error', function () { busy(false); ui(); });

  function loop() {
    cancelAnimationFrame(raf);
    var lastSec = -1;
    (function f() {
      if (!cur) return;
      draw(cur);
      var s = Math.floor(now());
      if (s !== lastSec) { lastSec = s; tick(); }
      if (!A.paused) raf = requestAnimationFrame(f);
    })();
  }

  /* ---------- UI state ---------- */
  function setBtn(b, on, label, lang) {
    if (!b) return;
    b.innerHTML = on ? ICON.pause : ICON.play;
    b.setAttribute('aria-label', (on ? TX[lang].pause : TX[lang].play) + (label ? ': ' + label : ''));
    if (b.hasAttribute('aria-pressed')) b.setAttribute('aria-pressed', on ? 'true' : 'false');
  }
  function tick() {
    items.forEach(function (it) {
      var t = cur === it ? now() : (it.last || 0);
      if (it.timeEl) it.timeEl.textContent = fmt(t) + ' / ' + fmt(it.total);
      if (it.slider) {
        it.slider.setAttribute('aria-valuenow', String(Math.round(t)));
        it.slider.setAttribute('aria-valuetext', fmt(t) + ' / ' + fmt(it.total));
      }
      if (it.chapters) {
        var ci = chapterAt(it, t);
        if (ci !== it.ci) {
          it.ci = ci;
          it.chapters.forEach(function (ch, j) { if (ch.btn) ch.btn.setAttribute('aria-current', j === ci && (cur === it || it.last) ? 'true' : 'false'); });
          if (it.nowEl) it.nowEl.innerHTML = '<small>' + (ci >= 0 ? (ci + 1) + '/' + it.chapters.length : '') + '</small>' + esc(ci >= 0 ? it.chapters[ci].name : it.title);
          if (it.nxEl) {
            var nx = it.chapters[ci + 1];
            it.nxEl.hidden = !nx;
            if (nx) {
              it.nxEl.textContent = (it.lang === 'ja' ? '次 → ' : 'Next → ') + nx.name + '  ' + fmt(nx.t);
              it.nxEl.setAttribute('aria-label', (it.lang === 'ja' ? '次の曲から再生: ' : 'Play from next track: ') + nx.name);
            }
          }
        }
      }
    });
    if (cur) {
      var t = now();
      bar.n.textContent = cur.chapters && cur.ci >= 0 ? cur.title + ' — ' + cur.chapters[cur.ci].name : cur.title;
      bar.tm.textContent = fmt(t) + ' / ' + fmt(cur.total);
      bar.p.style.width = (t / cur.total * 100).toFixed(2) + '%';
      if ('mediaSession' in navigator && navigator.mediaSession.setPositionState && isFinite(cur.total)) {
        try { navigator.mediaSession.setPositionState({ duration: cur.total, position: Math.min(cur.total, t), playbackRate: 1 }); } catch (e) {}
      }
    }
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function ui() {
    var playing = !A.paused;
    items.forEach(function (it) {
      var on = it === cur && playing;
      setBtn(it.btn, on, it.title, it.lang);
      if (it.li) it.li.classList.toggle('wv-act', it === cur);
    });
    if (cur) setBtn(bar.b, playing, cur.title, cur.lang);
    if ('mediaSession' in navigator) navigator.mediaSession.playbackState = cur ? (playing ? 'playing' : 'paused') : 'none';
    tick(); drawAll(); showBar();
  }
  function meta() {
    if (!('mediaSession' in navigator) || !cur || !window.MediaMetadata) return;
    try {
      navigator.mediaSession.metadata = new MediaMetadata({
        title: cur.title, artist: 'HAMAYUKI', album: 'HAMAYUKI Sessions',
        artwork: [{ src: '/hamayuki/photo.jpg', sizes: '512x512', type: 'image/jpeg' }]
      });
    } catch (e) {}
  }
  if ('mediaSession' in navigator) {
    var ms = navigator.mediaSession, h = function (n, f) { try { ms.setActionHandler(n, f); } catch (e) {} };
    h('play', function () { if (cur) A.play().catch(function () {}); });
    h('pause', function () { A.pause(); });
    h('seekto', function (d) { if (cur && d.seekTime != null) seek(cur, d.seekTime, !A.paused); });
    h('seekbackward', function (d) { if (cur) seek(cur, now() - (d.seekOffset || 10), !A.paused); });
    h('seekforward', function (d) { if (cur) seek(cur, now() + (d.seekOffset || 10), !A.paused); });
    h('nexttrack', function () {
      if (!cur) return;
      if (cur.chapters && cur.ci + 1 < cur.chapters.length) seek(cur, cur.chapters[cur.ci + 1].t, true);
      else if (cur.next) seek(cur.next, 0, true);
    });
    h('previoustrack', function () {
      if (!cur) return;
      if (cur.chapters && cur.ci > 0) seek(cur, cur.chapters[now() - cur.chapters[cur.ci].t > 3 ? cur.ci : cur.ci - 1].t, true);
      else seek(cur, 0, true);
    });
  }

  /* ---------- sticky bar ---------- */
  var bar = (function () {
    var d = document.createElement('div');
    d.className = 'wv-bar'; d.setAttribute('role', 'region');
    d.innerHTML = '<button type="button" class="wv-mp"></button><div class="wv-bt"><span class="wv-bn"></span><span class="wv-bp"><i></i></span><span class="wv-btm"></span></div><button type="button" class="wv-x">' + ICON.x + '</button>';
    document.body.appendChild(d);
    var o = { el: d, b: d.querySelector('.wv-mp'), n: d.querySelector('.wv-bn'), p: d.querySelector('.wv-bp i'), tm: d.querySelector('.wv-btm'), x: d.querySelector('.wv-x'), hidden: false };
    o.b.addEventListener('click', function () { if (cur) toggle(cur); });
    o.x.addEventListener('click', function () { A.pause(); o.hidden = true; showBar(); });
    return o;
  })();
  var visible = new Set();
  var io = 'IntersectionObserver' in window ? new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) visible.add(e.target); else visible.delete(e.target); });
    showBar();
  }) : null;
  function showBar() {
    var lang = (root.lang || 'ja').indexOf('ja') === 0 ? 'ja' : 'en';
    bar.el.setAttribute('aria-label', TX[lang].now);
    bar.x.setAttribute('aria-label', TX[lang].close);
    if (!A.paused) bar.hidden = false;
    var onScreen = cur && cur.box && visible.has(cur.box);
    var on = !!cur && !bar.hidden && !onScreen && (!A.paused || (cur.last || 0) > 0);
    bar.el.classList.toggle('on', on);
    document.body.style.paddingBottom = on ? '96px' : '';
    bar.el.inert = !on;
    if (!on) bar.el.setAttribute('aria-hidden', 'true'); else bar.el.removeAttribute('aria-hidden');
  }

  /* ---------- pointer / keyboard on a waveform ---------- */
  function bindWave(it, el) {
    function pos(ev) { var r = el.getBoundingClientRect(); return Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)); }
    var down = false;
    el.addEventListener('pointermove', function (ev) {
      if (ev.pointerType === 'touch' && !down) return;
      var f = pos(ev); it.hover = f; el.classList.add('hov');
      if (it.tip) {
        var t = f * it.total, ci = chapterAt(it, t);
        it.tip.textContent = fmt(t) + (ci >= 0 ? '  ' + it.chapters[ci].name : '');
        it.tip.style.top = it.mini ? '-4px' : '4px'; it.tip.style.transform = it.mini ? 'translate(-50%,-100%)' : 'translate(-50%,0)';
        var r = el.getBoundingClientRect(), tw = it.tip.offsetWidth / 2;
        it.tip.style.left = Math.max(tw, Math.min(r.width - tw, f * r.width)) + 'px';
      }
      draw(it);
    });
    el.addEventListener('pointerleave', function () { it.hover = null; el.classList.remove('hov'); draw(it); });
    el.addEventListener('pointerdown', function (ev) { down = true; if (ev.pointerType !== 'touch') el.setPointerCapture && el.setPointerCapture(ev.pointerId); });
    el.addEventListener('pointerup', function (ev) {
      if (!down) return; down = false;
      var f = pos(ev); seek(it, f * it.total, true);
      if (ev.pointerType === 'touch') { it.hover = null; el.classList.remove('hov'); }
    });
    el.addEventListener('pointercancel', function () { down = false; it.hover = null; el.classList.remove('hov'); draw(it); });
    el.addEventListener('keydown', function (ev) {
      var t = cur === it ? now() : (it.last || 0), d = ev.shiftKey ? 30 : 5, k = ev.key;
      if (k === 'ArrowRight' || k === 'ArrowUp') t += d;
      else if (k === 'ArrowLeft' || k === 'ArrowDown') t -= d;
      else if (k === 'PageUp') t += 60; else if (k === 'PageDown') t -= 60;
      else if (k === 'Home') t = 0; else if (k === 'End') t = it.total - 1;
      else if (k === ' ' || k === 'Enter') { ev.preventDefault(); toggle(it); return; }
      else return;
      ev.preventDefault();
      if (cur !== it) { it.last = Math.max(0, Math.min(it.total - 1, t)); tick(); draw(it); return; }
      seek(it, t, !A.paused);
    });
  }
  function slider(el, it, label) {
    el.tabIndex = 0;
    el.setAttribute('role', 'slider');
    el.setAttribute('aria-label', TX[it.lang].seek + ': ' + label);
    el.setAttribute('aria-valuemin', '0');
    el.setAttribute('aria-valuemax', String(Math.round(it.total)));
    el.setAttribute('aria-valuenow', '0');
    it.slider = el;
  }

  /* ---------- build ---------- */
  /* ---------- synchronized listening ----------
     Everyone derives the same playback position from one shared server clock
     (/api/clock) plus an epoch (server ms at mix position 0) carried in the
     join link ?sync=1&e=... . No relay, no session state: the QR link alone
     is enough to join, and any number of phones stay on the same timeline.
     The clock offset is measured from the lowest-round-trip sample and
     refreshed periodically; small drift is corrected with a gentle
     playback-rate nudge, large drift with a hard seek. */
  var sync = { on: false, item: null, epoch: 0, offset: 0, rtt: Infinity,
               timer: 0, clockTimer: 0, host: false, lastSeek: 0,
               sid: '', hbTimer: 0, liveTimer: 0, gone: false, nokv: false,
               fanId: '', count: 0, hostName: '', unverified: false, _unmute: false, lastClock: 0,
               pendingJoin: null };

  function serverNow() { return Date.now() + sync.offset; }

  function newSid() {
    try {
      var a = new Uint32Array(2); crypto.getRandomValues(a);
      return a[0].toString(36) + a[1].toString(36);
    } catch (e) { return Math.random().toString(36).slice(2, 12); }
  }
  // iOS Safari only lets audio start inside a user gesture. Prime the element
  // muted right now (synchronously, in the tap handler) so the later seek+play
  // after the async clock fetch is allowed; unmute once playback is underway.
  function unlockAudio(it) {
    try {
      if (it && it.files && it.files.length) {
        var src = BASE + it.files[0] + '.mp3';
        if (A.src.indexOf(src) < 0) { A.src = src; }
      }
      A.muted = true;
      var p = A.play();
      if (p && p.catch) p.catch(function () {});
    } catch (e) {}
    sync._unmute = true;
  }
  function releaseUnmute() {
    if (!sync._unmute) return;
    sync._unmute = false;
    try { A.muted = false; } catch (e) {}
  }
  function heartbeat(end) {
    if (!sync.sid) return;
    try {
      fetch('/api/sync', { method: 'POST', cache: 'no-store', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ s: sync.sid, e: Math.round(sync.epoch), end: !!end, name: TX[sync.item ? sync.item.lang : 'ja'].syncHostName }) })
        .then(function (r) { return r.json(); })
        .then(function (j) { if (j && j.nokv) sync.nokv = true; })
        .catch(function () {});
    } catch (e) {}
  }
  function fanPresence() {
    if (!sync.sid || sync.host) return;
    if (!sync.fanId) sync.fanId = newSid();
    try {
      fetch('/api/sync', { method: 'POST', cache: 'no-store', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ s: sync.sid, fan: sync.fanId }) })
        .then(function (r) { return r.json(); })
        .then(function (j) { if (j && j.nokv) sync.nokv = true; })
        .catch(function () {});
    } catch (e) {}
  }
  function checkLive(sid, cb) {
    fetch('/api/sync?s=' + encodeURIComponent(sid), { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (j) { cb(j || {}); })
      .catch(function () { cb({ nokv: true }); });
  }

  function clockSync(cb) {
    var samples = [], need = 5, done = 0;
    function finish() {
      if (!samples.length) { cb(false); return; }
      samples.sort(function (a, b) { return a.rtt - b.rtt; });
      var k = Math.max(1, Math.ceil(samples.length / 3)), sum = 0;
      for (var i = 0; i < k; i++) sum += samples[i].off;
      sync.offset = sum / k;
      sync.rtt = samples[0].rtt;
      sync.lastClock = Date.now();
      cb(true);
    }
    (function one() {
      var t0 = Date.now();
      fetch('/api/clock', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) {
        var t1 = Date.now(), rtt = t1 - t0, off = j.t - (t0 + rtt / 2);
        samples.push({ rtt: rtt, off: off });
        if (++done < need) one(); else finish();
      }).catch(function () { if (++done < need) one(); else finish(); });
    })();
  }

  function syncPos() {
    if (!sync.item) return 0;
    var total = sync.item.total;
    var p = (serverNow() - sync.epoch) / 1000;
    p = p % total; if (p < 0) p += total;
    return p;
  }

  function syncTick() {
    if (!sync.on || !sync.item) return;
    var it = sync.item, target = syncPos();
    if (cur !== it) { seek(it, target, true); return; }
    var pos = now();
    var drift = pos - target;
    if (drift > it.total / 2) drift -= it.total;
    if (drift < -it.total / 2) drift += it.total;
    if (A.paused) return;                 // respect a deliberate local pause
    if (Math.abs(drift) > 0.4) {
      var t = Date.now();
      if (t - sync.lastSeek > 1500) { sync.lastSeek = t; seek(it, target, true); }
    } else {
      var rate = 1 - drift * 0.25;
      rate = Math.max(0.97, Math.min(1.03, rate));
      if (Math.abs(drift) < 0.03) rate = 1;
      if (Math.abs(A.playbackRate - rate) > 0.001) { try { A.playbackRate = rate; } catch (e) {} }
    }
  }

  function activateSync(it, epoch, host) {
    sync.item = it; sync.epoch = epoch; sync.on = true; sync.host = host; sync.lastSeek = 0; sync.gone = false;
    seek(it, syncPos(), true);
    if (!sync.timer) sync.timer = setInterval(syncTick, 250);
    if (!sync.clockTimer) sync.clockTimer = setInterval(function () { clockSync(function () {}); }, 30000);
    if (host) {
      if (!sync.sid) sync.sid = newSid();
      heartbeat();
      if (!sync.hbTimer) sync.hbTimer = setInterval(heartbeat, 4000);
      hostCountPoll();
      if (!sync.liveTimer) sync.liveTimer = setInterval(hostCountPoll, 2000);
    } else if (sync.sid) {
      fanPresence();
      if (!sync.liveTimer) sync.liveTimer = setInterval(function () { fanLiveness(); }, 4000);
    }
    renderSyncUI();
  }

  function hostCountPoll() {
    if (!sync.on || !sync.host || !sync.sid) return;
    checkLive(sync.sid, function (j) {
      if (j.nokv) return;
      var prev = sync.count, n = j.n || 0;
      sync.count = n;
      if (n > prev && prev >= 0) hostToast(n);
      renderSyncStatus();
    });
  }
  function hostToast(n) {
    var lang = sync.item ? sync.item.lang : 'ja';
    var el = document.createElement('div'); el.className = 'wv-toast';
    el.setAttribute('role', 'status'); el.setAttribute('aria-live', 'polite');
    el.textContent = TX[lang].syncJoined(n);
    document.body.appendChild(el);
    requestAnimationFrame(function () { el.classList.add('on'); });
    setTimeout(function () { el.classList.remove('on'); setTimeout(function () { el.parentNode && el.parentNode.removeChild(el); }, 300); }, 4000);
  }

  function fanLiveness() {
    if (!sync.on || sync.host || !sync.sid) return;
    fanPresence();
    checkLive(sync.sid, function (j) {
      if (j.nokv) { sync.unverified = true; renderSyncStatus(); return; }   // KV down: keep syncing, but say we can't confirm
      sync.unverified = false;
      if (j.seen === false || j.live === false || j.ended) { hostGone(); return; }
      sync.count = j.n || 0;
      sync.hostName = j.name || '';
      renderSyncStatus();
    });
  }

  function hostGone() {
    if (!sync.on || sync.gone) return;
    sync.gone = true;
    sync.on = false;                      // stop re-aligning; keep playing solo
    if (sync.timer) { clearInterval(sync.timer); sync.timer = 0; }
    if (sync.clockTimer) { clearInterval(sync.clockTimer); sync.clockTimer = 0; }
    if (sync.liveTimer) { clearInterval(sync.liveTimer); sync.liveTimer = 0; }
    try { A.playbackRate = 1; } catch (e) {}
    renderSyncUI();
  }

  function hostSync(it) {
    sync.pendingJoin = null;
    var pos = (cur === it) ? now() : (it.last || 0);
    setStatusText(it, TX[it.lang].syncConnecting);
    clockSync(function (ok) {
      if (!ok) { setStatusText(it, TX[it.lang].syncError); return; }   // don't claim sync on a failed clock
      sync.sid = newSid();
      activateSync(it, serverNow() - pos * 1000, true);
    });
  }

  function joinSync(it, epoch, sid, done) {
    sync.sid = sid || '';
    sync.unverified = !sid;               // no session id: we can't confirm a host is here
    clockSync(function (ok) {
      if (!ok) { sync.pendingJoin = { item: it, epoch: epoch, sid: sid }; renderSyncUI(); setStatusText(it, TX[it.lang].syncError); if (done) done(false); return; }
      sync.pendingJoin = null;
      activateSync(it, epoch, false);
      if (sid) fanLiveness();             // immediate check for a stale link
      else renderSyncUI();
      if (done) done(true);
    });
  }

  function stopSync() {
    if (sync.host && sync.sid) heartbeat(true);   // tell fans the party ended
    sync.on = false; sync.item = null; sync.gone = false;
    if (sync.timer) { clearInterval(sync.timer); sync.timer = 0; }
    if (sync.clockTimer) { clearInterval(sync.clockTimer); sync.clockTimer = 0; }
    if (sync.hbTimer) { clearInterval(sync.hbTimer); sync.hbTimer = 0; }
    if (sync.liveTimer) { clearInterval(sync.liveTimer); sync.liveTimer = 0; }
    sync.sid = '';
    try { A.playbackRate = 1; } catch (e) {}
    renderSyncUI();
  }
  window.__hySync = function () {
    return { on: sync.on, epoch: sync.epoch, offset: sync.offset, rtt: sync.rtt,
             pos: sync.on ? syncPos() : null, cur: cur ? cur.files.join() : null,
             part: part, pending: pending, ct: A.currentTime, paused: A.paused,
             ready: A.readyState, dur: A.duration, host: sync.host, gone: sync.gone, sid: sync.sid };
  };

  function syncURL() {
    return location.origin + location.pathname + '?sync=1&e=' + Math.round(sync.epoch) + (sync.sid ? '&s=' + sync.sid : '');
  }

  var qrLoading = null;
  function loadQR() {
    if (window.qrcode) return Promise.resolve(true);
    if (qrLoading) return qrLoading;
    qrLoading = new Promise(function (res) {
      var s = document.createElement('script');
      s.src = '/hamayuki/qrcode.js';
      s.onload = function () { res(!!window.qrcode); };
      s.onerror = function () { res(false); };
      document.head.appendChild(s);
    });
    return qrLoading;
  }
  function qrSVG(text) {
    try {
      var qr = window.qrcode(0, 'M'); qr.addData(text); qr.make();
      return qr.createSvgTag({ cellSize: 6, margin: 2, scalable: true });
    } catch (e) { return ''; }
  }

  function buildSyncUI(it, w) {
    var wrap = document.createElement('div'); wrap.className = 'wv-sync';
    var btn = document.createElement('button'); btn.type = 'button'; btn.className = 'wv-syncb';
    btn.setAttribute('aria-pressed', 'false');
    btn.innerHTML = ICON.sync + '<span>' + esc(TX[it.lang].syncStart) + '</span>';
    btn.setAttribute('aria-label', TX[it.lang].syncStart);
    var st = document.createElement('span'); st.className = 'wv-syncs'; st.setAttribute('role', 'status'); st.setAttribute('aria-live', 'polite');
    var hint = document.createElement('span'); hint.className = 'wv-synch'; hint.hidden = true;
    wrap.appendChild(btn); wrap.appendChild(st); wrap.appendChild(hint);
    var panel = document.createElement('div'); panel.className = 'wv-syncp'; panel.hidden = true;
    w.appendChild(wrap); w.appendChild(panel);
    it.syncBtn = btn; it.syncStatus = st; it.syncHint = hint; it.syncPanel = panel;
    btn.addEventListener('click', function () {
      if (sync.on && sync.item === it) { stopSync(); return; }
      if (!sync.on && sync.pendingJoin && sync.pendingJoin.item === it) {
        var pj = sync.pendingJoin;
        unlockAudio(it);
        setStatusText(it, TX[it.lang].syncConnecting);
        joinSync(it, pj.epoch, pj.sid, function () {});
        return;
      }
      unlockAudio(it); hostSync(it);
    });
  }

  function renderPanel(it) {
    var lang = it.lang, p = it.syncPanel, url = syncURL();
    p.hidden = false;
    p.innerHTML = '<div class="wv-qr" data-qr></div>' +
      '<div class="wv-synct">' + esc(TX[lang].syncPanelTitle) + '<small>' + esc(TX[lang].syncPanelHint) + '</small></div>' +
      '<input class="wv-syncl" readonly value="' + esc(url) + '" aria-label="' + esc(TX[lang].syncLink) + '">' +
      '<div class="wv-syncr"><button type="button" class="wv-syncc">' + esc(TX[lang].syncCopy) + '</button>' +
      '<button type="button" class="wv-syncx">' + esc(TX[lang].syncStop) + '</button></div>';
    var qrBox = p.querySelector('[data-qr]');
    qrBox.setAttribute('role', 'img');
    qrBox.setAttribute('aria-label', TX[lang].syncPanelTitle);
    loadQR().then(function (ok) {
      if (ok) { var svg = qrSVG(url); if (svg) { qrBox.innerHTML = svg; return; } }
      qrBox.textContent = url;
    });
    p.querySelector('.wv-syncx').addEventListener('click', stopSync);
    p.querySelector('.wv-syncc').addEventListener('click', function (ev) {
      var inp = p.querySelector('.wv-syncl'); try { inp.select(); } catch (e) {}
      try { navigator.clipboard.writeText(url); } catch (e) {}
      ev.target.textContent = TX[lang].syncCopied;
      setTimeout(function () { ev.target.textContent = TX[lang].syncCopy; }, 1500);
    });
  }

  function renderSyncUI() {
    items.forEach(function (it) {
      if (!it.syncBtn) return;
      var lang = it.lang, active = sync.on && sync.item === it;
      it.syncBtn.classList.toggle('on', active);
      it.syncBtn.setAttribute('aria-pressed', active ? 'true' : 'false');
      var label = it.syncBtn.querySelector('span');
      var pending = !active && sync.pendingJoin && sync.pendingJoin.item === it;
      var txt = active ? (sync.host ? TX[lang].syncStop : TX[lang].syncLeave) : (pending ? TX[lang].syncRetryJoin : TX[lang].syncStart);
      if (label) label.textContent = txt;
      it.syncBtn.setAttribute('aria-label', txt);
      var status = '';
      if (active) {
        if (sync.lastClock && (Date.now() - sync.lastClock) > 35000) status = TX[lang].syncReconnect;
        else if (A.paused && !sync.host) status = TX[lang].syncPaused;
        else {
          status = TX[lang].syncLive;
          if (sync.host) status += ' · ' + (sync.count > 0 ? TX[lang].syncListeners(sync.count) : TX[lang].syncWaiting);
          else if (sync.unverified) status += ' · ' + TX[lang].syncUnverified;
          else if (sync.count > 0) status += ' · ' + TX[lang].syncWith(sync.count, sync.hostName);
        }
      } else if (pending) status = TX[lang].syncError;
      else if (sync.gone) status = TX[lang].syncHostGone;
      if (it.syncStatus.textContent !== status) it.syncStatus.textContent = status;
      if (it.syncHint) {
        if (active && !sync.host) { it.syncHint.textContent = TX[lang].syncHint; it.syncHint.hidden = false; }
        else { it.syncHint.hidden = true; it.syncHint.textContent = ''; }
      }
      if (active) { if (it.syncPanel.hidden) renderPanel(it); }
      else { it.syncPanel.hidden = true; it.syncPanel.innerHTML = ''; }
    });
  }
  function setStatusText(it, txt) {
    if (it && it.syncStatus && it.syncStatus.textContent !== txt) it.syncStatus.textContent = txt;
  }
  function renderSyncStatus() {
    items.forEach(function (it) {
      if (!it.syncBtn || !it.syncStatus) return;
      var lang = it.lang, active = sync.on && sync.item === it;
      if (!active) return;
      var base;
      if (sync.lastClock && (Date.now() - sync.lastClock) > 35000) base = TX[lang].syncReconnect;
      else {
        base = (A.paused && !sync.host) ? TX[lang].syncPaused : TX[lang].syncLive;
        if (A.paused && !sync.host) { /* pause: show state only, keep it short */ }
        else if (sync.host) { base += ' · ' + (sync.count > 0 ? TX[lang].syncListeners(sync.count) : TX[lang].syncWaiting); }
        else if (sync.unverified) base += ' · ' + TX[lang].syncUnverified;
        else if (sync.count > 0) base += ' · ' + TX[lang].syncWith(sync.count, sync.hostName);
      }
      if (it.syncStatus.textContent !== base) it.syncStatus.textContent = base;
    });
  }

  function pickPrimaryMix() {
    var lang = (root.lang || 'ja').indexOf('ja') === 0 ? 'ja' : 'en';
    var multi = items.filter(function (o) { return !o.mini && o.files.length > 1; });
    return multi.filter(function (o) { return o.lang === lang; })[0] || multi[0] || null;
  }

  function showJoinBanner(it, epoch, sid) {
    var lang = it.lang, hostName = TX[lang].syncHostName;
    var joinMsg = TX[lang].joinText(hostName);
    var b = document.createElement('div'); b.className = 'wv-join';
    b.setAttribute('role', 'dialog');
    b.setAttribute('aria-modal', 'true');
    b.setAttribute('aria-label', joinMsg);
    b.innerHTML = '<span class="wv-joinm" role="status" aria-live="polite">' + esc(joinMsg) + '</span>' +
      '<button type="button" class="wv-joinb">' + esc(TX[lang].joinBtn) + '</button>' +
      '<button type="button" class="wv-joinx" aria-label="' + esc(TX[lang].syncDismiss) + '">' + ICON.x + '</button>';
    document.body.appendChild(b);
    var prevFocus = document.activeElement;
    function close() {
      b.parentNode && b.parentNode.removeChild(b);
      document.removeEventListener('keydown', onKey);
      try { if (prevFocus && prevFocus.focus && document.contains(prevFocus)) prevFocus.focus(); } catch (e) {}
    }
    try { b.querySelector('.wv-joinb').focus(); } catch (e) {}
    function onKey(ev) {
      if (ev.key === 'Escape') { ev.preventDefault(); close(); return; }
      if (ev.key !== 'Tab') return;
      var f = b.querySelectorAll('button:not([disabled])');
      if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (ev.shiftKey && document.activeElement === first) { ev.preventDefault(); last.focus(); }
      else if (!ev.shiftKey && document.activeElement === last) { ev.preventDefault(); first.focus(); }
    }
    document.addEventListener('keydown', onKey);
    b.querySelector('.wv-joinx').addEventListener('click', close);
    b.querySelector('.wv-joinb').addEventListener('click', function () {
      var btn = b.querySelector('.wv-joinb');
      var msg = b.querySelector('.wv-joinm');
      function attempt() {
        btn.disabled = true;
        unlockAudio(it);                    // prime audio inside the tap gesture (iOS)
        msg.textContent = TX[lang].syncConnecting;
        // verify the host is still live before joining a possibly stale link
        if (!sid) {
          joinSync(it, epoch, '', function (ok) {
            if (ok) { close(); return; }
            msg.textContent = TX[lang].syncError; btn.disabled = false;
          });
          return;
        }
        checkLive(sid, function (j) {
          if (j && !j.nokv && (j.seen === false || j.live === false || j.ended)) {
            msg.textContent = TX[lang].syncEnded;
            btn.parentNode && btn.parentNode.removeChild(btn);
            setTimeout(close, 3500);
            return;
          }
          joinSync(it, epoch, sid, function (ok) {
            if (ok) { close(); return; }
            msg.textContent = TX[lang].syncError; btn.disabled = false;
          });
        });
      }
      attempt();
    });
  }

  function maybeJoinFromURL() {
    var q;
    try { q = new URLSearchParams(location.search); } catch (e) { return; }
    if (q.get('sync') !== '1') return;
    var e = parseInt(q.get('e'), 10);
    if (!e || !isFinite(e)) return;
    var sid = q.get('s') || '';
    var it = pickPrimaryMix();
    if (it) showJoinBanner(it, e, sid);
  }

  function partsOf(k) {
    var m = /^(.*-)(\d+)$/.exec(k);
    if (!m || !PEAKS[m[1] + '2']) return [k];
    var out = [], i = 1;
    while (PEAKS[m[1] + i]) out.push(m[1] + i++);
    return out;
  }
  function buildMix(box) {
    var au = box.querySelector('audio'); if (!au) return;
    var k = key(au.getAttribute('src')); if (!PEAKS[k]) return;
    var files = partsOf(k), lang = L(box);
    var it = { box: box, files: files, lang: lang, title: (box.querySelector('b') || {}).textContent || 'HAMAYUKI', mini: false };
    it.durs = files.map(function (f) { return PEAKS[f].d; });
    it.total = it.durs.reduce(function (a, b) { return a + b; }, 0);
    it.peaks = [].concat.apply([], files.map(function (f) { return PEAKS[f].p; }));
    var chs = box.querySelectorAll('.hy-chap button[data-t]');
    if (chs.length) {
      it.chapters = [].map.call(chs, function (b) {
        var tm = b.querySelector('.tm'), name = b.textContent.replace(tm ? tm.textContent : '', '').trim();
        return { t: +b.dataset.t, name: name, btn: b };
      });
      it.chapters.forEach(function (ch) {
        ch.btn.addEventListener('click', function () { seek(it, ch.t, true); });
      });
    }
    var w = document.createElement('div'); w.className = 'wv';
    w.innerHTML = '<div class="wv-row"><button type="button" class="wv-play"></button><div class="wv-meta"><span class="wv-now"></span><span class="wv-time"></span>' + (chs.length ? '<button type="button" class="wv-nx"></button>' : '') + '</div></div>' +
      '<div class="wv-c"><canvas aria-hidden="true"></canvas><span class="wv-tip" aria-hidden="true"></span></div>' +
      '<div class="wv-ax" aria-hidden="true"><span>0:00</span><span>' + fmt(it.total / 2) + '</span><span>' + fmt(it.total) + '</span></div>' +
      '<button type="button" class="wv-sp" aria-pressed="false">' + ICON.spatial + '<span class="wv-spt"></span></button>';
    au.parentNode.insertBefore(w, au);
    box.classList.add('hy-wv-on');
    var pill = document.createElement('span');
    pill.className = 'wv-pill' + (it.files.length > 1 ? '' : ' wv-pill-preview');
    pill.textContent = it.files.length > 1 ? TX[it.lang].syncParty : TX[it.lang].syncPreview;
    w.insertBefore(pill, w.firstChild);
    it.btn = w.querySelector('.wv-play'); it.canvas = w.querySelector('canvas'); it.tip = w.querySelector('.wv-tip');
    it.nowEl = w.querySelector('.wv-now'); it.timeEl = w.querySelector('.wv-time');
    if (!it.chapters) { it.nowEl.hidden = true; it.timeEl.style.fontSize = '14.5px'; }
    if (it.chapters) it.nowEl.innerHTML = '<small>1/' + it.chapters.length + '</small>' + esc(it.chapters[0].name);
    it.ci = -2;
    it.nxEl = w.querySelector('.wv-nx');
    if (it.nxEl) it.nxEl.addEventListener('click', function () {
      var t = cur === it ? now() : (it.last || 0), ci = chapterAt(it, t);
      if (ci + 1 < it.chapters.length) seek(it, it.chapters[ci + 1].t, true);
    });
    var wc = w.querySelector('.wv-c');
    slider(wc, it, it.title); bindWave(it, wc);
    it.btn.addEventListener('click', function () { toggle(it); });
    var sp = w.querySelector('.wv-sp');
    if (sp) {
      if (!window.AudioContext && !window.webkitAudioContext) { sp.hidden = true; }
      else {
        sp.addEventListener('click', function () {
          if (!audioGraph()) { sp.hidden = true; return; }
          if (!setSpatial(!spatial) && !spatial) sp.hidden = true;
        });
      }
    }
    if (it.files.length > 1) buildSyncUI(it, w);
    if (io) io.observe(box);
    items.push(it);
  }
  function buildTrack(li, prev) {
    var b = li.querySelector('button[data-src]'); if (!b) return prev;
    var k = key(b.dataset.src); if (!PEAKS[k]) return prev;
    var tEl = li.querySelector('.t'), title = tEl ? tEl.firstChild.textContent.trim() : k;
    var it = { li: li, box: li, files: [k], durs: [PEAKS[k].d], total: PEAKS[k].d, peaks: PEAKS[k].p, lang: L(li), title: title, mini: true };
    var nb = b.cloneNode(false); nb.removeAttribute('data-src'); b.parentNode.replaceChild(nb, b); it.btn = nb;
    nb.addEventListener('click', function () { toggle(it); });
    var mc = document.createElement('div'); mc.className = 'wv-mc';
    mc.innerHTML = '<canvas aria-hidden="true"></canvas><span class="wv-tip" aria-hidden="true"></span>';
    var mt = document.createElement('span'); mt.className = 'wv-mt';
    tEl.parentNode.insertBefore(mc, tEl.nextSibling);
    var tag = li.querySelector('.hy-tag');
    if (tag) li.insertBefore(mt, tag); else li.appendChild(mt);
    li.classList.add('wv-li');
    it.canvas = mc.querySelector('canvas'); it.timeEl = mt; it.tip = mc.querySelector('.wv-tip');
    slider(mc, it, title); bindWave(it, mc);
    if (io) io.observe(li);
    if (prev) prev.next = it;
    items.push(it);
    return it;
  }
  function build() {
    document.querySelectorAll('.hy-mix').forEach(buildMix);
    // tracks chain per language block so "next" stays inside the same list
    var groups = new Map();
    document.querySelectorAll('.hy-tr li').forEach(function (li) {
      var g = L(li);
      groups.set(g, buildTrack(li, groups.get(g)));
    });
    items.forEach(function (it) { setBtn(it.btn, false, it.title, it.lang); });
    updateSpatial();
    try {
      if (localStorage.getItem('hy-spatial') === '1' && (window.AudioContext || window.webkitAudioContext)) {
        setSpatial(true);   // context stays suspended until the first play gesture
      }
    } catch (e) {}
    tick(); drawAll();
    var t; addEventListener('resize', function () { clearTimeout(t); t = setTimeout(drawAll, 60); });
    if ('ResizeObserver' in window) { var ro = new ResizeObserver(function () { drawAll(); }); items.forEach(function (it) { if (it.canvas) ro.observe(it.canvas); }); }
    // repaint when a closed <details> opens, the language or theme flips
    document.querySelectorAll('details').forEach(function (d) { d.addEventListener('toggle', drawAll); });
    new MutationObserver(function () {
      var lang = (root.lang || 'ja').indexOf('ja') === 0 ? 'ja' : 'en';
      if (cur && cur.lang !== lang) {
        var twin = items.filter(function (o) { return o.lang === lang && o.files.join() === cur.files.join(); })[0];
        if (twin) { var t = now(); cur.last = 0; twin.last = t; cur = twin; ui(); meta(); }
      }
      setTimeout(drawAll, 0); showBar();
    }).observe(root, { attributes: true, attributeFilter: ['lang', 'data-theme'] });
    if (window.matchMedia) matchMedia('(prefers-color-scheme: dark)').addEventListener && matchMedia('(prefers-color-scheme: dark)').addEventListener('change', drawAll);
    maybeJoinFromURL();
  }
  window.hyStop = function () { A.pause(); };

  fetch('/hamayuki/peaks.json?v=3').then(function (r) { if (!r.ok) throw 0; return r.json(); })
    .then(function (j) { PEAKS = j; build(); })
    .catch(function () { /* keep native players */ });
})();
