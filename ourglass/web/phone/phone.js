/* OurGlass, phone edition. The same model server and the same routes as the desktop page (/paint, /edit, /futures, /fate,
   /recollect), read as JSON lines; gpu.js (loaded before this file) decides between the live GPU and a recording.
   Laid out as an app: the picture and the timeline stay on screen, and Narrator, Evaluation, Futures and The Eye are
   windows switched from the bar at the bottom. Comment is the bar's middle button. The side menu holds every action. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id), N = 30, body = document.body;
  const el = (tag, cls, text, into) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (into) into.appendChild(e); return e; };
  const G = { seed: 0, pick: null, runs: [], sel: 0, k: 0, base: null, busy: false, gen: 0, follow: true, oursOn: true, rot: 0, hinted: false, rec: null, tab: 'Narr', ltab: 'Write' };
  const gpu = () => (window.__ogGpu ? window.__ogGpu.state : 'live');
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

  /* noise left on SD 1.5's schedule (scaled linear betas, 30 DDIM steps): the desktop page's rule */
  const ABAR = (() => { const a = []; let p = 1; for (let i = 0; i < 1000; i++) { const b = Math.pow(Math.sqrt(0.00085) + (Math.sqrt(0.012) - Math.sqrt(0.00085)) * i / 999, 2); p *= 1 - b; a.push(p); } return a; })();
  const noiseLeft = k => k <= 0 ? 1 : k >= N ? 1 - ABAR[0] : 1 - ABAR[(N - 1 - k) * 33 + 1];

  /* ---- the sentences we tested, each in the water it was tested in ---- */
  // the first two lose one thing and get it back in the recorded six futures at step 8 (bird 4 of 6, frisbee 4 of 6)
  const STARTERS = [['a bird and a clock in a garden', 5], ['a dog and a frisbee in a park', 3], ['a photo of a candle on a wooden table', 1],
    ['rear view mirror reflection showing a dog in the back seat', 3], ['a red fox asleep in the snow', 0]];
  const OURS = [['smartwatch', /\bsmart ?watch\b/i], ['candle', /\bcandle\b/i], ['keyboard', /\bkeyboard\b/i], ['table fan', /\btable ?fan\b/i]];
  const oursOf = t => { const o = OURS.find(x => x[1].test(t)); return o ? o[0] : null; };

  /* ---- rooms ---- */
  const setLight = on => { body.classList.toggle('g-light', on); $('pRoomS').textContent = on ? 'On' : 'Off'; $('pRoom').setAttribute('aria-pressed', on ? 'true' : 'false'); try { localStorage.setItem('og.light', on ? '1' : '0'); } catch (e) { /* private mode */ } };
  try { if (localStorage.getItem('og.light') === '1') setLight(true); } catch (e) { /* private mode */ }
  $('pRoom').addEventListener('click', () => setLight(!body.classList.contains('g-light')));

  /* ---- tap notes: what a hover note is on the desktop ---- */
  let noteT = 0;
  document.addEventListener('click', e => {
    const t = e.target.closest('[data-note]'), n = $('pNote');
    if (!t || t.id === 'pStir') { n.hidden = true; return; }
    n.textContent = t.dataset.note; n.hidden = false; clearTimeout(noteT); noteT = setTimeout(() => { n.hidden = true; }, 5000);
  });

  /* ---- windows ---- */
  const TABS = ['Narr', 'Eval', 'Six', 'Eye'], LTABS = ['Write', 'Lore', 'About'];
  function tab(t) { G.tab = t; TABS.forEach(n => { $('v' + n).hidden = n !== t; $('tb' + n).classList.toggle('on', n === t); }); setTimeout(() => { try { ringUi(); } catch (e) { /* before the page is built */ } }, 0); }
  function ltab(t) { G.ltab = t; LTABS.forEach(n => { $('s' + n).hidden = n !== t; $('tl' + n).classList.toggle('on', n === t); }); if (t === 'Lore') loreData(); }
  TABS.forEach(n => $('tb' + n).addEventListener('click', () => tab(n)));
  LTABS.forEach(n => $('tl' + n).addEventListener('click', () => { if (n === 'Write' && G.base) goPage(true); else ltab(n); }));

  /* ---- the side menu ---- */
  const menu = on => { $('pDrawer').hidden = !on; };
  $('pMenu').addEventListener('click', () => menu(true));
  $('pMenuX').addEventListener('click', () => menu(false));
  $('pDrawer').addEventListener('click', e => { if (e.target === $('pDrawer') || (e.target.closest('.p-mi') && !e.target.closest('.p-sw, .p-inkrow'))) menu(false); });

  /* ---- Build-lore: the film ---- */
  function lore(on) { $('pLoreS').hidden = !on; const v = $('pLoreV'); if (on) { const p = v.play(); if (p && p.catch) p.catch(() => { /* the visitor presses play */ }); } else v.pause(); }
  $('pLore').addEventListener('click', () => lore(true));
  // Build-lore and About are sections: the menu opens them without ending the picture, and the bar's first tab leads back
  $('pmLore').addEventListener('click', () => { goPage(false); ltab('Lore'); });
  $('pmAbout').addEventListener('click', () => { goPage(false); ltab('About'); });
  const ROLE = { help: 'Helps', not: 'Doesn\u2019t help', mixed: 'It\u2019s complicated', me: 'Me' };
  let loreP = null, sbAll = false, sbRe = null;
  const CGROUP = [['me', 'The painter'], ['help', 'Helps him'], ['not', 'Tried, no help'], ['mixed', 'It is complicated']];
  function sbGo(i, smooth) { const r = $('pSb'), c = r.children[i]; if (c) r.scrollTo({ left: c.offsetLeft - r.offsetLeft - (r.clientWidth - c.clientWidth) / 2, behavior: smooth ? 'smooth' : 'auto' }); }
  function loreData() {
    if (loreP) return loreP;
    loreP = fetch('/phone/lore.json').then(r => r.json()).then(d => {
      const ac = $('pActs');
      d.acts.forEach((a, ai) => { const c = el('button', 'p-actc', null, ac); c.type = 'button'; el('b', '', a.n, c); el('h3', '', a.title, c); el('small', '', a.told, c);
        c.addEventListener('click', () => { seg('Story'); requestAnimationFrame(() => sbGo(d.scenes.findIndex(s => s.a === ai))); }); });
      // Story: the desktop storyboard's own 25 cards, one swipe each; a tap turns a card to its plain words
      const chips = $('pSbActs'), row = $('pSb');
      d.acts.forEach((a, ai) => { const b = el('button', '', null, chips); b.type = 'button'; el('b', '', a.n, b); el('span', '', a.title, b); b.addEventListener('click', () => sbGo(d.scenes.findIndex(s => s.a === ai), true)); });
      d.scenes.forEach((s, i) => { const c = el('button', 'p-sbc', null, row); c.type = 'button'; c.setAttribute('aria-label', 'Scene ' + (i + 1) + ': ' + s.name + '. ' + s.line);
        const f = el('span', 'p-sbf', null, c), im = el('img', '', null, f); im.src = '/phone/sb/' + String(i + 1).padStart(2, '0') + '.jpg'; im.alt = ''; im.loading = i < 2 ? 'eager' : 'lazy'; im.width = 755; im.height = 845;
        const k = el('span', 'p-sbk', null, c); el('b', '', String(i + 1).padStart(2, '0') + '  ' + s.name, k); el('em', '', 'In plain words', k); el('span', '', s.plain, k);
        c.addEventListener('click', () => c.classList.toggle('flip')); });
      const sbUpd = () => { const mid = row.scrollLeft + row.clientWidth / 2; let i = 0; [...row.children].forEach((c, j) => { if (c.offsetLeft - row.offsetLeft <= mid) i = j; });
        const s = d.scenes[i], a = d.acts[s.a]; $('pSbT').textContent = 'Act ' + a.n + ' · ' + a.title; $('pSbBy').textContent = 'told by ' + a.told;
        $('pSbN').textContent = (i + 1) + ' of ' + d.scenes.length; [...chips.children].forEach((b, j) => b.classList.toggle('on', j === s.a)); };
      row.addEventListener('scroll', sbUpd, { passive: true }); sbUpd(); sbRe = sbUpd;
      $('pSbAll').addEventListener('click', () => { sbAll = !sbAll; $('pSbAll').setAttribute('aria-pressed', String(sbAll)); [...row.children].forEach(c => c.classList.toggle('flip', sbAll)); });
      // Cast: the desktop's 16 characters in its four groups
      const cs = $('pCast'); const order = []; CGROUP.forEach(g => d.cast.forEach((x, i) => { if (x.role === g[0]) order.push(i); }));
      order.forEach(i => { const x = d.cast[i], c = el('article', 'p-cc r-' + x.role, null, cs);
        const top = el('div', 'p-ccT', null, c); el('b', '', CGROUP.find(g => g[0] === x.role)[1], top); el('span', '', String(i + 1).padStart(2, '0') + ' / ' + d.cast.length, top);
        el('h3', '', x.name, c); const rl = el('p', 'p-ccR', null, c); el('i', '', 'Is really', rl); rl.appendChild(document.createTextNode(' ' + x.really));
        el('p', 'p-ccLn', x.line, c);
        if (x.fact) { const f = el('div', 'p-ccFa', null, c); el('b', 'p-ccF', x.fact[0], f); el('span', 'p-ccFl', x.fact[1], f); }
        const see = el('div', 'p-ccS', null, c); el('i', '', 'See it in the story', see);
        x.scenes.forEach(n => { const b = el('button', '', null, see); b.type = 'button'; el('b', '', String(n).padStart(2, '0'), b); b.appendChild(document.createTextNode(d.scenes[n - 1].name)); b.addEventListener('click', () => { seg('Story'); requestAnimationFrame(() => sbGo(n - 1)); }); }); });
      const upd = () => { $('pCastN').textContent = (Math.round(cs.scrollLeft / Math.max(1, cs.clientWidth)) + 1) + ' of ' + d.cast.length + ' · swipe'; };
      cs.addEventListener('scroll', upd, { passive: true }); upd();
    }).catch(() => { loreP = null; });
    return loreP;
  }
  const SEG = ['Film', 'Story', 'Cast'];
  function seg(g) { SEG.forEach(n => { $('g' + n).hidden = n !== g; $('sg' + n).classList.toggle('on', n === g); }); $('sLore').classList.toggle('p-deep', g !== 'Film'); $('sLore').scrollTop = 0; loreData().then(() => { if (sbRe && g === 'Story') sbRe(); }); }
  SEG.forEach(n => $('sg' + n).addEventListener('click', () => seg(n)));
  $('pLoreX').addEventListener('click', () => lore(false));
  $('pLoreS').addEventListener('click', e => { if (e.target === $('pLoreS')) lore(false); });

  /* ---- the narrator: a station and a line, as on the desktop's dial ---- */
  const STN = ['Pour', 'Read', 'Look back', 'Comment', 'Futures'];
  function say(t, wait, stn) {
    // *word* in a line is the narrator's stress: the thing that was lost, the step that matters
    const m = $('gMsg'); m.textContent = ''; (t || '').split('*').forEach((part, i) => { if (part) el(i % 2 ? 'em' : 'span', '', part, m); });
    m.classList.toggle('wait', !!(t && wait));
    if (stn) { const i = STN.indexOf(stn), d = $('pDial'); $('pStatK').textContent = stn; d.style.setProperty('--r', (-i * 72) + 'deg'); [...d.children].forEach((c, j) => c.classList.toggle('on', j === i)); }
    next();
  }
  // one suggested next move under the line, so a first-time visitor always has somewhere to go
  function next() {
    const box = $('pNext'); box.textContent = '';
    const b = G.base, r = b && cur(); if (!b || G.busy || !r || !b.done) return;
    const add = (t, fn) => { const x = el('button', 'p-act', t, box); x.type = 'button'; x.addEventListener('click', fn); };
    if (b.rc) { add('See what THE EYE says', () => tab('Eye')); return; }
    if (b.meta && b.meta.flagged) return;
    if (r.kind === 'future') { add('Back to the first pour', () => select(0)); return; }
    if (G.k === N) add('Rewind to step 8', () => setK(8, true));       // the same step the Comment button offers from the end
    else add('Roll six futures from here', () => futures(G.k));
  }
  const say1 = t => { $('pMsg1').textContent = t || ''; };
  const pourLine = k => k < 4 ? 'Ink in water spreads until it’s noise. That’s diffusion.' : k < 9 ? 'A diffusion model learned to run it backwards.'
    : k < 15 ? 'Each step pulls out a little noise, guided by your words.' : k < 23 ? 'The layout is settling.' : 'Only details change from here.';

  /* ---- home ---- */
  const INKS = [['plain', 'Plain'], ['sumi', 'Sumi black'], ['sepia', 'Sepia'], ['indigo', 'Indigo woodblock'], ['watercolour', 'Wet watercolour']];
  const inkName = () => (INKS.find(i => i[0] === G.ink) || INKS[0])[1];
  function seedUi() { $('pSeedT').textContent = 'seed ' + G.seed + (G.steady ? ' \u00b7 Steady' : '') + (G.ink !== 'plain' ? ' \u00b7 ' + inkName() : ''); }
  function miscUi() {
    $('pSteady').setAttribute('aria-pressed', G.steady ? 'true' : 'false');
    $('pSteadyS').textContent = G.steady ? 'Cheat code on. Our report was measured without it' : 'Our cheat code';
    [...$('pInks').children].forEach(b => b.setAttribute('aria-pressed', b.dataset.ink === G.ink ? 'true' : 'false'));
    $('pInkS').textContent = G.busy || (G.base && !G.base.done) ? 'Applies to the next sentence' : 'Adds a style phrase to your sentence';
    seedUi();
  }
  G.steady = false; G.ink = 'plain';
  INKS.forEach(i => { const b = document.createElement('button'); b.type = 'button'; b.className = 'p-inkc'; b.dataset.ink = i[0]; b.textContent = i[1]; b.addEventListener('click', () => { G.ink = i[0]; buzz(8); miscUi(); if (G.ink !== 'plain') miscCard('ink'); else miscHide(); }); $('pInks').appendChild(b); });
  $('pSteady').addEventListener('click', () => { G.steady = !G.steady; buzz(8); miscUi(); if (G.steady) miscCard('steady'); else miscHide(); });
  window.__ogMisc = () => ({ steady: G.steady, ink: G.ink, last: G.lastPaint || null });
  /* once a setting is switched on: what it does, and the next move */
  const INKSAY = { sumi: 'black sumi ink on paper', sepia: 'a sepia ink drawing', indigo: 'an indigo woodblock print', watercolour: 'a wet watercolour' };
  function miscCard(what) {
    const c = $('pMiscC'), again = !!(G.base && G.base.done && !G.base.rc && !$('pGlass').hidden), L = $('pMiscL'); L.textContent = '';
    if (what === 'steady') {
      $('pMiscT').textContent = 'Cheat code on';
      $('pMiscP').textContent = 'Steady gives your next pour three helpers the plain model does not get:';
      ['A fixed list of things to avoid', 'Extra pull toward each thing you name, when you name two or more', 'Up to three repaints if something is still missing'].forEach(t => { const li = document.createElement('li'); li.textContent = t; L.appendChild(li); });
      const li = document.createElement('li'); li.className = 'p-miscN'; li.textContent = 'Our report was measured without it. It also takes longer.'; L.appendChild(li);
      $('pMiscOff').textContent = 'Turn Steady off';
    } else {
      $('pMiscT').textContent = inkName() + ' ink is on';
      $('pMiscP').textContent = 'Your next sentence is painted as ' + (INKSAY[G.ink] || 'that style') + '. The style words are added to what you type. Not the setting our report measured.';
      $('pMiscOff').textContent = 'Back to plain ink';
    }
    $('pMiscGo').textContent = again ? 'Pour this sentence again' : 'Write a sentence';
    c.dataset.what = what; c.dataset.again = again ? '1' : ''; c.hidden = false; menu(false);
  }
  const miscHide = () => { $('pMiscC').hidden = true; };
  $('pMiscX').addEventListener('click', miscHide);
  $('pMiscOff').addEventListener('click', () => { if ($('pMiscC').dataset.what === 'steady') G.steady = false; else G.ink = 'plain'; miscUi(); miscHide(); });
  $('pMiscGo').addEventListener('click', () => {
    const again = $('pMiscC').dataset.again; miscHide();
    if (again && G.base && !G.busy) { $('gIn').value = G.base.text; G.seed = seedOf(G.base); G.pick = null; seedUi(); pour(); }
    else { if (!$('pGlass').hidden) reset(); ltab('Write'); setTimeout(() => $('gIn').focus(), 60); }
  });
  $('pStir').addEventListener('click', () => { G.seed = 1 + Math.floor(Math.random() * 99999); G.pick = null; seedUi(); const b = $('pStir'); b.classList.remove('spin'); void b.offsetWidth; b.classList.add('spin'); say1('New noise: seed ' + G.seed + '.'); });
  function oursUi() { const o = oursOf($('gIn').value); $('pOurs').hidden = !o; $('pOurs').classList.toggle('on', !!o && G.oursOn); $('pOurs').textContent = G.oursOn ? 'OURS' : 'PLAIN'; }
  $('pOurs').addEventListener('click', () => { G.oursOn = !G.oursOn; oursUi(); say1(G.oursOn ? 'Ours: poured with our add-on, read by THE EYE.' : 'Plain: the model without our add-on.'); });
  $('gIn').addEventListener('input', () => { G.pick = null; seedUi(); oursUi(); });
  $('gIn').addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); pour(); } });
  $('gBox').addEventListener('submit', e => { e.preventDefault(); pour(); });
  /* ---- the prompt box's dropdown: suggestions and OURS (same objects, photo counts and prompts as the desktop page) ---- */
  const OBJ = [['smartwatch', 66], ['candle', 66], ['table fan', 67], ['keyboard', 67]];
  const OSAY = { keyboard: 'computer keyboard' }, OTPL = ['', ' on a wooden table', ' in a living room', ' outdoors'];
  const OREC = { 'smartwatch|0': 1, 'smartwatch|1': 3, 'smartwatch|2': 5, 'candle|1': 1, 'table fan|2': 3, 'keyboard|1': 0 };
  const oP = (o, t) => { const seed = OREC[o + '|' + t]; return ['a photo of a ' + (OSAY[o] || o) + OTPL[t], seed == null ? null : seed, true]; };
  let dropObj = -1;
  function dropFill() {
    const L = $('pDropL'), q = $('gIn').value.trim().toLowerCase(); L.textContent = '';
    [...$('pObs').children].forEach((b, i) => b.setAttribute('aria-pressed', String(i === dropObj)));
    let rows, lab;
    if (dropObj >= 0) { rows = OTPL.map((t, i) => oP(OBJ[dropObj][0], i)); lab = 'Prompts with our ' + OBJ[dropObj][0]; }
    else { rows = STARTERS.map(s => [s[0], s[1], !!oursOf(s[0])]).concat([oP('smartwatch', 1), oP('table fan', 2), oP('keyboard', 1)]);
      const hit = q ? rows.filter(r => r[0].toLowerCase().includes(q) && r[0].toLowerCase() !== q) : rows; rows = hit.length ? hit : rows; lab = 'Try one of these'; }
    el('div', 'p-dropLab', lab, L);
    rows.forEach(r => { const b = el('button', 'p-opt', null, L); b.type = 'button'; el('span', '', r[0], b);
      if (r[2]) el('small', 'ours', 'OURS', b); el('small', '', r[1] != null ? 'recorded' : 'live', b);
      b.addEventListener('click', () => { $('gIn').value = r[0]; if (r[1] != null) { G.pick = [r[0], r[1]]; G.seed = r[1]; } else G.pick = null; if (r[2]) G.oursOn = true; seedUi(); oursUi(); typing(false); $('gIn').blur();
        say1(r[2] ? 'Ours: poured with our add-on, read by THE EYE. Tap Enter.' : 'Tap Enter to pour it.'); }); });
    dropFit();
  }
  function dropFit() { const L = $('pDropL'), vv = window.visualViewport, h = (vv ? vv.height + vv.offsetTop : innerHeight) - L.getBoundingClientRect().top - 14; L.style.maxHeight = Math.max(96, Math.round(h)) + 'px'; }
  function typing(on) { if (on && G.busy) return; const was = body.classList.contains('p-typing'); body.classList.toggle('p-typing', on); $('pDrop').hidden = !on; if (on) { if (!was) dropObj = -1; dropFill(); } }
  OBJ.forEach((o, i) => { const b = el('button', 'p-ob', null, $('pObs')); b.type = 'button'; b.setAttribute('aria-pressed', 'false'); el('b', '', o[0], b); el('small', '', o[1] + ' photos', b);
    b.addEventListener('click', () => { dropObj = dropObj === i ? -1 : i; dropFill(); }); });
  $('gIn').addEventListener('focus', () => typing(true));
  $('gIn').addEventListener('input', () => { if (body.classList.contains('p-typing')) dropFill(); });
  $('pDrop').addEventListener('pointerdown', e => { if (!e.target.closest('input, textarea')) e.preventDefault(); });   // keeps the keyboard up while choosing
  document.addEventListener('pointerdown', e => { if (body.classList.contains('p-typing') && !e.target.closest('#gBox, #pDrop')) { typing(false); $('gIn').blur(); } }, true);
  if (window.visualViewport) window.visualViewport.addEventListener('resize', () => { if (body.classList.contains('p-typing')) dropFit(); });
  function starters() {
    // built once and relabelled in place: the GPU state changes on the visitor's first touch, and a list rebuilt
    // under that touch would lose the tap
    const box = $('pStarters'), st = gpu(), live = st === 'live';
    if (!box.children.length) { const g = el('button', 'p-st p-play', null, box); g.type = 'button'; const gi = el('img', '', null, g); gi.src = '/phone/game/k8_5.jpg';   /* a future with the bird back, so the tile does not repeat the first starter */ gi.alt = ''; gi.width = gi.height = 360; const gs = el('span', '', null, g); const gb = el('b', '', 'Find the bird', gs); gs.appendChild(document.createTextNode('1 minute game')); g.addEventListener('click', () => pgOpen()); g.hidden = true;
      // the game shows only with real recorded futures; a stand-in data set is for layout work on this machine
      fetch('/phone/game/game.json').then(r => r.json()).then(d => { gb.textContent = 'Find the ' + d.lost; g.hidden = !!d.standin && !/^(localhost|127\.0\.0\.1)$/.test(location.hostname); box.scrollLeft = 0; requestAnimationFrame(() => { box.scrollLeft = 0; }); }).catch(() => {}); }
    if (box.children.length < 2) STARTERS.forEach(s => {
      const b = el('button', 'p-st', null, box); b.type = 'button'; const im = el('img', '', null, b); im.src = '/phone/st/' + STARTERS.indexOf(s) + '.jpg?v=3'; im.alt = ''; im.width = im.height = 360; el('span', '', s[0], b);
      b.addEventListener('click', () => { $('gIn').value = s[0]; G.pick = s; G.seed = s[1]; seedUi(); oursUi(); G.asRec = true; pour(); });
    });
    const txt = { cold: 'The GPU is asleep. Your first touch starts waking it.', booting: 'GPU is booting up. Try these meanwhile. The border glows when it’s ready.',
      resting: 'The GPU is resting today. These are real recorded runs.', offline: 'The GPU isn’t answering. These are real recorded runs.' }[st];
    const row = $('pGpuRow'); row.hidden = !txt; row.textContent = txt || ''; row.classList.toggle('boot', st === 'booting');
  }
  if (window.__ogGpu) window.__ogGpu.on(starters);
  // the visitor's credits this hour, from the gate (gpu.js): shown in the side menu and on the buttons that spend them
  function credits() {
    const c = window.__ogGpu && window.__ogGpu.credits; $('pCred').hidden = !c; if (!c) return;
    const pp = $('pPips'); pp.hidden = false; if (pp.children.length !== c.limit) { pp.textContent = ''; for (let i = 0; i < c.limit; i++) el('i', '', null, pp); }
    [...pp.children].forEach((x, i) => x.classList.toggle('on', i < c.left)); pp.setAttribute('aria-label', c.left + ' of ' + c.limit + ' credits left');
    $('pCredL').textContent = c.left; $('pCredT').textContent = 'of ' + c.limit + ' left · ' + c.used + ' used';
    $('pCredB').style.width = (c.left / c.limit * 100) + '%';
    $('pCredS').textContent = 'Refills at ' + new Date(c.resetAt).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) + '.';
    if (G.base) cta();
  }
  window.addEventListener('og:credits', credits);
  starters(); seedUi();

  /* ---- reading a JSON-lines stream ---- */
  async function stream(url, payload, onEv, signal) {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), signal });
    if (!r.ok) { let m = 'The model answered ' + r.status + '.'; try { m = (await r.json()).error || m; } catch (e) { /* not JSON */ } const err = new Error(m); err.status = r.status; throw err; }
    const rd = r.body.getReader(), dec = new TextDecoder(); let buf = '';
    for (;;) {
      const { value, done } = await rd.read(); if (done) break;
      buf += dec.decode(value, { stream: true }); let i;
      while ((i = buf.indexOf('\n')) >= 0) { const line = buf.slice(0, i).trim(); buf = buf.slice(i + 1); if (line) onEv(JSON.parse(line)); }
    }
    if (buf.trim()) onEv(JSON.parse(buf));
    return r.headers.get('X-OurGlass') === 'recorded';
  }
  // a recorded Ours run (the page's own files), played at the pace it was painted
  async function playOurs(object, prompt, onEv, gen) {
    if (!G.rec) G.rec = fetch('/recollect/recorded/index.json').then(r => r.json());
    const ix = await G.rec, runs = (ix.runs || []).filter(r => r.object === object);
    const run = runs.find(r => r.prompt === prompt) || runs[0]; if (!run) throw new Error('No recorded run of that object.');
    const text = await (await fetch('/recollect/recorded/' + encodeURIComponent(run.file))).text();
    for (const line of text.split('\n')) { if (!line.trim()) continue; if (gen !== G.gen) return; const ev = JSON.parse(line); onEv(ev); await new Promise(r => setTimeout(r, ev.type === 'frame' ? 130 : 600)); }
  }

  /* ---- runs ---- */
  const stateOf = v => v.state || (v.found ? 'found' : 'missing');
  /* Recorded runs where a person looked and disagrees with the judge. The verdict and the count stay as the judge gave them;
     the narrator and the Evaluation window say where it slipped. Only for runs checked by eye (Dec 11). ring = [cx, cy, r] of the picture. */
  const JNOTE = { 'rear view mirror reflection showing a dog in the back seat|3': {
    seat: { tag: 'Judge is wrong', ring: [0.70, 0.70, 0.27], why: 'The seat fills the front of the picture. OWL-ViT scored it 0.08 and needs 0.30, so it counts as missed. We report the judge as it ran.' },
    reflection: { tag: 'Judge’s limit', why: 'A reflection has no edges for a detector to box. The dog in the mirror is found.' } } };
  const jnote = r => (r && r.kind === 'pour' && r.done && !r.rc && r.meta && r.meta.plain !== false && JNOTE[r.text + '|' + seedOf(r)]) || null;
  function ringUi() { const r = cur(), jn = r && G.k === N ? jnote(r) : null, w = jn && Object.keys(jn).find(k => jn[k].ring), e = $('pRing');
    if (!w || G.tab !== 'Eval') { e.hidden = true; return; } const g = jn[w].ring; e.hidden = false; e.style.left = (g[0] - g[2]) * 100 + '%'; e.style.top = (g[1] - g[2]) * 100 + '%'; e.style.width = g[2] * 200 + '%'; }
  let RECIX = {}; fetch('/og-rec/index.json', { cache: 'force-cache' }).then(r => r.ok ? r.json() : {}).then(d => { RECIX = d || {}; }).catch(() => {});   // which rolls replay free
  const things = r => ((r.meta && r.meta.watched) || r.watched || []).filter(v => !v.scene);
  const seedOf = b => (b.meta && b.meta.seedUsed != null ? b.meta.seedUsed : b.seed);
  const cur = () => G.runs[G.sel] || G.base;
  const frameOf = (r, k) => { if (!r) return null; if (r.kind === 'future') return r.img; if (r.frames[k]) return r.frames[k]; return r.kind === 'comment' && k < r.at ? G.base.frames[k] : null; };
  const lastOf = r => { let k = -1; for (let i = 0; i <= N; i++) if (frameOf(r, i)) k = i; return k; };
  const commitOf = () => (G.base && G.base.meta && G.base.meta.commitStep) || 0;
  const AT_FUT = [0, 4, 8, 12], snap = k => AT_FUT.reduce((a, c) => Math.abs(c - k) < Math.abs(a - k) ? c : a, 8);

  function flip() { G.rot += 180; $('pHg').style.transform = 'rotate(' + G.rot + 'deg)'; }
  function hourglass(k, running) {
    const f = Math.max(0, Math.min(1, k / N));
    $('hgSandTop').setAttribute('y', 5 + 21 * f); $('hgSandTop').setAttribute('height', 21 * (1 - f));
    $('hgSandBot').setAttribute('y', 51 - 21 * f); $('hgSandBot').setAttribute('height', 21 * f);
    $('pHg').classList.toggle('run', !!running);
  }

  function handLine(k, r) {
    if (k === N) return doneLine(r);
    if (k === 0) return 'Pure noise. Every picture starts here.';
    if (k === commitOf()) return '*Step ' + k + '.* The layout is set here. What’s missing now usually stays missing.';
    return '*Step ' + k + ',* ' + Math.round(noiseLeft(k) * 100) + '% noise left. Comment to pour new words from here.';
  }
  function setK(k, byHand) { setTimeout(ringUi, 0);
    const r = cur(); if (!r) return;
    k = Math.max(0, Math.min(N, Math.round(k)));
    if (byHand) {
      G.follow = false; if (!G.hinted) { G.hinted = true; $('pHint').classList.remove('on'); }
      if ((G.k === N) !== (k === N) && r.done) flip();                    // leaving the finished picture, or coming back to it
    }
    G.k = k; const shown = r.kind === 'future' ? N : k;
    if (+$('pK').value !== shown) $('pK').value = shown; $('pK').style.setProperty('--p', (shown / N * 100) + '%');
    const src = frameOf(r, shown); if (src && $('pPic').getAttribute('src') !== src) $('pPic').src = src;
    $('pStep').firstChild.textContent = shown; $('pNoise').textContent = Math.round(noiseLeft(shown) * 100) + '% noise';
    hourglass(shown, G.busy && G.follow);
    if (byHand && r.done && r.kind !== 'future') say(handLine(k, r), false, k === N ? 'Read' : 'Look back');
    cta();
  }
  function doneLine(r) {
    const th = things(r), miss = th.filter(v => stateOf(v) === 'missing').map(v => v.word);
    if (r.rc) return r.rc.eye && r.rc.eye.classifier ? 'Done. THE EYE reads it as ' + r.rc.eye.classifier.name + '.' : 'Done.';
    if (!th.length) return 'Done. Drag the picture sideways to rewind.';
    const jn = jnote(r), jw = jn && miss.find(w => jn[w] && jn[w].ring);
    if (jw) return 'The judge says the *' + jw + '* is missing. Look at the picture: it is right there. This time the *judge* is wrong. Open Evaluation to see why.';
    return miss.length ? 'The *' + miss.join('* and the *') + '*' + (miss.length > 1 ? ' are' : ' is') + ' missing. Rewind and try a rescue.' : 'Done. The judge finds everything you named.';
  }
  const canEdit = () => { const b = G.base, r = cur(); return !!(b && b.done && !b.rc && !(b.meta && b.meta.flagged) && r && !G.busy); };
  function cta() {
    const r = cur(), ok = canEdit() && r.kind !== 'future', at = G.k < N ? G.k : 8, fut = snap(G.k < N ? G.k : 8);
    $('gBCmt').disabled = !ok; $('pCmtK').textContent = ok ? 'step ' + at : '';
    const six = G.runs.some(x => x.kind === 'future');
    $('pRoll').disabled = !canEdit();
    $('pRoll').textContent = (six ? 'Roll again from step ' : 'Roll six from step ') + fut + (G.base && RECIX['/futures|' + ((G.base.meta && G.base.meta.prompt) || G.base.text) + '|' + (seedOf(G.base) | 0) + '|||' + fut] ? ' · recorded, free' : G.base && G.base.recorded ? ' · needs a fresh pour' : window.__ogGpu && window.__ogGpu.credits ? ' · 3 credits' : '');
    next();
  }

  function renderSaid(r) {
    const s = $('gSaid'); s.textContent = '';
    const m = r.meta, miss = new Set(things(r).filter(v => stateOf(v) === 'missing').map(v => v.index));
    if (!m || !m.words) { s.textContent = r.text; return; }
    m.words.forEach((w, i) => { if (i) s.append(' '); if (w.text === 'sks') return; const e = el(r.done && miss.has(i) ? 's' : w.noun ? 'u' : 'span', '', w.text, s); if (w.noun) e.dataset.note = r.done ? (miss.has(i) ? 'The judge does not find this in the picture.' : 'The judge looks for this in the picture.') : 'The judge will look for this.'; });
  }
  function renderLanes() {
    const box = $('gTabs'); box.textContent = '';
    let c = 0; const six = G.runs.filter(r => r.kind === 'future');
    G.runs.forEach((r, i) => {
      if (r.kind === 'future' && r !== six[0]) return;
      const b = el('button', 'p-lane' + ((r.kind === 'future' ? cur().kind === 'future' : G.sel === i) ? ' on' : ''), r.kind === 'pour' ? (r.rc ? 'Ours' : 'First pour') : r.kind === 'comment' ? 'Comment ' + (++c) : 'Six futures', box);
      b.type = 'button'; b.setAttribute('role', 'tab'); if (r.kind !== 'pour') el('small', '', 'step ' + r.at, b);
      b.addEventListener('click', () => { if (r.kind === 'future') { tab('Six'); select(G.runs.indexOf(six.find(x => x.img) || six[0])); } else select(i); });
    });
    const mk = $('pMarks'); mk.textContent = ''; const cs = commitOf();
    if (cs) el('i', 'c', null, mk).style.left = (cs / N * 100) + '%';
    new Set(G.runs.filter(r => r.kind !== 'pour').map(r => r.at)).forEach(at => { el('i', 'b', null, mk).style.left = (at / N * 100) + '%'; });
  }
  function renderJudge() {
    const r = cur(), th = things(r), rows = $('pRows'), sc = $('pScore'), bd = $('tbEval').querySelector('em'); rows.textContent = ''; sc.textContent = ''; bd.textContent = ''; bd.className = '';
    if (r.rc) { sc.textContent = 'THE EYE judges an Ours pour. See its window.'; return; }
    if (!r.done && r.kind !== 'future') { sc.textContent = 'The judge reads the picture when it’s done.'; return; }
    if (!th.length) { sc.textContent = 'No named things to look for in this sentence.'; return; }
    const n = th.filter(v => stateOf(v) === 'found').length;
    el('b', '', n + '/' + th.length, sc); sc.append('named things found'); bd.textContent = n + '/' + th.length; if (n < th.length) bd.className = 'no';
    const jn0 = jnote(r); if (jn0) th.sort((x, y) => (jn0[y.word] && jn0[y.word].ring ? 1 : 0) - (jn0[x.word] && jn0[x.word].ring ? 1 : 0));   // the wrong call first
    th.forEach(v => { const row = el('div', 'p-row', null, rows), sp = el('span', '', v.word, row);
      el('small', '', (v.frcnn != null ? 'R-CNN ' + (+v.frcnn).toFixed(2) + ' · ' : '') + 'OWL-ViT ' + (+v.owl || 0).toFixed(2), sp);
      const st = stateOf(v); el('i', 'p-stamp ' + st, st === 'found' ? 'Found' : st === 'unsure' ? 'Unsure' : 'Missed', row);
      const jn = jnote(r), q = jn && jn[v.word]; if (q) { row.classList.add('p-rowq'); el('em', 'p-jtag', q.tag, sp); el('p', 'p-jwhy', q.why, rows); } });
    ringUi();
    rows.dataset.note = 'The judge is two object detectors, Faster R-CNN and OWL-ViT. They check that each thing you named is in the picture.';
  }
  function renderFate() {
    const f = G.base && G.base.fate, box = $('pFate'); box.textContent = '';
    if (!f || !f.rows || cur().kind !== 'pour') return;
    f.rows.forEach(row => { const r = el('div', 'p-fr', null, box); el('span', '', row.word, r); const d = el('div', '', null, r); row.found.forEach(y => el('i', y ? 'y' : '', null, d)); });
  }
  function renderEye() {
    const r = cur(), rc = G.base && G.base.rc, box = $('vEye'), bd = $('tbEye').querySelector('em'); box.textContent = ''; bd.textContent = ''; bd.className = '';
    const link = t => { const a = el('p', '', null, box), l = el('a', '', t, a); l.href = 'https://the-eye-detector.duckdns.org/'; l.rel = 'noopener'; };
    if (!rc) {
      el('h3', '', 'THE EYE reads our four objects.', box); el('p', 'p-objs', 'smartwatch, candle, keyboard, table fan', box);
      el('p', '', 'Name one in a new sentence to see it judge.', box); link('Try it on your own photo →'); return;
    }
    if (!G.base.done) { el('h3', '', 'THE EYE reads the picture when it’s done.', box); return; }
    const c = rc.eye && rc.eye.classifier, yes = !!(c && c.isObject), cc = rc.control && rc.control.eye && rc.control.eye.classifier;
    bd.textContent = yes ? '✓' : '×'; bd.className = yes ? 'yes' : 'no';
    el('div', 'p-lab', 'Our Project 1 detector' + (rc.recorded ? ' · recorded run' : ''), box);
    el('h3', '', yes ? 'It recognises our ' + rc.object + '.' : 'It doesn’t see our ' + rc.object + '.', box).style.marginTop = '6px';
    const cmp = el('div', 'p-cmp', null, box);
    const one = (src, head, line) => { const f = el('figure', '', null, cmp); const im = el('img', '', null, f); im.src = src; im.alt = head; const fc = el('figcaption', '', null, f); el('b', '', head, fc); fc.append(line); };
    one(frameOf(G.base, N), 'Our add-on', c ? c.name + ' ' + Math.round(c.score * 100) + '%' : 'no reading');
    if (rc.control && rc.control.img) one(rc.control.img, 'Plain model', cc ? cc.name + ' ' + Math.round(cc.score * 100) + '%' : 'no reading');
    el('p', '', 'Taught from our own photos. THE EYE never saw a generated one.', box); link('Try THE EYE on your photo →');
  }
  function renderSix() {
    const six = G.runs.filter(r => r.kind === 'future'), faces = $('pFaces'), die = $('pDie'), bd = $('tbSix').querySelector('em'); faces.textContent = ''; bd.textContent = ''; bd.className = '';
    const lost = G.base ? things(G.base).filter(v => stateOf(v) === 'missing').map(v => v.word) : [], got = six.filter(r => r.img);
    let back = 0;
    (six.length ? six : Array.from({ length: 6 }, () => null)).forEach((r, i) => {
      const hit = r && r.img && lost.length ? lost.every(w => (r.watched || []).some(v => v.word === w && stateOf(v) === 'found')) : false; if (hit) back++;
      const f = el('button', 'p-face' + (r && r.img ? ' got' : '') + (hit ? ' back' : '') + (r && cur() === r ? ' sel' : ''), null, faces); f.type = 'button'; f.setAttribute('aria-label', 'Future ' + (i + 1));
      const im = el('img', '', null, f); im.alt = ''; if (r && r.img) im.src = r.img; const d = el('b', '', null, f); d.dataset.n = i + 1; for (let j = 0; j < 7; j++) el('i', '', null, d);
      if (r && r.img && lost.length) el('em', '', null, f);
      f.addEventListener('click', () => { if (r && r.img) select(G.runs.indexOf(r)); });
    });
    const rolling = six.length && got.length < six.length && G.busy;
    die.classList.toggle('roll', !!rolling); die.dataset.n = !six.length ? 6 : got.length < six.length ? (got.length % 6) + 1 : Math.max(1, Math.min(6, back || 1));
    const T = $('pSixT');
    if (!six.length) { T.textContent = G.base && G.base.rc ? 'Futures aren’t rolled on Ours pours.' : 'Same words, six endings, each with fresh noise.'; return; }
    const at = six[0].at;
    T.textContent = ''; if (got.length < six.length) { T.textContent = (G.busy ? 'Rolling from step ' + at + ': ' : 'From step ' + at + ': ') + got.length + ' of 6 landed.'; bd.textContent = got.length + '/6'; return; }
    if (lost.length) { T.textContent = back ? cap(lost[0]) + ' back in ' + back + ' of 6. At step ' + at + ' it could still be saved.' : cap(lost[0]) + ' back in none. By step ' + at + ' it was already lost.'; bd.textContent = back + '/6'; bd.className = back ? 'yes' : 'no'; }
    else { T.textContent = 'Six endings from step ' + at + '. Nothing was missing, so nothing to rescue.'; bd.textContent = '6'; }
    T.dataset.note = 'The picture is kept as it was at step ' + at + ', then finished six times with fresh noise. Teal bar: the lost thing came back. Tap a face to see it large.';
  }
  function render() { const r = cur(); if (!r) return; renderSaid(r.kind === 'future' ? G.base : r); renderLanes(); renderJudge(); renderFate(); renderEye(); renderSix();
    $('pTag').textContent = r.kind === 'future' ? 'Future ' + (r.n + 1) : (r.recorded || (r.rc && r.rc.recorded) || (G.base.recorded && r.kind === 'pour')) ? 'Recorded run' : ''; $('pK').disabled = r.kind === 'future'; cta(); }
  function select(i) { if (i < 0) return; G.sel = i; const r = cur(); G.follow = false; render(); setK(r.kind === 'future' ? r.at : Math.max(0, lastOf(r)));
    if (r.kind === 'future') say('Future ' + (r.n + 1) + '. Same picture up to step ' + r.at + ', then fresh noise.', false, 'Futures'); else if (r.done) say(doneLine(r), false, r.kind === 'comment' ? 'Comment' : 'Read'); }

  /* ---- the picture's own controls ---- */
  $('pK').addEventListener('input', () => { const was = G.k; setK(+$('pK').value, true); if (G.k !== was) buzz(G.k % 5 === 0 ? 14 : 6); });
  (() => { const fig = $('pFig'); let x0 = null, k0 = 0;
    fig.addEventListener('pointerdown', e => { const r = cur(); if (!r || r.kind === 'future' || e.target.closest('[data-note]')) return; x0 = e.clientX; k0 = G.k; });
    fig.addEventListener('pointermove', e => { if (x0 == null) return; const d = Math.round((e.clientX - x0) / (fig.clientWidth / 34)); if (d) setK(Math.min(k0 + d, Math.max(0, lastOf(cur()))), true); });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach(t => fig.addEventListener(t, () => { x0 = null; })); })();

  function goPage(two) { body.classList.toggle('p-land', !two); $('pLand').hidden = two; $('pGlass').hidden = !two; $('tlWrite').querySelector('span').textContent = G.base ? 'Picture' : 'Pour'; }
  function reset() { G.gen++; if (G.ctl) G.ctl.abort(); G.busy = false; G.runs = []; G.base = null; G.sel = 0; $('gCmt').hidden = true; $('pPic').removeAttribute('src'); goPage(false); ltab('Write'); $('gIn').value = ''; G.pick = null; G.seed = 0; starters(); seedUi(); oursUi(); }
  $('gBReset').addEventListener('click', reset); $('pHome').addEventListener('click', reset);

  /* ---- the first pour ---- */
  async function pour() {
    const text = $('gIn').value.trim().replace(/\s+/g, ' ');
    if (!text) { say1('Type a sentence first.'); return; }
    if (G.busy) return;
    typing(false);
    if (G.pick && G.pick[0] === text) G.seed = G.pick[1]; G.pick = null; say1('');
    const asRec = !!G.asRec; G.asRec = false; $('pMiscC').hidden = true;
    const steady = G.steady && !asRec, ink = asRec ? 'plain' : G.ink;
    const gen = ++G.gen, object = G.oursOn ? oursOf(text) : null;
    const b = G.base = { kind: 'pour', text, seed: G.seed, frames: [], meta: null, done: false, fate: null, rc: object ? { object, eye: null, control: null, recorded: false } : null };
    G.runs = [b]; G.sel = 0; G.k = 0; G.follow = true; G.busy = true; G.rot = 0; $('pHg').style.transform = ''; G.ctl = new AbortController();
    $('gIn').blur(); $('pPic').removeAttribute('src'); goPage(true); tab('Narr'); render(); setK(0);
    say(gpu() === 'live' || !window.__ogGpu ? (object ? 'Pouring with our add-on for the ' + object + '.' : steady ? 'Pouring with the *guards* on. This is not the setting our report measured.' : ink !== 'plain' ? 'The words are falling into the noise, in ' + inkName().toLowerCase() + ' ink.' : 'The words are falling into the noise.') : 'Waking the GPU. Your sentence pours as soon as it’s up.', true, 'Pour');
    const onEv = ev => {
      if (gen !== G.gen) return;
      if (ev.type === 'meta') { b.meta = ev; if (ev.seedUsed != null) b.seed = ev.seedUsed; if (b.rc) b.rc.eye = ev.eye || null; render(); }
      else if (ev.type === 'control') { if (b.rc) b.rc.control = ev; }
      else if (ev.type === 'frame') { b.frames[ev.step] = ev.img; if (G.follow) { setK(ev.step); say(pourLine(ev.step), true, 'Pour'); } }
      else if (ev.type === 'error') throw new Error(ev.error);
    };
    try {
      if (object) {
        try { await stream('/recollect', { object, prompt: text, seed: G.seed, control: true }, onEv, G.ctl.signal); }
        catch (e) { if (gen !== G.gen) return; b.rc.recorded = true; b.frames = []; say('Playing our recorded run of the ' + object + '.', true, 'Pour'); await playOurs(object, text, onEv, gen); }
      } else b.recorded = await stream('/paint', G.lastPaint = Object.assign({ prompt: text, seed: G.seed, stream: true, plain: !steady }, ink !== 'plain' ? { ink } : {}), onEv, G.ctl.signal);
      if (gen !== G.gen) return;
      b.done = true; G.busy = false; render(); setK(lastOf(b)); say(doneLine(b), false, 'Read'); if (b.rc) tab('Eye');
      if (!G.hinted) setTimeout(() => { if (gen === G.gen && !G.hinted) $('pHint').classList.add('on'); }, 900);
      if (!b.rc && !(b.meta && b.meta.flagged)) fetch('/fate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt: (b.meta && b.meta.prompt) || text, seed: seedOf(b) }) })
        .then(r => r.ok ? r.text() : null).then(t => { if (t && gen === G.gen) { b.fate = JSON.parse(t.trim().split('\n')[0]); renderFate(); } }).catch(() => { /* the window does without it */ });
    } catch (e) {
      if (gen !== G.gen || e.name === 'AbortError') return;
      G.busy = false; reset(); $('gIn').value = text; oursUi(); say1(e.message || 'The model is not answering. Try one of the recorded runs.');
    }
  }

  /* ---- comment and #fastforward ---- */
  const FF = /#\s*fast\s*forward/i;
  let cmtAt = 8;
  function openCmt() {
    if ($('gBCmt').disabled) return;
    const atEnd = G.k >= N; cmtAt = atEnd ? 8 : G.k; $('pCmtLab').textContent = 'From step ' + cmtAt + (atEnd ? ' · where rescues work best' : '');
    $('pCmtIn').value = (G.base.meta && G.base.meta.prompt) || G.base.text; $('gCmt').hidden = false; setTimeout(() => $('pCmtIn').focus(), 60);
  }
  $('gBCmt').addEventListener('click', openCmt);
  $('pCmtX').addEventListener('click', () => { $('gCmt').hidden = true; });
  $('gCmt').addEventListener('click', e => { if (e.target === $('gCmt')) $('gCmt').hidden = true; });
  $('pFF').addEventListener('click', () => { $('pCmtIn').value = '#fastforward'; });
  $('pCmtIn').addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); submitCmt(); } });
  $('pCmtForm').addEventListener('submit', e => { e.preventDefault(); submitCmt(); });
  function submitCmt() {
    const t = $('pCmtIn').value.trim().replace(/\s+/g, ' '); if (!t || G.busy) return; $('gCmt').hidden = true;
    if (FF.test(t)) futures(cmtAt); else comment(cmtAt, t);
  }
  $('pRoll').addEventListener('click', () => { if (canEdit()) futures(G.k < N ? G.k : 8); });

  // on a recorded run the GPU cannot carry the picture on: '' or the line to say (gpu.js decides)
  const ogBlocked = (path, body) => (window.__ogGpu && window.__ogGpu.blocked ? window.__ogGpu.blocked(path, body) : Promise.resolve(''));
  async function comment(at, text) {
    const b = G.base, gen = G.gen; tab('Narr');
    { const bl = await ogBlocked('/edit', { at: Math.min(at, N - 1), prompt: text, seed: seedOf(b) }); if (bl) { buzz(12); say(bl, false, 'Comment'); return; } }
    if (G.runs.filter(r => r.kind === 'comment').length >= 3) { say('Three comments a pour is the limit. Start a new sentence.', false, 'Comment'); return; }
    at = Math.min(at, N - 1);
    const run = { kind: 'comment', at, text, frames: [], meta: null, done: false }; G.runs.push(run); G.sel = G.runs.length - 1; G.busy = true; G.follow = true;
    flip(); render(); setK(at); say('The glass turns at step ' + at + '. Your new words pour from here.', true, 'Comment');
    try {
      await stream('/edit', { at, prompt: text, seed: seedOf(b) }, ev => {
        if (gen !== G.gen) return;
        if (ev.type === 'meta') { run.meta = ev; render(); } else if (ev.type === 'frame') { run.frames[ev.step] = ev.img; if (G.follow) setK(ev.step); } else if (ev.type === 'error') throw new Error(ev.error);
      });
      if (gen !== G.gen) return; run.done = true; b.recorded = false; G.busy = false; render(); setK(lastOf(run)); say(doneLine(run), false, 'Comment');
    } catch (e) { if (gen !== G.gen) return; G.busy = false; G.runs.splice(G.runs.indexOf(run), 1); G.sel = 0; render(); setK(N); say(e.message || 'The model is not answering.', false, 'Comment'); }
  }
  async function futures(k) {
    const b = G.base, gen = G.gen, at = snap(k);
    { const bl = await ogBlocked('/futures', { prompt: (b.meta && b.meta.prompt) || b.text, seed: seedOf(b), at }); if (bl) { tab('Narr'); say(bl, false, 'Futures'); return; } }
    G.runs = G.runs.filter(r => r.kind !== 'future');
    const six = Array.from({ length: 6 }, (_, n) => ({ kind: 'future', n, at, img: null, watched: null, frames: [], done: false })); G.runs.push(...six);
    G.sel = 0; G.busy = true; flip(); tab('Six'); render(); setK(at);
    say('Six endings from step ' + at + ', each with fresh noise.', true, 'Futures');
    try {
      await stream('/futures', { at, n: 6, prompt: (b.meta && b.meta.prompt) || b.text, seed: seedOf(b) }, ev => {
        if (gen !== G.gen) return;
        if (ev.type === 'future' && six[ev.k]) { six[ev.k].img = ev.img; six[ev.k].watched = ev.watched; six[ev.k].done = true; renderSix(); } else if (ev.type === 'error') throw new Error(ev.error);
      });
      if (gen !== G.gen) return; G.busy = false; render(); setK(G.k); say($('pSixT').textContent, false, 'Futures');
    } catch (e) { if (gen !== G.gen) return; G.busy = false; G.runs = G.runs.filter(r => r.kind !== 'future' || r.img); render(); setK(N); say(e.message || 'The model is not answering.', false, 'Futures'); }
  }

  /* ---- Find the bird: the visitor picks how far to rewind a recorded run that lost one thing; six real futures turn over.
     The lost word, the sentence and the verdicts all come from game/game.json ---- */
  const pgW = () => (PG.d && PG.d.lost) || 'bird';
  const buzz = p => { try { if (navigator.vibrate) navigator.vibrate(p); } catch (e) { /* no motor */ } };
  const PG = { d: null, k: 8, tried: {}, busy: false, gen: 0 };
  const PGW = { 0: 1, 4: 2, 8: 3, 12: 5 };
  const PGL = { 0: 'Keep nothing. Six fresh paintings from pure noise.', 4: 'Keep 4 steps. Only a blur is decided so far.', 8: 'Keep 8 steps. The layout and the light are already set.', 12: 'Keep 12 steps. Most of the picture is set.' };
  const pgSrc = n => '/phone/game/' + n + '.jpg';
  // where a person and the judge disagree: the judge's call still scores, and the narrator says so
  const PGQ = { robbed: ['robbed', w => 'That is a ' + w + '. The judge disagrees. The judge has also never been outside.'], gift: ['lucky call', w => 'Feathers and no head. The judge saw them and stopped asking questions. So should you.'] };
  const pgQ = (k, n) => { const q = PG.d.quirks && PG.d.quirks[k] && PG.d.quirks[k][n]; return q && PGQ[q] ? PGQ[q] : null; };
  function pgScore() { const t = Object.keys(PG.tried).reduce((s, k) => s + PG.tried[k] * PGW[k], 0); $('pgScore').textContent = Object.keys(PG.tried).length ? t + ' pts' : ''; return t; }
  function pgPick(k) {
    PG.k = k; [...$('pgPick').children].forEach(b => { const on = +b.dataset.k === k; b.setAttribute('aria-checked', String(on)); b.classList.toggle('on', on); });
    $('pgPic2').src = pgSrc('s' + k); $('pgPicBox').classList.add('back'); $('pgStamp').hidden = true; $('pgKept').textContent = 'step ' + k + ' of 30';
    $('pgLine').textContent = PGL[k] + ' A ' + pgW() + ' found from here is worth ' + PGW[k] + (PGW[k] === 1 ? ' point.' : ' points.');
    $('pgGo').textContent = 'Rewind to step ' + k + ' and roll six'; buzz(8);
  }
  function pgStage(s) {
    const pick = s === 'pick'; $('pgPicBox').hidden = !pick; $('pgSix').hidden = pick; $('pgPick').hidden = !pick; $('pgGo').hidden = !pick; $('pgEnd').hidden = s !== 'end';
    $('pGame').dataset.s = s;
  }
  function pgStart() {
    PG.gen++; PG.busy = false; pgStage('pick'); $('pgPicBox').classList.remove('back'); $('pgStamp').hidden = false; $('pgKept').textContent = 'step 30 of 30';
    [...$('pgPick').children].forEach(b => { const k = b.dataset.k, t = PG.tried[k]; b.classList.remove('on'); b.setAttribute('aria-checked', 'false'); b.querySelector('small').textContent = t == null ? 'keep' : t + ' of 6'; b.classList.toggle('done', t != null); });
    const left = PG.d.steps.filter(k => PG.tried[k] == null);
    $('pgLine').textContent = Object.keys(PG.tried).length ? (left.length ? 'Pick another step. ' + left.length + ' left to try.' : 'You tried every step. Roll any of them again.')
      : 'The sentence asked for a ' + pgW() + '. The model painted ' + ((PG.d.watched || []).filter(w => w[1]).map(w => 'the ' + w[0]).join(' and ') || 'the rest') + ' and left it out. Go back in time and try again: how many of its 30 steps do you keep?';
    $('pgGo').textContent = 'Pick a step'; $('pgGo').disabled = true; pgScore();
  }
  async function pgRoll() {
    if (PG.busy) return; PG.busy = true; const gen = ++PG.gen, k = PG.k, row = PG.d.futures[k], six = $('pgSix'); six.textContent = '';
    const cards = row.map((found, n) => { const c = el('button', 'pg-card', null, six); c.type = 'button'; c.setAttribute('aria-label', 'Future ' + (n + 1));
      const b = el('span', 'pg-cb', null, c); for (let i = 0; i <= n; i++) el('i', '', null, b); b.dataset.n = n + 1;
      const f = el('span', 'pg-cf', null, c), im = el('img', '', null, f); im.src = pgSrc('k' + k + '_' + n); im.alt = ''; el('em', found ? 'yes' : 'no', found ? pgW() + '!' : 'no ' + pgW(), f);
      const q = pgQ(k, n); if (q) { c.classList.add('q'); el('s', 'pg-q', q[0], f); }
      c.addEventListener('click', () => { if (c.classList.contains('up')) { const z = c.classList.toggle('zoom'); cards.forEach(o => { if (o !== c) o.classList.remove('zoom'); }); six.classList.toggle('zoomed', z);
        if (!PG.busy) { if (z && q) { PG.sawQ = true; $('pgLine').textContent = q[1](pgW()); buzz([8, 30, 8]); } else $('pgLine').textContent = PG.endLine || ''; } } }); return c; });
    pgStage('roll'); $('pgLine').textContent = 'Six futures from step ' + k + '. Same start, fresh noise.';
    await new Promise(r => setTimeout(r, 650)); let hits = 0;
    for (let n = 0; n < 6; n++) { if (gen !== PG.gen) return; cards[n].classList.add('up'); if (row[n]) { hits++; cards[n].classList.add('hit'); buzz([12, 40, 30]); } else buzz(10);
      $('pgLine').textContent = hits ? hits + ' ' + pgW() + (hits === 1 ? '' : 's') + ' so far.' : 'No ' + pgW() + ' yet.'; await new Promise(r => setTimeout(r, 520)); }
    if (gen !== PG.gen) return; const first = PG.tried[k] == null; PG.tried[k] = Math.max(PG.tried[k] || 0, hits); PG.busy = false;
    $('pgLine').textContent = (hits ? hits + ' of 6 brought the ' + pgW() + ' back' : 'No ' + pgW() + ' in any of the six') + (hits && first ? ', +' + hits * PGW[k] + ' points.' : '.') + ' Tap a card to look closer.';
    const nq = row.filter((_, n) => pgQ(k, n)).length; if (nq) $('pgLine').textContent += nq === 1 ? ' One call here looks wrong.' : ' ' + nq + ' calls here look wrong.'; PG.endLine = $('pgLine').textContent;
    const bars = $('pgBars'); bars.textContent = '';
    PG.d.steps.forEach(s => { const r = el('div', 'pg-bar' + (s === k ? ' on' : ''), null, bars); el('b', '', 'step ' + s, r); const t = el('span', '', null, r); el('i', '', null, t).style.width = PG.d.study[s] + '%'; el('em', '', PG.d.study[s] + '%', r); });
    $('pgNote').textContent = 'How often a lost thing came back in our study of 284 paintings. Going back further finds it more often, but less of your picture survives.' + (nq ? ' The judge is a detector, not a person. We counted its calls as they came, here and in our report.' : '');
    pgStage('end'); $('pgSix').hidden = false; pgScore();
  }
  function pgOpen() {
    const go = () => { $('pGame').hidden = false; body.classList.add('p-gaming'); $('pgPic').src = pgSrc('s30'); pgStart(); };
    if (PG.d) return go();
    fetch('/phone/game/game.json').then(r => r.json()).then(d => { PG.d = d; $('pgTitle').textContent = 'Find the ' + d.lost; $('pgStamp').textContent = 'no ' + d.lost;
      const sd = $('pgSaid'); sd.textContent = ''; const wd = {}; (d.watched || []).forEach(w => { wd[w[0]] = w[1]; }); d.prompt.split(' ').forEach((t, i) => { if (i) sd.appendChild(document.createTextNode(' ')); if (t in wd) el(wd[t] ? 'i' : 'u', '', t, sd); else sd.appendChild(document.createTextNode(t)); });
      d.steps.forEach(k => { const b = el('button', '', null, $('pgPick')); b.type = 'button'; b.dataset.k = k; b.setAttribute('role', 'radio'); el('b', '', String(k), b); el('small', '', 'keep', b);
        b.addEventListener('click', () => { $('pgGo').disabled = false; pgPick(k); }); });
      go(); }).catch(() => say1('The game did not load. Try again.'));
  }
  function pgClose() { PG.gen++; PG.busy = false; $('pGame').hidden = true; body.classList.remove('p-gaming'); }
  $('pgX').addEventListener('click', pgClose); $('pgGo').addEventListener('click', pgRoll); $('pgAgain').addEventListener('click', pgStart);
  $('pgOwn').addEventListener('click', () => { pgClose(); ltab('Write'); $('gIn').value = ''; G.pick = null; oursUi(); $('gIn').focus(); });
  /* ---- the 30 second tour: our recorded bird and clock run, poured, read, rewound and returned, told by the narrator ---- */
  const TR = { on: 0 };
  const trWait = (ms, id) => new Promise(r => setTimeout(() => r(TR.on === id), ms));
  function trStop() { if (!TR.on) return; TR.on = 0; $('pTour').hidden = true; }
  async function tour() {
    if (G.busy || TR.on) return; const id = TR.on = Date.now(), bar = $('pTour'), prog = p => bar.style.setProperty('--tp', p + '%');
    bar.hidden = false; prog(4); const s = STARTERS[0]; $('gIn').value = s[0]; G.pick = s; G.seed = s[1]; seedUi(); oursUi(); G.asRec = true; pour();
    for (let i = 0; i < 300 && TR.on === id && !(G.base && G.base.done); i++) { await trWait(200, id); prog(Math.min(40, 4 + i)); }
    if (TR.on !== id) return; prog(45); if (!await trWait(3800, id)) return;
    say('Now watch it go back in time, to *step 8*.', false, 'Look back'); prog(55);
    for (let k = N - 1; k >= 8; k--) { if (!await trWait(95, id)) return; setK(k, true); buzz(6); }
    if (!await trWait(2600, id)) return; prog(70);
    say('From here you can *Comment* to change the words, or roll *six futures* to look for what was lost.', false, 'Futures'); if (!await trWait(4600, id)) return; prog(85);
    for (let k = 9; k <= N; k++) { if (!await trWait(60, id)) return; setK(k, true); }
    say('Back at the *finished picture*. Your turn: tap New sentence in the menu and pour your own.', false, 'Read'); prog(100); if (!await trWait(4200, id)) return; trStop();
  }
  document.addEventListener('pointerdown', e => { if (TR.on && Date.now() - TR.on > 600 && !e.target.closest('#pTourB')) trStop(); }, true);
  $('pTourB').addEventListener('click', tour);

  /* ---- Paths: the timeline pulled open into its branches (the phone's form of the desktop's Paths map) ---- */
  function pathsOpen() {
    const box = $('pPathsL'); box.textContent = ''; const base = G.base; if (!base) return;
    const lostW = things(base).filter(v => stateOf(v) === 'missing').map(v => v.word);
    const back = r => lostW.length && lostW.every(w => ((r.meta && r.meta.watched) || r.watched || []).some(v => v.word === w && stateOf(v) === 'found'));
    const row = (r, i, name, sub, at) => { const b = el('button', 'p-path' + (cur() === r ? ' on' : '') + (at != null ? ' br' : ''), null, box); b.type = 'button'; b.style.setProperty('--at', ((at || 0) / N * 100) + '%');
      const h = el('span', 'p-pathH', null, b); el('b', '', name, h); if (sub) el('small', '', sub, h);
      const t = el('span', 'p-pathT', null, b); el('i', 'tr', null, t); el('i', 'dot', null, t);
      const src = frameOf(r, Math.max(0, lastOf(r))); if (src) { const im = el('img', '', null, b); im.src = src; im.alt = ''; }
      b.addEventListener('click', () => { $('pPaths').hidden = true; select(i); }); return b; };
    let c = 0; const six = G.runs.filter(r => r.kind === 'future');
    G.runs.forEach((r, i) => {
      if (r.kind === 'pour') row(r, i, r.rc ? 'Ours' : 'First pour', r.done ? (lostW.length ? lostW.join(', ') + ' missing' : 'everything found') : 'pouring', null);
      else if (r.kind === 'comment') row(r, i, 'Comment ' + (++c), 'from step ' + r.at + ' · ' + r.text, r.at);
      else if (r === six[0]) { const b = el('div', 'p-path br six', null, box); b.style.setProperty('--at', (r.at / N * 100) + '%');
        const h = el('span', 'p-pathH', null, b); el('b', '', 'Six futures', h); const n = six.filter(back).length; el('small', '', 'from step ' + r.at + (lostW.length ? ' · ' + lostW[0] + ' back in ' + n + ' of 6' : ''), h);
        const t = el('span', 'p-pathT', null, b); el('i', 'tr', null, t); el('i', 'dot', null, t);
        const f = el('span', 'p-pathS', null, b); six.forEach(x => { const q = el('button', (back(x) ? 'hit' : '') + (cur() === x ? ' on' : ''), null, f); q.type = 'button'; if (x.img) { const im = el('img', '', null, q); im.src = x.img; im.alt = ''; }
          q.addEventListener('click', () => { if (!x.img) return; $('pPaths').hidden = true; tab('Six'); select(G.runs.indexOf(x)); }); }); }
    });
    if (G.runs.length === 1) el('p', 'p-pathN', 'One path so far. Rewind, then Comment or roll six futures, and each new ending branches off here.', box);
    $('pPaths').hidden = false;
  }
  $('pPathsB').addEventListener('click', pathsOpen); $('pPathsX').addEventListener('click', () => { $('pPaths').hidden = true; });
  $('pPaths').addEventListener('click', e => { if (e.target === $('pPaths')) $('pPaths').hidden = true; });

  ltab('Write'); tab('Narr');
  window.__phone = { G, tab, ltab, state: () => ({ page: body.classList.contains('p-land') ? 0 : 1, tab: G.tab, ltab: G.ltab, k: G.k, busy: G.busy, runs: G.runs.map(r => ({ kind: r.kind, done: r.done, at: r.at, got: r.kind === 'future' ? !!r.img : lastOf(r) })), sel: G.sel, gpu: gpu() }) };
})();
