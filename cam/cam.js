/*
 * cam.js — vremenska kamera na meteorec.si (slika iz R2 prek workerja cam-upload).
 *
 * Uporaba: na stran daj element z atributom data-wxcam (primer je v cam-worker/README.md):
 *   <div class="card chart-card wxcam" data-wxcam>
 *     <div class="chart-hdr"> … <span class="chart-range" data-wxcam-time></span></div>
 *     <div data-wxcam-frame></div>
 *   </div>
 * in naloži <link rel="stylesheet" href="/cam/cam.css"> ter <script src="/cam/cam.js" defer>.
 * Neobvezni atributi na elementu: data-base (naslov workerja), data-alt (alt besedilo slike).
 * Razmerje stranic nastavi CSS spremenljivka --wxcam-ar (privzeto 4/3), da ni premika postavitve.
 *
 * Pravila (CLAUDE.md, »Meje Cloudflare« in kartice, ki jih odkrije JS):
 *   - nič se ne prenese, dokler element ni blizu zaslona in zavihek viden (v preprostem pogledu je
 *     kartica skrita, torej IntersectionObserver ne sproži nič);
 *   - klic latest.json najpogosteje na 5 minut, ob napaki z naraščajočim zamikom;
 *   - slika starejša od 30 min ali nedosegljiv vir = »Kamera trenutno ni na voljo«, nikoli stara slika
 *     brez oznake. Starost se šteje od ure STREŽNIKA (age_s), ne od ure obiskovalčevega telefona.
 */
