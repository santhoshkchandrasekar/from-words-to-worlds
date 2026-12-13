// OurGlass landing intro, the logo opening, phone edition (made by phone_build.py from the desktop intro.js; do not edit by hand).
// A film of the logo itself (drawn from the logo's own geometry, 60 frames a second): the O over G mark draws itself in the
// middle, steps left, the name writes in, the l kicks the u from its right, the u flies up and left, drops into the O,
// knocks the glass, turns on its side and slips through the neck into the water under the G's bar, where it dissolves
// as ink (a fluid simulation). The camera closes in on the ink and the noise comes up slowly over it; a first visit then
// wipes the noise away, a return visit watches it clear. Any key, click, wheel or touch skips it; a typed letter lands in
// the prompt box. It never takes a click (pointer-events none), plays once per load, and is off with ?intro=0, with reduced
// motion, with a hash in the address, and under automation (navigator.webdriver) unless ?intro=1. If the film cannot play,
// the intro leaves without a trace. window.__intro.at(t) shows one moment (for stills and clips), .state(), .skip().
(function () {
  var Q = new URLSearchParams(location.search), FORCE = Q.get('intro') === '1';
  var ov = document.getElementById('gIntro');
  if (!ov) return;
  var $ = function (id) { return document.getElementById(id); };
  var blobUrl = '';
  function data() { ['iVd', 'iVl'].forEach(function (id) { var e = $(id); if (e) e.parentNode.removeChild(e); }); }
  function kill() { if (ov && ov.parentNode) ov.parentNode.removeChild(ov); if (blobUrl) { URL.revokeObjectURL(blobUrl); blobUrl = ''; } }
  var off = Q.get('intro') === '0' || (!FORCE && (navigator.webdriver || location.hash.length > 1 ||
    (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches)));
  var ST = { on: !off, t: 0, phase: off ? 'off' : 'wait', done: off, skipped: false, frames: 0, worst: 0, long: [], held: 0, seeking: false };
  window.__intro = { state: function () { return JSON.parse(JSON.stringify(ST)); }, skip: function () {}, at: function () { return false; } };
  if (off) { data(); kill(); return; }
  // idle work waits for the intro: anything the page asks to run "when idle" while the intro is on (the Build-lore story's
  // preload, a 7 MB page in an iframe, asks 3.5 s after the landing is ready) is held and let go 0.8 s after the intro ends
  var RIC = window.requestIdleCallback, CIC = window.cancelIdleCallback, HELD = [], hid = 0;
  if (RIC) {
    window.requestIdleCallback = function (cb, o) { if (ST.done) return RIC.call(window, cb, o); hid -= 1; HELD.push({ id: hid, cb: cb, o: o }); ST.held += 1; return hid; };
    window.cancelIdleCallback = function (id) { if (id < 0) { HELD = HELD.filter(function (h) { return h.id !== id; }); return; } return CIC.call(window, id); };
  }
  function letIdleGo() {
    if (!RIC) return;
    window.requestIdleCallback = RIC; window.cancelIdleCallback = CIC;
    var q = HELD; HELD = [];
    setTimeout(function () { q.forEach(function (h) { RIC.call(window, h.cb, h.o); }); }, 800);
  }
  var light = false;
  try { light = localStorage.getItem('og.light') === '1'; } catch (e) { /* private mode */ }
  light = light || Q.get('light') === '1';
  if (light) ov.classList.add('lt');
  var vid = $('iVid'), zm = $('iZm'), nz = $('iNz'), bg = $('iBg'), cv = $('iCv'), skipEl = $('iSkip');
  // the brush: a first visit ends on the noise, and the visitor wipes it away; a return visit lets it clear by itself
  var seen = false; try { seen = localStorage.getItem('ogIntroSeen') === '1'; } catch (e) { /* private mode */ }
  var BRUSH = !!(cv && cv.getContext) && (Q.get('brush') === '1' || (Q.get('brush') !== '0' && !seen));
  var G = null, nzImg = null, BR = null, idleT = 0, revealed = false;
  ST.brush = BRUSH; ST.strokes = 0; ST.cover = 0;
  // a return visit (seen before, nothing forced in the address) gets the short opening: the mark, the name, then the page
  var SHORT = seen && Q.get('brush') === null; ST.short = SHORT;
  function cl(x, a, b) { return Math.max(a, Math.min(b, x)); }
  function u(t, a, b) { return cl((t - a) / (b - a), 0, 1); }
  function ss(x) { return x * x * (3 - 2 * x); }
  // the film is 7.1 s (1920 x 1080). The name is complete at RET (a return visit stops there); the u meets the water at 3.75 s; the camera is deep in the ink by Z0, the noise comes
  // up over it from N0 to N1 while the picture keeps closing in a little (to Z1), and without the brush it clears by END
  var DUR = 7.1, Z0 = 6.2, Z1 = 7.0, N0 = 6.7, N1 = 6.98, END = 8.4, RET = 1.62, PL = [0,0,720,1560], FW = 720, FH = 1560;
  var VW = 0, VH = 0, AN = [], canAnim = !!(zm.animate && document.timeline);
  function frames(fn, a, b, n) { var k = [], i, t; for (i = 0; i <= n; i++) { t = a + (b - a) * i / n; k.push(fn(t, t / END)); } return k; }
  function fit() {
    var at = AN.length ? AN[0].currentTime : null, run = AN.length && AN[0].playState === 'running';
    AN.forEach(function (a) { a.cancel(); }); AN = [];
    VW = innerWidth; VH = innerHeight;
    var s = Math.max(VW / FW, VH / FH), ox = (VW - FW * s) / 2, oy = (VH - FH * s) / 2;
    var px = ox + PL[0] * s, py = oy + PL[1] * s, pw = PL[2] * s, ph = PL[3] * s, cx = px + pw / 2, cy = py + ph / 2;
    var zf = 1.06 * Math.max(VW / pw, VH / ph);
    // no plate in this film: the noise is a square that covers the screen, about its middle, and the last push is 5%
    pw = ph = FH * s; cx = VW / 2; cy = VH / 2; zf = 1.05;
    // the noise is ONE canvas, laid out at the size it ends at (it covers the screen) and scaled down onto the plate by the
    // same clock as the push: a texture the compositor moves, never rastered again, and the same one the visitor wipes
    var w = pw * zf, h = ph * zf, Lx = VW / 2 - w / 2, Ly = VH / 2 - h / 2;
    cv.style.width = w.toFixed(1) + 'px'; cv.style.height = h.toFixed(1) + 'px'; cv.style.left = Lx.toFixed(2) + 'px'; cv.style.top = Ly.toFixed(2) + 'px';
    zm.style.transformOrigin = cx.toFixed(2) + 'px ' + cy.toFixed(2) + 'px';
    G = { pw: pw, ph: ph, zf: zf, w: w, h: h, Lx: Lx, Ly: Ly };
    if (ST.phase === 'brush') { reveal('resize'); return; }
    if (nzImg && nzImg.naturalWidth) paint();
    if (!canAnim) return;
    function cam(t, o) {
      var z = u(t, Z0, Z1), e = z < .5 ? 4 * z * z * z : 1 - Math.pow(-2 * z + 2, 3) / 2;      // slow away, fast through, soft landing
      var Z = Math.exp(Math.log(zf) * e), k = (Z - 1) / (zf - 1);
      if (!BRUSH) Z *= 1 + .05 * ss(u(t, Z1, END));                                                       // the noise keeps coming a little as it clears
      return { offset: o, transform: 'translate(' + ((VW / 2 - cx) * k).toFixed(2) + 'px,' + ((VH / 2 - cy) * k).toFixed(2) + 'px) scale(' + Z.toFixed(4) + ')' };
    }
    function cvm(t, o) {                                                                                  // the canvas on the plate, through the same push
      var z = u(t, Z0, Z1), e = z < .5 ? 4 * z * z * z : 1 - Math.pow(-2 * z + 2, 3) / 2;
      var Z = Math.exp(Math.log(zf) * e), k = (Z - 1) / (zf - 1), S = Z / zf;
      return { offset: o, transform: 'translate(' + (cx - Lx + S * (Lx - VW / 2) + (VW / 2 - cx) * k).toFixed(2) + 'px,' + (cy - Ly + S * (Ly - VH / 2) + (VH / 2 - cy) * k).toFixed(2) + 'px) scale(' + S.toFixed(6) + ')' };
    }
    var kc = [cvm(0, 0)].concat(frames(cvm, Z0, Z1, 42), [{ offset: 1, transform: 'translate(0px,0px) scale(1)' }]);
    var O = { duration: END * 1000, fill: 'both', easing: 'linear' };
    var kz = [{ offset: 0, transform: 'translate(0px,0px) scale(1)' }].concat(frames(cam, Z0, Z1, 42), frames(cam, Z1, END, 12).slice(1));
    var kn = [{ offset: 0, opacity: .002 }].concat(frames(function (t, o) { return { offset: o, opacity: Math.max(ss(u(t, N0, N1)), .002) }; }, N0, N1, 8),
      frames(function (t, o) { var e = u(t, Z1 + .08, END); return { offset: o, opacity: BRUSH ? 1 : 1 - e * e * e * (e * (6 * e - 15) + 10) }; }, Z1 + .08, END, 24));
    var gone = [{ offset: 0, opacity: 1 }, { offset: Z1 / END, opacity: 1, easing: 'steps(1, jump-start)' }, { offset: (Z1 + .02) / END, opacity: 0 }, { offset: 1, opacity: 0 }];
    // the film never reaches opacity 1: a fully opaque video is handed to the system's video overlay on Windows, and that
    // overlay is torn down and recommitted frame by frame once the film ends under the push (50 to 100 ms presents on the laptop)
    var kv = [{ offset: 0, opacity: .002 }, { offset: .16 / END, opacity: .999 }, { offset: Z1 / END, opacity: .999, easing: 'steps(1, jump-start)' }].concat(gone.slice(2));
    AN = [zm.animate(kz, O), cv.animate(kn, O), cv.animate(kc, O), vid.animate(kv, O), bg.animate(gone, O)];
    AN.forEach(function (a) { a.pause(); a.currentTime = at || 0; });
    if (run) AN.forEach(function (a) { a.play(); });
  }
  var raf = 0, last = 0, manual = false, started = false;
  function finish(skipped, why) {
    if (ST.done) return;
    ST.why = why || (skipped ? 'skip' : 'end'); ST.done = true; ST.skipped = !!skipped; ST.phase = skipped ? 'skipped' : 'end';
    cancelAnimationFrame(raf); unhook(); letIdleGo();
    try { vid.pause(); } catch (e) { /* not started */ }
    if (skipped) { ov.classList.add('out'); setTimeout(kill, 420); } else kill();
  }
  function now() { return AN.length && AN[0].currentTime != null ? AN[0].currentTime / 1000 : 0; }
  function tick(n) {
    if (ST.done || manual) return;
    var dt = last ? (n - last) / 1000 : 0; last = n;
    var t = now(); ST.t = +t.toFixed(3);
    if (dt > ST.worst) ST.worst = +dt.toFixed(4);
    if (dt > .04 && ST.long.length < 40) ST.long.push([+t.toFixed(2), Math.round(dt * 1000), Math.round(n)]);     // [intro t, frame ms, page ms]
    ST.frames += 1;
    ST.phase = t < Z0 ? 'fall' : t < Z1 ? 'in' : t < END ? 'clear' : 'end';
    if (SHORT && t >= RET) { finish(true, 'short'); return; }
    if (BRUSH && t >= Z1 + .03) { enterBrush(); return; }
    if (t >= END - .001) { finish(false); return; }
    raf = requestAnimationFrame(tick);
  }
  function start() {
    if (started || ST.done || !ov.parentNode) return;
    if (!canAnim || vid.readyState < 3) { finish(false, 'nofilm'); return; }
    started = true;
    if (innerWidth !== VW || innerHeight !== VH) fit();
    if (BRUSH && !BR) { BRUSH = ST.brush = false; fit(); }
    ov.classList.add('go');
    var go = function () {
      if (ST.done || manual) return;
      // the push and the clearing run on the same clock the film started on
      AN.forEach(function (a) { a.currentTime = vid.currentTime * 1000; a.play(); });
      ST.phase = 'fall'; raf = requestAnimationFrame(tick);
    };
    vid.addEventListener('playing', go, { once: true });
    var p = vid.play();
    if (p && p.catch) p.catch(function () { finish(false, 'noplay'); });
  }
  // the noise as a picture the visitor can wipe: the same picture in the same place as the layer the push ends on
  function paint() {
    if (!G || !nzImg || !nzImg.naturalWidth) return false;
    // at most about 4 million pixels: the noise picture is no sharper than that, and the texture stays light
    var k = Math.min(window.devicePixelRatio || 1, 1.5, Math.sqrt(4e6 / (G.w * G.h))), c = cv.getContext('2d');
    cv.width = Math.round(G.w * k); cv.height = Math.round(G.h * k);
    c.setTransform(cv.width / G.w, 0, 0, cv.height / G.h, 0, 0); c.globalCompositeOperation = 'source-over'; c.imageSmoothingQuality = 'high';
    c.drawImage(nzImg, 0, 0, G.w, G.h);
    var coarse = window.matchMedia && matchMedia('(pointer: coarse)').matches, r = Math.max(46, (coarse ? .15 : .095) * Math.min(VW, VH));
    var b = document.createElement('canvas'); b.width = b.height = Math.ceil(2 * r * k);
    var g = b.getContext('2d'), gr = g.createRadialGradient(r * k, r * k, 0, r * k, r * k, r * k);
    gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(.5, 'rgba(0,0,0,.9)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(0, 0, b.width, b.height);
    BR = { c: c, r: r, sp: b, last: null, grid: new Uint8Array(144), hit: 0 };
    return true;
  }
  function stamp(x, y) {
    var B = BR; B.c.globalCompositeOperation = 'destination-out'; B.c.drawImage(B.sp, x - G.Lx - B.r, y - G.Ly - B.r, 2 * B.r, 2 * B.r);
    var i = cl(Math.floor(y / VH * 16), 0, 15) * 9 + cl(Math.floor(x / VW * 9), 0, 8);
    if (!B.grid[i]) { B.grid[i] = 1; B.hit += 1; ST.cover = +(B.hit / 144).toFixed(3); }
  }
  function stroke(x, y) {
    var B = BR, l = B.last, d, n, i;
    if (!l) stamp(x, y); else { d = Math.hypot(x - l.x, y - l.y); n = Math.max(1, Math.ceil(d / (B.r * .28))); for (i = 1; i <= n; i++) stamp(l.x + (x - l.x) * i / n, l.y + (y - l.y) * i / n); }
    B.last = { x: x, y: y };
    if (!ST.strokes) ov.classList.add('hh');          // the hint goes at the first stroke
    ST.strokes += 1;
    if (manual) return;
    clearTimeout(idleT);
    if (ST.cover >= .24) reveal('brushed'); else idleT = setTimeout(function () { reveal('idle'); }, 2600);
  }
  function onBr(e) {
    if (ST.done || revealed || !BR) return;
    if (e.type === 'pointerleave' || e.type === 'pointercancel') { BR.last = null; return; }
    if (e.cancelable) e.preventDefault();
    if (e.type === 'pointerdown') BR.last = null;
    var evs = e.type === 'pointermove' && e.getCoalescedEvents ? e.getCoalescedEvents() : null;
    if (evs && evs.length) evs.forEach(function (q) { stroke(q.clientX, q.clientY); }); else stroke(e.clientX, e.clientY);
  }
  function reveal(why) {
    if (revealed || ST.done) return; revealed = true; clearTimeout(idleT); ST.phase = 'clear';
    ov.classList.add('fin'); setTimeout(function () { finish(false, why); }, 780);
  }
  function enterBrush() {
    if (ST.done || ST.phase === 'brush') return;
    cancelAnimationFrame(raf);
    if (!BR) { finish(false, 'nobrush'); return; }
    ST.phase = 'brush';
    try { localStorage.setItem('ogIntroSeen', '1'); } catch (e) { /* private mode */ }
    try { vid.pause(); } catch (e) { /* ended */ }
    ov.classList.add('br');                            // the canvas is already where it ends: only the film's layers go
    AN.forEach(function (a) { a.cancel(); }); AN = [];
    if (skipEl) skipEl.textContent = '';
    EVS.forEach(function (p) { if (p[0] !== 'wheel') removeEventListener(p[0], p[1], true); });
    ['pointerdown', 'pointermove', 'pointerleave', 'pointercancel'].forEach(function (t) { cv.addEventListener(t, onBr, { passive: false }); });
    if (!manual) idleT = setTimeout(function () { reveal('idle'); }, 5000);
  }
  // skipping: a printable key goes into the prompt box (and nothing else hears it), Enter only focuses the box
  function onKey(e) {
    if (ST.done) return;
    if (!(e.metaKey || e.ctrlKey || e.altKey)) {
      var k = e.key, box = document.getElementById('gIn');
      if (box && (k.length === 1 || k === 'Enter')) {
        e.preventDefault(); e.stopImmediatePropagation();
        box.focus();
        if (k.length === 1) {
          var a = box.selectionStart || 0, b = box.selectionEnd || 0;
          if (box.value.length - (b - a) < (box.maxLength > 0 ? box.maxLength : 1e9)) box.setRangeText(k, a, b, 'end');
          box.dispatchEvent(new Event('input', { bubbles: true }));
        }
      } else if (k === 'Escape') { e.preventDefault(); e.stopImmediatePropagation(); }
    }
    finish(true, 'key');
  }
  function onAny(e) { finish(true, e.type); }
  function onVis() { if (document.hidden) finish(true, 'hidden'); }
  var EVS = [['pointerdown', onAny], ['wheel', onAny], ['touchstart', onAny]];
  function unhook() {
    removeEventListener('keydown', onKey, true);
    EVS.forEach(function (p) { removeEventListener(p[0], p[1], true); });
    document.removeEventListener('visibilitychange', onVis); removeEventListener('resize', fit); clearTimeout(idleT);
  }
  // the film for this room: a file beside the page (H.264 where it plays, else VP9)
  data();
  var filmReady = new Promise(function (res) {
    var room = light ? 'l' : 'd', base = ov.getAttribute('data-src') || '/phone/intro/';
    var mp4 = vid.canPlayType && vid.canPlayType('video/mp4; codecs="avc1.640028"'), webm = vid.canPlayType && vid.canPlayType('video/webm; codecs="vp9"');
    if (!mp4 && !webm) { res(false); return; }
    vid.addEventListener('canplaythrough', function () { res(true); }, { once: true });
    vid.addEventListener('error', function () { res(false); }, { once: true });
    var name = 'pour-' + room + (mp4 ? '.mp4' : '.webm'); ov.setAttribute('data-film', name);
    // the whole film (about 1 MB) is fetched first and played from memory: it never stalls mid-pour, and a slow line just
    // means no intro (the forced start finds no film and leaves)
    fetch(base + name).then(function (r) { if (!r.ok) throw 0; return r.blob(); }).then(function (b) {
      if (ST.done) return; blobUrl = URL.createObjectURL(b); vid.src = blobUrl; vid.load();
    }).catch(function () { res(false); });
  });
  fit();          // sizes the layers now, while the page loads under the room's colour, so they raster before anything moves
  addEventListener('keydown', onKey, true);
  EVS.forEach(function (p) { addEventListener(p[0], p[1], { capture: true, passive: true }); });
  document.addEventListener('visibilitychange', onVis); addEventListener('resize', fit);
  window.__intro.skip = function () { finish(true, 'api'); };
  window.__intro.enter = function () { if (BRUSH && !BR) paint(); enterBrush(); return ST.phase === 'brush'; };          // for stills: the brush step by hand
  window.__intro.brushAt = function (x, y) { if (ST.phase !== 'brush') return false; stroke(x, y); return true; };
  window.__intro.at = function (T) {
    if (ST.done || !AN.length) return false;
    manual = true; started = true; cancelAnimationFrame(raf); ov.classList.add('go');
    try { vid.pause(); } catch (e) { /* not playing */ }
    AN.forEach(function (a) { a.pause(); a.currentTime = T * 1000; });
    ST.t = T; ST.phase = T < Z0 ? 'fall' : T < Z1 ? 'in' : T < END ? 'clear' : 'end';
    var vt = cl(T, 0, DUR - .004);
    if (Math.abs(vid.currentTime - vt) > .001) { ST.seeking = true; vid.addEventListener('seeked', function () { ST.seeking = false; }, { once: true }); vid.currentTime = vt; }
    return true;
  };
  // it starts once the page is parsed, the film can play through and the noise is decoded; the room colour covers the wait
  function ready() {
    // then the page's own start-up is let through: the glass warms its shaders one program a frame after load (the first
    // draw of each compiles it on the graphics card, 80 to 200 ms on the laptop), and says so with window.__glWarm (a hook
    // intro_build.py adds). The intro waits for that and three steady frames after it, 3 s at most
    var go = function (ok) {
      if (ok === false) { finish(false, 'nofilm'); return; }
      var t0 = performance.now(), prev = 0, calm = 0;
      requestAnimationFrame(function wait(n) {
        if (ST.done || started) return;
        calm = prev && n - prev < 30 ? calm + 1 : 0; prev = n;
        var warm = (window.__glWarm === true || !('__glWarm' in window)) && document.readyState === 'complete';
        if ((warm && calm >= 3) || n - t0 > 3000) { ST.waited = Math.round(n - t0); start(); } else requestAnimationFrame(wait);
      });
    };
    var m = /url\("?(.*?)"?\)$/.exec(getComputedStyle(nz).backgroundImage || ''), im = new Image(), dec = null;
    if (m) { nzImg = im; im.src = m[1]; dec = im.decode ? Promise.race([im.decode().catch(function () {}), new Promise(function (r) { setTimeout(r, 1200); })]) : null; }
    Promise.all([filmReady, dec]).then(function (r) { if (!ST.done) paint(); go(r[0]); }, function () { go(false); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready); else ready();
  // never stands in front of a parsed page: 4 s after DOMContentLoaded it starts or goes, whatever the waits above say
  document.addEventListener('DOMContentLoaded', function () { setTimeout(function () { if (!started && !ST.done) start(); }, 4000); });
})();
