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
 *     brez oznake. Starost se šteje od ure STREŽNIKA (age_s), ne od ure obiskovalčevega telefona;
 *   - ponoči je kartica SKRITA (12. 12. 2026, Filip: nočne slike so črne): ko je sonce pod mejo, dobi
 *     element atribut data-wxcam-night, CSS ga skrije in zahtev ni (IntersectionObserver skritega
 *     elementa ne sproži). Meja je asimetrična: ZJUTRAJ (sonce se dviga) DAWN_ALT_DEG = −3°, ker so
 *     slike pred zoro črne; ZVEČER (sonce zahaja) DUSK_ALT_DEG = −12° (konec nautičnega mraka), ker
 *     kamera z avtomatsko osvetlitvijo mrak še dobro posname (Filip: »do 17:30 kaži sliko«; 12. 12.
 *     je −12° ob 17:28). Višina sonca je izračun za postajo (isti NOAA/Meeus kot tools/sonce_horizont.py),
 *     ne ura, ker se čas mraka čez leto spreminja. Atributa na elementu: data-night-alt (ena meja
 *     v stopinjah za zjutraj in zvečer), data-always (brez skrivanja).
 */
(() => {
  'use strict';

  const DEFAULT_BASE = 'https://cam-upload.filip-eremita.workers.dev';
  const STALE_MS = 30 * 60 * 1000;
  const POLL_MS = 5 * 60 * 1000;
  const TICK_MS = 30 * 1000;
  const FETCH_TIMEOUT_MS = 10 * 1000;
  const TZ = 'Europe/Ljubljana';
  // Koordinate postaje so javne (kot LAT/LON v app.js); višina sonca je za kartico dovolj natančna.
  const LAT = 46.325779;
  const LON = 14.921137;
  const DAWN_ALT_DEG = -3;     // zjutraj: kartica se pokaže, ko sonce preseže to mejo
  const DUSK_ALT_DEG = -12;    // zvečer: kartica se skrije, ko sonce pade pod to mejo
  const RISING_PROBE_MS = 5 * 60 * 1000;
  const NIGHT_CHECK_MS = 60 * 1000;
  const DEFAULT_ALT = 'Zadnja slika vremenske kamere v Rečici ob Savinji: nebo in pokrajina';

  const fmtClock = new Intl.DateTimeFormat('sl-SI', { timeZone: TZ, hour: 'numeric', minute: '2-digit', hourCycle: 'h23' });
  const fmtDate = new Intl.DateTimeFormat('sl-SI', { timeZone: TZ, day: 'numeric', month: 'numeric' });
  const fmtKey = new Intl.DateTimeFormat('en-CA', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit' });

  /**
   * Višina sonca (°) za lat/lon ob času ms (UTC): NOAA/Meeus, enako kot sun_position() v
   * tools/sonce_horizont.py (test_cam_night.py primerja obe). Brez zračne refrakcije.
   */
  function sunAltitudeDeg(lat, lon, ms) {
    const rad = (d) => (d * Math.PI) / 180;
    const unix = ms / 1000;
    const jd = unix / 86400 + 2440587.5;
    const t = (jd - 2451545) / 36525;
    const l0 = (((280.46646 + t * (36000.76983 + t * 0.0003032)) % 360) + 360) % 360;
    const m = 357.52911 + t * (35999.05029 - 0.0001537 * t);
    const e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t);
    const c = Math.sin(rad(m)) * (1.914602 - t * (0.004817 + 0.000014 * t))
      + Math.sin(rad(2 * m)) * (0.019993 - 0.000101 * t) + Math.sin(rad(3 * m)) * 0.000289;
    const appLong = l0 + c - 0.00569 - 0.00478 * Math.sin(rad(125.04 - 1934.136 * t));
    const eps0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60;
    const eps = eps0 + 0.00256 * Math.cos(rad(125.04 - 1934.136 * t));
    const decl = Math.asin(Math.sin(rad(eps)) * Math.sin(rad(appLong)));
    const y = Math.tan(rad(eps / 2)) ** 2;
    const eqt = 4 * (180 / Math.PI) * (y * Math.sin(rad(2 * l0)) - 2 * e * Math.sin(rad(m))
      + 4 * e * y * Math.sin(rad(m)) * Math.cos(rad(2 * l0))
      - 0.5 * y * y * Math.sin(rad(4 * l0)) - 1.25 * e * e * Math.sin(rad(2 * m)));
    const utcMin = (((unix / 60) % 1440) + 1440) % 1440;
    const tst = (((utcMin + eqt + 4 * lon) % 1440) + 1440) % 1440;
    const ha = rad(tst / 4 - 180);
    const la = rad(lat);
    const cosz = Math.sin(la) * Math.sin(decl) + Math.cos(la) * Math.cos(decl) * Math.cos(ha);
    return 90 - (180 / Math.PI) * Math.acos(Math.max(-1, Math.min(1, cosz)));
  }

  /**
   * Ali je na postaji tema za kamero: sonce je pod mejo. Brez `limitDeg` je meja zjutraj (sonce se dviga)
   * DAWN_ALT_DEG, zvečer in ponoči do sončne polnoči DUSK_ALT_DEG; z `limitDeg` ena meja za oba.
   */
  function isNight(ms, limitDeg) {
    const alt = sunAltitudeDeg(LAT, LON, ms);
    if (Number.isFinite(limitDeg)) return alt < limitDeg;
    const rising = sunAltitudeDeg(LAT, LON, ms + RISING_PROBE_MS) > alt;
    return alt < (rising ? DAWN_ALT_DEG : DUSK_ALT_DEG);
  }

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

    // Ponoči kartica izgine (CSS), ob tem IntersectionObserver javi »ni v vidnem polju« in sync() ustavi
    // klice. Ko se zdani, atribut izgine, kartica se spet pokaže in observer sproži prvi klic.
    const nightLimit = root.dataset.nightAlt !== undefined ? Number(root.dataset.nightAlt) : NaN;
    function dayNight() {
      const night = root.dataset.always === undefined && isNight(Date.now(), nightLimit);
      if (night === (root.dataset.wxcamNight !== undefined)) return;
      if (night) root.dataset.wxcamNight = '1';
      else delete root.dataset.wxcamNight;
      if (!('IntersectionObserver' in window)) { st.inView = !night; sync(); }
    }
    dayNight();
    setInterval(dayNight, NIGHT_CHECK_MS);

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

  // Za test (Node): isti izračun, ki ga dobi brskalnik. V brskalniku `module` ne obstaja.
  if (typeof module === 'object' && module && module.exports) module.exports = { sunAltitudeDeg, isNight, LAT, LON, DAWN_ALT_DEG, DUSK_ALT_DEG };
  if (typeof document === 'undefined') return;

  function boot() {
    document.querySelectorAll('[data-wxcam]').forEach(init);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