(() => {
  'use strict';

  const DEFAULT_BASE = 'https://cam-upload.filip-eremita.workers.dev';
  const STALE_MS = 30 * 60 * 1000;
  const POLL_MS = 5 * 60 * 1000;
  const TICK_MS = 30 * 1000;
  const FETCH_TIMEOUT_MS = 10 * 1000;
  const TZ = 'Europe/Ljubljana';
  const DEFAULT_ALT = 'Zadnja slika vremenske kamere v Rečici ob Savinji: nebo in pokrajina';

  const fmtClock = new Intl.DateTimeFormat('sl-SI', { timeZone: TZ, hour: 'numeric', minute: '2-digit', hourCycle: 'h23' });
  const fmtDate = new Intl.DateTimeFormat('sl-SI', { timeZone: TZ, day: 'numeric', month: 'numeric' });
  const fmtKey = new Intl.DateTimeFormat('en-CA', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit' });

  /** »pred 3 min«, »pred 2 h«. */
  function ageText(ms) {
    const min = Math.floor(ms / 60000);
    if (min < 1) return 'pravkar';
    if (min < 60) return `pred ${min} min`;
    return `pred ${Math.floor(min / 60)} h`;
  }

  /** »danes ob 9:05«, »včeraj ob 23:10«, »11. 12. ob 9:05« (ljubljanski dan). */
  function whenText(ms) {
    const d = new Date(ms);
    const day = fmtKey.format(d);
    const today = fmtKey.format(new Date());
    const yesterday = fmtKey.format(new Date(Date.now() - 86400000));
    const clock = fmtClock.format(d);
    if (day === today) return `danes ob ${clock}`;
    if (day === yesterday) return `včeraj ob ${clock}`;
    return `${fmtDate.format(d)} ob ${clock}`;
  }

  function init(root) {
    if (root.dataset.wxcamReady) return;
    root.dataset.wxcamReady = '1';

    const base = (root.dataset.base || DEFAULT_BASE).replace(/\/+$/, '');
    // Samo https (na strani https je http tako ali tako blokiran); localhost je za razvoj.
    if (!/^(https:\/\/|http:\/\/(localhost|127\.0\.0\.1)(:\d+)?(\/|$))/.test(base)) return;

    let frame = root.querySelector('[data-wxcam-frame]');
    if (!frame) {
      frame = document.createElement('div');
      root.appendChild(frame);
    }
    frame.classList.add('wxcam-frame');

    let timeEl = root.querySelector('[data-wxcam-time]');
    if (!timeEl) {
      timeEl = document.createElement('p');
      timeEl.className = 'wxcam-cap';
      root.appendChild(timeEl);
    }

    const link = document.createElement('a');
    link.className = 'wxcam-link';
    link.target = '_blank';
    link.rel = 'noopener';
    link.hidden = true;
    link.setAttribute('aria-label', 'Odpri zadnjo sliko kamere v polni velikosti (nov zavihek)');
    const img = document.createElement('img');
    img.className = 'wxcam-img';
    img.alt = root.dataset.alt || DEFAULT_ALT;
    img.decoding = 'async';
    link.appendChild(img);
    const msg = document.createElement('p');
    msg.className = 'wxcam-msg';
    msg.setAttribute('role', 'status');
    msg.textContent = 'Nalaganje slike kamere …';
    frame.replaceChildren(link, msg);

    const st = {
      meta: null,          // { updatedMs, ageMs, fetchedAt }
      fails: 0,
      lastFetch: 0,
      timer: 0,
      tick: 0,
      inView: false,
      shownUrl: '',        // naslov slike, ki je v <img>
      pendingUrl: '',      // naslov, ki se prenaša
      imgFailed: false,
    };

    const active = () => st.inView && !document.hidden;
    const ageNow = () => (st.meta ? st.meta.ageMs + (Date.now() - st.meta.fetchedAt) : Infinity);

    function setState(state, text, time, title) {
      root.dataset.wxcamState = state;
      const showImg = state === 'live';
      link.hidden = !showImg;
      msg.hidden = showImg;
      if (!showImg) msg.textContent = text;
      timeEl.textContent = time || '';
      if (title) timeEl.title = title; else timeEl.removeAttribute('title');
    }

    function ensureImage(url) {
      if (url === st.shownUrl || url === st.pendingUrl) return;
      st.pendingUrl = url;
      st.imgFailed = false;
      const probe = new Image();
      probe.onload = () => {
        if (st.pendingUrl !== url) return;
        st.pendingUrl = '';
        st.shownUrl = url;
        img.src = url;
        link.href = url;
        render();
      };
      probe.onerror = () => {
        if (st.pendingUrl !== url) return;
        st.pendingUrl = '';
        st.imgFailed = true;
        render();
      };
      probe.src = url;
    }

    function render() {
      if (!st.meta) {
        if (st.fails) setState('error', 'Kamera trenutno ni na voljo');
        else setState('loading', 'Nalaganje slike kamere …');
        return;
      }
      const age = ageNow();
      if (age > STALE_MS) {
        setState('stale', 'Kamera trenutno ni na voljo', `zadnja slika ${whenText(st.meta.updatedMs)}`);
        return;
      }
      // Starejša slika ostane v <img>, dokler se nova ne prenese; prikaz je odvisen od naslova, ki ga kaže stanje.
      const url = `${base}/latest.jpg?t=${st.meta.updatedMs}`;
      ensureImage(url);
      if (st.imgFailed) {
        setState('error', 'Kamera trenutno ni na voljo');
        return;
      }
      if (!st.shownUrl) {
        setState('loading', 'Nalaganje slike kamere …');
        return;
      }
      setState('live', '', ageText(age), `Posneto ${whenText(st.meta.updatedMs)}`);
    }

    async function fetchMeta() {
      const ctl = new AbortController();
      const t = setTimeout(() => ctl.abort(), FETCH_TIMEOUT_MS);
      try {
        const res = await fetch(`${base}/latest.json`, { cache: 'no-store', signal: ctl.signal });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const j = await res.json();
        const updatedMs = Date.parse(j.updated);
        if (!Number.isFinite(updatedMs)) throw new Error('neveljaven čas');
        const ageMs = Number.isFinite(j.age_s) ? j.age_s * 1000 : Math.max(0, Date.now() - updatedMs);
        return { updatedMs, ageMs, fetchedAt: Date.now() };
      } finally {
        clearTimeout(t);
      }
    }

    function schedule(delay) {
      clearTimeout(st.timer);
      if (active()) st.timer = setTimeout(refresh, delay);
    }

    async function refresh() {
      clearTimeout(st.timer);
      if (!active()) return;
      st.lastFetch = Date.now();
      try {
        st.meta = await fetchMeta();
        st.fails = 0;
      } catch (_) {
        st.fails += 1;
      }
      render();
      // Ob napaki 30 s, 60 s, 2 min … do običajnih 5 min; nikoli pogosteje kot na pol minute.
      schedule(st.fails ? Math.min(POLL_MS, 30000 * 2 ** (st.fails - 1)) : POLL_MS);
    }

    function sync() {
      clearInterval(st.tick);
      if (!active()) {
        clearTimeout(st.timer);
        return;
      }
      st.tick = setInterval(render, TICK_MS);
      const since = Date.now() - st.lastFetch;
      if (!st.lastFetch || since >= POLL_MS - 15000) refresh();
      else {
        render();
        schedule(POLL_MS - since);
      }
    }

    render();
    document.addEventListener('visibilitychange', sync);
    if ('IntersectionObserver' in window) {
      new IntersectionObserver((entries) => {
        const was = st.inView;
        st.inView = entries.some((e) => e.isIntersecting);
        if (st.inView !== was) sync();
      }, { rootMargin: '200px' }).observe(root);
    } else {
      st.inView = true;
      sync();
    }
  }

  function boot() {
    document.querySelectorAll('[data-wxcam]').forEach(init);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
