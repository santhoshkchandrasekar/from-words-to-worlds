/* OurGlass public: the GPU state and the recorded-to-live handoff (deploy/GPU-STATE-CONTRACT.md).
   Runs only in the public build (gpu_build.py sets window.__ogPublic before this file). It must load before the page's
   own scripts, because it wraps window.fetch: every model call the page makes goes through here.

   - /health never reaches the GPU (the page polls it every 5 s): it answers ok here, so the engine always pours.
   - Until the GPU is live, a model call that has a recording (deploy/recorded/index.json, captured from the real
     server) is answered from the recording, paced as it was painted. A call with no recording waits for the GPU
     (the visitor's own sentence), or, when the GPU is resting or offline, fails with a plain line the page shows.
   - /recollect while not live fails at once, so the page plays its own recorded Ours run (its existing fallback).
   - A recorded pour only replays: an /edit, /futures or /wordless with no recording of its own is refused with a
     line that says the GPU is booting up, or that it is up but cannot be used for this pour (start a fresh pour).
   - The GPU wakes on the first human sign (never on load), sleeps after 120 s on the server; here 'live' turns back
     to 'cold' after 100 s without a model call, and the next sign wakes it again. */
(function () {
  'use strict';
  if (!window.__ogPublic) return;
  const realFetch = window.fetch.bind(window);
  const MODEL = new Set(['/paint', '/edit', '/futures', '/fate', '/wordless', '/recollect', '/score']);
  const NEEDS_BASE = new Set(['/edit', '/futures', '/fate', '/wordless']);
  const WARM_TIMEOUT = 90000, IDLE_COLD = 80000, WAIT_LIVE = 95000;
  const LIGHT = { cold: 'recorded run', booting: 'GPU is booting up', live: 'live GPU', resting: 'recorded runs only today', offline: 'recorded runs' };

  const S = { offAt: 0, state: 'cold', subs: new Set(), lastCall: 0, warmP: null, fails: 0, lastPaint: null, lastPaintRecorded: false, rec: null, credits: null };
  function set(next) {
    if (S.state === next) return;
    const prev = S.state; S.state = next;
    if (document.body) document.body.dataset.ogGpu = next;
    S.subs.forEach(fn => { try { fn(next, prev); } catch (e) { console.error(e); } });
    window.dispatchEvent(new CustomEvent('og:gpu', { detail: { state: next, prev } }));
    paintLight();
    if (prev === 'booting' && next === 'live') glow();
    if (next !== 'live') unglow();
    if (noteOn && S.lastPaintRecorded) note(recLine());
  }
  // the visitor's credits this hour, as the gate reports them with every answer (left/limit/seconds to refill)
  function credit(res) {
    const h = res && res.headers && res.headers.get('X-OurGlass-Credits'); if (!h) return;
    const p = h.split('/').map(Number); if (p.length < 3 || p.some(isNaN)) return;
    S.credits = { left: p[0], limit: p[1], used: p[1] - p[0], resetAt: Date.now() + p[2] * 1000 };
    S.subs.forEach(fn => { try { fn(S.state, S.state); } catch (e) { console.error(e); } });
    window.dispatchEvent(new CustomEvent('og:credits', { detail: S.credits }));
    paintLight();
  }
  const refillAt = () => S.credits ? new Date(S.credits.resetAt).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) : '';
  // the hour turned: the gate's count starts again, so the page's copy does too
  setInterval(() => { if (S.credits && Date.now() > S.credits.resetAt) { S.credits = { left: S.credits.limit, limit: S.credits.limit, used: 0, resetAt: Date.now() + 3600000 }; paintLight(); window.dispatchEvent(new CustomEvent('og:credits', { detail: S.credits })); } }, 15000);
  // resting lasts the session; offline is tried again on a sign a minute later (the GPU may only have been slow)
  const sticky = () => S.state === 'resting' || (S.state === 'offline' && Date.now() - S.offAt < 60000);

  function wake() {
    if (S.state === 'live' || sticky()) return S.warmP || Promise.resolve(S.state);
    if (S.warmP) return S.warmP;
    set('booting');
    S.warmP = (async () => {
      for (let attempt = 0; attempt < 2; attempt++) {
        const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), WARM_TIMEOUT);
        try {
          const r = await realFetch('/warm', { cache: 'no-store', signal: ctl.signal });
          clearTimeout(t);
          credit(r);
          // only the gate's own answer means resting; the web server's speed limit is just a retry
          if (r.status === 429) { let j = {}; try { j = await r.clone().json(); } catch (e) { /* not JSON */ } if (j.resting && j.scope !== 'you') { set('resting'); return S.state; } await new Promise(z => setTimeout(z, 4000)); continue; }
          if (r.ok) { S.lastCall = Date.now(); set('live'); return S.state; }
        } catch (e) { clearTimeout(t); }
      }
      S.offAt = Date.now(); set('offline'); return S.state;
    })().finally(() => { S.warmP = null; });
    return S.warmP;
  }
  // live -> cold after a quiet spell: the server is about to sleep, and the next sign wakes it again
  setInterval(() => { if (S.state === 'live' && Date.now() - S.lastCall > IDLE_COLD) set('cold'); }, 5000);
  const sign = () => { if (S.state === 'cold' || (S.state === 'offline' && !sticky())) wake(); };
  // human signs only: the page focuses the prompt box by itself, so focus is not one (a person's click or Tab is)
  ['pointermove', 'pointerdown', 'wheel', 'touchstart', 'keydown'].forEach(t => window.addEventListener(t, sign, { passive: true, capture: true }));

  /* A recorded run only replays what we recorded. An action that needs the GPU (a comment, futures we did not record)
     cannot continue it: the server does not hold that painting. The visitor is told so, in the GPU's own state. */
  const REC_LINE = {
    live: 'The GPU is up, but it can\u2019t be used for this pour. Start a fresh pour.',
    booting: 'The GPU is booting up. Explore this recorded run while you wait. When the screen\u2019s edge glows, start a fresh pour.',
    resting: 'This is a recorded run, and the GPU is resting today. The recorded prompts still pour.',
    offline: 'This is a recorded run, and the GPU is not answering right now. The recorded prompts still pour.',
  };
  const recLine = () => REC_LINE[S.state === 'cold' ? 'booting' : S.state] || REC_LINE.booting;
  // '' when the action can go ahead; the line to show when it cannot (the phone asks before it turns the glass)
  async function blocked(path, body) {
    if (!S.lastPaintRecorded || !NEEDS_BASE.has(path) || path === '/fate') return '';
    const ix = await recIndex();
    if (ix[keyOf(path, body || {})]) return '';
    if (S.state === 'cold') wake();
    return recLine();
  }
  let noteT = 0, noteOn = false;
  function note(msg) {
    if (window.__phone) return;                       // the phone says it in its narrator line
    let n = document.getElementById('ogNote');
    if (!n) { n = document.createElement('div'); n.id = 'ogNote'; n.setAttribute('role', 'status'); document.body.appendChild(n); }
    n.textContent = msg; n.classList.add('on'); noteOn = true;
    clearTimeout(noteT); noteT = setTimeout(() => { n.classList.remove('on'); noteOn = false; }, 6500);
  }

  window.__ogGpu = {
    get state() { return S.state; },
    get credits() { return S.credits; },                 // null until the GPU has answered once
    cost: { pour: 1, comment: 1, futures: 3 },
    on(fn) { S.subs.add(fn); return () => S.subs.delete(fn); },
    wake,
    blocked,
  };

  /* ---------------- recordings ---------------- */
  function recIndex() {
    if (!S.rec) S.rec = realFetch('/og-rec/index.json', { cache: 'force-cache' }).then(r => r.ok ? r.json() : {}).catch(() => ({}));
    return S.rec;
  }
  recIndex();
  const keyOf = (path, b) => [path, String(b.prompt || '').trim(), b.seed | 0, path === '/paint' ? (b.plain === false ? 'steady' : 'plain') : '', b.ink || '', b.at != null ? b.at : ''].join('|');
  // a recording is {lines: [[ms, "json line"], ...]}; played back at its own pace so the fall looks as it did live
  function replay(rec, signal) {
    const enc = new TextEncoder();
    const body = new ReadableStream({
      async start(ctl) {
        let last = 0;
        for (const [ms, line] of rec.lines) {
          if (signal && signal.aborted) { ctl.error(new DOMException('aborted', 'AbortError')); return; }
          const wait = rec.lines.length === 1 ? 0 : Math.max(0, Math.min(ms - last, 2500)); last = ms;   // a one-line answer (the judge's trace) has no pace to keep
          if (wait) await new Promise(r => setTimeout(r, wait));
          ctl.enqueue(enc.encode(line + '\n'));
        }
        ctl.close();
      },
    });
    return new Response(body, { status: 200, headers: { 'Content-Type': rec.type || 'application/x-ndjson', 'X-OurGlass': 'recorded' } });
  }
  const fail = (code, msg, extra) => new Response(JSON.stringify(Object.assign({ error: msg }, extra || {})), { status: code, headers: { 'Content-Type': 'application/json' } });
  const pathOf = u => { try { return new URL(typeof u === 'string' ? u : u.url, location.href).pathname; } catch (e) { return ''; } };
  // aborts that come before the GPU is up are the page's 45 s timer, not the visitor leaving: they are dropped until the call starts
  async function waitLive() {
    const deadline = Date.now() + WAIT_LIVE;
    while (S.state !== 'live') {
      if (sticky()) return false;
      if (Date.now() > deadline) return false;
      await (S.warmP || wake());
      if (S.state !== 'live') await new Promise(r => setTimeout(r, 500));
    }
    return true;
  }

  window.fetch = async function (input, init) {
    const path = pathOf(input), method = ((init && init.method) || (input && input.method) || 'GET').toUpperCase();
    // always ok: the engine pours only when /health is ok, and every model call below decides for itself between
    // the GPU, a recording, a wait for the GPU, or a plain failure (resting, offline)
    if (path === '/health') return new Response(JSON.stringify({ ok: true, public: true, gpu: S.state }), { status: 200, headers: { 'Content-Type': 'application/json' } });
    if (!MODEL.has(path) || method !== 'POST') return realFetch(input, init);
    let body = {};
    try { body = JSON.parse((init && init.body) || '{}'); } catch (e) { /* the server answers it */ }

    let waited = false;
    // A recording is used whenever we have one, whether the GPU is up or not: the starters are free and instant, and
    // the visitor's credits go to their own sentences.
    {
      const ix = await recIndex(), r = ix[keyOf(path, body)];
      if (r) {
        try {
          const rec = await realFetch('/og-rec/' + r, { cache: 'force-cache' }).then(x => x.json());
          if (path === '/paint') { S.lastPaint = body; S.lastPaintRecorded = true; paintLight(); }
          if (S.state === 'cold') wake();
          return replay(rec, init && init.signal);
        } catch (e) { /* fall through to the GPU */ }
      }
    }
    // The judge's trace of a recorded run with no recorded trace: the page does without it. Waking the GPU and repainting
    // the run there would spend the visitor's credit on a side panel of a free run.
    if (path === '/fate' && S.lastPaintRecorded) return fail(503, 'recorded run');
    // Any other action on a recorded run that needs the GPU: say why it cannot happen, and what to do instead.
    if (NEEDS_BASE.has(path) && S.lastPaintRecorded) { if (S.state === 'cold') wake(); const m = recLine(); note(m); return fail(503, m, { recordedRun: true }); }
    // An Ours pour has the page's own 30 s patience. If the GPU may have gone back to sleep, do not spend that on a
    // cold start: play the page's recorded Ours run now and wake the GPU for the next one.
    if (path === '/recollect' && S.state === 'live' && Date.now() - S.lastCall > 60000) { set('cold'); wake(); return fail(503, 'recorded run'); }
    if (S.state !== 'live') {
      waited = true;
      if (path === '/recollect') { if (S.state === 'cold') wake(); return fail(503, 'recorded run'); }   // the page plays its recorded Ours run
      if (sticky()) return fail(503, S.state === 'resting' ? 'The GPU is resting today. The prompts in the list are recorded runs you can still pour.'
        : 'The GPU is not answering right now. The prompts in the list are recorded runs you can still pour.');
      if (path === '/score') { if (!(await waitLive())) return fail(503, 'not live'); }
      else {
        waitingLine(true);
        const ok = await waitLive();
        waitingLine(false);
        if (!ok) return fail(503, 'The GPU did not wake in time. Try a prompt from the list; those are recorded runs.');
      }
    }
    const i2 = Object.assign({}, init);
    // after a wait for the GPU, the page's own timers (started when it asked) would cut a healthy stream: drop them
    if (waited || (init && init.signal && init.signal.aborted)) delete i2.signal;
    S.lastCall = Date.now();
    const res = await realFetch(input, i2);
    S.lastCall = Date.now();
    credit(res);
    if (res.status === 429) {
      try {
        const j = await res.clone().json();
        // the visitor's own hour is used up: the GPU is still live for others, and theirs refills on the hour
        if (j.resting && j.scope === 'you') return fail(429, 'You have used this hour\u2019s ' + (S.credits ? S.credits.limit : 8) + ' credits. They refill at ' + refillAt() + '. The prompts in the list are recorded runs and stay free.', { resting: true, scope: 'you' });
        if (j.resting) set('resting');
      } catch (e) { /* not ours */ }
    }
    if (path === '/paint' && res.ok) { S.lastPaint = body; S.lastPaintRecorded = false; paintLight(); }
    return res;
  };

  /* ---------------- the light at the top right, the waiting line and the border glow ---------------- */
  function paintLight() {
    document.querySelectorAll('.g-live').forEach(l => {
      l.classList.toggle('og-boot', S.state === 'booting');
      l.classList.toggle('og-rec', S.state !== 'live' && S.state !== 'booting');
      l.classList.toggle('off', S.state !== 'live' && S.state !== 'booting');
      const t = l.querySelector('.g-liveT');
      // the picture in front is a recording: say so whatever the GPU is doing
      const txt = window.__ogPips && S.state !== 'cold' ? LIGHT[S.state]
        : S.lastPaintRecorded && S.state === 'booting' ? 'recorded run · GPU booting up'
        : S.lastPaintRecorded && S.state === 'live' ? 'recorded run · live GPU ready'
        : S.state === 'live' && S.credits && !window.__ogPips ? 'live GPU · ' + S.credits.left + ' of ' + S.credits.limit + ' credits' : LIGHT[S.state];
      if (t && t.textContent !== txt) t.textContent = txt;
      roomForLight();
      l.title = S.state === 'live' ? 'Stable Diffusion 1.5 is painting live on our GPU.' + (S.credits ? ' You have ' + S.credits.left + ' of ' + S.credits.limit + ' credits left this hour (used ' + S.credits.used + '). A pour or a comment costs 1, six futures cost 3. They refill at ' + refillAt() + '. Recorded runs are free.' : '')
        : S.state === 'booting' ? 'A GPU in the cloud is starting (up to a minute). The screen border glows when it is ready.'
        : 'This is a real run we recorded from the same model. Click the prompt box to wake the live GPU.';
    });
  }
  // the light grows to the left as its words get longer; the About button sits just left of it, so it steps aside
  let roomT = 0, roomT2 = 0, roomAgain = false;
  const roomForLight2 = () => { roomAgain = true; roomForLight(); roomAgain = false; };
  function roomForLight() {
    cancelAnimationFrame(roomT);
    roomT = requestAnimationFrame(() => {
      const ab = document.getElementById('gAbout'), l = document.querySelector('.g-live'); if (!ab || !l) return;
      // measured against where About would sit unmoved (its own slide is animated, so its box may be mid-way)
      const now = parseFloat(getComputedStyle(ab).translate) || 0, lr = l.getBoundingClientRect();
      const over = ab.getBoundingClientRect().right - now + 12 - lr.left;
      ab.style.translate = over > 0 && lr.width ? (-Math.ceil(over)) + 'px 0' : '';
    });
    if (!roomAgain) { clearTimeout(roomT2); roomT2 = setTimeout(roomForLight2, 450); }      // the light's own size change is animated too
  }
  window.addEventListener('resize', roomForLight, { passive: true });
  // the page writes its own words into the light every 5 s; this keeps ours
  function keepLight() {
    const mo = new MutationObserver(() => { mo.disconnect(); paintLight(); watch(); });
    const watch = () => document.querySelectorAll('.g-liveT').forEach(t => mo.observe(t, { childList: true, characterData: true, subtree: true }));
    watch();
  }
  function waitingLine(on) {
    let w = document.getElementById('ogWait');
    if (!w) { w = document.createElement('div'); w.id = 'ogWait'; w.setAttribute('role', 'status'); document.body.appendChild(w); }
    w.textContent = on ? 'Your sentence pours as soon as the GPU is up.' : '';
    w.classList.toggle('on', !!on);
  }
  let glowT = 0;
  function glow() {
    const g = document.getElementById('ogGlow'); if (!g) return;
    clearTimeout(glowT); g.className = 'rise';
    glowT = setTimeout(() => { if (S.state === 'live') g.className = 'settle'; }, 3000);
  }
  function unglow() { const g = document.getElementById('ogGlow'); if (g) { clearTimeout(glowT); g.className = ''; } }

  function ready() {
    document.body.dataset.ogGpu = S.state;
    if (!document.getElementById('ogGlow')) { const g = document.createElement('div'); g.id = 'ogGlow'; g.setAttribute('aria-hidden', 'true'); document.body.appendChild(g); }
    paintLight(); keepLight();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready); else ready();
})();
