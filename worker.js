// ═══════════════════════════════════════════════════════════
// Cloudflare Worker — IREICA1 Weather Proxy
// ═══════════════════════════════════════════════════════════
import { DurableObject } from "cloudflare:workers";

const STATION = "IREICA1";
// Ključi NIKOLI v kodi (repozitorij je javen): WU_KEY, EW_APP, EW_API in EW_MAC so skrivnosti v Cloudflaru
// (docs/nastavitev-skrivnosti.md). WU_KEY je neobvezen: WU je od 2. 11. 2026 stalno 401, brez ključa vrne isto
// in worker vzame Ecowitt.
const WU_BASE = "https://api.weather.com/v2/pws/";
const wuKey = env => encodeURIComponent(env?.WU_KEY || "");
const wuCurrentUrl = env => WU_BASE+"observations/current?stationId="+STATION+"&format=json&units=m&apiKey="+wuKey(env)+"&numericPrecision=decimal";
const wuHourlyUrl  = env => WU_BASE+"observations/hourly/7day?stationId="+STATION+"&format=json&units=m&apiKey="+wuKey(env)+"&numericPrecision=decimal";

const ANTHROPIC_KEY = "REPLACE_WITH_ANTHROPIC_API_KEY";
// GEMINI_KEY: add as Secret in Cloudflare Workers dashboard → Settings → Variables → Secret variables

// Google Maps Weather API key — pridobi na console.cloud.google.com → Weather API
const GOOGLE_WEATHER_KEY = "REPLACE_WITH_GOOGLE_MAPS_API_KEY";

// Kompaktna baza 51 vrst (iz species_rules.yaml) — kontekst za AI prepoznavo fotografij.
const GOBE_SPECIES_DB = [{"id":"boletus_edulis","sl":"Jesenski goban (Jurček)","lat":"Boletus edulis","ed":"Užitna","dbl":"Žolčasti goban (Tylopilus felleus) – neužiten; loči se po izrazito grenkem okusu in rožnati trosovnici."},{"id":"boletus_reticulatus","sl":"Poletni goban","lat":"Boletus reticulatus","ed":"Užitna","dbl":"Žolčasti goban (Tylopilus felleus) – neužiten; loči se po izrazito grenkem okusu in mrežici na betu."},{"id":"boletus_pinophilus","sl":"Borov goban","lat":"Boletus pinophilus","ed":"Užitna","dbl":"Žolčasti goban (Tylopilus felleus) – neužiten, grenak okus. Druge vrste užitnih gobanov."},{"id":"boletus_aereus","sl":"Črni goban","lat":"Boletus aereus","ed":"Užitna","dbl":"Ni nevarnih neposrednih dvojnic zaradi zelo temnega klobuka in čvrstega, nespremenljivega belega mesa."},{"id":"neoboletus_erythropus","sl":"Žametasti goban","lat":"Neoboletus erythropus","ed":"Pogojno užitna","dbl":"Vražji goban (Rubroboletus satanas) – strupen; loči se po zelo svetlem (sivem) klobuku in rasti na apnencu."},{"id":"imleria_badia","sl":"Kostanjevka","lat":"Imleria badia","ed":"Užitna","dbl":"Žolčasti goban (Tylopilus felleus) – neužiten, grenak. Kostanjevka močno pomodri na cevkatem delu ob pritisku."},{"id":"xerocomellus_chrysenteron","sl":"Rdečebetka","lat":"Xerocomellus chrysenteron","ed":"Užitna","dbl":"Sorodni polstenci (npr. rdečeči polstenec), ki so prav tako večinoma užitni."},{"id":"suillus_grevillei","sl":"Macesnova lupljivka","lat":"Suillus grevillei","ed":"Užitna","dbl":"Druge maslenke in lupljivke pod iglavci, ki pa so vse užitne in nekatere prav tako sluzaste."},{"id":"rubroboletus_satanas","sl":"Vražji goban","lat":"Rubroboletus satanas","ed":"Strupena","dbl":"Žametasti goban (Neoboletus erythropus) – užiten po kuhanju (ima temno rjav klobuk, vražji pa siv/bel)."},{"id":"caloboletus_calopus","sl":"Leponogi postavnež","lat":"Caloboletus calopus","ed":"Neužitna","dbl":"Grenki goban (Caloboletus radicans) – neužiten in grenak. Leponogi ima izrazito rdeč spodnji del beta."},{"id":"cantharellus_cibarius","sl":"Navadna lisička","lat":"Cantharellus cibarius","ed":"Užitna","dbl":"Oljkov livkar (Omphalotus olearius) – strupen; raste v šopih na lesu (predvsem na Primorskem pod oljkami/hrasti)."},{"id":"craterellus_tubaeformis","sl":"Lijasta lisička","lat":"Craterellus tubaeformis","ed":"Užitna","dbl":"Zlatorumena lisička (Cantharellus lutescens) – prav tako užitna, nima tako izrazitih letvic."},{"id":"craterellus_cornucopioides","sl":"Črna trobenta","lat":"Craterellus cornucopioides","ed":"Užitna","dbl":"Ni nevarnih dvojnic zaradi specifične trobentaste oblike in povsem črne/sive barve."},{"id":"hydnum_repandum","sl":"Rumeni ježek","lat":"Hydnum repandum","ed":"Užitna","dbl":"Rdečerjavi ježek (Hydnum rufescens) – manjši, bolj oranžen, prav tako užiten (odstranijo se bodičke)."},{"id":"russula_cyanoxantha","sl":"Modrikasta golobica","lat":"Russula cyanoxantha","ed":"Užitna","dbl":"Zelena mušnica (Amanita phalloides) – smrtno strupena; mušnica ima obroček na betu in lupino v dnu beta, golobica ne."},{"id":"russula_vesca","sl":"Užitna golobica","lat":"Russula vesca","ed":"Užitna","dbl":"Druge rdeče golobice – nekatere so pekoče in neužitne/strupene (pripravite test s konico jezika)."},{"id":"russula_virescens","sl":"Zelena golobica","lat":"Russula virescens","ed":"Užitna","dbl":"Zelena mušnica (Amanita phalloides) – smrtno strupena! Mušnica ima kožnat obroček in lupino (vrečko) v dnu beta."},{"id":"russula_emetica","sl":"Bljuvna golobica","lat":"Russula emetica","ed":"Strupena","dbl":"Užitne rdeče golobice – bljuvna je izjemno pekoča in povzroča hude prebavne motnje."},{"id":"lactarius_deliciosus","sl":"Užitna sirovka","lat":"Lactarius deliciosus","ed":"Užitna","dbl":"Navadna tura (Lactarius torminosus) – strupena; raste pod brezami in izloča bel, zelo pekoč mleček."},{"id":"lactarius_deterrimus","sl":"Smrekova sirovka","lat":"Lactarius deterrimus","ed":"Užitna","dbl":"Druge sirovke z oranžnim mlečkom – vse so užitne (smrekova hitro pozeleni na mestih poškodb)."},{"id":"lactifluus_piperatus","sl":"Kravja mlečnica","lat":"Lactifluus piperatus","ed":"Pogojno užitna","dbl":"Polsteni mlečnik (Lactifluus vellereus) – neužiten; ima žametno dlako na klobuku in bolj razmaknjene lističe."},{"id":"lactifluus_vellereus","sl":"Polsteni mlečnik","lat":"Lactifluus vellereus","ed":"Neužitna","dbl":"Kravja mlečnica (Lactifluus piperatus) – pogojno užitna; ima popolnoma gladko kožico klobuka."},{"id":"amanita_caesarea","sl":"Knežja mušnica (Karželj)","lat":"Amanita caesarea","ed":"ZAŠČITENA","dbl":"Rdeča mušnica (Amanita muscaria) – strupena; rdeča mušnica ima bele lističe in bet ter luskice, karželj pa je živo rumen."},{"id":"amanita_rubescens","sl":"Rdečkasta mušnica (Bisernica)","lat":"Amanita rubescens","ed":"Pogojno užitna","dbl":"Panterjeva mušnica (Amanita pantherina) – zelo strupena! Bisernica vedno rdeči na zraku/poškodbah in ima narebren obroček."},{"id":"amanita_muscaria","sl":"Rdeča mušnica","lat":"Amanita muscaria","ed":"Strupena","dbl":"Knežja mušnica (Amanita caesarea) – užitna/zaščitena; karželj ima rumene lističe, bet in obroček."},{"id":"amanita_phalloides","sl":"Zelena mušnica","lat":"Amanita phalloides","ed":"Smrtno strupena","dbl":"Zelena golobica (Russula virescens) – užitna; golobica nima obročka na betu in nima lupine (vrečke) v dnu beta."},{"id":"amanita_pantherina","sl":"Panterjeva mušnica","lat":"Amanita pantherina","ed":"Zelo strupena","dbl":"Rdečkasta mušnica (Amanita rubescens) – užitna; rdečkasta rdeči ob poškodbi, panterjeva pa ne spreminja barve mesa."},{"id":"amanita_virosa","sl":"Koničasta mušnica","lat":"Amanita virosa","ed":"Smrtno strupena","dbl":"Poljski kukmaki (Agaricus campestris) – užitni; kukmaki nimajo lupine v dnu beta, njihovi lističi pa hitro pordečijo ali rjavijo."},{"id":"macrolepiota_procera","sl":"Orjaški dežnik (Marela)","lat":"Macrolepiota procera","ed":"Užitna","dbl":"Strupena rdečeča dežnica (Chlorophyllum brunneum) – strupena; meso ob poškodbi močno pordeči, bet nima marogastega vzorca."},{"id":"agaricus_campestris","sl":"Poljski kukmak","lat":"Agaricus campestris","ed":"Užitna","dbl":"Karbolni kukmak (Agaricus xanthodermus) – strupen; v dnu beta ob prerezu močno porumeni in smrdi po črnilu."},{"id":"agaricus_xanthodermus","sl":"Karbolni kukmak","lat":"Agaricus xanthodermus","ed":"Strupena","dbl":"Poljski kukmak (Agaricus campestris) – užiten; poljski kukmak prijetno diši po mandljih in v dnu beta ne rumeni."},{"id":"cortinarius_caperatus","sl":"Pšenična koprenka","lat":"Cortinarius caperatus","ed":"Užitna","dbl":"Sorodne strupene koprenke – pšenična se loči po narebranem svetlem klobuku z značilnim srebrnkastim prahom."},{"id":"armillaria_mellea","sl":"Sivorumena mraznica (Štorovka)","lat":"Armillaria mellea","ed":"Pogojno užitna","dbl":"Navadna žveplenjača (Hypholoma fasciculare) – strupena; nima obročka na betu, klobuk je žvepleno rumen in zelo grenak."},{"id":"flammulina_velutipes","sl":"Zimska panjevka","lat":"Flammulina velutipes","ed":"Užitna","dbl":"Strupena galerina (Galerina marginata) – smrtno strupena; galerina raste na iglavcih, ima obroček in nima žametnega beta."},{"id":"pleurotus_ostreatus","sl":"Bukov ostrigar","lat":"Pleurotus ostreatus","ed":"Užitna","dbl":"V času njegove rasti (pozno jeseni in pozimi) ni nevarnih podobnih gob na lesu."},{"id":"hypholoma_fasciculare","sl":"Navadna žveplenjača","lat":"Hypholoma fasciculare","ed":"Strupena","dbl":"Sivorumena mraznica (Armillaria mellea) – užitna po kuhanju; mraznica ima nežen obroček, luskice in bel trosni prah."},{"id":"laccaria_amethystina","sl":"Vijoličasta bledivka","lat":"Laccaria amethystina","ed":"Užitna","dbl":"Vijoličasta čeladica (Mycena pura) – strupena; loči se po izrazitem vonju po redkvici in tanjših, gostejših lističih."},{"id":"morchella_esculenta","sl":"Užitni smrček (Mavrah)","lat":"Morchella esculenta","ed":"Užitna","dbl":"Pomladanski hrček (Gyromitra esculenta) – zelo strupen; hrček ima možgansko naguban klobuk in ni votel."},{"id":"morchella_elata","sl":"Koničasti smrček","lat":"Morchella elata","ed":"Užitna","dbl":"Pomladanski hrček (Gyromitra esculenta) – zelo strupen; hrček ima klobuk podoben možganom in nima pravilnih navpičnih jamic."},{"id":"gyromitra_esculenta","sl":"Pomladanski hrček","lat":"Gyromitra esculenta","ed":"Zelo strupena","dbl":"Užitni smrček (Morchella esculenta) – užiten; smrček ima satast klobuk (kot panj) in je v celoti votel."},{"id":"gyromitra_infula","sl":"Jesenski hrček","lat":"Gyromitra infula","ed":"Strupena","dbl":"Rogati hrček (Gyromitra gigas) ali drugi jesenski hrčki, ki so vsi sumljivi in potencialno nevarni."},{"id":"paxillus_involutus","sl":"Navadna podvihanka","lat":"Paxillus involutus","ed":"Smrtno strupena","dbl":"Velike rjave livke – podvihanka se prepozna po močno spodvihanem žametnem robu klobuka in rjavenju ob dotiku."},{"id":"calvatia_gigantea","sl":"Orjaška plešivka","lat":"Calvatia gigantea","ed":"Užitna","dbl":"Zaradi izjemne velikosti (lahko kot velika bela žoga) in kroglaste oblike je praktično nezamenljiva."},{"id":"coprinus_comatus","sl":"Velika tintnica","lat":"Coprinus comatus","ed":"Užitna","dbl":"Gola tintnica (Coprinopsis atramentaria) – pogojno strupena z alkoholom; nima luskastega in visokega valjastega klobuka."},{"id":"auricularia_auricula_judae","sl":"Bezgova uhljevka","lat":"Auricularia auricula-judae","ed":"Užitna","dbl":"Vijoličasta zvedavka (Auricularia mesenterica) – neužitna; nima oblike ušesa in je bolj usnjata."},{"id":"lycoperdon_perlatum","sl":"Betičasta prašnica","lat":"Lycoperdon perlatum","ed":"Užitna","dbl":"Navadna smrdljivka (Scleroderma citrinum) – strupena; zelo trda, lupina je debela, usnjata, meso znotraj hitro počrni."},{"id":"gomphidius_glutinosus","sl":"Veliki slinar","lat":"Gomphidius glutinosus","ed":"Užitna","dbl":"Bakerasti polžar (Chroogomphus rutilus) – užiten; nima prozorne debele sluzi in je ves rdečkasto-bakerne barve."},{"id":"leccinum_scabrum","sl":"Brezov ded","lat":"Leccinum scabrum","ed":"Užitna","dbl":"Žolčasti goban (Tylopilus felleus) – neužiten, izredno grenak; loči se po rožnati trosovnici (cevke pod klobukom)."},{"id":"leccinum_versipelle","sl":"Brezov turek","lat":"Leccinum versipelle","ed":"Užitna","dbl":"Trepetlikov turek (Leccinum aurantiacum) – prav tako užiten in odličen, raste pod trepetlikami/topoli."},{"id":"leccinum_aurantiacum","sl":"Hrastov turek","lat":"Leccinum aurantiacum","ed":"Užitna","dbl":"Druge vrste užitnih turkov in dedov – vsi so varni in odlični za hrano."},{"id":"trametes_versicolor","sl":"Pisana ploskocevka","lat":"Trametes versicolor","ed":"Neužitna","dbl":"Bližnje sorodne ploskocevke – nobena ni strupena, so pa vse preveč lesene za neposredno prehrano."}];

// Poverilnice Ecowitt samo iz skrivnosti. S ključema in MAC-om se da prebrati tudi NOTRANJE meritve, mimo vseh zarez.
function ecowittAuth(env) {
  const app = env?.EW_APP, api = env?.EW_API, mac = env?.EW_MAC;
  return app && api && mac ? { application_key: app, api_key: api, mac } : null;
}

// Enkraten popravek živega prikaza: 16,5 mm je bilo 9. 9. 2026 ročno zalitih v
// dežemer za preverjanje delovanja senzorja, ne pravi dež — isti dogodek kot
// PRECIP_OVERRIDES["2026-09-09"] v tools/update_history.py (ta popravi jutrišnji
// zapis v history.json; to tukaj popravi ISTI dan v živih odčitkih, ki bi sicer
// ves dan kazali lažen dež na strani — v /current, /ecowitt-current in
// tools/inject_current_weather.py --live, ki bere WU neposredno). Odšteje se,
// ne postavi na 0, da se pravi dež, če pade še isti dan, prišteje na vrh in
// ne izgine. _ljDatum() je definiran nižje v datoteki.
const RAIN_TEST_OFFSET = { date: "2026-09-09", mm: 16.5 };
function _stripRainTestOffset(precipTotal) {
  if (precipTotal == null || _ljDatum() !== RAIN_TEST_OFFSET.date) return precipTotal;
  return Math.max(0, precipTotal - RAIN_TEST_OFFSET.mm);
}

// Sosednja postaja IREICA7 v Varpolju (~1,6 km jugozahodno), last prijatelja,
// ki jo javno objavlja kot JSON. Njegov strežnik se osveži približno vsakih
// 5 minut — pogostejše poizvedovanje ne vrne ničesar novega.
const VARPOLJE_URL = "https://varpolje.si/station.json";

// Cestne vremenske postaje DRSI (Direkcija RS za infrastrukturo) — isti
// seznam, ki ga bere javna stran ceste.si/vreme. Postaja 201 je na prelazu
// Črnivec (meri na 10 minut: temperatura, vlaga, rosišče, veter, sunki,
// dnevne padavine; temperature cestišča ne objavlja), 262 v Gornjem Gradu.
// Endpoint ni dokumentiran API, zato ga beremo vljudno: /crnivec-drsi ga
// predpomni na robu 5 minut, torej DRSI dobi največ en klic na 5 minut ne
// glede na število obiskovalcev.
const DRSI_POSTAJE_URL = "https://www.ceste.si/Vremenske/Vreme/KamereInVreme";
const DRSI_POSTAJE = { crnivec: 201, gornji_grad: 262 };

// DRSI piše čas meritve kot lokalni čas brez pasu ("2026-09-25T11:47:14") —
// pretvori v ISO/UTC, da ga odjemalec lahko primerja z Date.now().
function _drsiCas(s) {
  const kotUtc = Date.parse(String(s || "").trim().replace(" ", "T") + "Z");
  if (isNaN(kotUtc)) return null;
  let odmikMin = 60;
  try {
    const tz = new Intl.DateTimeFormat("en-US", { timeZone: "Europe/Ljubljana", timeZoneName: "shortOffset" })
      .formatToParts(new Date(kotUtc)).find(p => p.type === "timeZoneName")?.value || "";
    const m = /GMT([+-]\d{1,2})(?::(\d{2}))?/.exec(tz);
    if (m) odmikMin = Number(m[1]) * 60 + Math.sign(Number(m[1])) * Number(m[2] || 0);
  } catch (_) { /* ostane +1 h */ }
  return new Date(kotUtc - odmikMin * 60000).toISOString();
}

// Seznam DRSI postaj, predpomnjen na robu 5 minut (glej zgoraj) — skupen
// za /crnivec-drsi in /crnivec/znacka.svg, da oba bereta isti posnetek.
async function _drsiSeznam() {
  const dRes = await fetch(DRSI_POSTAJE_URL, {
    headers: { "Accept": "application/json" },
    cf: { cacheTtl: 300, cacheEverything: true },
  });
  if (!dRes.ok) throw new Error("HTTP " + dRes.status);
  const seznam = await dRes.json();
  const postaje = {};
  for (const [kljuc, id] of Object.entries(DRSI_POSTAJE)) {
    const p = Array.isArray(seznam) ? seznam.find(s => s && s.stationId === id) : null;
    postaje[kljuc] = _drsiPostaja(p);
  }
  return postaje;
}

// "V zadnjih 60 minutah" na /crnivec/: sprememba temperature, vlage, vetra
// in padavine v zadnji uri, iz zgodovine postaje (meri na 10 minut). DRSI
// pričakuje lokalni čas brez pasu; oba konca sta zaokrožena na 5 minut, da
// je URL v 5-minutnem oknu enak in ga robni predpomnilnik (cacheTtl) res
// ujame -- sicer bi vsak obisk pomenil svoj klic na DRSI.
const DRSI_ZGODOVINA_URL = "https://www.ceste.si/Vremenske/Vreme/vremenski_podatki";

function _ljLokalno(ms) {
  // "2026-09-25 12:35:00" v Europe/Ljubljana (sv-SE da ISO-podoben zapis)
  return new Date(ms).toLocaleString("sv-SE", { timeZone: "Europe/Ljubljana" }).replace(" ", "T");
}

async function _drsiTrend(stationId) {
  try {
    const korak = 5 * 60000;
    const doMs = Math.floor(Date.now() / korak) * korak;
    const odMs = doMs - 80 * 60000;
    const url = `${DRSI_ZGODOVINA_URL}?weatherStationID=${stationId}` +
      `&fromDate=${encodeURIComponent(_ljLokalno(odMs))}&toDate=${encodeURIComponent(_ljLokalno(doMs))}&queryCount=20`;
    const res = await fetch(url, { headers: { "Accept": "application/json" }, cf: { cacheTtl: 300, cacheEverything: true } });
    if (!res.ok) return null;
    const vrste = (await res.json() || [])
      .map(r => ({ ts: _drsiCas(r.timestamp), t: r.outdoorTemperatureC, rh: r.humidityPercentage,
                   v: r.windSpeedKmh, p: r.dailyRainMm }))
      .filter(r => r.ts && r.t != null)
      .sort((a, b) => Date.parse(a.ts) - Date.parse(b.ts));
    if (vrste.length < 2) return null;
    const zad = vrste[vrste.length - 1];
    const cilj = Date.parse(zad.ts) - 60 * 60000;
    let prej = null;
    for (const r of vrste) {
      if (!prej || Math.abs(Date.parse(r.ts) - cilj) < Math.abs(Date.parse(prej.ts) - cilj)) prej = r;
    }
    const min = Math.round((Date.parse(zad.ts) - Date.parse(prej.ts)) / 60000);
    if (min < 45 || min > 75) return null;
    const r1 = x => Math.round(x * 10) / 10;
    // dailyRainMm se ob polnoči ponastavi -- negativna razlika pomeni, da je
    // vmes bila polnoč, in takrat je vse, kar kaže zadnja meritev, iz te ure.
    let pad = null;
    if (zad.p != null && prej.p != null) pad = zad.p >= prej.p ? r1(zad.p - prej.p) : r1(zad.p);
    return {
      od: prej.ts, do: zad.ts, minut: min,
      d_temp_c: r1(zad.t - prej.t),
      d_vlaga_pct: (zad.rh > 0 && prej.rh > 0) ? Math.round(zad.rh - prej.rh) : null,
      d_veter_kmh: (zad.v != null && prej.v != null) ? Math.round(zad.v - prej.v) : null,
      padavine_mm: pad,
    };
  } catch (_) {
    return null;
  }
}

// Sveža meritev s Črnivca ali null — isti prag 40 min kot DRSI_MAX_AGE_MIN
// v tools/crnivec_zones.py (namerna podvojitev, worker ne bere Pythona).
async function _drsiCrnivec() {
  try {
    const st = (await _drsiSeznam()).crnivec;
    const ts = st && st.ts ? Date.parse(st.ts) : NaN;
    return (!isNaN(ts) && (Date.now() - ts) / 60000 <= 40) ? st : null;
  } catch (_) {
    return null;
  }
}

function _drsiPostaja(p) {
  const w = p && p.weather;
  if (!w) return null;
  const num = v => (v === null || v === undefined || v === "" || isNaN(Number(v))) ? null : Number(v);
  // Vlaga 0 % je okvarjen senzor (npr. Pijava Gorica), ne suh zrak.
  const rh = num(w.humidityPercentage);
  return {
    ime: p.name,
    ts: _drsiCas(w.timestamp),
    temp_c: num(w.outdoorTemperatureC),
    vlaga_pct: rh && rh > 0 ? rh : null,
    rosisce_c: num(w.dewPointC),
    veter_kmh: num(w.windSpeedKmh),
    sunki_kmh: num(w.windGustKmh),
    smer: w.windDirection ? String(w.windDirection).trim() : null,
    padavine_danes_mm: num(w.dailyRainMm),
    tmin_c: num(w.minOutdoorTemperatureC),
    tmax_c: num(w.maxOutdoorTemperatureC),
  };
}

// Zapore, dela in dogodki na cesti čez Črnivec (crnivec.si, razdelek
// »Zapore«). Uradni vir je Prometno-informacijski center (DARS, PIC) prek
// Nacionalne točke dostopa (NAP): GeoJSON prometnih dogodkov in del na cesti.
// Dostop zahteva račun na nap.si in odobritev za vsak nabor, zato sta
// uporabniško ime in geslo Worker secreta NAP_USER / NAP_PASS (HTTP Basic, ki
// ga B2B API NAP podpira ob bearer žetonu). Brez njiju endpoint vrne
// {ok:false, razlog:"ni_dostopa"} in stran pusti statično besedilo.
//
// Oba nabora sta za vso Slovenijo (več sto kB), zato ju beremo največ enkrat na
// 5 minut: najprej pomnilnik izolata, nato KV. Cache API na workers.dev ne
// deluje, cf.cacheTtl pa zahtev z Authorization ne predpomni.
const NAP_ZAPORE_VIRI = [
  ["dogodek", "https://b2b.nap.si/data/b2b.events.geojson.sl_SI"],
  ["delo", "https://b2b.nap.si/data/b2b.roadworks.geojson.sl_SI"],
];
// Cesta čez prelaz je R1-225 (Stahovica–Črnivec–Radmirje). Ime prelaza ujame
// še dogodke, ki jih PIC opiše brez številke ceste.
const CRN_CESTA_RE = /R1-225|[ČC]rnivec/i;
const CRN_ZAPORE_TTL_S = 300;
let _crnZaporeMem = null;

async function _crnivecZapore(env) {
  if (!env.NAP_USER || !env.NAP_PASS) return { ok: false, razlog: "ni_dostopa" };
  const zdaj = Date.now();
  if (_crnZaporeMem && zdaj - _crnZaporeMem.t < CRN_ZAPORE_TTL_S * 1000) return _crnZaporeMem.data;
  const kv = env.COUNTER_KV;
  if (kv) {
    const shranjeno = await kv.get("crnivec_zapore", "json");
    if (shranjeno && zdaj - Date.parse(shranjeno.ts) < CRN_ZAPORE_TTL_S * 1000) {
      _crnZaporeMem = { t: Date.parse(shranjeno.ts), data: shranjeno };
      return shranjeno;
    }
  }
  const auth = "Basic " + btoa(env.NAP_USER + ":" + env.NAP_PASS);
  const vidni = new Set();
  const dogodki = [];
  for (const [tip, url] of NAP_ZAPORE_VIRI) {
    const r = await fetch(url, { headers: { "Authorization": auth, "Accept": "application/json" } });
    if (!r.ok) throw new Error(tip + " HTTP " + r.status);
    const gj = await r.json();
    for (const f of (gj && gj.features) || []) {
      const p = (f && f.properties) || {};
      if (!CRN_CESTA_RE.test(String(p.cesta || "") + " " + String(p.opis || ""))) continue;
      const kljuc = p.EntityId || p.id;
      if (kljuc && vidni.has(kljuc)) continue;
      if (kljuc) vidni.add(kljuc);
      dogodki.push({
        // Stalen ključ dogodka -- po njem _cronCheckCrnivec loči nove dogodke
        // od že sporočenih.
        id: String(kljuc || (tip + ":" + String(p.opis || "")).slice(0, 120)),
        tip,
        cesta: String(p.cesta || ""),
        vzrok: String(p.vzrok || ""),
        opis: String(p.opis || ""),
        pojasnilo: String(p.dodatnoPojasnilo || ""),
        posodobljeno: p.updated || null,
      });
    }
  }
  const out = { ok: true, vir: "PIC (DARS) prek NAP", ts: new Date(zdaj).toISOString(), dogodki };
  _crnZaporeMem = { t: zdaj, data: out };
  if (kv) await kv.put("crnivec_zapore", JSON.stringify(out), { expirationTtl: 3600 });
  return out;
}

// Bbox Zgornje Savinjske doline za MeteoHmeljar zemljevid — isto območje kot
// fetch_hydrants.py (Solčava–Luče–Ljubno–Rečica–Mozirje–Nazarje–Gornji Grad).
// esriGeometryEnvelope pričakuje xmin,ymin,xmax,ymax (lon,lat,lon,lat).
const RABA_BBOX = "14.60,46.26,15.05,46.45";

const ALLOWED_ORIGINS = [
  "https://ibanezar.github.io",
  "https://meteorec.si",
  "https://www.meteorec.si",
  // Stran "Kako je čez Črnivec?" živi od 25. 9. 2026 na svoji domeni
  // (wrangler-crnivec.toml) in kliče ta worker za /crnivec-drsi, /crnivec/glas …
  "https://crnivec.si",
  "https://www.crnivec.si",
  // Stran /tv/ se na televizorjih pogosto odpre po http:// (meteorec.si ne preusmeri na https);
  // podatki so javni, izvor brez tega dobi 403 in televizor pokaže »Ni povezave z virom«.
  "http://meteorec.si",
  "http://www.meteorec.si",
  "http://localhost",
  "http://127.0.0.1",
];

const ALLOWED_REFERER_HOSTS = ["facebook.com", "fb.com", "fb.me", "instagram.com", "fbsbx.com"];

function isAllowedOrigin(request) {
  const origin  = request.headers.get("Origin")  || "";
  const referer = request.headers.get("Referer") || "";
  if (!origin && !referer) return true;
  if (ALLOWED_ORIGINS.some(o => origin.startsWith(o) || referer.startsWith(o))) return true;
  // Facebook/Instagram in-app browsers strip Origin and route via shim domains
  // (e.g. lm.facebook.com). Allow their referer hosts — this is public data.
  try {
    const h = new URL(referer).hostname;
    if (ALLOWED_REFERER_HOSTS.some(d => h === d || h.endsWith("." + d))) return true;
  } catch (_) {}
  return false;
}

// Končne točke, ki jih sme prek meteorec.si/tv-api/ brati stran /tv/ (glej fetch()).
const TV_API_PATHS = ["/", "/hourly", "/napoved-om", "/arso-warning", "/radar-composite.json", "/radar-composite"];

const CORS_ALLOWED = {
  "Access-Control-Allow-Origin":  "*",
  "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type,Authorization",
};
const CORS_DENY = { "Access-Control-Allow-Origin": "null" };

// ── ARSO official text forecast ────────────────────────────
// Tries several known ARSO endpoints; uses the first that yields prose.
const ARSO_TEXT_ENDPOINTS = [
  "https://vreme.arso.gov.si/api/1.0/nonlocation/",
  "https://meteo.arso.gov.si/uploads/probase/www/fproduct/text/sl/fcast_SLOVENIA_latest.xml",
  "https://meteo.arso.gov.si/uploads/probase/www/fproduct/text/sl/fcast_SI_SAVINJSKA_latest.xml",
];

// Sekcije, ki NISO napoved in ne smejo nikoli v napovedno kartico.
// "OPOZORILO" (oz. warning_si) je isto besedilo, kot že teče v traku na vrhu
// strani — če pride sem, kartica "Napoved za Rečico" podvaja opozorilo.
const ARSO_SKIP_SECTIONS = /^(OPOZORILO|WARNING)/i;

const _arsoClean = s => (s || "").replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
const _arsoIsProse = s => s.length > 45 && /\s/.test(s) && /[a-zčšžćđA-ZČŠŽ]/.test(s);

// `para` je pri ARSO enkrat niz, enkrat seznam nizov, enkrat seznam objektov
// z lastnim `para` (glej fcast_si_hint) — vse zvedi na seznam čistih nizov.
function _arsoParas(para) {
  const out = [];
  const take = v => {
    if (typeof v === "string") { const s = _arsoClean(v); if (s) out.push(s); }
    else if (Array.isArray(v)) v.forEach(take);
    else if (v && typeof v === "object" && v.para !== undefined) take(v.para);
  };
  take(para);
  return out;
}

// Namensko branje fcast_si_text.section[] iz /api/1.0/nonlocation/.
// Sekcije z nepraznim `title` začnejo novo skupino, sekcije s praznim `title`
// so nadaljevanje prejšnje — tako je "NAPOVED ZA SLOVENIJO" sestavljena iz
// section[0] (nocoj) in section[1] (jutri).
function _arsoFcastSections(parsed) {
  const sections = parsed?.fcast_si_text?.section;
  if (!Array.isArray(sections)) return {};
  const groups = {};
  let current = null;
  for (const sec of sections) {
    const title = _arsoClean(sec?.title).toUpperCase();
    if (title) { current = title; if (!groups[current]) groups[current] = []; }
    if (!current) continue;
    groups[current].push(..._arsoParas(sec?.para).filter(_arsoIsProse));
  }
  for (const k of Object.keys(groups)) if (!groups[k].length) delete groups[k];
  return groups;
}

function _arsoExtractProse(body, ct) {
  const proses = [];
  const push = s => {
    s = _arsoClean(s);
    if (_arsoIsProse(s)) proses.push(s);
  };
  let parsed = null;
  if (/json/i.test(ct) || /^\s*[\{\[]/.test(body)) {
    try { parsed = JSON.parse(body); } catch (_) {}
  }
  if (parsed) {
    // Varovalka: warning_si stoji v odgovoru PRED fcast_si_text, zato bi ga
    // slepi obhod vedno pobral prvega. Napovedi ne sme izriniti opozorilo.
    const walk = (v, key) => {
      if (key === "warning_si") return;
      if (typeof v === "string") push(v);
      else if (Array.isArray(v)) v.forEach(x => walk(x, key));
      else if (v && typeof v === "object") {
        for (const [k, x] of Object.entries(v)) {
          if (k === "title" && ARSO_SKIP_SECTIONS.test(_arsoClean(x))) return;
        }
        for (const [k, x] of Object.entries(v)) walk(x, k);
      }
    };
    walk(parsed, null);
  } else {
    body.replace(/<[^>]+>/g, "\n").split(/\n+/).forEach(push);
  }
  return proses;
}

async function _arsoFetch(url) {
  const ctrl = new AbortController();
  const to = setTimeout(() => ctrl.abort(), 6000);
  try {
    const r = await fetch(url, {
      signal: ctrl.signal,
      headers: {
        "User-Agent": "Mozilla/5.0 (compatible; Meteorec/1.0)",
        "Accept": "application/json,text/xml,*/*",
        "Referer": "https://meteo.arso.gov.si/",
      },
    });
    return r;
  } finally { clearTimeout(to); }
}

const ARSO_TEXT_LIMIT = 600;

function _arsoTrim(t) {
  return t.length > ARSO_TEXT_LIMIT ? t.slice(0, ARSO_TEXT_LIMIT - 20).replace(/\s+\S*$/, "") + "…" : t;
}

async function fetchArsoText() {
  for (const url of ARSO_TEXT_ENDPOINTS) {
    try {
      const r = await _arsoFetch(url);
      if (!r.ok) continue;
      const ct = r.headers.get("content-type") || "";
      const body = await r.text();

      // 1) Strukturirana pot: iz JSON vira preberi točno napovedne sekcije.
      if (/json/i.test(ct) || /^\s*[\{\[]/.test(body)) {
        let parsed = null;
        try { parsed = JSON.parse(body); } catch (_) {}
        const groups = _arsoFcastSections(parsed);
        const fcast = groups["NAPOVED ZA SLOVENIJO"] || [];
        if (fcast.length) {
          let t = fcast.join(" ");
          // Obete pripni le, če se skupaj še prilegajo — sicer raje sama napoved.
          const outlook = groups["OBETI"] || [];
          if (outlook.length) {
            const withOutlook = t + " " + outlook.join(" ");
            if (withOutlook.length <= ARSO_TEXT_LIMIT) t = withOutlook;
          }
          return { text: _arsoTrim(t), title: "Napoved za Slovenijo", source: "ARSO", url };
        }
      }

      // 2) Rezerva za XML vire brez sekcijske sheme.
      const proses = _arsoExtractProse(body, ct);
      if (proses.length) {
        return { text: _arsoTrim(proses.slice(0, 2).join(" ")), title: "ARSO", source: "ARSO", url };
      }
    } catch (_) {}
  }
  return { text: null, title: null, source: null, url: null };
}

// Standard ARSO warning descriptions per type + severity
const WARNING_TEXTS = {
  WarningTS: {
    yellow: { desc: "Možne so krajevne nevihte.", more: "Lokalno možni kratki nalivi, piš vetra in udari strel. Hitro lahko narastejo hudourniški vodotoki." },
    orange: { desc: "Nevihte bodo ponekod z obilnimi padavinami, točo in nevarnimi sunki vetra.", more: "Pričakujte možnost škode. Odmakni se od dreves in daljnovodov." },
    red:    { desc: "Hude nevihte z nevarno točo, izjemno obilnimi padavinami in nevarnimi sunki vetra.", more: "Ostani v zavetju. Izogibaj se poplavljenim cestam in hudourniškim vodam." },
  },
  WarningWind: {
    yellow: { desc: "Pričakovati je močnejše sunke vetra.", more: "Zavarujte predmete na prostem." },
    orange: { desc: "Sunki vetra bodo nevarno močni.", more: "Možna je škoda na objektih. Ne hodite v gozd." },
    red:    { desc: "Izjemno nevarni sunki vetra z nevarnostjo večje škode.", more: "Ostani v zavetju. Nevarnost rušenja objektov." },
  },
  WarningRA: {
    yellow: { desc: "Možni so krajevni obilnejši nalivi.", more: "Bodite pozorni na naraščanje hudourniških voda." },
    orange: { desc: "Obilne padavine z nevarnostjo poplav.", more: "Izogibaj se nižinam ob vodotokih." },
    red:    { desc: "Izjemno obilne padavine z nevarnostjo hudih poplav.", more: "Zapustite območja v bližini voda. Sledite navodilom služb." },
  },
  WarningSN: {
    yellow: { desc: "Možno sneženje.", more: "Na cestah je možna povečana nevarnost." },
    orange: { desc: "Obilno sneženje z nevarnostjo na cestah.", more: "Potujte samo, če je nujno. Prilagodite hitrost." },
    red:    { desc: "Izjemno obilno sneženje.", more: "Ostani doma. Ceste so neprehodne." },
  },
  WarningFG: {
    yellow: { desc: "Možna gosta megla z vidljivostjo pod 200 m.", more: "Prilagodite hitrost vožnje." },
    orange: { desc: "Gosta megla z vidljivostjo pod 50 m.", more: "Izogibajte se vožnji. Prižgite meglenke." },
    red:    { desc: "Izjemno gosta megla.", more: "Ne vozite, če ni nujno potrebno." },
  },
  WarningIC: {
    yellow: { desc: "Možna poledica ali žled.", more: "Previdno na cestah in hodnikih. Preverite cestne razmere." },
    orange: { desc: "Nevarnost poledice ali žleda.", more: "Možna škoda na drevju in infrastrukturi." },
    red:    { desc: "Nevarni žledeni pojavi.", more: "Ostani doma. Nevarnost rušenja dreves in daljnovodov." },
  },
  WarningHT: {
    yellow: { desc: "Visoke temperature.", more: "Pijte dovolj tekočine. Izogibajte se fizičnim naporom v vročini." },
    orange: { desc: "Nevarna vročina.", more: "Poskrbite za starejše in bolne. Ne puščajte živali v zaprtih avtomobilih." },
    red:    { desc: "Nevarno vroče vreme.", more: "Ostanite v hladnih prostorih. Sledite navodilom oblasti." },
  },
  WarningLT: {
    yellow: { desc: "Nizke temperature.", more: "Zaščitite občutljive rastline in živali." },
    orange: { desc: "Mrzlo vreme.", more: "Poskrbite za ogrevanje in zaščito pred mrazom." },
    red:    { desc: "Nevarno mrzlo vreme.", more: "Omejite bivanje zunaj. Nevarnost ozeblin." },
  },
  WarningFF: {
    yellow: { desc: "Povečana požarna ogroženost.", more: "Ne kuriti na prostem. Bodite previdni z ognjem." },
    orange: { desc: "Visoka požarna ogroženost.", more: "Prepoved kurjenja na prostem." },
    red:    { desc: "Kritična požarna ogroženost.", more: "Sledite navodilom gasilcev in oblasti." },
  },
  WarningAV: {
    yellow: { desc: "Možnost sprožitve snežnih plazov.", more: "V goreh bodite previdni na nevarnih pobočjih." },
    orange: { desc: "Povečana nevarnost snežnih plazov.", more: "Izogibajte se gorskim pobočjem." },
    red:    { desc: "Velika nevarnost snežnih plazov.", more: "Ostanite v varnih predelih. Ne hodite v gore." },
  },
};

// Fetch warnings from vreme.arso.gov.si JSON API (same host as text forecast — works from CF Workers)
// ── ARSO: trenutna verjetnost toče po pokrajinah (radar, VIL) ─────────────
// ARSO objavlja za vsako pokrajino RSS (`warning_hp_<ID>_latest.rss`, osvežuje se na ~10 min):
// stopnja 0–3/3 ("NO_SIGNAL" … "HGH") ali -/3 (ni podatkov). To je ZAZNANO STANJE po radarju
// (Lisca, Pasja ravan), ne napoved — zato samo živ prikaz, brez statičnega posnetka.
// TOCA_REGIJE je seznam z ARSO strani /met/sl/warning/hail (POKRAJINE).
const TOCA_REGIJE = [
  ["Belokranjska", "SI_BELOKRANJSKA"], ["Bovška", "SI_BOVSKA"], ["Dolenjska", "SI_DOLENJSKA"],
  ["Gorenjska", "SI_GORENJSKA"], ["Goriška", "SI_GORISKA"], ["Kočevska", "SI_KOCEVSKA"],
  ["Koroška", "SI_KOROSKA"], ["Ljubljana in okolica", "SI_OSREDNJESLOVENSKA"],
  ["Notranjska", "SI_NOTRANJSKO-KRASKA"], ["Obala", "SI_OBALNO-KRASKA"], ["Podravje", "SI_PODRAVSKA"],
  ["Pomurje", "SI_POMURSKA"], ["Savinjska", "SI_SAVINJSKA"], ["Spodnje Posavje", "SI_SPODNJEPOSAVSKA"],
  ["Zgornjesavska", "SI_ZGORNJESAVSKA"],
];
const TOCA_BESEDILO = ["zelo majhna", "zaznavna", "srednja", "velika"];

// Iz naslova RSS elementa razbere stopnjo (0–3, null = ni podatkov) in čas izdaje (15. člen ZDMHS).
// Regexa sta nizova (RegExp), ker izrezovalnik v tools/_parity_js.mjs ne prenese oklepajev v regex literalih.
// ── Gobarski detektiv: vreme na Rečici (zadnjih N dni iz history.json) ───────
// Vrne SAMO tri zunanja polja (tempHigh, tempLow, precipTotal) po dnevih. history.json je
// zunanji senzor IREICA1; notranjih meritev v njem ni, a odgovor je vseeno po beli listi, ne po
// »vse razen«. Dan brez katerega koli polja se preskoči (ne izmišljamo vrednosti).
const DETEKTIV_VREME_DNI = 7;
function _detektivVreme(hist, danes) {
  if (!hist || typeof hist !== "object") return null;
  const dnevi = Object.keys(hist).filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d) && d <= danes).sort();
  const out = [];
  for (const d of dnevi) {
    const v = hist[d] || {};
    if (typeof v.tempHigh !== "number" || typeof v.tempLow !== "number" || typeof v.precipTotal !== "number") continue;
    out.push({ date: d, tmax: v.tempHigh, tmin: v.tempLow, precip: v.precipTotal });
  }
  return out.length ? out.slice(-DETEKTIV_VREME_DNI) : null;
}

const _TOCA_ITEM_RE = new RegExp("<item>\\s*<title>([\\s\\S]*?)</title>", "i");
const _TOCA_TITLE_RE = new RegExp("\\(([^)]*?)\\):\\s*Verjetnost[\\s\\S]*?stopnja\\s*(-|\\d)\\s*/\\s*3", "i");
function _parseArsoToca(xml) {
  const t = _TOCA_ITEM_RE.exec(String(xml));
  const m = t && _TOCA_TITLE_RE.exec(t[1]);
  if (!m) return null;
  const level = m[2] === "-" ? null : Number(m[2]);
  if (level !== null && !(level >= 0 && level <= 3)) return null;
  return { level, text: level === null ? "ni podatkov" : TOCA_BESEDILO[level], issued: m[1].trim() };
}

async function fetchArsoWarnings() {
  const r = await _arsoFetch("https://vreme.arso.gov.si/api/1.0/nonlocation/");
  if (!r.ok) throw new Error("ARSO API " + r.status);
  const data = await r.json();

  // Field is warning_si (not warnings.summary as initially assumed)
  const wsi = data?.warning_si;
  // `updated` je čas, ko je ARSO opozorilo izdal oz. nazadnje posodobil.
  // 15. člen ZDMHS zahteva, da vsak, ki opozorilo povzame, navede vir IN ta
  // čas -- zato ga vračamo odjemalcem skupaj z opozorili.
  const issued = wsi?.updated || null;
  if (!wsi) return { alerts: [], issued: null };

  const now = Date.now();
  const alerts = [];
  const seen = new Set();

  // Walk entire warning_si tree collecting event objects with degree + validEnd
  const walkEvents = (node) => {
    if (!node || typeof node !== "object") return;
    if (Array.isArray(node)) { node.forEach(walkEvents); return; }

    // Event object: has degree + (validStart or validEnd or parameter_desc)
    const degree = (node.degree || node.level || "").toLowerCase();
    if (degree && (node.validEnd || node.validStart || node.parameter_desc || node.parameter)) {
      const validEnd = node.validEnd ? new Date(node.validEnd).getTime() : Infinity;
      if (validEnd >= now) {
        const level = ["red", "orange", "yellow"].includes(degree) ? degree : "yellow";
        const typeDesc = node.parameter_desc || node.type_desc || node.parameter || node.type || "Vremensko opozorilo";
        const key = `${typeDesc}:${level}:${node.validStart || ""}`;
        if (!seen.has(key)) {
          seen.add(key);
          let timeStr = "";
          if (node.validStart && node.validEnd) {
            const opts = { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Ljubljana" };
            const dOpts = { weekday: "short", day: "numeric", month: "numeric", timeZone: "Europe/Ljubljana" };
            const s = new Date(node.validStart);
            const e = new Date(node.validEnd);
            const sameDay = s.toLocaleDateString("sl", { timeZone: "Europe/Ljubljana" }) ===
                            e.toLocaleDateString("sl", { timeZone: "Europe/Ljubljana" });
            timeStr = sameDay
              ? ` · ${s.toLocaleDateString("sl", dOpts)} ${s.toLocaleTimeString("sl", opts)}–${e.toLocaleTimeString("sl", opts)}`
              : ` · ${s.toLocaleDateString("sl", dOpts)} ${s.toLocaleTimeString("sl", opts)} – ${e.toLocaleDateString("sl", dOpts)} ${e.toLocaleTimeString("sl", opts)}`;
          }
          const wt = WARNING_TEXTS[node.parameter]?.[level];
          alerts.push({
            level,
            text: typeDesc + timeStr,
            desc: wt?.desc || typeDesc,
            more: wt?.more || "",
            timeStr: timeStr.replace(/^ · /, ""),
            type: node.parameter || "",
            validStart: node.validStart || "",
            validEnd: node.validEnd || "",
          });
        }
      }
      return; // don't recurse into an event node's children
    }
    Object.values(node).forEach(walkEvents);
  };

  walkEvents(wsi);
  return { alerts, issued };
}

// ── Ecowitt helpers ────────────────────────────────────────
const pad = n => String(n).padStart(2, "0");
const fmtDate = d => d.getFullYear()+"-"+pad(d.getMonth()+1)+"-"+pad(d.getDate());

async function fetchEcowitt(start, end, env) {
  const auth = ecowittAuth(env);
  if (!auth) return null;
  // Ecowitt device/history zahteva GET s query parametri — POST vrne 40010.
  const qs = new URLSearchParams({
    ...auth,
    start_date: start+" 00:00:00", end_date: end+" 23:59:59",
    cycle_type: "auto",
    call_back: "outdoor.temperature,outdoor.humidity,wind.wind_speed,rainfall.daily,pressure.relative",
    temp_unitid:"1", pressure_unitid:"5", wind_speed_unitid:"7", rainfall_unitid:"12"
  });
  const res = await fetch("https://api.ecowitt.net/api/v3/device/history?"+qs.toString(), {
    method: "GET",
    headers: {"Accept":"application/json"}
  });
  const json = await res.json();
  if (json.code !== 0) throw new Error("Ecowitt "+json.code+": "+json.msg);
  return json.data;
}

// Rezerva za /current: postaja→Ecowitt oblak deluje, a WU (Weather Underground)
// upload iz Ecowitt konzole je lahko ugasnjen/zastal. Zgradi WU-oblikovan
// observations[0] iz Ecowitt real_time, da ostane fetchCurrent()/applyObs() v
// app.js nespremenjen.
// WU je od 2. 11. 2026 stalno 401, zato je ta rezerva dejansko GLAVNI vir meritve na naslovnici.
// Brez zaščite je vsak izpad ali omejitev Ecowitt API-ja (3. 12. 2026 ob 21:32: »Napaka: HTTP 503«)
// šel naravnost do obiskovalca, ker je worker prepošiljal WU-jev odgovor z napako. Zato:
//  - zadnja dobra meritev se drži v pomnilniku izolata: 30 s se uporabi brez klica Ecowitta
//    (več obiskovalcev hkrati = en klic), do 15 min pa kot rezerva ob izpadu;
//  - ob napaki en ponoven poskus.
// Rezervna meritev nosi ČAS ORIGINALNEGA PRENOSA (obsTimeUtc), ne »zdaj«: stran sama pokaže, da je stara.
let _ewObsCache = null; // { ts, obs }
const EW_OBS_FRESH_MS = 30 * 1000;
const EW_OBS_STALE_MS = 15 * 60 * 1000;
async function fetchEcowittAsWuObs(env) {
  const now = Date.now();
  if (_ewObsCache && now - _ewObsCache.ts < EW_OBS_FRESH_MS) return _ewObsCache.obs;
  let live = await _fetchEcowittRealtimeObs(env);
  if (!live) {
    await new Promise(r => setTimeout(r, 400));
    live = await _fetchEcowittRealtimeObs(env);
  }
  if (live) { _ewObsCache = { ts: Date.now(), obs: live }; return live; }
  if (_ewObsCache && Date.now() - _ewObsCache.ts < EW_OBS_STALE_MS) return _ewObsCache.obs;
  return null;
}
async function _fetchEcowittRealtimeObs(env) {
  const auth = ecowittAuth(env);
  if (!auth) return null;
  const qs = new URLSearchParams({
    ...auth,
    call_back: "outdoor,wind,pressure,rainfall,solar_and_uvi",
    temp_unitid: "1", pressure_unitid: "3", wind_speed_unitid: "7",
    rainfall_unitid: "12", solar_irradiance_unitid: "16",
  });
  let json;
  try {
    const res = await fetch("https://api.ecowitt.net/api/v3/device/real_time?" + qs.toString(), {
      headers: { "Accept": "application/json" }
    });
    json = await res.json();
  } catch (_) { return null; }
  if (json?.code !== 0) return null;
  const d = json.data || {};
  const v = x => num(x?.value);
  const temp = v(d.outdoor?.temperature);
  if (temp == null) return null;
  const now = new Date();
  return {
    stationID: STATION,
    obsTimeUtc: now.toISOString(),
    // Worker teče v UTC: getHours()/toTimeString() bi dala UTC uro, ki jo app.js
    // prebere kot lokalno (1 h zamika pozimi, 2 h poleti → »podatki stari 1 h«).
    obsTimeLocal: now.toLocaleString("sv-SE", { timeZone: "Europe/Ljubljana" }),
    lat: 46.3258, lon: 14.9211,
    humidity: v(d.outdoor?.humidity),
    winddir: v(d.wind?.wind_direction) ?? 0,
    uv: v(d.solar_and_uvi?.uvi),
    softwareType: "Ecowitt (WU rezerva)",
    qcStatus: 1,
    metric: {
      temp,
      dewpt: v(d.outdoor?.dew_point),
      windSpeed: v(d.wind?.wind_speed),
      windGust: v(d.wind?.wind_gust),
      pressure: v(d.pressure?.relative),
      precipRate: v(d.rainfall?.rain_rate),
      precipTotal: _stripRainTestOffset(v(d.rainfall?.daily)),
      solarRadiation: v(d.solar_and_uvi?.solar),
    }
  };
}

// Zadnja znana meritev postaje v obliki WU »current« zapisa, kadar real_time ne vrne ničesar (postaja offline).
// Vir je zadnji 30-min zapis iz Ecowitt device/history (predpomnjen 5 min prek cf.cacheTtl, zato obiskovalci ne
// obremenjujejo Ecowitta). obsTimeUtc je PRAVI čas zadnjega vzorca, ne »zdaj«: stran meritev označi kot staro.
// Samo zunanji kanali (fetchEcowittHourlyAsWuObs notranjih ne zahteva).
async function _ecowittLastKnownObs(env) {
  let rows = null;
  try { rows = await fetchEcowittHourlyAsWuObs(env); } catch (_) { return null; }
  const r = rows && rows.length ? rows[rows.length - 1] : null;
  const m = r && r.metric;
  if (!r || !m || m.tempAvg == null || !r.epoch) return null;
  const mid = (a, b) => (a != null && b != null) ? Math.round((a + b) / 2 * 10) / 10 : (a ?? b ?? null);
  return {
    stationID: r.stationID,
    obsTimeUtc: new Date(r.epoch * 1000).toISOString(),
    obsTimeLocal: new Date(r.epoch * 1000).toLocaleString("sv-SE", { timeZone: "Europe/Ljubljana" }),
    lat: r.lat, lon: r.lon,
    humidity: r.humidityAvg ?? null,
    winddir: r.winddirAvg ?? 0,
    uv: r.uvHigh ?? null,
    softwareType: "Ecowitt (zadnja znana meritev)",
    qcStatus: 1,
    metric: {
      temp: m.tempAvg,
      dewpt: m.dewptAvg ?? null,
      windSpeed: m.windspeedAvg ?? null,
      windGust: m.windgustHigh ?? null,
      pressure: mid(m.pressureMax, m.pressureMin),
      precipRate: m.precipRate ?? 0,
      precipTotal: _stripRainTestOffset(m.precipTotal ?? 0),
      solarRadiation: r.solarRadiationHigh ?? null,
    }
  };
}

// Rezerva za /hourly: WU hourly/7day je 2. 11. 2026 vračal 401 (issue
// »Napaka pri pridobivanju podatkov IREICA1«), zato so ostali grafi »Urni
// temperaturni profil«, »Temperatura« in »Padavine« v večnem »Nalaganje…«.
// Zgradi WU-oblikovane urne zapise iz Ecowitt device/history (30-min korak,
// zadnjih 7 koledarskih dni) — app.js (applyHourly in vse, kar bere
// observations) in Python odjemalci ostanejo nespremenjeni. Bere SAMO zunanje
// kanale (notranjih ne zahteva: pravilo z vrha CLAUDE.md). Vrne [] ali null,
// če Ecowitt ne odgovori.
async function fetchEcowittHourlyAsWuObs(env) {
  const auth = ecowittAuth(env);
  if (!auth) return null;
  const dayStr = d => d.toLocaleDateString("sv-SE", { timeZone: "Europe/Ljubljana" });
  const now = new Date();
  const qs = new URLSearchParams({
    ...auth,
    start_date: dayStr(new Date(now - 6 * 864e5)) + " 00:00:00",
    end_date: dayStr(now) + " 23:59:59",
    cycle_type: "30min",
    call_back: "outdoor.temperature,outdoor.humidity,outdoor.dew_point,wind.wind_speed,wind.wind_gust,wind.wind_direction,rainfall.daily,rainfall.rain_rate,pressure.relative,solar_and_uvi.solar,solar_and_uvi.uvi",
    temp_unitid: "1", pressure_unitid: "3", wind_speed_unitid: "7",
    rainfall_unitid: "12", solar_irradiance_unitid: "16",
  });
  let json;
  try {
    const res = await fetch("https://api.ecowitt.net/api/v3/device/history?" + qs.toString(), {
      headers: { "Accept": "application/json" },
      cf: { cacheTtl: 300, cacheEverything: true },   // klici iz brskalnikov ne smejo vsi na Ecowitt
    });
    json = await res.json();
  } catch (_) { return null; }
  if (json?.code !== 0 || !json.data) return null;
  const data = json.data;
  const series = (...p) => { let c = data; for (const k of p) { c = c?.[k]; if (c == null) return {}; } return c?.list || {}; };
  const val = v => (v && typeof v === "object") ? num(v.avg ?? v.value ?? Object.values(v)[0]) : num(v);

  const hourKeys = {};
  const hourOf = ts => hourKeys[ts] ||
    (hourKeys[ts] = new Date(parseInt(ts) * 1000).toLocaleString("sv-SE", { timeZone: "Europe/Ljubljana" }).slice(0, 13));
  const buckets = {};
  const add = (field, path) => {
    for (const [ts, v] of Object.entries(series(...path))) {
      const x = val(v);
      if (x == null) continue;
      const k = hourOf(ts);
      const b = buckets[k] || (buckets[k] = { last: 0 });
      (b[field] || (b[field] = [])).push(x);
      b.last = Math.max(b.last, parseInt(ts));
    }
  };
  add("t", ["outdoor", "temperature"]);
  add("h", ["outdoor", "humidity"]);
  add("dp", ["outdoor", "dew_point"]);
  add("w", ["wind", "wind_speed"]);
  add("g", ["wind", "wind_gust"]);
  add("wd", ["wind", "wind_direction"]);
  add("r", ["rainfall", "daily"]);
  add("rr", ["rainfall", "rain_rate"]);
  add("p", ["pressure", "relative"]);
  add("s", ["solar_and_uvi", "solar"]);
  add("uv", ["solar_and_uvi", "uvi"]);

  const mean = a => a && a.length ? a.reduce((x, y) => x + y, 0) / a.length : null;
  const mx = a => a && a.length ? Math.max(...a) : null;
  const mn = a => a && a.length ? Math.min(...a) : null;
  const circ = a => {
    if (!a || !a.length) return null;
    const s = a.reduce((x, d) => x + Math.sin(d * Math.PI / 180), 0), c = a.reduce((x, d) => x + Math.cos(d * Math.PI / 180), 0);
    return Math.round(((Math.atan2(s, c) * 180 / Math.PI) + 360) % 360);
  };
  const r1 = x => x == null ? null : Math.round(x * 10) / 10;

  return Object.keys(buckets).sort().filter(k => buckets[k].t && buckets[k].t.length).map(k => {
    const b = buckets[k];
    return {
      stationID: STATION,
      // WU žigosa urni zapis na konec ure (HH:59) — app.js to pričakuje.
      obsTimeLocal: k + ":59:00",
      obsTimeUtc: new Date(b.last * 1000).toISOString(),
      epoch: b.last,
      lat: 46.3258, lon: 14.9211,
      solarRadiationHigh: mx(b.s),
      uvHigh: mx(b.uv),
      winddirAvg: circ(b.wd),
      humidityHigh: mx(b.h), humidityLow: mn(b.h), humidityAvg: r1(mean(b.h)),
      qcStatus: 1,
      metric: {
        tempHigh: mx(b.t), tempLow: mn(b.t), tempAvg: r1(mean(b.t)),
        dewptAvg: r1(mean(b.dp)),
        windspeedHigh: mx(b.w), windspeedLow: mn(b.w), windspeedAvg: r1(mean(b.w)),
        windgustHigh: mx(b.g),
        pressureMax: mx(b.p), pressureMin: mn(b.p),
        precipRate: mx(b.rr),
        // kumulativa od polnoči na koncu ure, kot jo piše WU
        precipTotal: mx(b.r) ?? 0,
      },
    };
  });
}

const tsToDate = ts => new Date(parseInt(ts)*1000).toISOString().slice(0,10);
const pf = v => v==null?null:typeof v==="object"?parseFloat(v.avg??v.max??Object.values(v)[0])||null:parseFloat(v)||null;
// Ecowitt vrača vrednosti kot skalarje ("19.2") ALI objekte {max,min,avg};
// num() ohrani tudi 0, pHi/pLo robustno izlušči high/low iz obeh oblik.
const num = x => { const n = parseFloat(x); return Number.isFinite(n) ? n : null; };
const pHi = v => (v && typeof v==="object") ? num(v.max??v.avg??v.value??Object.values(v)[0]) : num(v);
const pLo = v => (v && typeof v==="object") ? num(v.min??v.avg??v.value??Object.values(v)[0]) : num(v);

function normalize(data){
  const days={};
  const get=ts=>{const d=tsToDate(ts);if(!days[d])days[d]={obsTimeLocal:d,_h:[],_l:[],_a:[],_wH:[],_wA:[],_hum:[],_r:[]};return days[d];};
  const L=(...p)=>{let c=data;for(const k of p){c=c?.[k];if(c==null)return{};}return c?.list||{};};
  for(const[ts,v] of Object.entries(L("outdoor","temperature")||{})){
    const b=get(ts);b._h.push(pHi(v));b._l.push(pLo(v));b._a.push(pf(v));
  }
  for(const[ts,v] of Object.entries(L("outdoor","humidity")||{})) get(ts)._hum.push(pf(v));
  for(const[ts,v] of Object.entries(L("wind","wind_speed")||{})){
    const b=get(ts);b._wH.push(pHi(v));b._wA.push(pf(v));
  }
  const rList=L("rainfall","daily")||{};
  for(const[ts,v] of Object.entries(rList)) get(ts)._r.push(typeof v==="object"?parseFloat(v.total??v.max??0)||0:parseFloat(v)||0);
  const avg=a=>{const f=a.filter(x=>x!=null);return f.length?f.reduce((x,y)=>x+y,0)/f.length:null;};
  return Object.values(days).map(b=>({obsTimeLocal:b.obsTimeLocal,metric:{
    tempHigh:     b._h.filter(x=>x!=null).length?Math.max(...b._h.filter(x=>x!=null)):null,
    tempLow:      b._l.filter(x=>x!=null).length?Math.min(...b._l.filter(x=>x!=null)):null,
    tempAvg:      avg(b._a),
    windspeedHigh:b._wH.filter(x=>x!=null).length?Math.max(...b._wH.filter(x=>x!=null)):null,
    windspeedAvg: avg(b._wA),
    humidityAvg:  avg(b._hum)!=null?Math.round(avg(b._hum)):null,
    precipTotal:  b._r.length?Math.max(...b._r):0,
  }})).filter(s=>s.metric.tempHigh!=null).sort((a,b)=>a.obsTimeLocal.localeCompare(b.obsTimeLocal));
}

// ── Visitor counter (in-memory, resets on Worker restart) ─
// Za pravi persistentni counter potrebuješ Cloudflare KV binding "COUNTER_KV"
let _memCount = 1000; // začetna vrednost — nastavi po želji
const _memLikes = {}; // fallback za všečke, kadar KV ni na voljo (resetira se ob restartu)
const _memViews = {}; // fallback za oglede člankov, kadar KV ni na voljo
const _memPoll = {}; // fallback za dnevni poll, kadar KV ni na voljo (resetira se ob restartu)
let _memAndroidPoll = { da: 0, ne: 0 }; // fallback za android-poll, kadar KV ni na voljo
const _memCrnGlas = {}; // fallback za /crnivec/glas, kadar KV ni na voljo (resetira se ob restartu)

// ── Glavni handler ─────────────────────────────────────────
// ── Edge-rendered weather archive page helpers ─────────────────────────────

const MES_NOM_SL = ["januar","februar","marec","april","maj","junij",
                    "julij","avgust","september","oktober","november","december"];
const MES_GEN_SL = ["januarja","februarja","marca","aprila","maja","junija",
                    "julija","avgusta","septembra","oktobra","novembra","decembra"];

function numSl(x, d=1) {
  if (x == null) return "—";
  return x.toFixed(d).replace(".", ",");
}

function renderCurrentMonthPage(yr, mo, days) {
  const y = parseInt(yr), m = parseInt(mo);
  const monNom = MES_NOM_SL[m - 1];
  const monGen = MES_GEN_SL[m - 1];
  const url = `https://meteorec.si/vreme/${yr}/${mo}/`;
  const title = `Vreme — ${monNom.charAt(0).toUpperCase() + monNom.slice(1)} ${y}, Rečica ob Savinji`;
  const tavgs = days.map(([,v]) => v.tempAvg).filter(x => x != null);
  const precs = days.map(([,v]) => v.precipTotal ?? 0);
  const avg = tavgs.length ? (tavgs.reduce((a,b) => a+b,0)/tavgs.length) : null;
  const totalPrec = precs.reduce((a,b) => a+b,0);
  const desc = `${monNom.charAt(0).toUpperCase() + monNom.slice(1)} ${y} na Rečici ob Savinji: povp. temperatura ${numSl(avg)} °C, padavine ${numSl(totalPrec)} mm. Tekoče meritve postaje IREICA1.`;

  const rows = days.slice().reverse().map(([date, v]) => {
    const dd = parseInt(date.slice(8));
    return `<tr><td><a href="/vreme/${yr}/${mo}/${String(dd).padStart(2,'0')}/">${dd}.</a></td>`
      + `<td>${numSl(v.tempAvg)} °C</td>`
      + `<td>${numSl(v.tempLow)} °C / ${numSl(v.tempHigh)} °C</td>`
      + `<td>${numSl(v.precipTotal ?? 0)} mm</td>`
      + `<td>${numSl(v.windspeedHigh)} km/h</td></tr>`;
  }).join("\n");

  return `<!DOCTYPE html>
<html lang="sl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>${title} | Meteorec</title>
<link rel="canonical" href="${url}">
<meta name="description" content="${desc}">
<meta name="robots" content="index, follow">
<meta property="og:title" content="${title}">
<meta property="og:description" content="${desc}">
<meta property="og:url" content="${url}">
<meta property="og:site_name" content="Meteorec">
<meta property="og:image" content="https://meteorec.si/og-image.jpg">
<meta property="og:locale" content="sl_SI">
<link rel="stylesheet" href="/fonts/fonts.css">
<link rel="stylesheet" href="/blog/blog.css">
<link rel="stylesheet" href="/vreme/vreme.css">
</head>
<body>
<div id="bg" aria-hidden="true"><div class="blob b1"></div><div class="blob b2"></div><div class="blob b3"></div><div class="blob b4"></div><div class="blob b5"></div></div>
<div class="wrap">
  <header class="site-head">
    <a class="brand" href="/"><img class="brand-logo" src="/logo.svg" alt="" width="42" height="42">
    <span class="brand-name">Meteo<em>rec</em></span></a>
    <nav class="site-nav"><a href="/">Vreme v živo</a><a href="/blog/">Blog</a><a href="/vreme/">Arhiv</a></nav>
  </header>
  <nav class="crumbs" aria-label="Drobtine">
    <a href="/">Meteorec</a> › <a href="/vreme/">Vremenski arhiv</a> › <a href="/vreme/${y}/">${y}</a> › <span aria-current="page">${monNom.charAt(0).toUpperCase() + monNom.slice(1)} ${y}</span>
  </nav>
  <div class="stn-badge"><span></span> IREICA1 · Rečica ob Savinji</div>
  <h1 class="page-title">${monNom.charAt(0).toUpperCase() + monNom.slice(1)} ${y} — Rečica ob Savinji</h1>
  <p class="post-meta">Tekoče meritve · postaja IREICA1 · 366 m n. m. · ${days.length} dni</p>
  <div class="partial-note">Mesec še ni zaključen — prikazani so podatki do danes.</div>
  <div class="stat-grid">
    <div class="stat-card c-temp"><div class="sc-label">Povp. temperatura</div><div class="sc-val">${numSl(avg)} °C</div></div>
    <div class="stat-card c-rain"><div class="sc-label">Padavine skupaj</div><div class="sc-val">${numSl(totalPrec)} mm</div></div>
  </div>
  <h2>Dnevi v mesecu</h2>
  <table class="stats day-table">
    <thead><tr><th>Dan</th><th>Povp. T</th><th>Min / Max T</th><th>Padavine</th><th>Sunek</th></tr></thead>
    <tbody>${rows}</tbody>
  </table>
  <p class="muted-note">Vir: meteorološka postaja IREICA1, Rečica ob Savinji, Savinjska dolina (366 m n. m.).</p>
  <nav class="month-nav">
    <a href="/vreme/${y}/">← ${y}</a>
    <a href="/vreme/">Vsi arhivi</a>
    <span></span>
  </nav>
  <footer class="site-foot">
    <span>© ${y} Meteorec · Rečica ob Savinji</span>
    <span><a href="/">Vreme v živo</a> · <a href="/blog/">Blog</a> · <a href="/vreme/">Arhiv</a></span>
  </footer>
</div>
</body>
</html>`;
}

// ═══════════════════════════════════════════════════════════
// Web Push (VAPID + RFC 8291 aes128gcm) — brez zunanjih knjižnic
// ═══════════════════════════════════════════════════════════
const VAPID_PUBLIC = "BCKBiX8AvTSRv98CufvMl51rpizfpg_LHm9K0rSCQYNJzfxV88tP60_n8mJ7bUEQo02zS02_l-FvTCtkSvfx3iY";
const VAPID_SUBJECT = "mailto:filip.eremita@gmail.com";

const _enc = new TextEncoder();
function _b64u(buf) {
  let s = ""; const b = new Uint8Array(buf);
  for (let i = 0; i < b.length; i++) s += String.fromCharCode(b[i]);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
function _unb64u(str) {
  str = str.replace(/-/g, "+").replace(/_/g, "/"); while (str.length % 4) str += "=";
  const bin = atob(str), out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}
function _cat() {
  let n = 0; for (const a of arguments) n += a.length;
  const out = new Uint8Array(n); let o = 0;
  for (const a of arguments) { out.set(a, o); o += a.length; }
  return out;
}
async function _hkdf(salt, ikm, info, len) {
  const key = await crypto.subtle.importKey("raw", ikm, "HKDF", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "HKDF", hash: "SHA-256", salt, info }, key, len * 8));
}
async function _vapidJWT(aud, d) {
  const pub = _unb64u(VAPID_PUBLIC);
  const jwk = { kty: "EC", crv: "P-256", d, x: _b64u(pub.subarray(1, 33)), y: _b64u(pub.subarray(33, 65)), ext: true };
  const key = await crypto.subtle.importKey("jwk", jwk, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  const head = _b64u(_enc.encode(JSON.stringify({ typ: "JWT", alg: "ES256" })));
  const body = _b64u(_enc.encode(JSON.stringify({ aud, exp: Math.floor(Date.now() / 1000) + 43200, sub: VAPID_SUBJECT })));
  const si = head + "." + body;
  const sig = new Uint8Array(await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key, _enc.encode(si)));
  return si + "." + _b64u(sig);
}
async function _encryptPush(payload, p256dhB64, authB64) {
  const ua_pub = _unb64u(p256dhB64), ua_auth = _unb64u(authB64);
  const asKey = await crypto.subtle.generateKey({ name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]);
  const as_pub = new Uint8Array(await crypto.subtle.exportKey("raw", asKey.publicKey));
  const uaKey = await crypto.subtle.importKey("raw", ua_pub, { name: "ECDH", namedCurve: "P-256" }, false, []);
  const ecdh = new Uint8Array(await crypto.subtle.deriveBits({ name: "ECDH", public: uaKey }, asKey.privateKey, 256));
  const prk = await _hkdf(ua_auth, ecdh, _cat(_enc.encode("WebPush: info\0"), ua_pub, as_pub), 32);
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const cek = await _hkdf(salt, prk, _enc.encode("Content-Encoding: aes128gcm\0"), 16);
  const nonce = await _hkdf(salt, prk, _enc.encode("Content-Encoding: nonce\0"), 12);
  const content = _cat(_enc.encode(payload), new Uint8Array([0x02]));
  const aes = await crypto.subtle.importKey("raw", cek, { name: "AES-GCM" }, false, ["encrypt"]);
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv: nonce }, aes, content));
  const header = _cat(salt, new Uint8Array([0, 0, 0x10, 0x00]), new Uint8Array([65]), as_pub);
  return _cat(header, ct);
}
// ── Zaščita javnih vnosov ───────────────────────────────────
// Push endpoint mora biti pravi naslov brskalniškega push strežnika: worker nanj pošilja POST z VAPID podpisom,
// poljuben URL bi bil odboj (reflection) in izrinil prave naročnike (seznam je omejen na 5000).
const PUSH_HOST_OK = [/^fcm\.googleapis\.com$/, /^android\.googleapis\.com$/, /(^|\.)push\.services\.mozilla\.com$/,
  /(^|\.)notify\.windows\.com$/, /(^|\.)push\.apple\.com$/];
function _pushSubOk(s) {
  try {
    if (!s || typeof s.endpoint !== "string" || s.endpoint.length > 1000 || !s.keys) return false;
    if (typeof s.keys.p256dh !== "string" || typeof s.keys.auth !== "string"
        || s.keys.p256dh.length > 200 || s.keys.auth.length > 100) return false;
    const u = new URL(s.endpoint);
    return u.protocol === "https:" && !u.port && PUSH_HOST_OK.some(r => r.test(u.hostname));
  } catch (_) { return false; }
}
// Primerjava skrivnosti v konstantnem času (ne razkrije dolžine ujemajočega se predpona prek časa odgovora).
function _safeEq(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let r = 0;
  for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}
// Omejitev po IP: vrne true, ko je meja presežena. KV ni atomaren (vzporedni klici lahko mejo malo presežejo) -- za
// blag ščit pred skriptami to zadošča, za kaj strožjega bi bil potreben Durable Object.
async function _ipLimited(env, request, name, max, ttl) {
  const kv = env?.COUNTER_KV; if (!kv) return false;
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const key = name + ":" + ip;
  const n = parseInt((await kv.get(key)) || "0") || 0;
  if (n >= max) return true;
  await kv.put(key, String(n + 1), { expirationTtl: ttl });
  return false;
}
// ── /jk-risbe/* — skupna galerija risb Ježkovega kviza (1. 1. 2027) ───────────
// Strežnik hrani samo ŠIFRIRANE zapise (ključ nastane iz gesla na napravi; glej jezkov-kviz/src/logic/cloud.ts) in
// zgoščeno vrednost žetona lastnika. Galerija je ena: prva naprava z geslom jo prevzame, vsi drugi žetoni dobijo 403.
//   GET/PUT /kljuc            zavit ključ galerije (PUT z `novi` = menjava gesla, samo s starim žetonom)
//   GET /seznam               [[id, različica, izbrisana]], število risb v košu
//   GET/PUT/DELETE /d/<id>    PUT ?v=&base=, DELETE ?base=: 409, če različica v oblaku ni `base` (nič se ne povozi)
//   POST /obnovi              vrne risbe iz koša (30 dni, čisti _jkPocistiKos)
const JK_PRE = "jk-risbe/", JK_D = JK_PRE + "d/", JK_KOS = JK_PRE + "kos/", JK_LASTNIK = JK_PRE + "lastnik.json";
const JK_MAX_BYTES = 3_000_000, JK_MAX_RISB = 600, JK_KOS_MS = 30 * 86400_000;
async function _jkList(r2, prefix) {
  const out = []; let cursor;
  do {
    const p = await r2.list({ prefix, cursor, include: ["customMetadata"] });
    out.push(...p.objects); cursor = p.truncated ? p.cursor : undefined;
  } while (cursor);
  return out;
}
async function _jkHash(s) {
  return [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)))].map(x => x.toString(16).padStart(2, "0")).join("");
}
async function _jkPocistiKos(env, now = Date.now()) {
  const r2 = env?.PHOTOS_R2; if (!r2) return 0;
  let n = 0;
  for (const o of await _jkList(r2, JK_KOS)) if (now - Number(o.customMetadata?.izbrisana || 0) > JK_KOS_MS) { await r2.delete(o.key); n++; }
  return n;
}
async function _jkRisbe(request, env, url) {
  const j = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" } });
  const r2 = env?.PHOTOS_R2; if (!r2) return j({ error: "ni shrambe" }, 503);
  const token = (request.headers.get("Authorization") || "").replace(/^Bearer /, "");
  if (!/^[0-9a-f]{64}$/.test(token)) return j({ error: "Nedovoljeno" }, 401);
  const h = await _jkHash(token), sub = url.pathname.slice("/jk-risbe".length), m = request.method;
  const lo = await r2.get(JK_LASTNIK), lastnik = lo ? JSON.parse(await lo.text()) : null;
  if (lastnik && !_safeEq(lastnik.h, h)) return j({ error: "Nedovoljeno" }, 403);

  if (sub === "/kljuc" && m === "GET") return lastnik ? j({ w: lastnik.w }) : j({ error: "prosto" }, 404);
  if (sub === "/kljuc" && m === "PUT") {
    let b = null; try { b = JSON.parse((await request.text()).slice(0, 2000)); } catch (_) {}
    if (typeof b?.w?.iv !== "string" || typeof b?.w?.data !== "string") return j({ error: "Neveljavno" }, 400);
    const w = { iv: b.w.iv, data: b.w.data };
    if (lastnik) {
      if (!/^[0-9a-f]{64}$/.test(b.novi || "")) return j({ ok: true });      // že prevzeta: ključa se brez menjave gesla ne zamenja
      await r2.put(JK_LASTNIK, JSON.stringify({ h: b.novi, w }));
      return j({ ok: true });
    }
    if (await _ipLimited(env, request, "jk_prevzem_rl", 5, 3600)) return j({ error: "Preveč poskusov" }, 429);
    await r2.put(JK_LASTNIK, JSON.stringify({ h, w }), { onlyIf: new Headers({ "If-None-Match": "*" }) });
    return j({ ok: true });
  }
  if (!lastnik) return j({ error: "Nedovoljeno" }, 403);

  if (sub === "/seznam" && m === "GET") {
    const d = (await _jkList(r2, JK_D)).map(o => [o.key.slice(JK_D.length), o.customMetadata?.v || "", o.customMetadata?.izbrisana ? 1 : 0]);
    return j({ d, kos: (await _jkList(r2, JK_KOS)).length });
  }
  if (sub === "/obnovi" && m === "POST") {
    let n = 0;
    for (const k of await _jkList(r2, JK_KOS)) {
      const key = JK_D + k.key.slice(JK_KOS.length), cur = await r2.head(key);
      if (!cur || cur.customMetadata?.izbrisana) {
        const o = await r2.get(k.key); if (!o) continue;
        await r2.put(key, await o.arrayBuffer(), { customMetadata: { v: o.customMetadata.v } }); n++;
      }
      await r2.delete(k.key);
    }
    return j({ n });
  }
  const id = (sub.match(/^\/d\/([a-z0-9]{6,40})$/) || [])[1];
  if (!id) return j({ error: "Ni najdeno" }, 404);
  const key = JK_D + id;
  if (m === "GET") {
    const o = await r2.get(key);
    if (!o || o.customMetadata?.izbrisana) return j({ error: "Ni najdeno" }, 404);
    return new Response(o.body, { headers: { ...CORS_ALLOWED, "Content-Type": "application/octet-stream", "Cache-Control": "no-store" } });
  }
  if (m !== "PUT" && m !== "DELETE") return j({ error: "Ni dovoljeno" }, 405);
  const base = url.searchParams.get("base") || "", cur = await r2.head(key);
  const curV = cur?.customMetadata?.v || "", izbrisana = !!cur?.customMetadata?.izbrisana;
  const pogoj = cur ? { etagMatches: cur.etag } : new Headers({ "If-None-Match": "*" });
  if (m === "DELETE") {
    if (!cur || izbrisana) return j({ ok: true });
    if (curV !== base) return j({ error: "Spremenjena drugje", v: curV }, 409);
    const o = await r2.get(key); if (!o) return j({ ok: true });
    if (o.etag !== cur.etag) return j({ error: "Spremenjena drugje" }, 409);
    const cas = String(Date.now());
    await r2.put(JK_KOS + id, await o.arrayBuffer(), { customMetadata: { v: curV, izbrisana: cas } });
    // nagrobnik: druge naprave iz njega vedo, da risbo odstranijo in je ne pošljejo znova
    const ok = await r2.put(key, "", { customMetadata: { v: curV, izbrisana: cas }, onlyIf: pogoj });
    return ok ? j({ ok: true }) : j({ error: "Spremenjena drugje" }, 409);
  }
  const v = url.searchParams.get("v") || "";
  if (!/^[a-z0-9-]{5,40}$/.test(v)) return j({ error: "Neveljavno" }, 400);
  if (cur && !izbrisana && curV === v) return j({ ok: true });                // ponovitev: odgovor se je prvič izgubil
  if (izbrisana || curV !== base) return j({ error: "Spremenjena drugje", v: curV }, 409);
  if (Number(request.headers.get("Content-Length") || 0) > JK_MAX_BYTES) return j({ error: "Prevelika" }, 413);
  const body = await request.arrayBuffer();
  if (body.byteLength < 40 || body.byteLength > JK_MAX_BYTES) return j({ error: "Prevelika ali prazna" }, 413);
  if (!cur && (await _jkList(r2, JK_D)).filter(o => !o.customMetadata?.izbrisana).length >= JK_MAX_RISB) return j({ error: "Polno" }, 507);
  const ok = await r2.put(key, body, { customMetadata: { v }, onlyIf: pogoj });
  return ok ? j({ ok: true }) : j({ error: "Spremenjena drugje" }, 409);
}
// Slovar igralcev na lestvici ima zgornjo mejo: sicer bi ga skripta z naključnimi id-ji napihnila do meje KV.
function _capPlayers(obj, max, better) {
  const keys = Object.keys(obj);
  if (keys.length <= max) return obj;
  keys.sort((a, b) => better(obj[a], obj[b]));
  const out = {}; for (const k of keys.slice(0, max)) out[k] = obj[k];
  return out;
}
async function _sendPush(env, sub, payloadObj) {
  const url = new URL(sub.endpoint);
  const jwt = await _vapidJWT(url.origin, env.VAPID_PRIVATE);  // env.VAPID_PRIVATE = skrivnost (d)
  const body = await _encryptPush(JSON.stringify(payloadObj), sub.keys.p256dh, sub.keys.auth);
  const res = await fetch(sub.endpoint, {
    method: "POST",
    headers: {
      "Authorization": "vapid t=" + jwt + ", k=" + VAPID_PUBLIC,
      "Content-Encoding": "aes128gcm",
      "Content-Type": "application/octet-stream",
      "TTL": "86400"
    },
    body
  });
  return res.status;
}
// Pošlji obvestilo naročnikom (počisti potekle). Vrne {sent, pruned}.
// Brez `filter` gre vsem; z njim samo tistim, ki mu ustrezajo — tako gredo
// obvestila za posamezno vas res le naročnikom te vasi. Potekle naročnine
// počistimo iz celotnega seznama, ne le iz izbranega podniza. `key` izbere
// seznam naročnin: privzeto meteorec.si, CRN_PUSH_KEY za crnivec.si.
// `payload` je lahko tudi funkcija naročnine — za obvestila, ki so za vsakega
// naročnika drugačna (osebni napovedni pragovi).
async function _pushAll(env, payload, filter, key = "push/subs.json") {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return { sent: 0, pruned: 0 };
  let subs = []; try { const o = await r2.get(key); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  const target = filter ? subs.filter(filter) : subs;
  const dead = [];
  await Promise.all(target.map(async s => {
    try { const st = await _sendPush(env, s, typeof payload === "function" ? payload(s) : payload); if (st === 404 || st === 410) dead.push(s.endpoint); }
    catch (_) {}
  }));
  if (dead.length) await r2.put(key, JSON.stringify(subs.filter(x => dead.indexOf(x.endpoint) === -1)), { httpMetadata: { contentType: "application/json" } });
  return { sent: target.length - dead.length, pruned: dead.length };
}

// ── Opozorila po ocenah (Web Push; strani »vreme za …« in /astma/) ──────────
// Obiskovalec si na strani izbere, KDAJ želi obvestilo: raven (npr. »odlično« ali »slabo ali slabše«) in dan (danes/jutri).
// Strežnik hrani samo naslovnico naročnine in pravila {page, op, lvl, when} -- do OCENE_MAX_RULES na napravo. Ocene dni
// piše Python (tools/day_score_common.py → data/vsakdan-ocene.json); worker jih samo bere, računa ne podvaja. Obvestilo
// gre ENKRAT na pravilo in ciljni dan (st[ključ] = datum), ne ob vsaki uri. Podatki, starejši od OCENE_MAX_AGE_H, ne sprožijo
// nič (cron javi napako prek _cronBeat). Ločen seznam kot migrena/gobe/crnivec; odjava ne odjavi brskalnika.
const OCENE_PUSH_KEY = "push/ocene-subs.json";
const OCENE_STATE = "push/ocene_state.json";
const OCENE_URL = "https://meteorec.si/data/vsakdan-ocene.json";
const OCENE_SITE = "https://meteorec.si";
const OCENE_MAX_RULES = 5;               // ↔ ALERT_MAX_RULES v tools/day_score_common.py (test_day_pages.py primerja)
const OCENE_MAX_AGE_H = 36;
const OCENE_EVERY_MS = 55 * 60 * 1000;
const OCENE_TIHO_OD = 22, OCENE_TIHO_DO = 7;

// Dve datoteki ocen: strani »vreme za …« (vsakdan-forecast.yml) in zimska opozorila (zima-forecast.yml). Ločeni sta zato, ker ju
// pišeta različna workflowa; vsaka stran dobi `generated` svoje datoteke, svežino pa presojamo po strani. Izpad ene datoteke
// druge ne zavre (zima pozimi, ostalo vse leto).
const OCENE_URLS = ["https://meteorec.si/data/vsakdan-ocene.json", "https://meteorec.si/data/zima-ocene.json"];

async function _oceneData() {
  const files = await Promise.all(OCENE_URLS.map(async url => {
    try {
      const r = await fetch(url, { cf: { cacheTtl: 1800, cacheEverything: true } });
      if (!r.ok) return null;
      const d = await r.json();
      return d && d.pages && d.generated ? d : null;
    } catch (_) { return null; }
  }));
  const ok = files.filter(Boolean);
  if (!ok.length) return null;
  const pages = {};
  for (const f of ok) for (const k of Object.keys(f.pages)) pages[k] = { ...f.pages[k], generated: f.generated };
  return { generated: ok.map(f => f.generated).sort()[0], pages };
}

// Vrne očiščen seznam pravil ali null, če katero ni veljavno (neznana stran, raven, dan).
function _oceneClean(data, rules) {
  if (!Array.isArray(rules)) return null;
  const out = [], seen = new Set();
  for (const r of rules.slice(0, OCENE_MAX_RULES)) {
    if (!r || typeof r !== "object") return null;
    const page = String(r.page || ""), op = r.op === "le" || r.op === "ge" ? r.op : null;
    const when = r.when === "danes" || r.when === "jutri" ? r.when : null, lvl = Number(r.lvl);
    if (!data.pages[page] || !op || !when || !Number.isInteger(lvl) || lvl < 0 || lvl > 3) return null;
    const key = page + "|" + op + lvl + "|" + when;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push({ page, op, lvl, when });
  }
  return out;
}

function _oceneDates(now) {
  const today = new Date(now).toLocaleDateString("sv-SE", { timeZone: "Europe/Ljubljana" });
  return { danes: today, jutri: new Date(Date.parse(today + "T12:00:00Z") + 864e5).toISOString().slice(0, 10) };
}

// Preveri pravila vsake naročnine proti ocenam in pošlje največ eno obvestilo na napravo (ostala pravila se omenijo).
async function _oceneNotify(env, data, now) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return { checked: 0, sent: 0, skipped: "ni shrambe ali VAPID" };
  const fresh = page => now - Date.parse(page.generated || data.generated) <= OCENE_MAX_AGE_H * 3600 * 1000;
  if (!Object.values(data.pages).some(fresh)) return { checked: 0, sent: 0, skipped: "ocene so stare" };
  let subs = []; try { const o = await r2.get(OCENE_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  const dates = _oceneDates(now);
  let sent = 0, changed = false; const dead = [];
  for (const sub of subs) {
    const st = sub.st || (sub.st = {}), hits = [];
    for (const rule of sub.rules || []) {
      const page = data.pages[rule.page]; if (!page || !fresh(page)) continue;   // stara stran ne sproži nič
      const target = dates[rule.when];
      const day = (page.days || []).find(d => d.date === target); if (!day) continue;
      const hit = rule.op === "le" ? day.lvl <= rule.lvl : day.lvl >= rule.lvl;
      const key = rule.page + "|" + rule.op + rule.lvl + "|" + rule.when;
      if (hit && st[key] !== target) hits.push({ rule, page, day, target, key });
    }
    if (!hits.length) continue;
    const h = hits[0];
    const wd = new Date(h.target + "T12:00:00Z").toLocaleDateString("sl-SI", { weekday: "long", timeZone: "UTC" });
    const why = (h.day.reasons || []).slice(0, 2).join("; ");
    const body = h.page.naslov + ": " + h.rule.when + " (" + wd + ") raven »" + h.page.levels[h.day.lvl] + "«" + (why ? ": " + why : "")
      + (hits.length > 1 ? ". In še " + (hits.length - 1) + (hits.length === 2 ? " tvoje opozorilo" : " tvojih opozoril") : "")
      + ". Modelska napoved, ne meritev.";
    try {
      const code = await _sendPush(env, sub, { title: "Meteorec · opozorilo", body, url: OCENE_SITE + h.page.url, tag: "ocene-" + h.rule.page, icon: "/icon-192.png" });
      if (code === 404 || code === 410) dead.push(sub.endpoint);
      else { sent++; for (const x of hits) st[x.key] = x.target; changed = true; }
    } catch (_) {}
  }
  if (dead.length || changed) await r2.put(OCENE_PUSH_KEY, JSON.stringify(subs.filter(x => dead.indexOf(x.endpoint) === -1)), { httpMetadata: { contentType: "application/json" } });
  return { checked: subs.length, sent, pruned: dead.length };
}

// ── Sevanje sosednje postaje (IREICA7, Varpolje): priča za preizkus »senzor IREICA1 stoji v senci« ──
// Model obzorja se na IREICA1 ne ujema (sevanje skoči mediano +126 min po izračunanem prvem žarku; CLAUDE.md, »Sonce v dolini«).
// Domneva je senca bližnjega objekta. Varpolje (~1,6 km, isto dno doline) objavlja sončno sevanje, a samo TRENUTNO vrednost,
// zato ga vsakih 5 minut zapišemo sami in `tools/eval_sonce_varpolje.py` primerja čas prvega žarka obeh postaj.
// Sosed je GOST: podatek gre samo v to primerjavo, ne v history.json, ne v učenje, ne na semafor. Berejo se TRIJE ključi
// (sevanje, UV, temperatura); notranjega bloka ne preberemo in ne shranimo (pravilo z vrha CLAUDE.md).
const VPS_KEY = "feedback/varpolje-solar.json";
const VPS_HOLD_MS = 72 * 3600000;            // worker hrani zadnje 3 dni; dnevni tek v repozitoriju jih prenese
const VPS_MAX_AGE_MS = 15 * 60000;           // posnetek, starejši od 15 min, ni meritev ob tem času
const VPS_HOUR_FROM = 4, VPS_HOUR_TO = 21;   // lokalna ura; ponoči sevanja ni, zapisov ne kopičimo
// Čista funkcija (tools/test_varpolje_solar.py): doda posnetek na konec seznama [t_unix, W/m², UV, °C] ali vrne null (ni novega).
function _vpsAppend(list, vp, nowMs) {
  const cur = vp && vp.current, upd = vp && vp.updated_utc ? Date.parse(vp.updated_utc) : NaN;
  if (!cur || !isFinite(upd) || nowMs - upd > VPS_MAX_AGE_MS) return null;
  const sol = Number(cur.solar_radiation_wm2);
  if (cur.solar_radiation_wm2 == null || !isFinite(sol) || sol < 0 || sol > 1600) return null;
  const t = Math.round(upd / 1000);
  const arr = Array.isArray(list) ? list.slice() : [];
  if (arr.length && arr[arr.length - 1][0] >= t) return null;       // isti (ali starejši) posnetek
  const uv = Number(cur.uv_index), tc = Number(cur.temp_c);
  arr.push([t, Math.round(sol * 10) / 10, cur.uv_index == null || !isFinite(uv) ? null : uv, cur.temp_c == null || !isFinite(tc) ? null : Math.round(tc * 10) / 10]);
  const from = Math.round((nowMs - VPS_HOLD_MS) / 1000);
  return arr.filter(x => x[0] >= from);
}
async function _cronVarpoljeSolar(env) {
  const r2 = env?.PHOTOS_R2; if (!r2) return { ok: false, reason: "ni shrambe" };
  const hourSI = Number(new Date().toLocaleString("en-GB", { timeZone: "Europe/Ljubljana", hour: "2-digit", hour12: false })) % 24;
  if (hourSI < VPS_HOUR_FROM || hourSI >= VPS_HOUR_TO) return;
  const res = await fetch(VARPOLJE_URL, { headers: { "Accept": "application/json" }, cf: { cacheTtl: 120 } });
  if (!res.ok) return { ok: false, reason: "Varpolje HTTP " + res.status };
  const vp = await res.json();
  let list = []; try { const o = await r2.get(VPS_KEY); list = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  const next = _vpsAppend(list, vp, Date.now());
  if (next) await r2.put(VPS_KEY, JSON.stringify(next), { httpMetadata: { contentType: "application/json" } });
}

// ── Kopija napovedi za /napoved-om ─────────────────────────
// Naslovnica in /tv/ bereta napoved prek /napoved-om. Živ klic je odvisen od izhoda vozlišča, zato cron zadnji uspešen
// odgovor hrani v R2 (en zapis na ~15 min, teža ~1,2 klica); točka ga vrne takoj, ob izpadu vira pa še do 3 h.
const OM_NAPOVED_URL = "https://api.open-meteo.com/v1/forecast?latitude=46.325779&longitude=14.921137"
  + "&hourly=temperature_2m,precipitation_probability,precipitation,weather_code,is_day"
  + "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,uv_index_max,wind_speed_10m_max"
  + "&timezone=Europe%2FLjubljana&forecast_days=8";
const OM_KOPIJA_KEY = "cache/napoved-om.json";
const OM_KOPIJA_OSVEZI_MS = 14 * 60 * 1000;
const OM_KOPIJA_SVEZA_MS = 25 * 60 * 1000;     // do sem brez živega klica
const OM_KOPIJA_MAX_MS = 3 * 60 * 60 * 1000;   // ista meja kot shramba v brskalniku (app.js, wx-cu-v1)
const OM_KOPIJA_JAVI_MS = 60 * 60 * 1000;      // /health javi napako šele, ko kopija zares zastari
async function _omNapoved(init) {
  const r = await fetch(OM_NAPOVED_URL, init || {});
  if (!r.ok) {
    let why = ""; try { why = String((await r.json()).reason || ""); } catch (_) {}
    throw new Error("HTTP " + r.status + (why ? ": " + why.slice(0, 120) : ""));
  }
  const j = await r.json();
  if (!j || !j.hourly || !j.daily) throw new Error("neznana oblika");
  return j;
}
async function _omKopija(env) {
  try {
    const o = await env?.PHOTOS_R2?.get(OM_KOPIJA_KEY);
    const k = o ? JSON.parse(await o.text()) : null;
    return k && k.ts && k.data && k.data.hourly && k.data.daily ? k : null;
  } catch (_) { return null; }
}
async function _cronNapovedOm(env) {
  const r2 = env?.PHOTOS_R2; if (!r2) return { ok: false, reason: "ni shrambe" };
  const now = Date.now(), prej = await _omKopija(env), age = prej ? now - prej.ts : Infinity;
  if (age < OM_KOPIJA_OSVEZI_MS) return true;
  try {
    const ctrl = new AbortController(); const tid = setTimeout(() => ctrl.abort(), 15000);
    const data = await _omNapoved({ signal: ctrl.signal }).finally(() => clearTimeout(tid));
    await r2.put(OM_KOPIJA_KEY, JSON.stringify({ ts: now, data }), { httpMetadata: { contentType: "application/json" } });
    return true;
  } catch (e) {
    return age < OM_KOPIJA_JAVI_MS ? true : { ok: false, reason: "Open-Meteo " + String((e && e.message) || e) };
  }
}

async function _cronCheckOcene(env) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return;
  const hourSI = Number(new Date().toLocaleString("en-GB", { timeZone: "Europe/Ljubljana", hour: "2-digit", hour12: false })) % 24;
  if (hourSI >= OCENE_TIHO_OD || hourSI < OCENE_TIHO_DO) return;
  let subs = []; try { const o = await r2.get(OCENE_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  if (!subs.length) return;                                   // brez naročnikov vira ne beremo
  let state = {}; try { const o = await r2.get(OCENE_STATE); state = o ? JSON.parse(await o.text()) : {}; } catch (_) {}
  const now = Date.now();
  if (now - (state._lastRun || 0) < OCENE_EVERY_MS) return;
  const data = await _oceneData();
  if (!data) return { ok: false, reason: "vsakdan-ocene.json ni dosegljiv" };
  const out = await _oceneNotify(env, data, now);
  await r2.put(OCENE_STATE, JSON.stringify({ _lastRun: now }), { httpMetadata: { contentType: "application/json" } });
  return out && out.skipped ? { ok: false, reason: out.skipped } : true;
}

// ── Snegofili alarm (Web Push, /snegofili/) ────────────────
// Obiskovalec izbere do SG_MAX_RULES pravil {id točke, prag v cm}: obvestilo, ko model za tisto točko napove vsaj toliko NOVEGA snega v
// naslednjih 24 h. Ocene piše Python (tools/snegofili_data.py → data/snegofili.json, `next24_cm`); worker jih samo bere, računa ne podvaja.
// Ločen seznam naročnin (push/snegofili-subs.json, kot migrena, nebo, gobe); odjava ne odjavi brskalnika. Obvestilo gre ob PREHODU čez prag
// (ponovno šele ko napoved pade pod SG_RESET_FRAC praga in po SG_COOLDOWN_MS), največ eno na napravo na tik (ostala pravila se omenijo).
// Modelska ocena iz padavin in meje sneženja, ne meritev, ne plazovni bilten in ne nasvet za turo -- besedilo to pove. Podatki starejši od
// SG_MAX_AGE_H ne sprožijo nič. Ponoči (SG_TIHO_OD–SG_TIHO_DO) se ne pošilja. Prag-izbire ↔ `step()` v snegofili/snegofili.js (5/15/30 cm).
// Poleg pravil je izbirna kljukica »sneži kjerkoli v Sloveniji« (`slo: true` na naročnini, lahko brez pravil): obvestilo ob PREHODU iz »nikjer«
// v »sneži«. Vir je snežna karta ICON-D2 (_snegKarta(), mreža 0,1°, ista kot /zima/snezna-karta/), ne Snegofilov seznam točk: seznam je
// dnevni posnetek (zima-forecast.yml teče enkrat na dan), karta se obnovi vsake 3 ure. Šteje samo mreža NOTRI v Sloveniji (SG_SLO_MASK) in
// sneži šele, ko ima vsaj SG_SLO_MIN_CELLS celic vsaj 0,1 cm/h v kateri od naslednjih SG_SLO_HOURS ur (ena celica je lahko šum modela).
// SG_SLO_MASK je namerna podvojitev obrisa SLO_POLY iz app.js (celice, katerih središče je v obrisu): preverja tools/test_snegofili_alarm.mjs.
const SG_PUSH_KEY = "push/snegofili-subs.json";
const SG_STATE = "push/snegofili_state.json";
const SG_URL = "https://meteorec.si/data/snegofili.json";
const SG_PAGE_URL = "https://meteorec.si/snegofili/";
const SG_MAX_RULES = 3;
const SG_CM_ALLOWED = [5, 15, 30];
const SG_MAX_AGE_H = 36;
const SG_EVERY_MS = 55 * 60 * 1000;
const SG_COOLDOWN_MS = 12 * 3600 * 1000;
const SG_RESET_FRAC = 0.5;
const SG_TIHO_OD = 22, SG_TIHO_DO = 7;
const SG_SLO_MIN_CELLS = 3;            // celic z ≥ 0,1 cm/h v isti uri
const SG_SLO_HOURS = 3;                // gleda ure, ki pokrijejo naslednje 3 ure
const SG_SLO_MAX_AGE_MS = 4 * 3600 * 1000;   // karta starejša od tega ne sproži nič (rok karte SK_TTL_MS + ura rezerve)
const SG_SLO_COOLDOWN_MS = 12 * 3600 * 1000;
const SG_SLO_CELL_KM2 = 85;            // 0,1° × 0,1° pri 46° N
const SG_SLO_URL = "https://meteorec.si/zima/snezna-karta/";
// Mreža 35 × 16 (MK_NX × MK_NY), vrstice od juga proti severu, stolpci od zahoda proti vzhodu; 1 = središče celice je v Sloveniji.
const SG_SLO_MASK = [
  "00000000000000000000000000000000000",
  "00011110111000011111100000000000000",
  "00000011111110111111000000000000000",
  "00000011111111111111000000000000000",
  "00001111111111111111110000000000000",
  "00001111111111111111111100000000000",
  "00111111111111111111111110000000000",
  "00011111111111111111111100000000000",
  "00011111111111111111111100000000000",
  "01111111111111111111111111100000000",
  "00011111111111111111111111111100000",
  "00000110000000011111111111111100100",
  "00000000000000001111111111111111000",
  "00000000000000000000000011101110000",
  "00000000000000000000000000011110000",
  "00000000000000000000000000000000000"
];

async function _sgData() {
  try {
    const r = await fetch(SG_URL, { cf: { cacheTtl: 1800, cacheEverything: true } });
    if (!r.ok) return null;
    const d = await r.json();
    return d && Array.isArray(d.tocke) && d.generated_at ? d : null;
  } catch (_) { return null; }
}

// ── Sličice Windy kamer (/windy-thumb) ─────────────────────────────────────────────────────────────────────────────
// Windy Webcams API v3 (ključ: secret WINDY_API_KEY) vrne sličico z začasnim žetonom (brezplačni ključ: 10 min), zato
// naslova sličice ni mogoče zapisati v podatke. Worker jo prebere, rezultat drži 8 min v pomnilniku izolata (brez KV) in
// jo vrne odjemalcu. Dovoljene so SAMO kamere s seznama točk (`data/snegofili-tocke.json`, vdelava Windy): sicer bi
// poljuben id porabil kvoto ključa. Windyjev klic gre največ enkrat na 8 min na kamero ne glede na obisk.
const WINDY_TOCKE_URLS = ["https://meteorec.si/data/snegofili-tocke.json", "https://meteorec.si/data/snegofili-svet-tocke.json"];
const WINDY_THUMB_TTL_MS = 8 * 60 * 1000, WINDY_THUMB_ERR_MS = 60 * 1000, WINDY_IDS_TTL_MS = 60 * 60 * 1000;
const _windyThumbCache = new Map();
let _windyIds = null;

function _windyEmbedId(s) {
  const m = /^https:\/\/webcams\.windy\.com\/webcams\/public\/embed\/player\/(\d{1,12})\//.exec(String(s || ""));
  return m ? m[1] : null;
}
async function _windyAllowedIds() {
  if (_windyIds && Date.now() - _windyIds.ts < WINDY_IDS_TTL_MS) return _windyIds.set;
  try {
    const set = new Set();
    let okAny = false;
    for (const url of WINDY_TOCKE_URLS) {
      try {
        const r = await fetch(url, { cf: { cacheTtl: 1800, cacheEverything: true } });
        if (!r.ok) continue;
        const d = await r.json();
        okAny = true;
        for (const t of (d && d.tocke) || []) for (const c of (t.kamere || [])) { const id = _windyEmbedId(c && c.embed); if (id) set.add(id); }
      } catch (_) { /* en seznam lahko manjka, drugi velja naprej */ }
    }
    if (!okAny) return _windyIds ? _windyIds.set : null;
    _windyIds = { ts: Date.now(), set };
    return set;
  } catch (_) { return _windyIds ? _windyIds.set : null; }
}
// Windy vrne sličice kot https naslove na Windyjevih domenah; vse drugo se zavrže.
function _windyImgOk(u) {
  try { const x = new URL(u); return x.protocol === "https:" && /(^|\.)windy\.com$/.test(x.hostname) ? x.href : null; } catch (_) { return null; }
}
async function _windyThumb(env, id) {
  const hit = _windyThumbCache.get(id);
  if (hit && Date.now() < hit.until) return hit.body;
  let body;
  try {
    const r = await fetch("https://api.windy.com/webcams/api/v3/webcams/" + id + "?lang=en&include=images", {
      headers: { "x-windy-api-key": env.WINDY_API_KEY, "Accept": "application/json" },
    });
    if (!r.ok) body = { error: "windy_" + r.status };
    else {
      const d = await r.json(), cur = (d && d.images && d.images.current) || {};
      const preview = _windyImgOk(cur.preview), thumb = _windyImgOk(cur.thumbnail);
      body = preview || thumb ? { id, preview, thumbnail: thumb } : { error: "no_image" };
    }
  } catch (_) { body = { error: "fetch" }; }
  _windyThumbCache.set(id, { body, until: Date.now() + (body.error ? WINDY_THUMB_ERR_MS : WINDY_THUMB_TTL_MS) });
  if (_windyThumbCache.size > 200) _windyThumbCache.delete(_windyThumbCache.keys().next().value);
  return body;
}

// Vrne očiščen seznam pravil ali null, če katero ni veljavno (neznana točka ali prag).
function _sgClean(data, rules) {
  if (!Array.isArray(rules)) return null;
  const ids = new Set((data.tocke || []).map(t => t.id)), out = [], seen = new Set();
  for (const r of rules.slice(0, SG_MAX_RULES)) {
    if (!r || typeof r !== "object") return null;
    const id = String(r.id || ""), cm = Number(r.cm);
    if (!ids.has(id) || SG_CM_ALLOWED.indexOf(cm) < 0) return null;
    const key = id + "|" + cm;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push({ id, cm });
  }
  return out;
}

function _sgText(pt, cm) {
  const n = Math.round(pt.next24_cm), mm = String(Math.round(pt.next24_mm * 10) / 10).replace(".", ",");
  return pt.ime + " (" + Math.round(pt.elevation_m) + " m): po modelu naslednjih 24 h okoli " + n + " cm novega snega (tvoj prag " + cm + " cm; padavin " + mm + " mm). Modelska ocena iz padavin in meje sneženja, ne meritev; ni plazovni bilten.";
}

async function _sgNotify(env, data, now) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return { checked: 0, sent: 0, skipped: "ni shrambe ali VAPID" };
  if (!(now - Date.parse(data.generated_at) <= SG_MAX_AGE_H * 3600 * 1000)) return { checked: 0, sent: 0, skipped: "snegofili so stari" };
  let subs = []; try { const o = await r2.get(SG_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  const byId = new Map((data.tocke || []).map(t => [t.id, t]));
  let sent = 0, changed = false; const dead = [];
  for (const sub of subs) {
    const st = sub.st || (sub.st = {}), hits = [];
    for (const rule of sub.rules || []) {
      const pt = byId.get(rule.id); if (!pt || typeof pt.next24_cm !== "number") continue;
      const key = rule.id + "|" + rule.cm, s = st[key] || (st[key] = { over: false, last: 0 });
      if (pt.next24_cm >= rule.cm) {
        if (!s.over) { s.over = true; changed = true; if (now - (s.last || 0) > SG_COOLDOWN_MS) hits.push({ rule, pt, s }); }
      } else if (s.over && pt.next24_cm < rule.cm * SG_RESET_FRAC) { s.over = false; changed = true; }
    }
    if (!hits.length) continue;
    const h = hits[0];
    const body = _sgText(h.pt, h.rule.cm) + (hits.length > 1 ? " In še " + (hits.length - 1) + (hits.length === 2 ? " tvoje opozorilo." : " tvoji opozorili.") : "");   // največ 3 pravila: 1 ali 2 dodatni
    try {
      const code = await _sendPush(env, sub, { title: "Snegofili: sneg", body, url: SG_PAGE_URL, tag: "snegofili-" + h.rule.id, icon: "/icon-192.png" });
      if (code === 404 || code === 410) dead.push(sub.endpoint);
      else { sent++; for (const x of hits) x.s.last = now; changed = true; }
    } catch (_) {}
  }
  if (dead.length || changed) await r2.put(SG_PUSH_KEY, JSON.stringify(subs.filter(x => dead.indexOf(x.endpoint) === -1)), { httpMetadata: { contentType: "application/json" } });
  return { checked: subs.length, sent, pruned: dead.length };
}

// Povzetek karte za naslednje SG_SLO_HOURS ur. Vrednost z žigom T velja za (T−1 h, T]; k-ti korak ima žig t0 + (k+1) h, zato se ure izberejo po
// žigu in ne po indeksu (karta je lahko stara do SG_SLO_MAX_AGE_MS). Vrne {active, cells, maxCmH, lowM, hours}; active = vsaj ena ura s
// ≥ SG_SLO_MIN_CELLS celicami, povzetek je samo za take ure.
function _sgSloSummary(karta, now) {
  const none = { active: false, cells: 0, maxCmH: 0, lowM: null, hours: 0 };
  if (!karta || !Array.isArray(karta.sn) || !(karta.nx > 0) || !(karta.ny > 0) || !(karta.t0 > 0)) return none;
  const inSlo = (idx) => { const row = SG_SLO_MASK[Math.floor(idx / karta.nx)]; return !!row && row[idx % karta.nx] === "1"; };
  const seen = new Set(); let maxV = 0, low = null, hours = 0;
  for (let k = 0; k < karta.sn.length; k++) {
    const stamp = karta.t0 + (k + 1) * 3600000;
    if (!(stamp > now && stamp < now + (SG_SLO_HOURS + 1) * 3600000)) continue;
    const row = karta.sn[k] || [], hit = [];
    for (let i = 0; i < row.length; i++) if (typeof row[i] === "number" && row[i] >= 1 && inSlo(i)) hit.push(i);
    if (hit.length < SG_SLO_MIN_CELLS) continue;
    hours++;
    for (const i of hit) {
      seen.add(i); if (row[i] > maxV) maxV = row[i];
      const z = karta.z && karta.z[i]; if (typeof z === "number" && (low === null || z < low)) low = z;
    }
  }
  return { active: hours > 0, cells: seen.size, maxCmH: maxV / 10, lowM: low, hours };
}

function _sgSloText(sm) {
  const km2 = Math.round(sm.cells * SG_SLO_CELL_KM2 / 10) * 10, mx = String(Math.round(sm.maxCmH * 10) / 10).replace(".", ",");
  return "Po modelu ICON-D2 v naslednjih urah sneži v Sloveniji: približno " + km2 + " km², najmočneje okoli " + mx + " cm/h"
    + (sm.lowM == null ? "" : ", najnižje na višini modelske celice okoli " + Math.round(sm.lowM / 10) * 10 + " m") + ". Modelska ocena, ne meritev in ne uradno opozorilo.";
}

// Naročnikom s `slo` pošlje obvestilo ob prehodu »nikjer« → »sneži«; stanje je st.slo = {over, last}. Karta starejša od SG_SLO_MAX_AGE_MS ne sproži
// nič (in ne ponastavi stanja: neznano ni »ne sneži«).
async function _sgSloNotify(env, karta, now) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return { checked: 0, sent: 0, skipped: "ni shrambe ali VAPID" };
  if (!karta || !(now - karta.generated <= SG_SLO_MAX_AGE_MS)) return { checked: 0, sent: 0, skipped: "snežna karta je stara" };
  let subs = []; try { const o = await r2.get(SG_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  const targets = subs.filter(x => x && x.slo === true);
  if (!targets.length) return { checked: 0, sent: 0 };
  const sm = _sgSloSummary(karta, now);
  let sent = 0, changed = false; const dead = [];
  for (const sub of targets) {
    const st = sub.st || (sub.st = {}), s = st.slo || (st.slo = { over: false, last: 0 });
    if (!sm.active) { if (s.over) { s.over = false; changed = true; } continue; }
    if (s.over) continue;
    s.over = true; changed = true;
    if (now - (s.last || 0) <= SG_SLO_COOLDOWN_MS) continue;
    try {
      const code = await _sendPush(env, sub, { title: "Snegofili: sneži v Sloveniji", body: _sgSloText(sm), url: SG_SLO_URL, tag: "snegofili-slo", icon: "/icon-192.png" });
      if (code === 404 || code === 410) dead.push(sub.endpoint);
      else { sent++; s.last = now; }
    } catch (_) { s.over = false; }   // neuspel poskus: ob naslednjem tiku znova
  }
  if (dead.length || changed) await r2.put(SG_PUSH_KEY, JSON.stringify(subs.filter(x => dead.indexOf(x.endpoint) === -1)), { httpMetadata: { contentType: "application/json" } });
  return { checked: targets.length, sent, pruned: dead.length, active: sm.active };
}

async function _cronCheckSnegofili(env) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return;
  const hourSI = Number(new Date().toLocaleString("en-GB", { timeZone: "Europe/Ljubljana", hour: "2-digit", hour12: false })) % 24;
  if (hourSI >= SG_TIHO_OD || hourSI < SG_TIHO_DO) return;
  let subs = []; try { const o = await r2.get(SG_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  if (!subs.length) return;                                   // brez naročnikov vira ne beremo
  let state = {}; try { const o = await r2.get(SG_STATE); state = o ? JSON.parse(await o.text()) : {}; } catch (_) {}
  const now = Date.now();
  if (now - (state._lastRun || 0) < SG_EVERY_MS) return;
  const data = await _sgData();
  let reason = null;
  if (!data) reason = "snegofili.json ni dosegljiv";
  else { const out = await _sgNotify(env, data, now); if (out && out.skipped) reason = out.skipped; }
  if (subs.some(x => x && x.slo === true)) {                  // »sneži kjerkoli v Sloveniji«: karta ICON-D2, neodvisna od posnetka točk
    let karta = null; try { karta = await _snegKarta(env); } catch (_) {}
    const o2 = await _sgSloNotify(env, karta, now);
    if (o2 && o2.skipped && !reason) reason = o2.skipped;
  }
  await r2.put(SG_STATE, JSON.stringify({ _lastRun: now }), { httpMetadata: { contentType: "application/json" } });
  return reason ? { ok: false, reason } : true;
}

// ── Nebo alarm (Web Push, /nebo-nocoj/) ────────────────────
// Izbirna obvestila z LOČENIM seznamom naročnin (push/nebo-subs.json, kot migrena, crnivec in gobe): (1) vrh roja utrinkov, kadar
// nočna oblačnost ni visoka; (2) možen polarni sij: napovedani Kp ≥ 7 IN nočna oblačnost < 70 %. Splošni alarm za sij
// (_cronCheckAurora) gre vsem naročnikom, bere samo opazovani Kp in oblačnosti ne pozna; ta gre samo tistim, ki so ga vklopili,
// ima oblačnost in isti `tag` ("wx-aurora"), da se obvestili na isti napravi ne podvojita. Največ eno obvestilo na vrsto in večer.
// Pravila in konstante so namerna podvojitev nebo-nocoj/nebo.js (tools/test_nebo_alarm.mjs jih primerja s tisto kodo).
// Ocena, ne obljuba: brez podatka o oblačnosti se ne pošlje nič. Pošilja se samo zvečer (NEBO_OD–NEBO_DO po lokalnem času).
const NEBO_PUSH_KEY = "push/nebo-subs.json";
const NEBO_PUSH_STATE = "push/nebo_state.json";
const NEBO_PAGE_URL = "https://meteorec.si/nebo-nocoj/";
const NEBO_KP_LIMIT = 7;
const NEBO_CLOUD_NO = 70;            // nočna oblačnost (%) od tod naprej: neba ne bo videti
const NEBO_EVERY_MS = 55 * 60 * 1000;
const NEBO_OD = 17, NEBO_DO = 23;
const NEBO_SYN = 29.530588853, NEBO_NEW0 = Date.UTC(2000, 0, 6, 18, 14);
const NEBO_SHOWERS = [
  { id: "leonidi", name: "Leonidi", peak: [11, 17], zhr: 15 },
  { id: "geminidi", name: "Geminidi", peak: [12, 14], zhr: 150 },
  { id: "ursidi", name: "Ursidi", peak: [12, 22], zhr: 10 },
  { id: "kvadrantidi", name: "Kvadrantidi", peak: [1, 3], zhr: 110 },
];

function _nebMoon(ms) {
  const ph = (((ms - NEBO_NEW0) / 864e5) % NEBO_SYN + NEBO_SYN) % NEBO_SYN / NEBO_SYN;
  return (1 - Math.cos(2 * Math.PI * ph)) / 2;
}
// Največji napovedani Kp od zdaj −3 h do +24 h. NOAA vrstice so lahko seznami [čas, kp, …] z glavo ali objekti {time_tag, kp}.
function _nebKpMax(rows, now) {
  let mx = null;
  for (const r of (Array.isArray(rows) ? rows : [])) {
    let t, v;
    if (Array.isArray(r)) { t = r[0]; v = r[1]; } else if (r && typeof r === "object") { t = r.time_tag; v = r.kp; } else continue;
    const s = String(t).replace(" ", "T"), ts = Date.parse(/Z$/.test(s) ? s : s + "Z"), k = parseFloat(v);
    if (isNaN(ts) || isNaN(k)) continue;
    if (ts >= now - 3 * 3600e3 && ts <= now + 24 * 3600e3 && (mx == null || k > mx)) mx = k;
  }
  return mx;
}
function _nebAddDay(d) { const x = new Date(d + "T12:00:00Z"); x.setUTCDate(x.getUTCDate() + 1); return x.toISOString().slice(0, 10); }
function _nebLocalDate(now) { return new Date(now).toLocaleDateString("en-CA", { timeZone: "Europe/Ljubljana" }); }
// Povprečna oblačnost v nočnih urah (20–5) za večer `localDate`; `h` = hourly Open-Meteo v lokalnem času (timezone=Europe/Ljubljana).
function _nebCloud(h, localDate) {
  const t = (h && h.time) || [], c = (h && h.cloud_cover) || [], next = _nebAddDay(localDate);
  let s = 0, n = 0;
  for (let i = 0; i < t.length; i++) {
    if (c[i] == null) continue;
    const day = String(t[i]).slice(0, 10), hr = Number(String(t[i]).slice(11, 13));
    if ((day === localDate && hr >= 20) || (day === next && hr <= 5)) { s += c[i]; n++; }
  }
  return n ? s / n : null;
}
function _nebShowerTonight(localDate) {
  const mo = Number(localDate.slice(5, 7)), d = Number(localDate.slice(8, 10));
  return NEBO_SHOWERS.find(s => s.peak[0] === mo && s.peak[1] === d) || null;
}

// Presodi vsako naročnino in pošlje obvestila. `inp` = { kp, cloud }; kp je lahko null (roji so neodvisni od Kp).
async function _nebNotify(env, inp, now) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return { checked: 0, sent: 0, skipped: "ni shrambe ali VAPID" };
  let subs = []; try { const o = await r2.get(NEBO_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  const { kp, cloud } = inp || {};
  if (cloud == null) return { checked: subs.length, sent: 0, skipped: "ni napovedi oblačnosti" };
  const date = _nebLocalDate(now), cl = Math.round(cloud);
  const sijGo = kp != null && kp >= NEBO_KP_LIMIT && cloud < NEBO_CLOUD_NO;
  const shower = _nebShowerTonight(date), showerGo = !!shower && cloud < NEBO_CLOUD_NO;
  let payloads = {};
  if (sijGo) payloads.sij = { title: "Polarni sij nocoj?", body: "Napovedan Kp " + String(Math.round(kp * 10) / 10).replace(".", ",") + " in nočna oblačnost " + cl + " %: ob jasnem nebu poglej proti severu, nizko nad obzorjem. Modelska napoved, ne obljuba.", url: NEBO_PAGE_URL, tag: "wx-aurora", icon: "/icon-192.png" };
  if (showerGo) {
    const mp = _nebMoon(Date.UTC(Number(date.slice(0, 4)), Number(date.slice(5, 7)) - 1, Number(date.slice(8, 10)), 22));
    payloads.roji = { title: "Nocoj vrh roja: " + shower.name, body: "Do " + shower.zhr + " utrinkov na uro ob idealnih pogojih (ZHR, IMO); v resnici bistveno manj. Luna je " + Math.round(mp * 100) + " % osvetljena (" + (mp > 0.5 ? "moti" : "ne moti") + "), nočna oblačnost " + cl + " %.", url: NEBO_PAGE_URL, tag: "nebo-roj", icon: "/icon-192.png" };
  }
  let sent = 0, changed = false; const dead = [];
  for (const sub of subs) {
    const st = sub.st || (sub.st = {});
    for (const key of ["sij", "roji"]) {
      if (!sub[key] || !payloads[key] || st[key] === date) continue;
      try {
        const code = await _sendPush(env, sub, payloads[key]);
        if (code === 404 || code === 410) { dead.push(sub.endpoint); break; }
        sent++; st[key] = date; changed = true;
      } catch (_) {}
    }
  }
  if (dead.length || changed) {
    await r2.put(NEBO_PUSH_KEY, JSON.stringify(subs.filter(x => dead.indexOf(x.endpoint) === -1)), { httpMetadata: { contentType: "application/json" } });
  }
  return { checked: subs.length, sent, pruned: dead.length, sijGo, showerGo };
}

async function _cronCheckNebo(env) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return;
  const hourSI = Number(new Date().toLocaleString("en-GB", { timeZone: "Europe/Ljubljana", hour: "2-digit", hour12: false })) % 24;
  if (hourSI < NEBO_OD || hourSI >= NEBO_DO) return;
  // Brez naročnikov virov ne kličemo.
  let subs = []; try { const o = await r2.get(NEBO_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  if (!subs.length) return;
  let state = {}; try { const o = await r2.get(NEBO_PUSH_STATE); state = o ? JSON.parse(await o.text()) : {}; } catch (_) {}
  const now = Date.now();
  if (now - (state._lastRun || 0) < NEBO_EVERY_MS) return;   // približno enkrat na uro
  const get = async url => {
    const ctrl = new AbortController(); const tid = setTimeout(() => ctrl.abort(), 10000);
    const res = await fetch(url, { signal: ctrl.signal, headers: { "User-Agent": "Meteorec-nebo/1.0" } }).finally(() => clearTimeout(tid));
    if (!res.ok) throw new Error("HTTP " + res.status);
    return res.json();
  };
  let kp = null, cloud = null;
  try { kp = _nebKpMax(await get("https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json"), now); } catch (_) { kp = null; }
  try {
    const j = await get("https://api.open-meteo.com/v1/forecast?latitude=46.3258&longitude=14.9211&hourly=cloud_cover&timezone=Europe%2FLjubljana&forecast_days=2");
    cloud = _nebCloud(j.hourly, _nebLocalDate(now));
  } catch (e) { return { ok: false, reason: "Open-Meteo: " + String((e && e.message) || e) }; }
  const out = await _nebNotify(env, { kp, cloud }, now);
  await r2.put(NEBO_PUSH_STATE, JSON.stringify({ _lastRun: now }), { httpMetadata: { contentType: "application/json" } });
  return out && out.skipped ? { ok: false, reason: out.skipped } : true;
}

// ── Elektrika (/elektrika/): cena za dan vnaprej in obvestilo o najcenejšem oknu ──
// Vir: Energy-Charts (Fraunhofer ISE), cona SI. Licenca je zapisana v odgovoru in se razlikuje po conah: cene objavimo SAMO, če je CC BY 4.0
// (»private and internal use« ne sme ven). Meja vira je 2 klica na minuto; cron kliče le, ko manjka danes ali (od 13. ure) jutri, največ na 15 min.
// Obiskovalec vira nikoli ne sproži. Okno je strnjenih 1–4 ur z najnižjo vsoto borza + omrežnina za energijo (brez DDV in pribitka dobavitelja).
const EL_KEY = "cache/elektrika.json";
const EL_PUSH_KEY = "push/elektrika-subs.json";
const EL_PAGE_URL = "https://meteorec.si/elektrika/";
const EL_UR = [1, 2, 3, 4];
const EL_POSKUS_MS = 14 * 60 * 1000;
const EL_VECER_OD = 18, EL_VECER_DO = 22;                       // obvestilo za jutri
const EL_PRED_MS = 20 * 60 * 1000, EL_PO_MS = 10 * 60 * 1000;   // obvestilo ob začetku okna
// <elektrika-jedro> Isti blok je v elektrika/elektrika.js in worker.js: spremeni oba (tools/test_elektrika.mjs primerja besedilo).
// Časovni bloki omrežnine od 1. 1. 2027 (Ur. l. RS 76/25) in postavke za energijo za leto 2027 (Agencija za energijo, c/kWh brez DDV).
const EL_BLOKI = [[6, 3, 5, 4, 5], [12, 1, 3, 3, 4], [17, 2, 4, 4, 5], [20, 1, 3, 3, 4], [22, 2, 3, 3, 4], [24, 3, 5, 4, 5]];   // [do ure, delavnik višja, delavnik nižja, prost višja, prost nižja]
const EL_POSTAVKE = { 2027: [0, 2.174, 2.114, 1.969, 1.626, 1.886] };   // leto → [_, blok 1 … blok 5]; novo leto = nova vrstica
const EL_PRAZNIKI = ["01-01", "01-02", "02-08", "04-27", "05-01", "05-02", "06-25", "08-15", "10-31", "11-01", "12-25", "12-26"];
function _elPlusDan(d, n) { return new Date(Date.parse(d + "T12:00:00Z") + n * 864e5).toISOString().slice(0, 10); }
function _elVelikaNoc(l) {
  const a = l % 19, b = Math.floor(l / 100), c = l % 100, e = (19 * a + b - Math.floor(b / 4) - Math.floor((b - Math.floor((b + 8) / 25) + 1) / 3) + 15) % 30;
  const f = (32 + 2 * (b % 4) + 2 * Math.floor(c / 4) - e - (c % 4)) % 7, g = e + f - 7 * Math.floor((a + 11 * e + 22 * f) / 451) + 114;
  return l + "-" + String(Math.floor(g / 31)).padStart(2, "0") + "-" + String(g % 31 + 1).padStart(2, "0");
}
function _elProst(d) {
  const t = new Date(d + "T12:00:00Z").getUTCDay();
  return t === 0 || t === 6 || EL_PRAZNIKI.includes(d.slice(5)) || d === _elPlusDan(_elVelikaNoc(Number(d.slice(0, 4))), 1);
}
function _elBlok(d, h) {
  const m = Number(d.slice(5, 7)), visja = m >= 11 || m <= 2;
  return EL_BLOKI.find(v => h < v[0])[(_elProst(d) ? 3 : 1) + (visja ? 0 : 1)];
}
// Postavka omrežnine za energijo; za leto brez vpisanih postavk 0 (takrat šteje samo cena na borzi).
function _elOmreznina(d, h) { const p = EL_POSTAVKE[d.slice(0, 4)]; return p ? p[_elBlok(d, h)] : 0; }
function _elLokalno(ms) {
  const s = new Date(ms).toLocaleString("sv-SE", { timeZone: "Europe/Ljubljana" });
  return { d: s.slice(0, 10), h: Number(s.slice(11, 13)) };
}
// [[unix s, EUR/MWh], …] (15 ali 60 min) → ure {ms, d, h, borza, cena} v c/kWh; cena = borza + omrežnina za energijo.
function _elUre(tocke) {
  const m = new Map();
  for (const [s, p] of tocke || []) {
    if (typeof s !== "number" || typeof p !== "number" || !isFinite(p)) continue;
    const k = Math.floor(s / 3600) * 3600e3, x = m.get(k) || [0, 0];
    x[0] += p; x[1]++; m.set(k, x);
  }
  return [...m].sort((a, b) => a[0] - b[0]).map(([ms, x]) => {
    const l = _elLokalno(ms), borza = x[0] / x[1] / 10;
    return { ms, d: l.d, h: l.h, borza, cena: borza + _elOmreznina(l.d, l.h) };
  });
}
// Cel dan ima 24 ur, ob premiku ure 23 ali 25.
function _elImaDan(ure, d) { return ure.filter(u => u.d === d).length >= 23; }
// Najcenejše strnjeno okno `n` ur v dnevu `d`; noc = false: samo med 6. in 22. uro; odMs: ure, ki so že mimo, ne štejejo.
function _elOkno(ure, d, n, noc, odMs) {
  const u = ure.filter(x => x.d === d && (noc || (x.h >= 6 && x.h < 22)) && !(odMs && x.ms + 3600e3 <= odMs));
  let naj = null;
  for (let i = 0; i + n <= u.length; i++) {
    if (u[i + n - 1].ms - u[i].ms !== (n - 1) * 3600e3) continue;
    let s = 0, b = 0;
    for (let j = i; j < i + n; j++) { s += u[j].cena; b += u[j].borza; }
    if (!naj || s / n < naj.cena - 1e-9) naj = { od: u[i].ms, do: u[i].ms + n * 3600e3, hOd: u[i].h, hDo: u[i + n - 1].h + 1, cena: s / n, borza: b / n };
  }
  return naj;
}
function _elRazpon(o) { return "od " + o.hOd + ". do " + o.hDo + ". ure"; }
function _elSt(x) { return (Math.round(x * 10) / 10).toFixed(1).replace(".", ",").replace("-", "−"); }
// </elektrika-jedro>
async function _elBeri(env, kljuc, prazno) { try { const o = await env?.PHOTOS_R2?.get(kljuc); return o ? JSON.parse(await o.text()) : prazno; } catch (_) { return prazno; } }
async function _elPisi(env, kljuc, v) { await env.PHOTOS_R2.put(kljuc, JSON.stringify(v), { httpMetadata: { contentType: "application/json" } }); }
function _elLicencaOk(s) { return /CC[ -]BY[ -]4\.0|creativecommons\.org\/licenses\/by\/4\.0/i.test(String(s || "")) && !/private|internal/i.test(String(s)); }
// Odgovor v1 /price: { license_info, unix_seconds: […], price: […], unit }.
function _elPreberi(j) {
  const t = (j && j.unix_seconds) || [], p = (j && j.price) || [];
  if (!t.length || t.length !== p.length || !/^EUR ?\/ ?MWh$/i.test(String(j.unit || ""))) throw new Error("nepričakovana oblika odgovora");
  return { licenca: String(j.license_info || ""), tocke: t.map((s, i) => [s, p[i]]).filter(x => typeof x[0] === "number" && typeof x[1] === "number") };
}
async function _elJson(url) {
  const ctrl = new AbortController(), tid = setTimeout(() => ctrl.abort(), 12000);
  try {
    const r = await fetch(url, { signal: ctrl.signal, headers: { "Accept": "application/json" } });
    if (!r.ok) throw new Error("HTTP " + r.status);
    return await r.json();
  } finally { clearTimeout(tid); }
}
// Trije viri istih cen po vrsti (2. 1. 2027: Energy-Charts je prvi dan vračal 504, workerju pa 429, ker si naslov IP deli z drugimi):
// Energy-Charts, izvorni SMARD (vrsta 260 = Slovenija, tedenske datoteke) in kopija, ki jo zapiše GitHub (tools/elektrika_rezerva.mjs).
const EL_SMARD = "https://www.smard.de/app/chart_data/260/DE/";
const EL_REZERVA_URL = "https://raw.githubusercontent.com/ibanezar/weather-station/main/data/elektrika.json";
const EL_REZERVA_MS = 55 * 60 * 1000;              // GitHub sprožimo največ enkrat na uro in samo, ko oba vira odpovesta
const EL_VIRI = {
  "Energy-Charts": async (d, jutri) => _elPreberi(await _elJson(`https://api.energy-charts.info/price?bzn=SI&start=${d}&end=${jutri}`)),
  "SMARD": async (d, jutri) => {
    const zac = Date.parse(d + "T00:00:00Z") - 2 * 3600e3, vse = ((await _elJson(EL_SMARD + "index_quarterhour.json")).timestamps || []).filter(t => t < zac + 50 * 3600e3);
    const tocke = [];
    for (const t of vse.slice(-2)) {
      if (t + 7 * 864e5 + 3600e3 <= zac) continue;    // teden se je končal pred današnjim dnem
      for (const [ms, p] of (await _elJson(`${EL_SMARD}260_DE_quarterhour_${t}.json`)).series || []) {
        if (typeof ms === "number" && typeof p === "number" && [d, jutri].includes(_elLokalno(ms).d)) tocke.push([ms / 1000, p]);
      }
    }
    return { licenca: "CC BY 4.0, Bundesnetzagentur | SMARD.de", tocke };
  },
};
// Prvi vir, ki ima vse potrebno (`jutriNujen`: tudi jutri); sicer prvi, ki ima vsaj danes. Nobeden: napaka z razlogi vseh.
async function _elPrenesi(viri, d, jutriNujen) {
  const jutri = _elPlusDan(d, 1), napake = []; let delno = null;
  for (const [ime, beri] of Object.entries(viri)) {
    try {
      const n = await beri(d, jutriNujen ? jutri : d);
      if (!_elLicencaOk(n.licenca)) throw new Error("licenca ne dovoli objave");
      const ure = _elUre(n.tocke);
      if (!_elImaDan(ure, d)) throw new Error("ni današnjih cen");
      const c = { vir: n.vir || ime, licenca: n.licenca, tocke: n.tocke };
      if (!jutriNujen || _elImaDan(ure, jutri)) return c;
      delno = delno || c; napake.push(ime + ": ni cen za jutri");
    } catch (e) { napake.push(ime + ": " + String((e && e.message) || e).slice(0, 60)); }
  }
  if (!delno) throw new Error(napake.join("; "));
  return { ...delno, napaka: napake.join("; ") };
}
async function _elOsvezi(env, now) {
  const k = await _elBeri(env, EL_KEY, {}), z = _elLokalno(now), jutri = _elPlusDan(z.d, 1), popoldne = z.h >= 13;
  const ima = d => _elImaDan(_elUre(k.tocke), d);
  if (ima(z.d) && (ima(jutri) || !popoldne)) return k;
  if (now - (k.poskus || 0) < EL_POSKUS_MS) return k;
  k.poskus = now;
  try {
    const n = await _elPrenesi({ ...EL_VIRI, "GitHub": async () => _elJson(EL_REZERVA_URL) }, z.d, popoldne);
    Object.assign(k, { ok: true, ts: now, napaka: null }, n);
  } catch (e) { k.napaka = String((e && e.message) || e).slice(0, 190); }
  // Cene za jutri so praviloma objavljene do 15. ure; prej je čakanje običajno in GitHuba ne budimo.
  if ((!ima(z.d) || (z.h >= 15 && !ima(jutri))) && now - (k.sprozen || 0) >= EL_REZERVA_MS) {
    k.sprozen = now;
    await _cronDispatchGithubWorkflow(env, "elektrika-rezerva.yml");
  }
  await _elPisi(env, EL_KEY, k);
  return k;
}
async function _elNotify(env, ure, now) {
  if (!env?.PHOTOS_R2 || !env.VAPID_PRIVATE) return { sent: 0, skipped: "ni shrambe ali VAPID" };
  const z = _elLokalno(now), jutri = _elPlusDan(z.d, 1), vecer = z.h >= EL_VECER_OD && z.h < EL_VECER_DO && _elImaDan(ure, jutri);
  const subs = await _elBeri(env, EL_PUSH_KEY, []), novo = new Map(), dead = new Set(); let sent = 0;
  for (const sub of subs) {
    const st = Object.assign({}, sub.st), poslji = [];
    if (sub.jutri && vecer && st.jutri !== jutri) {
      const o = _elOkno(ure, jutri, sub.ur, sub.noc);
      if (o) poslji.push(["jutri", jutri, { title: "Jutri najceneje " + _elRazpon(o), body: "Povprečno " + _elSt(o.cena) + " c/kWh (borza in omrežnina, brez DDV in pribitka dobavitelja).", tag: "elektrika-jutri" }]);
    }
    if (sub.zacetek) for (const d of [z.d, jutri]) {
      if (st.zacetek === d || !_elImaDan(ure, d)) continue;
      const o = _elOkno(ure, d, sub.ur, sub.noc);
      if (o && now >= o.od - EL_PRED_MS && now <= o.od + EL_PO_MS) poslji.push(["zacetek", d, { title: "Najcenejša elektrika " + _elRazpon(o), body: "Povprečno " + _elSt(o.cena) + " c/kWh. Čas za pranje, bojler ali polnjenje.", tag: "elektrika-zacetek" }]);
    }
    for (const [vrsta, d, p] of poslji) {
      try {
        const code = await _sendPush(env, sub, { ...p, url: EL_PAGE_URL, icon: "/icon-192.png" });
        if (code === 404 || code === 410) { dead.add(sub.endpoint); break; }
        sent++; st[vrsta] = d; novo.set(sub.endpoint, st);
      } catch (_) {}
    }
  }
  if (dead.size || novo.size) {
    // Seznam preberemo znova: prijava ali odjava med pošiljanjem se ne sme izgubiti.
    const svez = await _elBeri(env, EL_PUSH_KEY, subs);
    await _elPisi(env, EL_PUSH_KEY, svez.filter(x => !dead.has(x.endpoint)).map(x => (novo.has(x.endpoint) ? { ...x, st: novo.get(x.endpoint) } : x)));
  }
  return { sent, pruned: dead.size };
}
async function _cronElektrika(env, now = Date.now()) {
  if (!env?.PHOTOS_R2) return { ok: false, reason: "ni shrambe" };
  const k = await _elOsvezi(env, now), ure = _elUre(k.tocke), z = _elLokalno(now);
  if (!_elImaDan(ure, z.d)) return { ok: false, reason: "ni cen za danes: " + (k.napaka || "vir jih nima") };
  await _elNotify(env, ure, now);
  return z.h >= 20 && !_elImaDan(ure, _elPlusDan(z.d, 1)) ? { ok: false, reason: "ni cen za jutri: " + (k.napaka || "vir jih nima") } : true;
}

// ── Migrenski alarm (Web Push, /migrena/) ──────────────────
// Ločen seznam naročnin (kot crnivec.si in gobe): kdor se naroči na padec tlaka, ne dobi vročine ali dežja
// na Rečici in obratno. Naročnina nosi samo prag (3, 5 ali 8 hPa v 24 h) in stanje alarma -- nobenega
// zdravstvenega podatka, dnevnik napadov ostane v brskalniku. Obvestilo gre ob PREHODU čez prag
// (histereza MIG_RESET_HPA, hladilna doba MIG_COOLDOWN_MS), ne ob vsaki uri napovedanega padca.
// Vir: Open-Meteo pressure_msl za Rečico; ocena, ne zdravniški nasvet -- besedilo to pove.
const MIG_PUSH_KEY = "push/migrena-subs.json";
const MIG_PUSH_STATE = "push/migrena_state.json";
const MIG_PAGE_URL = "https://meteorec.si/migrena/";
const MIG_THR_ALLOWED = [3, 5, 8];   // hPa v 24 h; ↔ izbirnik na /migrena/ (test_parity.konstante_workerja)
const MIG_THR_DEFAULT = 5;
const MIG_RESET_HPA = 1;
const MIG_COOLDOWN_MS = 12 * 3600 * 1000;
const MIG_EVERY_MS = 55 * 60 * 1000;
const MIG_HORIZON_H = 24;
const MIG_TIHO_OD = 22, MIG_TIHO_DO = 7;

function _migThr(x) { const v = Number(x); return MIG_THR_ALLOWED.indexOf(v) >= 0 ? v : MIG_THR_DEFAULT; }

// Najstrmejši 24-urni padec za konce intervalov v naslednjih MIG_HORIZON_H urah.
// `h` = hourly Open-Meteo (časi UTC) z past_days >= 1; vrne {drop, at, pressure} ali null.
function _migDrop(h, now) {
  const t = (h && h.time) || [], p = (h && h.pressure_msl) || [], HOUR = 3600 * 1000;
  const idx = new Map(); for (let i = 0; i < t.length; i++) idx.set(Date.parse(t[i] + "Z"), i);
  let best = null;
  for (let i = 0; i < t.length; i++) {
    const ts = Date.parse(t[i] + "Z");
    if (ts <= now || ts > now + MIG_HORIZON_H * HOUR) continue;
    const j = idx.get(ts - 24 * HOUR);
    if (j == null || p[i] == null || p[j] == null) continue;
    const drop = p[j] - p[i];
    if (!best || drop > best.drop) best = { drop, at: ts, pressure: p[i] };
  }
  return best;
}

function _migText(best, thr) {
  const TZ = "Europe/Ljubljana", d = new Date(best.at);
  const wd = d.toLocaleDateString("sl-SI", { weekday: "long", timeZone: TZ });
  const hh = Number(d.toLocaleString("en-GB", { hour: "2-digit", hour12: false, timeZone: TZ })) % 24;
  return "Napovedan padec zračnega tlaka za " + best.drop.toFixed(1).replace(".", ",") + " hPa v 24 urah (do " + wd + " ob " + hh + ".00, tvoj prag "
    + thr + " hPa). Veliko ljudi z migreno to omenja kot sprožilec. Modelska napoved, ne zdravniški nasvet.";
}

// Preveri prag vsake naročnine proti najstrmejšemu napovedanemu padcu in pošlje obvestila.
async function _migNotify(env, h, now) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return { checked: 0, sent: 0, skipped: "ni shrambe ali VAPID" };
  let subs = []; try { const o = await r2.get(MIG_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  const best = _migDrop(h, now);
  if (!best) return { checked: subs.length, sent: 0, skipped: "ni podatkov o tlaku" };
  let sent = 0, changed = false; const dead = [];
  for (const sub of subs) {
    const thr = _migThr(sub.thr), st = sub.st || (sub.st = { over: false, last: 0 });
    if (best.drop >= thr) {
      if (!st.over) {
        if (now - (st.last || 0) > MIG_COOLDOWN_MS) {
          try {
            const code = await _sendPush(env, sub, { title: "🧠 Migrena: padec tlaka", body: _migText(best, thr), url: MIG_PAGE_URL, tag: "migrena-tlak", icon: "/icon-192.png" });
            if (code === 404 || code === 410) dead.push(sub.endpoint); else { sent++; st.last = now; }
          } catch (_) {}
        }
        st.over = true; changed = true;
      }
    } else if (st.over && best.drop < thr - MIG_RESET_HPA) { st.over = false; changed = true; }
  }
  if (dead.length || changed) {
    await r2.put(MIG_PUSH_KEY, JSON.stringify(subs.filter(x => dead.indexOf(x.endpoint) === -1)), { httpMetadata: { contentType: "application/json" } });
  }
  return { checked: subs.length, sent, pruned: dead.length, drop: best.drop };
}

async function _cronCheckMigrena(env) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return;
  const hourSI = Number(new Date().toLocaleString("en-GB", { timeZone: "Europe/Ljubljana", hour: "2-digit", hour12: false })) % 24;
  if (hourSI >= MIG_TIHO_OD || hourSI < MIG_TIHO_DO) return;
  // Brez naročnikov vira ne kličemo.
  let subs = []; try { const o = await r2.get(MIG_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  if (!subs.length) return;
  let state = {}; try { const o = await r2.get(MIG_PUSH_STATE); state = o ? JSON.parse(await o.text()) : {}; } catch (_) {}
  const now = Date.now();
  if (now - (state._lastRun || 0) < MIG_EVERY_MS) return;   // enkrat na uro; izpadel tik ne izgubi ure
  let data;
  try {
    const ctrl = new AbortController(); const tid = setTimeout(() => ctrl.abort(), 10000);
    const res = await fetch("https://api.open-meteo.com/v1/forecast?latitude=46.3329&longitude=14.9158&hourly=pressure_msl&past_days=1&forecast_days=3&timezone=UTC", { signal: ctrl.signal }).finally(() => clearTimeout(tid));
    if (!res.ok) return { ok: false, reason: "Open-Meteo HTTP " + res.status };
    data = await res.json();
  } catch (e) { return { ok: false, reason: "Open-Meteo: " + String((e && e.message) || e) }; }
  const out = await _migNotify(env, data.hourly, now);
  await r2.put(MIG_PUSH_STATE, JSON.stringify({ _lastRun: now }), { httpMetadata: { contentType: "application/json" } });
  return out && out.skipped ? { ok: false, reason: out.skipped } : true;
}

// ── Gobji alarm (Web Push, brezplačni del) ─────────────────
// Ločen seznam naročnin (kot crnivec.si): kdor si nastavi alarm za jurčka
// nad Ljubnim, ne dobi vročine na Rečici in obratno. Pravila so omejena na
// vrste in območja javnega izbirnika (izbirnik.json) -- polna paleta (vse
// vrste, vseh 97 območij, nastavljivi pragovi) ostane Premium, kot piše v
// CLAUDE.md. Vrednosti so iste kot v `premium:today` (isti model, isti dan),
// zato pošiljanje ne rabi svojega vira.
//
// Obvestilo gre ob PREHODU čez prag (histereza GOBE_ALARM_RESET_PTS) in
// najprej po GOBE_ALARM_COOLDOWN_DAYS dneh -- ne vsak dan, ko je indeks visok.
// Indeks je ocena ugodnosti pogojev, ne obljuba najdbe; besedilo to pove.
const GOBE_PUSH_KEY = "push/gobe-subs.json";
const GOBE_PICKER_URL = "https://meteorec.si/gobarska-napoved/izbirnik.json";
const GOBE_PAGE_URL = "https://meteorec.si/gobarska-napoved/";
const GOBE_ALARM_MAX_RULES = 3;
const GOBE_ALARM_THR_MIN = 40, GOBE_ALARM_THR_MAX = 95, GOBE_ALARM_THR_DEFAULT = 75;
const GOBE_ALARM_RESET_PTS = 8;
const GOBE_ALARM_COOLDOWN_DAYS = 3;

async function _gobePicker() {
  try {
    const r = await fetch(GOBE_PICKER_URL, { cf: { cacheTtl: 3600, cacheEverything: true } });
    if (!r.ok) return null;
    const d = await r.json();
    return {
      species: new Set((d.species || []).map(x => x.id)),
      locations: new Set((d.locations || []).map(x => x.name)),
    };
  } catch (_) { return null; }
}
// Vrne očiščen seznam ali null, če katero pravilo ni v izbirniku.
function _gobeAlarmClean(picker, rules) {
  if (!Array.isArray(rules)) return null;
  const out = [], seen = new Set();
  for (const r of rules.slice(0, GOBE_ALARM_MAX_RULES)) {
    if (!r || typeof r !== "object") return null;
    const species_id = String(r.species_id || ""), location = String(r.location || "");
    if (!picker.species.has(species_id) || !picker.locations.has(location)) return null;
    const threshold = Math.max(GOBE_ALARM_THR_MIN, Math.min(GOBE_ALARM_THR_MAX, parseInt(r.threshold, 10) || GOBE_ALARM_THR_DEFAULT));
    const key = species_id + "|" + location;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push({ species_id, location, threshold });
  }
  return out;
}
// Preveri pravila vsake naročnine proti današnjemu izvlečku in pošlje obvestila.
async function _gobeAlarmNotify(env, data) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return { checked: 0, sent: 0, skipped: "ni shrambe ali VAPID" };
  let subs = []; try { const o = await r2.get(GOBE_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  const meta = data.species_meta || {};
  const today = new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Ljubljana" });
  const idx = (rule) => {
    const loc = (data.locations || []).find(l => l.name === rule.location);
    const d0 = loc && (loc.days || [])[0];
    const sp = d0 && (d0.species || []).find(x => x.id === rule.species_id);
    return sp ? sp.index : null;
  };
  let sent = 0, dead = [], changed = false;
  for (const sub of subs) {
    const st = sub.st || (sub.st = {});
    const hits = [];
    for (const rule of sub.rules || []) {
      const v = idx(rule);
      if (v == null) continue;
      const key = rule.species_id + "|" + rule.location;
      const s = st[key] || (st[key] = { over: false, last: null });
      if (v >= rule.threshold) {
        const days = s.last ? (Date.parse(today) - Date.parse(s.last)) / 864e5 : Infinity;
        if (!s.over && days >= GOBE_ALARM_COOLDOWN_DAYS) { hits.push({ rule, v }); s.last = today; changed = true; }
        if (!s.over) changed = true;
        s.over = true;
      } else if (v < rule.threshold - GOBE_ALARM_RESET_PTS && s.over) {
        s.over = false; changed = true;
      }
    }
    if (!hits.length) continue;
    hits.sort((a, b) => b.v - a.v);
    const h = hits[0];
    const name = (meta[h.rule.species_id] && meta[h.rule.species_id].name_sl) || h.rule.species_id;
    const body = `${name} · ${h.rule.location}: ${h.v}/100 (prag ${h.rule.threshold}).` +
      (hits.length > 1 ? ` In še ${hits.length - 1} ${hits.length === 2 ? "tvoj alarm" : "tvojih alarmov"}.` : "") +
      " Ocena ugodnosti pogojev, ne obljuba najdbe.";
    try {
      const code = await _sendPush(env, sub, { title: "🍄 Gobji alarm", body, url: GOBE_PAGE_URL + "#izbirnik", tag: "gobe-alarm", icon: "/icons/logo-192.png" });
      if (code === 404 || code === 410) dead.push(sub.endpoint); else sent++;
    } catch (_) {}
  }
  if (dead.length || changed) {
    const keep = subs.filter(x => dead.indexOf(x.endpoint) === -1);
    await r2.put(GOBE_PUSH_KEY, JSON.stringify(keep), { httpMetadata: { contentType: "application/json" } });
  }
  return { checked: subs.length, sent, pruned: dead.length };
}

// ── Opozorila s prelaza Črnivec (crnivec.si) ───────────────
// Ločen seznam naročnin: kdor se naroči na crnivec.si, je pristal na razmere
// na prelazu, ne na vročino ali dež na Rečici — in obratno. _pushAll brez
// `key` zato crnivec.si naročnikov nikoli ne doseže.
//
// Sproži se ob PREHODU v stanje (histereza), ne ob vsakem tiku:
//   mraz      izmerjena temperatura DRSI <= 0 °C (ponastavi se pri >= 1 °C)
//   padavine  dnevna vsota DRSI zraste za >= 0,2 mm pri <= 1,5 °C — sneg ali
//             poledica (ponastavi se pri > 2,5 °C ali po uri brez padavin)
//   veter     sunki DRSI >= 70 km/h (ponastavi se pod 50 km/h)
//   zapora    nov dogodek PIC na R1-225 (/crnivec-zapore) in »ni več dogodkov«,
//             ko se vsi, o katerih smo obvestili, končajo
// Samo izmerjeno, ne model: meritev je stara največ 40 min (_drsiCrnivec),
// sicer vremenska opozorila molčijo. Napaka vira zapor nikoli ne pomeni
// »ni zapor« — isto pravilo kot na strani (ZAPORE_JS).
//
// Tihi čas 22:00–5:00 (Ljubljana): nič se ne pošlje in stanje se ne
// posodobi, zato razmere, ki trajajo, pridejo ob 5:00. Prvi tik novega dne
// vremenska stanja tudi ponovno oboroži — kdor se zjutraj vozi čez prelaz,
// mora izvedeti, da je spet pod ničlo, četudi je bilo tudi sinoči.
const CRN_PUSH_KEY = "push/crnivec-subs.json";
const CRN_PUSH_STATE = "push/crnivec_state.json";
const CRN_PUSH_URL = "https://crnivec.si/";
const CRN_ALERT_COOLDOWN_MS = 3 * 3600 * 1000;
const CRN_MRAZ_C = 0, CRN_MRAZ_RESET_C = 1;
const CRN_PAD_MM = 0.2, CRN_PAD_T_C = 1.5, CRN_PAD_RESET_C = 2.5, CRN_PAD_SUHO_MS = 60 * 60000;
const CRN_SUNKI_KMH = 70, CRN_SUNKI_RESET_KMH = 50;
const CRN_TIHO_OD = 22, CRN_TIHO_DO = 5;

function _crnNum(x) { return x.toFixed(1).replace(".", ",").replace("-", "−"); }
function _crnUra(iso) {
  const d = new Date(iso);
  return isNaN(d) ? "" : d.toLocaleTimeString("sl-SI", { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Ljubljana" });
}

async function _cronCheckCrnivec(env) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return;
  const hourSI = Number(new Date().toLocaleString("en-GB", { timeZone: "Europe/Ljubljana", hour: "2-digit", hour12: false })) % 24;
  if (hourSI >= CRN_TIHO_OD || hourSI < CRN_TIHO_DO) return;
  // Brez naročnikov ne kličemo virov (DRSI, NAP) po nepotrebnem.
  let subs = []; try { const o = await r2.get(CRN_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  if (!subs.length) return;

  let state = {}; try { const o = await r2.get(CRN_PUSH_STATE); state = o ? JSON.parse(await o.text()) : {}; } catch (_) {}
  const now = Date.now();
  const danes = new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Ljubljana" });
  if (state.dan !== danes) {
    for (const k of ["mraz", "padavine", "veter"]) if (state[k]) state[k].over = false;
    state.dan = danes;
  }
  const poslji = (tag, body) => _pushAll(env,
    { title: "Črnivec — opozorilo", body, url: CRN_PUSH_URL, tag: "crn-" + tag, icon: "/icon-192.png" },
    null, CRN_PUSH_KEY);
  // over: pogoj velja; reset: pogoj je zanesljivo mimo (histereza). Hladilna
  // doba po vrsti prepreči, da bi nihanje okoli praga pošiljalo znova.
  const preveri = async (key, over, reset, msg, tiho) => {
    const st = state[key] || { over: false, lastSent: 0 };
    if (over && !st.over) {
      if (!tiho && now - (st.lastSent || 0) > CRN_ALERT_COOLDOWN_MS) { await poslji(key, msg()); st.lastSent = now; }
      st.over = true;
    } else if (reset) {
      st.over = false;
    }
    state[key] = st;
    return over && !tiho;
  };

  const m = await _drsiCrnivec();
  if (m && m.temp_c != null) {
    const t = m.temp_c, ob = _crnUra(m.ts);
    // Padavine: prirastek dnevne vsote od prejšnje meritve. Negativen
    // prirastek pomeni polnočno ponastavitev — takrat je vsa vsota nova.
    let prirastek = 0;
    const prej = state.dez;
    if (m.padavine_danes_mm != null) {
      if (prej && prej.ts && prej.ts !== m.ts && prej.mm != null) {
        prirastek = m.padavine_danes_mm >= prej.mm ? m.padavine_danes_mm - prej.mm : m.padavine_danes_mm;
      }
      state.dez = { mm: m.padavine_danes_mm, ts: m.ts, mokro: prirastek >= CRN_PAD_MM ? now : (prej && prej.mokro) || 0 };
    }
    const pada = prirastek >= CRN_PAD_MM && t <= CRN_PAD_T_C;
    const suho = now - ((state.dez && state.dez.mokro) || 0) > CRN_PAD_SUHO_MS;
    const padlo = await preveri("padavine", pada, t > CRN_PAD_RESET_C || suho, () =>
      t <= 0
        ? `❄️ Na Črnivcu pada pri ${_crnNum(t)} °C (DRSI ob ${ob}). Na vozišču je lahko sneg ali poledica.`
        : `❄️ Na Črnivcu pada pri ${_crnNum(t)} °C (DRSI ob ${ob}). Lahko sneži, cesta je lahko spolzka.`);
    // Kdor je pravkar dobil »pada pri −1 °C«, ne rabi še »pod ničlo«:
    // mraz se ob tem samo označi kot sporočen.
    await preveri("mraz", t <= CRN_MRAZ_C, t >= CRN_MRAZ_RESET_C, () =>
      `🧊 Na Črnivcu je ${_crnNum(t)} °C (DRSI ob ${ob}). Vozišče je lahko poledenelo.`, padlo);
    if (m.sunki_kmh != null) {
      await preveri("veter", m.sunki_kmh >= CRN_SUNKI_KMH, m.sunki_kmh < CRN_SUNKI_RESET_KMH, () =>
        `💨 Sunki vetra na Črnivcu do ${Math.round(m.sunki_kmh)} km/h (DRSI ob ${ob}).`);
    }
  }

  const z = await _crnivecZapore(env).catch(() => null);
  if (z && z.ok && Array.isArray(z.dogodki)) {
    const ids = z.dogodki.map(d => d.id);
    const prej = state.zapore;
    if (!prej) {
      // Prvi tek: obstoječe dogodke le zabeležimo, sicer bi ob uvedbi vsi
      // naročniki naenkrat dobili obvestilo o delih, ki trajajo že tedne.
      state.zapore = { ids, obvescen: false };
    } else {
      const novi = z.dogodki.filter(d => prej.ids.indexOf(d.id) === -1);
      let obvescen = prej.obvescen && ids.length > 0;
      if (novi.length) {
        const d = novi[0];
        let opis = String(d.opis || "").trim().replace(/[.\s]+$/, "");
        if (opis.length > 160) opis = opis.slice(0, 157) + "…";
        await poslji("zapora", "🚧 Na cesti čez Črnivec: " +
          (d.vzrok || (d.tip === "delo" ? "delo na cesti" : "dogodek")) + (opis ? " — " + opis : "") +
          (novi.length > 1 ? ` (in še ${novi.length - 1})` : "") + ". Uradno na promet.si.");
        obvescen = true;
      } else if (!ids.length && prej.obvescen) {
        await poslji("zapora", "✅ Po podatkih Prometno-informacijskega centra na cesti čez Črnivec ni več zapor ali del.");
      }
      state.zapore = { ids, obvescen };
    }
  }

  await r2.put(CRN_PUSH_STATE, JSON.stringify(state), { httpMetadata: { contentType: "application/json" } });
}

// ── Samodejni pragovni alarm (cron) ────────────────────────
// Pragovi (po dogovoru): sunek >40 km/h, naliv >18 mm/h, vročina ≥30 °C, zmrzal ≤−1 °C.
const PUSH_THRESHOLDS = [
  { key: "gust",  test: m => (m.windGust ?? m.windSpeed ?? 0) > 40, msg: m => "💨 Močan sunek vetra: " + Math.round(m.windGust ?? m.windSpeed) + " km/h na Rečici ob Savinji — prav zdaj." },
  { key: "rain",  test: m => (m.precipRate ?? 0) > 18,             msg: m => "🌧️ Intenziven naliv: " + (m.precipRate).toFixed(1) + " mm/h na Rečici ob Savinji — prav zdaj." },
  { key: "heat",  test: m => (m.temp ?? -99) >= 30,                msg: m => "🌡️ Vročina: " + (m.temp).toFixed(1) + " °C na Rečici ob Savinji." },
  { key: "frost", test: m => (m.temp ?? 99) <= -1,                 msg: m => "🧊 Zmrzal: " + (m.temp).toFixed(1) + " °C na Rečici ob Savinji." },
];
const PUSH_COOLDOWN_MS = 3 * 3600 * 1000;
// Trenutna zunanja meritev za cron opozorila. WU je od 2. 11. 2026 stalno 401, zato sta obe opozorili (pragovi in
// začetek/konec dežja) do 3. 12. 2026 tiho nehali pošiljati (m je bil vedno prazen, tudi ob −2 °C). Ecowitt najprej, WU rezerva.
async function _currentMetric(env) {
  const ew = await fetchEcowittAsWuObs(env);
  if (ew?.metric) return ew.metric;
  try {
    const o = await (await fetch(wuCurrentUrl(env),{ headers: { "Accept": "application/json" } })).json();
    return o?.observations?.[0]?.metric || null;
  } catch (_) { return null; }
}
async function _cronCheckThresholds(env) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return;
  const m = await _currentMetric(env); if (!m) return;
  let state = {}; try { const o = await r2.get("push/state.json"); state = o ? JSON.parse(await o.text()) : {}; } catch (_) {}
  const now = Date.now();
  let changed = false;
  for (const t of PUSH_THRESHOLDS) {
    const over = t.test(m);
    const st = state[t.key] || { over: false, lastSent: 0 };
    if (over && !st.over && (now - (st.lastSent || 0) > PUSH_COOLDOWN_MS)) {
      await _pushAll(env, { title: "Meteorec — opozorilo", body: t.msg(m), url: "/", tag: "wx-" + t.key });
      st.lastSent = now;
    }
    st.over = over;
    state[t.key] = st;
    changed = true;
  }
  if (changed) await r2.put("push/state.json", JSON.stringify(state), { httpMetadata: { contentType: "application/json" } });
}

// ── Napovedni alarm — dež/nevihta v naslednjih ~10–45 min (Open-Meteo minutely_15) ──
// Ločeno od PUSH_THRESHOLDS: tisti opozarjajo na trenutne razmere, ta pa na napoved.
const NOWCAST_COOLDOWN_MS = 90 * 60 * 1000; // isti prihajajoči dogodek naznani le enkrat
async function _cronCheckPrecipNowcast(env) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return;
  let data;
  try {
    const url = "https://api.open-meteo.com/v1/forecast?latitude=46.3258&longitude=14.9211"
      + "&minutely_15=precipitation,weather_code&forecast_minutely_15=8&timezone=UTC";
    const ctrl = new AbortController(); const tid = setTimeout(() => ctrl.abort(), 8000);
    data = await (await fetch(url, { signal: ctrl.signal }).finally(() => clearTimeout(tid))).json();
  } catch (_) { return; }
  const m = data?.minutely_15; if (!m?.time?.length) return;

  const now = Date.now();
  const slots = m.time.map((t, i) => ({
    minAway: Math.round((new Date(t).getTime() - now) / 60000),
    precip: m.precipitation?.[i] || 0,
    wmo: m.weather_code?.[i] ?? 0,
  }));
  const nowSlot = slots.find(s => s.minAway >= -7 && s.minAway <= 7);
  const isWetNow = (nowSlot?.precip || 0) >= 0.1;
  const upcoming = slots.filter(s => s.minAway > 7 && s.minAway <= 45);
  const firstWet = upcoming.find(s => s.precip >= 0.1);
  const firstStorm = upcoming.find(s => [95, 96, 99].includes(s.wmo));

  let state = {}; try { const o = await r2.get("push/nowcast_state.json"); state = o ? JSON.parse(await o.text()) : {}; } catch (_) {}
  let changed = false;
  const maybeFire = async (key, hit, msgFn) => {
    const st = state[key] || { over: false, lastSent: 0 };
    const over = !!hit;
    if (over && !st.over && (now - (st.lastSent || 0) > NOWCAST_COOLDOWN_MS)) {
      await _pushAll(env, { title: "Meteorec — napoved", body: msgFn(hit), url: "/", tag: "wx-" + key });
      st.lastSent = now;
    }
    st.over = over;
    state[key] = st;
    changed = true;
  };
  await maybeFire("rain_soon", !isWetNow && firstWet, s => "🌧️ Dež pričakovan čez ~" + s.minAway + " min na Rečici ob Savinji.");
  await maybeFire("storm_soon", firstStorm, s => "⛈️ Nevihta pričakovana čez ~" + s.minAway + " min na Rečici ob Savinji.");
  if (changed) await r2.put("push/nowcast_state.json", JSON.stringify(state), { httpMetadata: { contentType: "application/json" } });
}

// ── Osebni pragovi po NAPOVEDI (push vnaprej) ───────────────
// Pragovi iz "Moja opozorila" (app.js) so prej veljali samo za izmerjene
// vrednosti in samo pri odprti strani. Kdor izrecno vklopi "Opozori vnaprej",
// pošlje iste pragove ob naročnini (`fc` v push/subs.json); tu jih enkrat na
// uro primerjamo z urno napovedjo Open-Meteo za njegovo vas.
// - Ura, ki teče, se ne šteje (to je že meritev, ne napoved) — gledamo 1–12 h.
// - Isti dogodek se naznani enkrat: obvestilo gre, ko prag v oknu NA NOVO
//   preseže, potem pa šele, ko napoved pod pragom pade in spet zraste
//   (in najprej po FC_THR_COOLDOWN_MS) — sicer bi vsaka ura poslala isto.
// - Besedilo vedno pove, da gre za modelsko napoved, ne uradno opozorilo.
// Meje vrednosti so dvojnik tistih v app.js (`FC_THR_LIMITS`) — če spremeniš
// eno, spremeni drugo, sicer strežnik tiho zavrže prag, ki ga obrazec pošlje.
const FC_THR_LIMITS = { wind: [10, 200], rain: [0.5, 100], tempMin: [-40, 40], tempMax: [-20, 50] };
const FC_THR_HOURS = 12;
const FC_THR_EVERY_MS = 55 * 60 * 1000;
const FC_THR_COOLDOWN_MS = 12 * 3600 * 1000;
const FC_THR_STATE = "push/fc_state.json";

// Očisti pragove iz zahtevka: samo znani ključi, števila v mejah. Vrne null,
// če ni nobenega veljavnega praga (= izklopljeno).
function _fcThrSanitize(fc) {
  if (!fc || typeof fc !== "object") return null;
  const out = {}; let any = false;
  for (const [k, [lo, hi]] of Object.entries(FC_THR_LIMITS)) {
    const v = typeof fc[k] === "number" ? fc[k] : NaN;
    if (Number.isFinite(v) && v >= lo && v <= hi) { out[k] = Math.round(v * 10) / 10; any = true; }
  }
  return any ? out : null;
}

// Prvi presežek vsakega praga v oknu 1–12 h za eno vas. Čista funkcija —
// `h` je hourly blok Open-Meteo (časi v UTC), `now` ms.
function _fcThrHits(fc, h, now) {
  // Urna vrednost Open-Meteo z žigom T velja za uro PRED njim (T-1h..T:
  // padavine so vsota, sunki maksimum te ure). Ura, ki teče, je torej žig
  // naslednje polne ure — zato mora začetek intervala (T-1h) biti po `now`.
  const hits = [];
  const idx = [];
  const HOUR = 3600 * 1000;
  for (let i = 0; i < (h?.time?.length || 0); i++) {
    const start = Date.parse(h.time[i] + "Z") - HOUR;
    if (start > now && start <= now + FC_THR_HOURS * HOUR) idx.push(i);
  }
  const first = (arr, test) => { for (const i of idx) { const v = arr?.[i]; if (v != null && test(v)) return i; } return -1; };
  const peak = (arr, from, better) => { let b = arr[from]; for (const i of idx) if (i >= from && arr[i] != null && better(arr[i], b)) b = arr[i]; return b; };
  const add = (key, arr, test, better) => {
    const i = first(arr, test); if (i < 0) return;
    hits.push({ key, value: peak(arr, i, better), at: Date.parse(h.time[i] + "Z") - HOUR });
  };
  if (fc.wind != null)    add("wind", h.wind_gusts_10m, v => v >= fc.wind, (a, b) => a > b);
  if (fc.rain != null)    add("rain", h.precipitation, v => v >= fc.rain, (a, b) => a > b);
  if (fc.tempMax != null) add("tempMax", h.temperature_2m, v => v >= fc.tempMax, (a, b) => a > b);
  if (fc.tempMin != null) add("tempMin", h.temperature_2m, v => v <= fc.tempMin, (a, b) => a < b);
  return hits;
}

function _fcThrText(hit, fc) {
  const ura = new Date(hit.at).toLocaleTimeString("sl-SI", { timeZone: "Europe/Ljubljana", hour: "2-digit", minute: "2-digit" });
  const f = (v, d) => v.toFixed(d).replace(".", ",");
  if (hit.key === "wind")    return "💨 sunki do " + Math.round(hit.value) + " km/h od ~" + ura + " (tvoj prag " + fc.wind + ")";
  if (hit.key === "rain")    return "🌧️ dež do " + f(hit.value, 1) + " mm/h od ~" + ura + " (tvoj prag " + f(fc.rain, 1) + ")";
  if (hit.key === "tempMax") return "🌡️ do " + f(hit.value, 1) + " °C od ~" + ura + " (tvoj prag " + f(fc.tempMax, 1) + ")";
  return "🧊 do " + f(hit.value, 1) + " °C od ~" + ura + " (tvoj prag " + f(fc.tempMin, 1) + ")";
}

async function _cronCheckForecastThresholds(env) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return;
  let state = {}; try { const o = await r2.get(FC_THR_STATE); state = o ? JSON.parse(await o.text()) : {}; } catch (_) {}
  const now = Date.now();
  // Petminutni tik lahko izpade, zato ne vežemo na minuto 0, ampak na čas
  // zadnjega teka — tako ena izpuščena minuta ne pomeni izpuščene ure.
  if (now - (state._lastRun || 0) < FC_THR_EVERY_MS) return;

  let subs = []; try { const o = await r2.get("push/subs.json"); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  const vasOf = (s) => NOWCAST_VASI.find(v => v.id === s.vas) || NOWCAST_VASI[0];
  const withFc = subs.filter(s => s.fc);
  const subsState = state.subs || {};
  if (!withFc.length) {
    await r2.put(FC_THR_STATE, JSON.stringify({ _lastRun: now, subs: {} }), { httpMetadata: { contentType: "application/json" } });
    return;
  }

  // En zahtevek za vse vasi z naročniki (Open-Meteo sprejme več točk naenkrat).
  const vasi = [...new Map(withFc.map(s => [vasOf(s).id, vasOf(s)])).values()];
  let data;
  try {
    const url = "https://api.open-meteo.com/v1/forecast?latitude=" + vasi.map(v => v.lat).join(",")
      + "&longitude=" + vasi.map(v => v.lon).join(",")
      + "&hourly=temperature_2m,precipitation,wind_gusts_10m&forecast_hours=" + (FC_THR_HOURS + 3) + "&timezone=UTC";
    const ctrl = new AbortController(); const tid = setTimeout(() => ctrl.abort(), 10000);
    const res = await fetch(url, { signal: ctrl.signal }).finally(() => clearTimeout(tid));
    if (!res.ok) return;                                  // brez _lastRun: poskusi naslednji tik
    data = await res.json();
  } catch (_) { return; }
  const list = Array.isArray(data) ? data : [data];
  const hourlyByVas = new Map(vasi.map((v, i) => [v.id, list[i]?.hourly]));

  const plan = new Map();
  const nextSubs = {};
  for (const s of withFc) {
    const h = hourlyByVas.get(vasOf(s).id); if (!h) continue;
    const hits = _fcThrHits(s.fc, h, now);
    const prev = subsState[s.endpoint] || {};
    const cur = {};
    const nove = [];
    for (const k of Object.keys(FC_THR_LIMITS)) {
      const p = prev[k] || { over: false, lastSent: 0 };
      const hit = hits.find(x => x.key === k);
      if (hit && !p.over && now - (p.lastSent || 0) > FC_THR_COOLDOWN_MS) { nove.push(hit); p.lastSent = now; }
      p.over = !!hit;
      if (p.over || p.lastSent) cur[k] = p;
    }
    if (Object.keys(cur).length) nextSubs[s.endpoint] = cur;
    if (nove.length) {
      plan.set(s.endpoint, {
        title: "Meteorec — napoved " + vasOf(s).loc,
        body: nove.map(x => _fcThrText(x, s.fc)).join(" · ") + ". Modelska napoved (Open-Meteo), ne uradno opozorilo.",
        url: "/", tag: "wx-fcthr",
      });
    }
  }
  if (plan.size) await _pushAll(env, s => plan.get(s.endpoint), s => plan.has(s.endpoint));
  await r2.put(FC_THR_STATE, JSON.stringify({ _lastRun: now, subs: nextSubs }), { httpMetadata: { contentType: "application/json" } });
}

// ── Začetek/konec dejanskih padavin na postaji ──────────────
// Ločeno od PUSH_THRESHOLDS (tisti javi šele pri intenzivnem nalivu >18 mm/h).
// Tu: dogodek se šteje za začetega pri ≥1 mm/h, konča pa se šele, ko stopnja pade na 0.
const RAIN_START_THR = 1; // mm/h
async function _cronCheckRainStartStop(env) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return;
  const m = await _currentMetric(env); if (!m) return;
  const rate = m.precipRate ?? 0;
  let state = {}; try { const o = await r2.get("push/rain_state.json"); state = o ? JSON.parse(await o.text()) : {}; } catch (_) {}
  const wasRaining = !!state.raining;
  let raining = wasRaining;
  if (!wasRaining && rate >= RAIN_START_THR) {
    await _pushAll(env, { title: "Meteorec — opozorilo", body: "🌧️ Začelo je deževati: " + rate.toFixed(1) + " mm/h na Rečici ob Savinji.", url: "/", tag: "wx-rain-start" });
    raining = true;
  } else if (wasRaining && rate <= 0) {
    await _pushAll(env, { title: "Meteorec — opozorilo", body: "☀️ Dež je ponehal na Rečici ob Savinji.", url: "/", tag: "wx-rain-stop" });
    raining = false;
  }
  if (raining !== wasRaining) await r2.put("push/rain_state.json", JSON.stringify({ raining }), { httpMetadata: { contentType: "application/json" } });
}

// ── Polarni sij: obvestilo ob hudi geomagnetni nevihti ─────
// S 46° s. š. je sij izjemen dogodek, zato je prag namerno visok (Kp ≥ 7).
// Nižje vrednosti bi pomenile obvestila brez pokritja: oval je takrat še nad
// Skandinavijo. Pri Kp ≥ 7 se splača pogledati proti severu, kot maja 2024.
const AURORA_KP_THR = 7;
const AURORA_COOLDOWN_MS = 6 * 3600 * 1000;
async function _cronCheckAurora(env) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return;
  // Sij je viden le v temi. Obvestilo podnevi bi bilo neuporabno, nevihta pa
  // tipično traja več ur, zato ga cron ujame zvečer, če še traja.
  // % 24, ker nekatere izvedbe ICU za polnoč vrnejo "24" namesto "00".
  const hourSI = Number(new Date().toLocaleString("en-GB", { timeZone: "Europe/Ljubljana", hour: "2-digit", hour12: false })) % 24;
  if (hourSI >= 6 && hourSI < 20) return;

  let kp = null;
  try {
    const rows = await (await fetch("https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json")).json();
    const obs = (Array.isArray(rows) ? rows : []).filter(r => r?.observed === "observed" && r.kp != null);
    if (obs.length) kp = Number(obs[obs.length - 1].kp);
  } catch (_) { return; }
  if (kp == null || kp < AURORA_KP_THR) return;

  let state = {}; try { const o = await r2.get("push/aurora_state.json"); state = o ? JSON.parse(await o.text()) : {}; } catch (_) {}
  const now = Date.now();
  if (now - (state.lastSent || 0) < AURORA_COOLDOWN_MS) return;

  await _pushAll(env, {
    title: "Meteorec — polarni sij?",
    body: "🌌 Huda geomagnetna nevihta (Kp " + kp.toFixed(1).replace(".", ",") + "). Poglej proti severu — ob jasnem nebu je mogoč rdeč sij nizko nad obzorjem.",
    url: "/", tag: "wx-aurora",
  });
  await r2.put("push/aurora_state.json", JSON.stringify({ lastSent: now, kp }), { httpMetadata: { contentType: "application/json" } });
}

// ═══════════════════════════════════════════════════════════
//  Nowcasting neviht in toče iz radarske slike ARSO
// ═══════════════════════════════════════════════════════════
// Za razliko od _cronCheckPrecipNowcast (ki bere Open-Meteo, torej model na
// mreži nekaj kilometrov z urno osvežitvijo) tu beremo dejansko radarsko
// sliko, ocenimo premik celic in izračunamo, kdaj celica doseže posamezno vas.
//
// Vir: si0-rm-anim.gif — animacija zadnjih 90 minut, nov posnetek vsakih 5 min,
// 821×660 px, 32-barvna paleta, lestvica "MAX RAINFALL RATE" v mm/h.
//
// Preverjeno na primeru 26. 7. 2026 (hindcast na 10-km okolici vasi):
//   dež ≥2 mm/h,   30 min: POD 0,73  FAR 0,20
//   nevihta ≥15,   30 min: POD 0,61  FAR 0,33
//   jedro ≥50,     30 min: POD 0,42  FAR 0,40
//   pri 45 minutah vse troje opazno pade (jedro FAR 0,60) — zato je obzorje
//   za nevihto in točo omejeno na 30 minut, za dež na 45.
// To je en dan in ena vremenska situacija; številke jemlji kot red velikosti.

const RADAR_URL = "https://meteo.arso.gov.si/uploads/probase/www/observ/radar/si0-rm-anim.gif";
const RADAR_MAX_AGE_MIN = 20;      // starejše slike ne uporabimo za nowcast

// Barvna lestvica z legende, od najšibkejše proti najmočnejši.
const RADAR_LEVEL_RGB = [
  [8, 90, 254], [0, 140, 254], [0, 174, 253], [0, 200, 254], [4, 216, 131],
  [66, 235, 66], [108, 249, 0], [184, 250, 0], [249, 250, 0], [254, 198, 0],
  [254, 132, 0], [255, 62, 1], [211, 0, 0], [181, 3, 3], [203, 0, 204],
];
// Legenda označuje vsako drugo polje (.5 1 2 5 15 50 100 mm/h); vmesna polja
// so geometrijska sredina sosedov.
const RADAR_LEVEL_MMH = [0.35, 0.5, 0.7, 1, 1.4, 2, 3.2, 5, 8.7, 15, 27, 50, 71, 100, 140];

// Pragovi v stopnjah lestvice zgoraj.
const RADAR_L_RAIN = 6;            // ≥2 mm/h
const RADAR_L_STORM = 10;          // ≥15 mm/h
const RADAR_L_CORE = 12;           // ≥50 mm/h — jedro, ki zmore točo
const RADAR_CORE_MIN_PX = 6;       // ~1,5 km² — odreže posamezne šumne piksle
const RADAR_HORIZON_RAIN = 45;
const RADAR_HORIZON_STORM = 30;
const RADAR_NEAR_PX = 6;           // ~3 km okoli vasi — dopusti napako lege

// Georeferenca: navadna enakopravokotna projekcija. Umerjeno na 14 mest
// (Ljubljana, Maribor, Celovec, Videm, Bovec …), RMS 1,7 px ≈ 0,85 km.
const RAD_AX = 153.013374, RAD_BX = -1849.035845;
const RAD_AY = -222.729262, RAD_BY = 10607.713236;
const RAD_KM_X = 0.5026, RAD_KM_Y = 0.4964;
const RAD_HEADER_PX = 44;          // naslovna vrstica z legendo — ni padavin
const RAD_STEP_MIN = 5;

function _radLonLat2Px(lon, lat) { return [RAD_AX * lon + RAD_BX, RAD_AY * lat + RAD_BY]; }

// Vasi, med katerimi uporabnik izbira. Koordinate so središča naselij —
// za 40-minutno napoved na 0,5-kilometrski mreži je to dovolj natančno.
// `loc` je mestnik, da so obvestila slovnično pravilna ("v Mozirju", "na Polzeli").
const NOWCAST_VASI = [
  { id: "recica",      name: "Rečica ob Savinji", loc: "na Rečici ob Savinji", lat: 46.3258, lon: 14.9211 },
  { id: "mozirje",     name: "Mozirje",           loc: "v Mozirju",           lat: 46.3389, lon: 14.9603 },
  { id: "nazarje",     name: "Nazarje",           loc: "v Nazarjah",          lat: 46.2903, lon: 14.9481 },
  { id: "ljubno",      name: "Ljubno ob Savinji", loc: "na Ljubnem ob Savinji", lat: 46.3439, lon: 14.8342 },
  { id: "luce",        name: "Luče",              loc: "v Lučah",             lat: 46.3547, lon: 14.7480 },
  { id: "solcava",     name: "Solčava",           loc: "v Solčavi",           lat: 46.4192, lon: 14.6931 },
  { id: "logarska",    name: "Logarska dolina",   loc: "v Logarski dolini",   lat: 46.3925, lon: 14.6289 },
  { id: "gornjigrad",  name: "Gornji Grad",       loc: "v Gornjem Gradu",     lat: 46.2958, lon: 14.8064 },
  { id: "smartnopaka", name: "Šmartno ob Paki",   loc: "v Šmartnem ob Paki",  lat: 46.3308, lon: 15.0339 },
  { id: "sostanj",     name: "Šoštanj",           loc: "v Šoštanju",          lat: 46.3789, lon: 15.0475 },
  { id: "velenje",     name: "Velenje",           loc: "v Velenju",           lat: 46.3592, lon: 15.1103 },
  { id: "braslovce",   name: "Braslovče",         loc: "v Braslovčah",        lat: 46.2872, lon: 15.0403 },
  { id: "polzela",     name: "Polzela",           loc: "na Polzeli",          lat: 46.2811, lon: 15.0722 },
  { id: "prebold",     name: "Prebold",           loc: "v Preboldu",          lat: 46.2364, lon: 15.0919 },
  { id: "zalec",       name: "Žalec",             loc: "v Žalcu",             lat: 46.2519, lon: 15.1647 },
  { id: "vransko",     name: "Vransko",           loc: "na Vranskem",         lat: 46.2450, lon: 14.9508 },
  { id: "celje",       name: "Celje",             loc: "v Celju",             lat: 46.2311, lon: 15.2683 },
];

// ── Dekodirnik GIF ─────────────────────────────────────────
// Delegates/canvas v Workerju ni, zato dekodiramo sami. ARSO uporablja eno
// samo globalno paleto, disposal 1 (okvirji se seštevajo) in prosojni indeks,
// ki se med okvirji spreminja — tudi na barve padavin, zato ga je nujno brati
// iz vsakega GCE posebej, sicer bi si pokvarili prav najmočnejša jedra.
function _gifDecodeFrames(bytes) {
  const u8 = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  if (u8[0] !== 0x47 || u8[1] !== 0x49 || u8[2] !== 0x46) throw new Error("ni GIF");
  const w = u8[6] | (u8[7] << 8), h = u8[8] | (u8[9] << 8);
  const flags = u8[10];
  let p = 13, gct = null;
  if (flags & 0x80) { const n = 1 << ((flags & 7) + 1); gct = u8.subarray(p, p + 3 * n); p += 3 * n; }

  const canvas = new Uint8Array(w * h);
  const frames = [];
  let tIndex = -1;
  const skipSub = (i) => { while (u8[i]) i += u8[i] + 1; return i + 1; };

  while (p < u8.length) {
    const b = u8[p];
    if (b === 0x21) {
      if (u8[p + 1] === 0xF9) tIndex = (u8[p + 3] & 1) ? u8[p + 6] : -1;
      p = skipSub(p + 2);
      continue;
    }
    if (b === 0x2C) {
      const left = u8[p + 1] | (u8[p + 2] << 8), top = u8[p + 3] | (u8[p + 4] << 8);
      const fw = u8[p + 5] | (u8[p + 6] << 8), fh = u8[p + 7] | (u8[p + 8] << 8);
      const f = u8[p + 9], interlaced = !!(f & 0x40);
      p += 10;
      if (f & 0x80) p += 3 * (1 << ((f & 7) + 1));
      const minCode = u8[p++];
      let total = 0;
      for (let q = p; u8[q]; q += u8[q] + 1) total += u8[q];
      const data = new Uint8Array(total);
      let dp = 0;
      for (let q = p; u8[q]; q += u8[q] + 1) { data.set(u8.subarray(q + 1, q + 1 + u8[q]), dp); dp += u8[q]; }
      p = skipSub(p);
      const px = _gifLzw(data, minCode, fw * fh);
      if (interlaced) {
        let src = 0;
        for (const [start, step] of [[0, 8], [4, 8], [2, 4], [1, 2]]) {
          for (let y = start; y < fh; y += step) { _gifBlit(canvas, w, h, px, src * fw, left, top + y, fw, tIndex); src++; }
        }
      } else {
        for (let y = 0; y < fh; y++) _gifBlit(canvas, w, h, px, y * fw, left, top + y, fw, tIndex);
      }
      frames.push(canvas.slice());
      continue;
    }
    break;                                   // 0x3B (konec) ali neznan blok
  }
  return { width: w, height: h, palette: gct, frames };
}

function _gifBlit(canvas, cw, ch, px, srcOff, left, y, fw, tIndex) {
  if (y < 0 || y >= ch) return;
  const dst = y * cw + left, n = Math.min(fw, cw - left);
  for (let x = 0; x < n; x++) { const v = px[srcOff + x]; if (v !== tIndex) canvas[dst + x] = v; }
}

function _gifLzw(data, minCodeSize, expected) {
  const out = new Uint8Array(expected);
  const clear = 1 << minCodeSize, eoi = clear + 1;
  const prefix = new Int32Array(4096), suffix = new Uint8Array(4096), stack = new Uint8Array(4096);
  let codeSize = minCodeSize + 1, mask = (1 << codeSize) - 1, next = clear + 2;
  let bitBuf = 0, bitCnt = 0, pos = 0, op = 0, prev = -1, prevFirst = 0;
  for (let i = 0; i < clear; i++) { prefix[i] = -1; suffix[i] = i; }

  while (op < expected) {
    while (bitCnt < codeSize) {
      if (pos >= data.length) return out;    // okrnjen tok — vrni, kar imamo
      bitBuf |= data[pos++] << bitCnt; bitCnt += 8;
    }
    const code = bitBuf & mask;
    bitBuf >>>= codeSize; bitCnt -= codeSize;
    if (code === clear) { codeSize = minCodeSize + 1; mask = (1 << codeSize) - 1; next = clear + 2; prev = -1; continue; }
    if (code === eoi) break;
    let sp = 0, cur = code;
    if (code >= next) { if (prev < 0) break; stack[sp++] = prevFirst; cur = prev; }
    while (cur >= clear) { stack[sp++] = suffix[cur]; cur = prefix[cur]; }
    const first = cur;
    stack[sp++] = first;
    while (sp > 0 && op < expected) out[op++] = stack[--sp];
    if (prev >= 0 && next < 4096) {
      prefix[next] = prev; suffix[next] = first; next++;
      if (next === (1 << codeSize) && codeSize < 12) { codeSize++; mask = (1 << codeSize) - 1; }
    }
    prev = code; prevFirst = first;
  }
  return out;
}

// ── Radarsko polje ─────────────────────────────────────────
// Paleto preslikamo prek RGB in ne prek fiksnih indeksov, da preživimo
// morebitno prerazporeditev barvne tabele pri ARSO.
function _radLut(palette) {
  const lut = new Uint8Array(256);
  for (let i = 0; i < palette.length / 3; i++) {
    const r = palette[i * 3], g = palette[i * 3 + 1], b = palette[i * 3 + 2];
    for (let L = 0; L < RADAR_LEVEL_RGB.length; L++) {
      const c = RADAR_LEVEL_RGB[L];
      if (c[0] === r && c[1] === g && c[2] === b) { lut[i] = L + 1; break; }
    }
  }
  return lut;
}

function _radLevels(frame, lut, w) {
  const out = new Uint8Array(frame.length);
  for (let i = 0; i < frame.length; i++) out[i] = lut[frame[i]];
  out.fill(0, 0, RAD_HEADER_PX * w);
  return out;
}

// Zadnji okvirji so podvojeni (animacija se na koncu ustavi). Ločimo jih po
// vžganem časovnem žigu — padavine se med posnetkoma lahko slučajno ne
// spremenijo, žig pa se vedno.
function _radDistinct(frames, w) {
  const seen = new Set(), keep = [];
  for (const f of frames) {
    let k = "";
    for (let y = 28; y < 38; y++) for (let x = 5; x < 165; x += 2) k += String.fromCharCode(f[y * w + x]);
    if (seen.has(k)) continue;
    seen.add(k); keep.push(f);
  }
  return keep;
}

function _radDownsample(src, w, x0, x1, y0, y1, k) {
  const dw = Math.floor((x1 - x0) / k), dh = Math.floor((y1 - y0) / k);
  const out = new Float32Array(dw * dh);
  for (let y = 0; y < dh; y++) for (let x = 0; x < dw; x++) {
    let s = 0;
    for (let j = 0; j < k; j++) { const row = (y0 + y * k + j) * w + x0 + x * k; for (let i = 0; i < k; i++) s += src[row + i]; }
    out[y * dw + x] = s / (k * k);
  }
  return { data: out, w: dw, h: dh };
}

// Ničelno-povprečna navzkrižna korelacija: odporna na rast in upadanje
// odbojnosti, česar vsota kvadratov razlik ni (tam rast celic potisne
// najboljši zadetek na ničelni zamik).
function _radNcc(A, B, w, h, rad, cx, cy) {
  let best = null;
  for (let dy = cy - rad; dy <= cy + rad; dy++) for (let dx = cx - rad; dx <= cx + rad; dx++) {
    const ax0 = Math.max(0, -dx), ax1 = Math.min(w, w - dx);
    const ay0 = Math.max(0, -dy), ay1 = Math.min(h, h - dy);
    const nw = ax1 - ax0, nh = ay1 - ay0;
    if (nw < 20 || nh < 20) continue;
    let sa = 0, sb = 0; const n = nw * nh;
    for (let y = ay0; y < ay1; y++) { const ra = y * w, rb = (y + dy) * w + dx; for (let x = ax0; x < ax1; x++) { sa += A[ra + x]; sb += B[rb + x]; } }
    const ma = sa / n, mb = sb / n;
    let num = 0, da = 0, db = 0;
    for (let y = ay0; y < ay1; y++) {
      const ra = y * w, rb = (y + dy) * w + dx;
      for (let x = ax0; x < ax1; x++) { const va = A[ra + x] - ma, vb = B[rb + x] - mb; num += va * vb; da += va * va; db += vb * vb; }
    }
    const den = Math.sqrt(da * db);
    if (den <= 0) continue;
    const r = num / den;
    if (!best || r > best.r) best = { r, dx, dy };
  }
  return best;
}

// Premik ocenimo na 15-minutni osnovi: v 5 minutah se celica premakne le
// dober piksel, kar je pod ločljivostjo mreže in vrne ničelni zamik.
function _radMotion(older, newer, w, minutes, roi) {
  const { x0, x1, y0, y1 } = roi, K = 4;
  const A = _radDownsample(older, w, x0, x1, y0, y1, K);
  const B = _radDownsample(newer, w, x0, x1, y0, y1, K);
  const coarse = _radNcc(A.data, B.data, A.w, A.h, 10, 0, 0);
  if (!coarse) return null;
  const sub = (src) => {
    const sw = x1 - x0, sh = y1 - y0, o = new Float32Array(sw * sh);
    for (let y = 0; y < sh; y++) for (let x = 0; x < sw; x++) o[y * sw + x] = src[(y0 + y) * w + x0 + x];
    return o;
  };
  const fine = _radNcc(sub(older), sub(newer), x1 - x0, y1 - y0, 3, coarse.dx * K, coarse.dy * K);
  const best = fine || { dx: coarse.dx * K, dy: coarse.dy * K, r: coarse.r };
  return {
    dxPerMin: best.dx / minutes, dyPerMin: best.dy / minutes, r: best.r,
    kmh: Math.hypot(best.dx * RAD_KM_X, best.dy * RAD_KM_Y) / (minutes / 60),
    smer: (Math.atan2(best.dx * RAD_KM_X, -best.dy * RAD_KM_Y) * 180 / Math.PI + 360) % 360,
  };
}

// Najvišja stopnja in velikost jedra v okencu okoli točke.
function _radProbe(levels, w, h, cx, cy, rad) {
  let max = 0, core = 0;
  const x0 = Math.max(0, Math.round(cx) - rad), x1 = Math.min(w - 1, Math.round(cx) + rad);
  const y0 = Math.max(RAD_HEADER_PX, Math.round(cy) - rad), y1 = Math.min(h - 1, Math.round(cy) + rad);
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
    const v = levels[y * w + x];
    if (v > max) max = v;
    if (v >= RADAR_L_CORE) core++;
  }
  return { max, core };
}

// Kar bo ob času t nad vasjo, je zdaj na legi (vas − hitrost·t).
function _radVillage(levels, w, h, motion, vas) {
  const [vx, vy] = _radLonLat2Px(vas.lon, vas.lat);
  const zdaj = _radProbe(levels, w, h, vx, vy, RADAR_NEAR_PX);
  const track = [];
  for (let t = RAD_STEP_MIN; t <= RADAR_HORIZON_RAIN; t += RAD_STEP_MIN) {
    const s = _radProbe(levels, w, h, vx - motion.dxPerMin * t, vy - motion.dyPerMin * t, RADAR_NEAR_PX);
    track.push({ t, level: s.max, core: s.core });
  }
  const first = (test, horizon) => { const hit = track.find(s => s.t <= horizon && test(s)); return hit ? hit.t : null; };
  return {
    id: vas.id, ime: vas.name,
    zdaj: zdaj.max,
    zdajMmh: zdaj.max ? RADAR_LEVEL_MMH[zdaj.max - 1] : 0,
    dez: first(s => s.level >= RADAR_L_RAIN, RADAR_HORIZON_RAIN),
    nevihta: first(s => s.level >= RADAR_L_STORM, RADAR_HORIZON_STORM),
    jedro: first(s => s.core >= RADAR_CORE_MIN_PX, RADAR_HORIZON_STORM),
    // Potek po petminutnih korakih — stran iz njega nariše trak približevanja.
    // `l` je stopnja lestvice, `mmh` pripadajoča jakost.
    potek: track.map(s => ({ t: s.t, l: s.level, mmh: s.level ? RADAR_LEVEL_MMH[s.level - 1] : 0 })),
  };
}

// Okolje za točo — en klic za celotno dolino, saj je zračna masa na 30 km
// praktično enaka. Radarsko jedro samo po sebi ne loči toče od močnega
// naliva, zato ga pogojujemo s CAPE in indeksom dviga.
const HAIL_CAPE_MIN = 700, HAIL_LI_MAX = -3;
// Vrsta padavin po temperaturi zraka: do 0,5 °C sneg, od 2,5 °C dež, vmes dež s snegom. Ista meja kot precipKind() v app.js
// (preverja test_parity.precip_vrsta). Radar odbojnosti dežja in snega ne loči: 26. 11. 2026 je ob 0,1 °C in sneženju kazal »nevihto«.
const NC_SNOW_MAX_C = 0.5;
const NC_RAIN_MIN_C = 2.5;
function _radVrsta(t) {
  if (t == null || !isFinite(t)) return "dez";
  return t <= NC_SNOW_MAX_C ? "sneg" : t < NC_RAIN_MIN_C ? "dez-sneg" : "dez";
}
async function _radOkolje() {
  try {
    const url = "https://api.open-meteo.com/v1/forecast?latitude=46.3258&longitude=14.9211"
      + "&minutely_15=cape,lifted_index,temperature_2m&forecast_minutely_15=4&timezone=UTC";
    const ctrl = new AbortController(); const tid = setTimeout(() => ctrl.abort(), 8000);
    const d = await (await fetch(url, { signal: ctrl.signal }).finally(() => clearTimeout(tid))).json();
    const cape = Math.max(...(d?.minutely_15?.cape || [0]).filter(v => v != null));
    const li = Math.min(...(d?.minutely_15?.lifted_index || [99]).filter(v => v != null));
    const t = (d?.minutely_15?.temperature_2m || []).find(v => v != null);   // zdajšnja četrturna vrednost (modelska temperatura zraka v dolini)
    return { cape, li, t: t ?? null, ugodno: cape >= HAIL_CAPE_MIN && li <= HAIL_LI_MAX };
  } catch (_) { return { cape: null, li: null, t: null, ugodno: false }; }
}

// Prenesi in razčleni radar; vrne null, če je slika prestara ali nedosegljiva.
async function _radFetch() {
  let res;
  try {
    const ctrl = new AbortController(); const tid = setTimeout(() => ctrl.abort(), 12000);
    res = await fetch(RADAR_URL, { signal: ctrl.signal, cf: { cacheTtl: 60 } }).finally(() => clearTimeout(tid));
  } catch (_) { return null; }
  if (!res.ok) return null;
  const lm = res.headers.get("last-modified");
  const ageMin = lm ? (Date.now() - new Date(lm).getTime()) / 60000 : 0;
  if (ageMin > RADAR_MAX_AGE_MIN) return null;      // zastarela slika — rajši nič kot narobe
  const g = _gifDecodeFrames(new Uint8Array(await res.arrayBuffer()));
  if (!g.palette || g.frames.length < 4) return null;
  const lut = _radLut(g.palette);
  const lv = _radDistinct(g.frames, g.width).map(f => _radLevels(f, lut, g.width));
  if (lv.length < 4) return null;
  const [x0, y0] = _radLonLat2Px(12.6, 47.1), [x1, y1] = _radLonLat2Px(16.5, 45.3);
  const roi = { x0: Math.round(x0), x1: Math.round(x1), y0: Math.round(y0), y1: Math.round(y1) };
  const motion = _radMotion(lv[lv.length - 4], lv[lv.length - 1], g.width, 3 * RAD_STEP_MIN, roi);
  if (!motion) return null;
  return { w: g.width, h: g.height, levels: lv[lv.length - 1], motion, ageMin };
}

// Izračunaj stanje za vse vasi in ga shrani v R2, da ga /nowcast le prebere.
async function _radNowcastAll(env) {
  const rad = await _radFetch();
  if (!rad) return null;
  const okolje = await _radOkolje();
  const vrsta = _radVrsta(okolje.t);
  const vasi = NOWCAST_VASI.map(v => {
    const n = _radVillage(rad.levels, rad.w, rad.h, rad.motion, v);
    n.vrsta = vrsta;
    if (vrsta !== "dez") {                         // ob ledišču je močna odbojnost moker sneg, ne nevihta ali toča
      n.nevihta = null; n.jedro = null; n.toca = false;
    } else {
      n.toca = n.jedro != null && okolje.ugodno;   // jedro + ugodno okolje
    }
    return n;
  });
  const out = {
    ts: new Date().toISOString(),
    starost_min: Math.round(rad.ageMin),
    premik: { kmh: Math.round(rad.motion.kmh), smer: Math.round(rad.motion.smer), r: Number(rad.motion.r.toFixed(2)) },
    okolje, vasi,
  };
  try { await env?.PHOTOS_R2?.put("nowcast/latest.json", JSON.stringify(out), { httpMetadata: { contentType: "application/json" } }); } catch (_) {}
  return out;
}

// Obvesti samo naročnike izbrane vasi. Ločena hladilna doba po vasi in vrsti
// dogodka, da isti prihod celice ne pošlje več obvestil zapored.
const RADAR_COOLDOWN_MS = 60 * 60 * 1000;
async function _cronCheckRadarNowcast(env) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return false;
  const nc = await _radNowcastAll(env);
  if (!nc) return false;

  let subs = []; try { const o = await r2.get("push/subs.json"); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {}
  // Naročnine od prej vasi nimajo — dokler je uporabnik ne izbere, veljajo za
  // postajo na Rečici. Brez tega bi obstoječi naročniki po tej spremembi tiho
  // nehali dobivati napovedna obvestila.
  const vasZaSub = (s) => (NOWCAST_VASI.some(v => v.id === s.vas) ? s.vas : NOWCAST_VASI[0].id);
  const vasiZNarocniki = new Set(subs.map(vasZaSub));
  if (!vasiZNarocniki.size) return true;              // radar deluje, le nihče ni naročen

  let state = {}; try { const o = await r2.get("push/radar_state.json"); state = o ? JSON.parse(await o.text()) : {}; } catch (_) {}
  const now = Date.now();
  let changed = false;

  for (const v of nc.vasi) {
    if (!vasiZNarocniki.has(v.id)) continue;
    const vas = NOWCAST_VASI.find(x => x.id === v.id);
    // Najresnejši dogodek najprej — o isti celici ne pošiljamo dveh obvestil.
    // Vsakič zahtevamo, da dogodek še ni v teku: opozorilo o toči, ki že pada,
    // je le nadloga.
    let key = null, body = null;
    // Vse stavke gradimo z mestnikom (`loc`), ker se le ta ujema z vsemi
    // imeni na seznamu — "se približuje Mozirju" bi zahtevalo še dajalnik.
    if (v.toca && v.zdaj < RADAR_L_CORE) {
      key = "toca";
      body = "🧊 Možnost toče " + vas.loc + ": močno jedro prihaja čez ~" + v.jedro + " min. Radar toče od močnega naliva ne loči zanesljivo — pripravi se, a ne paniči.";
    } else if (v.nevihta != null && v.zdaj < RADAR_L_STORM) {
      key = "nevihta";
      body = "⛈️ Nevihta " + vas.loc + " čez ~" + v.nevihta + " min.";
    } else if (v.dez != null && v.zdaj < RADAR_L_RAIN) {
      key = "dez";
      body = v.vrsta === "sneg" ? "🌨️ Sneg " + vas.loc + " čez ~" + v.dez + " min."
        : v.vrsta === "dez-sneg" ? "🌨️ Dež s snegom " + vas.loc + " čez ~" + v.dez + " min."
        : "🌧️ Dež " + vas.loc + " čez ~" + v.dez + " min.";
    }
    if (!key) continue;
    const sKey = v.id + ":" + key;
    const st = state[sKey] || { lastSent: 0 };
    if (now - (st.lastSent || 0) < RADAR_COOLDOWN_MS) continue;
    await _pushAll(env, {
      title: "Meteorec — " + vas.name,
      body, url: "/", tag: "wx-nc-" + v.id + "-" + key,
    }, s => vasZaSub(s) === v.id);
    state[sKey] = { lastSent: now };
    changed = true;
  }
  if (changed) await r2.put("push/radar_state.json", JSON.stringify(state), { httpMetadata: { contentType: "application/json" } });
  return true;
}

// ═══════════════════════════════════════════════════════════
//  Lasten kompozit padavin nad Slovenijo in širšo okolico
// ═══════════════════════════════════════════════════════════
// Nobeden od virov sam ne zadošča, zato ju sestavimo:
//   jedro  — ARSO si0-rm-anim.gif: ~0,5 km in 5 minut, a takoj čez mejo slep;
//   obroč  — EUMETNET OPERA (produkt CIRRUS, največja odbojnost DBZH):
//            1 km, 5 minut, vsa Evropa, CC BY 4.0 in brez prijave.
//
// Georeferenco obeh smo preverili navzkrižno na dežju 1. 8. 2026: polji
// padavin se ujameta celico za celico, preostali zamik je pod 1 km in ga
// pojasnita zaokroževanje na mrežo ter to, da posnetka nista z iste minute.
//
// OPERA GeoTIFF je tlakovan, zato z zahtevkom Range preberemo samo štiri
// ploščice nad našim oknom — ~115 KB namesto 2,7 MB cele datoteke.
// Naslov se je decembra 2026 preselil s CloudFerra k EUMETSAT-u (stari bucket je
// ostal dosegljiv, a prazen, zato napake ni bilo videti). Kje je vir zdaj, piše v
// https://eumetnet.github.io/openradardata-documentation/1-ORD-API-overview/
const OPERA_S3 = "https://s3.r1.cloud.eumetsat.int/openradar-24h";
const OPERA_MAX_AGE_MIN = 30;
const OPERA_IZPAD_MIN = 90;   // nad tem radar_composite v /health javi izpad vira

// Izsek, ki ga rišemo: Slovenija s celotnim alpsko-jadranskim zaledjem.
// Dva izseka. Široki pokriva alpsko-jadransko zaledje, ozki pa dolino, kjer
// stoji postaja: ta je v celoti znotraj 120 km od Lisce in Pasje ravni, torej
// je čisto ARSO jedro. Ker ga rišemo trikrat finejše od izvornih 0,5 km, ga
// vzorčimo gladko — pri širokem to ne pride v poštev, ker je izris tam
// praktično 1 : 1 z virom in bi glajenje detajl le razmazalo.
const COMP_VIEWS = {
  sirok: {
    lon0: 11.5, lon1: 17.8, lat0: 44.4, lat1: 47.9, w: 1024,
    ime: "Slovenija in širša okolica", gladkoArso: false,
  },
  savinja: {
    lon0: 14.25, lon1: 15.55, lat0: 46.0, lat1: 46.65, w: 640,
    ime: "Zgornja Savinjska dolina", gladkoArso: true,
  },
};
const COMP_VIEW_DEFAULT = "sirok";

// Lambertova azimutalna ploskovno enaka projekcija mreže OPERA (iz GeoTIFF-a).
const LAEA = { lat0: 55, lon0: 10, fe: 1950000, fn: -2100000, a: 6378137, f: 1 / 298.257223563 };

// Naša lestvica v mm/h. Prve stopnje so polprosojne, da šibka polja ne
// prekrijejo zemljevida pod seboj.
const COMP_MMH = [0.1, 0.2, 0.5, 1, 2, 3, 5, 8, 12, 20, 30, 50, 80, 120];
const COMP_RGB = [
  [90, 150, 255], [50, 120, 255], [0, 90, 235], [0, 160, 230], [0, 200, 180],
  [40, 205, 70], [130, 220, 0], [210, 230, 0], [255, 200, 0], [255, 150, 0],
  [255, 90, 0], [225, 20, 20], [175, 0, 60], [190, 0, 190],
];
const COMP_ALPHA = [110, 150, 190, 225, 245, 255, 255, 255, 255, 255, 255, 255, 255, 255];

// Naša radarja in doseg, znotraj katerega ima ARSO prednost pred OPERA.
const COMP_SI_RADARJI = [[46.068, 15.285], [46.099, 14.234]];  // Lisca, Pasja ravan
const COMP_R_JEDRO = 120, COMP_R_ROB = 170;                    // km
const COMP_KM_LAT = 111.32, COMP_KM_LON = 77.2;                // 1° pri ~46,2 °N

// Barvna lestvica zgoraj je lestvica *legende*. Za izris jo podrobimo, ker
// ima obroč zvezne vrednosti in bi ga 14 stopenj razrezalo v vidne pasove.
// Paletni PNG prenese 256 vnosov, zato je to zastonj.
const COMP_SUB = 3;
const _COMP_SCALE = (() => {
  const mmh = [], rgb = [], alpha = [];
  for (let i = 0; i < COMP_MMH.length; i++) {
    const m0 = COMP_MMH[i], m1 = i + 1 < COMP_MMH.length ? COMP_MMH[i + 1] : COMP_MMH[i] * 1.5;
    const c0 = COMP_RGB[i], c1 = i + 1 < COMP_RGB.length ? COMP_RGB[i + 1] : COMP_RGB[i];
    const a0 = COMP_ALPHA[i], a1 = i + 1 < COMP_ALPHA.length ? COMP_ALPHA[i + 1] : COMP_ALPHA[i];
    for (let k = 0; k < COMP_SUB; k++) {
      const t = k / COMP_SUB;
      mmh.push(m0 * Math.pow(m1 / m0, t));                       // geometrično, kot je lestvica
      rgb.push(c0.map((v, j) => Math.round(v + (c1[j] - v) * t)));
      alpha.push(Math.round(a0 + (a1 - a0) * t));
    }
  }
  return { mmh, rgb, alpha };
})();

// ── Projekcije ─────────────────────────────────────────────
// Avtalična širina zahteva logaritem, zato jo računamo enkrat na vrstico.
const _LAEA = (() => {
  const e2 = LAEA.f * (2 - LAEA.f), e = Math.sqrt(e2);
  const q = (p) => { const s = Math.sin(p); return (1 - e2) * (s / (1 - e2 * s * s) - (1 / (2 * e)) * Math.log((1 - e * s) / (1 + e * s))); };
  const p0 = LAEA.lat0 * Math.PI / 180, qp = q(Math.PI / 2);
  const b0 = Math.asin(q(p0) / qp), Rq = LAEA.a * Math.sqrt(qp / 2);
  const m0 = Math.cos(p0) / Math.sqrt(1 - e2 * Math.sin(p0) ** 2);
  return { q, qp, Rq, D: LAEA.a * m0 / (Rq * Math.cos(b0)), sinb0: Math.sin(b0), cosb0: Math.cos(b0) };
})();

function _laeaXY(lat, lon) {
  const b = Math.asin(_LAEA.q(lat * Math.PI / 180) / _LAEA.qp), dl = (lon - LAEA.lon0) * Math.PI / 180;
  const sb = Math.sin(b), cb = Math.cos(b), sd = Math.sin(dl), cd = Math.cos(dl);
  const B = _LAEA.Rq * Math.sqrt(2 / (1 + _LAEA.sinb0 * sb + _LAEA.cosb0 * cb * cd));
  return [B * _LAEA.D * cb * sd + LAEA.fe, (B / _LAEA.D) * (_LAEA.cosb0 * sb - _LAEA.sinb0 * cb * cd) + LAEA.fn];
}

// Sliko rišemo v Web Mercatorju, ker jo Leaflet prek L.imageOverlay položi
// na pravokotnik v prav tej projekciji; enakopravokotna slika bi se raztegnila.
const _mercY = (lat) => Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360));
const _mercLat = (y) => (2 * Math.atan(Math.exp(y)) - Math.PI / 2) * 180 / Math.PI;

// ── Bralnik tlakovanega GeoTIFF-a ──────────────────────────
function _tiffIFD(buf) {
  const dv = new DataView(buf);
  if (dv.getUint8(0) !== 0x49 || dv.getUint8(1) !== 0x49) throw new Error("TIFF ni little-endian");
  const ifd = dv.getUint32(4, true), n = dv.getUint16(ifd, true), t = {};
  for (let i = 0; i < n; i++) {
    const o = ifd + 2 + i * 12;
    const tag = dv.getUint16(o, true), typ = dv.getUint16(o + 2, true), cnt = dv.getUint32(o + 4, true);
    const sz = { 3: 2, 4: 4, 12: 8 }[typ];
    if (!sz) continue;
    const at = sz * cnt <= 4 ? o + 8 : dv.getUint32(o + 8, true);
    const v = new Array(cnt);
    for (let k = 0; k < cnt; k++) {
      v[k] = typ === 3 ? dv.getUint16(at + k * 2, true)
           : typ === 4 ? dv.getUint32(at + k * 4, true)
           : dv.getFloat64(at + k * 8, true);
    }
    t[tag] = v;
  }
  return {
    w: t[256][0], h: t[257][0], tw: t[322][0], th: t[323][0], spp: t[277][0],
    offs: t[324], lens: t[325],
    px: t[33550][0], py: t[33550][1], ox: t[33922][3], oy: t[33922][4],
  };
}

async function _inflate(bytes) {
  const ds = new DecompressionStream("deflate");
  const w = ds.writable.getWriter(); w.write(bytes); w.close();
  return new Uint8Array(await new Response(ds.readable).arrayBuffer());
}

// Ključi so OPERA@YYYYMMDDThhmm@0@DBZH.tiff; posnetek pride ~6 minut po
// terminu, zato ob prehodu ure pogledamo tudi prejšnjo.
function _operaPrefix(d) {
  const p = (n) => String(n).padStart(2, "0");
  const Y = d.getUTCFullYear(), M = p(d.getUTCMonth() + 1), D = p(d.getUTCDate());
  return `${Y}/${M}/${D}/OPERA/COMP/OPERA@${Y}${M}${D}T${p(d.getUTCHours())}`;
}

// Seznam si znotraj izolata zapomnimo za minuto: nov posnetek je vsakih pet
// minut, ta klic pa naredijo skoraj vsi radarski endpointi, zahtevek pa ima na
// brezplačnem planu omejeno število podzahtevkov (izris "sirok" jih porabi
// veliko za ploščice OPERA). Prazen izid ni odgovor, ampak izpad vira, zato se
// ne shrani.
let _operaKeysMemo = { ms: 0, keys: null };

// Ključi zadnjih treh ur, urejeni od najstarejšega. Tri ure, ker mora seznam
// pokriti celotno animacijo tudi tik po prehodu polne ure: OPERA zaostaja za
// realnim časom ~10 minut, animacija sega uro nazaj od zadnjega posnetka, zato
// je najstarejši potrebni žig lahko star 75 minut (ob 05:05 je to 03:50). Z
// dvema urama sta v takem trenutku najstarejša okvirja izpadla iz seznama in
// animacija se je začela s premikajočim se robom namesto z isto uro nazaj.
async function _operaKeys() {
  if (_operaKeysMemo.keys && Date.now() - _operaKeysMemo.ms < 60000) return _operaKeysMemo.keys;
  const out = [];
  for (const back of [7200e3, 3600e3, 0]) {
    try {
      const pfx = _operaPrefix(new Date(Date.now() - back));
      const r = await fetch(`${OPERA_S3}?list-type=2&prefix=${encodeURIComponent(pfx)}&max-keys=200`, { cf: { cacheTtl: 60 } });
      if (!r.ok) continue;
      out.push(...[...(await r.text()).matchAll(/<Key>([^<]+@DBZH\.tiff)<\/Key>/g)].map(m => m[1]));
    } catch (_) {}
  }
  out.sort();
  if (out.length) _operaKeysMemo = { ms: Date.now(), keys: out };
  return out;
}

async function _operaLatestKey() {
  const keys = await _operaKeys();
  return keys.length ? keys[keys.length - 1] : null;
}

// Ključ posnetka po časovnem žigu — brez seznama, saj je pot znana.
function _operaKeyForStamp(stamp) {
  const m = stamp.match(/^(\d{4})(\d{2})(\d{2})T(\d{4})$/);
  if (!m) return null;
  return `${m[1]}/${m[2]}/${m[3]}/OPERA/COMP/OPERA@${stamp}@0@DBZH.tiff`;
}

const _compStamp = (key) => (key.match(/@(\d{8}T\d{4})@/) || [])[1] || null;
function _compStampMs(stamp) {
  const m = stamp.match(/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})$/);
  return m ? Date.parse(`${m[1]}-${m[2]}-${m[3]}T${m[4]}:${m[5]}:00Z`) : NaN;
}
function _msToStamp(ms) {
  const d = new Date(ms), p = (n) => String(n).padStart(2, "0");
  return `${d.getUTCFullYear()}${p(d.getUTCMonth() + 1)}${p(d.getUTCDate())}T${p(d.getUTCHours())}${p(d.getUTCMinutes())}`;
}

// OPERA včasih obstane za več ur (zunanji vir), ARSO pa teče
// naprej — brez tega bi seznam okvirjev ostal prazen in bi frontend javil
// "Radar ni dosegljiv", čeprav je slovenski kompozit povsem v redu. Vrne
// samo čas zadnjega ARSO okvirja (poravnan na 5-minutno mrežo); sam izris
// tudi brez OPERA že zna narisati samo ARSO jedro (glej _radarComposite).
async function _arsoLatestMs() {
  try {
    const ctrl = new AbortController(); const tid = setTimeout(() => ctrl.abort(), 8000);
    let res = await fetch(RADAR_URL, { method: "HEAD", signal: ctrl.signal, cf: { cacheTtl: 60 } }).finally(() => clearTimeout(tid));
    if (res.status === 405 || res.status === 501) {
      const ctrl2 = new AbortController(); const tid2 = setTimeout(() => ctrl2.abort(), 8000);
      res = await fetch(RADAR_URL, { signal: ctrl2.signal, cf: { cacheTtl: 60 } }).finally(() => clearTimeout(tid2));
    }
    if (!res.ok) return null;
    const lm = res.headers.get("last-modified");
    if (!lm) return null;
    const lmMs = new Date(lm).getTime();
    if (Number.isNaN(lmMs) || (Date.now() - lmMs) / 60000 > RADAR_MAX_AGE_MIN) return null;
    return Math.floor(lmMs / ARSO_STEP_MS) * ARSO_STEP_MS;
  } catch (_) { return null; }
}

// Preberi samo ploščice, ki pokrivajo dano okno v koordinatah mreže.
async function _operaWindow(key, bbox) {
  const url = `${OPERA_S3}/${key}`;
  const head = await fetch(url, { headers: { Range: "bytes=0-16383" }, cf: { cacheTtl: 300 } });
  if (!head.ok) throw new Error("OPERA glava HTTP " + head.status);
  const hdr = _tiffIFD(await head.arrayBuffer());

  const c0 = Math.max(0, Math.floor((bbox.x0 - hdr.ox) / hdr.px));
  const c1 = Math.min(hdr.w - 1, Math.ceil((bbox.x1 - hdr.ox) / hdr.px));
  const r0 = Math.max(0, Math.floor((hdr.oy - bbox.y1) / hdr.py));
  const r1 = Math.min(hdr.h - 1, Math.ceil((hdr.oy - bbox.y0) / hdr.py));
  const ow = c1 - c0 + 1, oh = r1 - r0 + 1;
  const data = new Float32Array(ow * oh).fill(NaN);
  const tx = Math.ceil(hdr.w / hdr.tw);

  const jobs = [];
  for (let tr = Math.floor(r0 / hdr.th); tr <= Math.floor(r1 / hdr.th); tr++) {
    for (let tc = Math.floor(c0 / hdr.tw); tc <= Math.floor(c1 / hdr.tw); tc++) {
      const i = tr * tx + tc;
      jobs.push((async () => {
        const res = await fetch(url, { headers: { Range: `bytes=${hdr.offs[i]}-${hdr.offs[i] + hdr.lens[i] - 1}` }, cf: { cacheTtl: 300 } });
        if (!res.ok) return;
        const raw = await _inflate(new Uint8Array(await res.arrayBuffer()));
        const f = new Float32Array(raw.buffer, raw.byteOffset, Math.floor(raw.byteLength / 4));
        for (let y = 0; y < hdr.th; y++) {
          const gy = tr * hdr.th + y;
          if (gy < r0 || gy > r1) continue;
          for (let x = 0; x < hdr.tw; x++) {
            const gx = tc * hdr.tw + x;
            if (gx < c0 || gx > c1) continue;
            data[(gy - r0) * ow + (gx - c0)] = f[(y * hdr.tw + x) * hdr.spp];
          }
        }
      })());
    }
  }
  await Promise.all(jobs);
  return { data, w: ow, h: oh, c0, r0, ox: hdr.ox, oy: hdr.oy, px: hdr.px, py: hdr.py };
}

// ── Zapis indeksiranega PNG ────────────────────────────────
// Paletni PNG je za radarsko sliko nekajkrat manjši od RGBA, ker so velike
// ploskve enake barve; risalnika v Workerju tako ali tako ni.
const _CRC_T = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
  return t;
})();
function _crc32(b) { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = _CRC_T[(c ^ b[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }

function _pngChunk(type, data) {
  const out = new Uint8Array(12 + data.length), dv = new DataView(out.buffer);
  dv.setUint32(0, data.length);
  for (let i = 0; i < 4; i++) out[4 + i] = type.charCodeAt(i);
  out.set(data, 8);
  dv.setUint32(8 + data.length, _crc32(out.subarray(4, 8 + data.length)));
  return out;
}

async function _pngIndexed(idx, w, h, rgb, alpha) {
  const raw = new Uint8Array((w + 1) * h);
  for (let y = 0; y < h; y++) raw.set(idx.subarray(y * w, (y + 1) * w), y * (w + 1) + 1);  // filter 0
  const cs = new CompressionStream("deflate");
  const wr = cs.writable.getWriter(); wr.write(raw); wr.close();
  const z = new Uint8Array(await new Response(cs.readable).arrayBuffer());

  const ihdr = new Uint8Array(13), dv = new DataView(ihdr.buffer);
  dv.setUint32(0, w); dv.setUint32(4, h);
  ihdr[8] = 8; ihdr[9] = 3;                       // 8 bitov, paleta
  const plte = new Uint8Array(rgb.length * 3);
  rgb.forEach((c, i) => plte.set(c, i * 3));

  const parts = [
    new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10]),
    _pngChunk("IHDR", ihdr), _pngChunk("PLTE", plte),
    _pngChunk("tRNS", new Uint8Array(alpha)),
    _pngChunk("IDAT", z), _pngChunk("IEND", new Uint8Array(0)),
  ];
  const png = new Uint8Array(parts.reduce((s, p) => s + p.length, 0));
  let o = 0; for (const p of parts) { png.set(p, o); o += p.length; }
  return png;
}

// ── Sestavljanje ───────────────────────────────────────────
// Iz ARSO animacije (90 minut, korak 5 minut) vzamemo okvir, ki časovno
// pripada danemu posnetku OPERA, in ne kar zadnjega — sicer bi bilo jedro
// animacije za uro nazaj povsod isto in bi se razhajalo z obročem.
//
// Nacionalni kompozit je hitrejši od evropskega: najnovejši ARSO okvir je
// tipično 5–10 minut pred najnovejšim posnetkom OPERA. Izmerjeno na dveh
// vremenskih situacijah 1. 8. 2026 z navzkrižno korelacijo mask padavin —
// zamik po tej formuli ostane pod pol okvirja (~1 km pri običajni hitrosti
// celic), medtem ko bi parjenje "najnovejši z najnovejšim" zgrešilo za 3 km.
const ARSO_STEP_MS = 5 * 60000;

// Dekodirano ARSO animacijo si zapomnimo za minuto (isti vzorec kot
// _operaKeysMemo). En sam GIF nosi vse okvirje zadnjih ~90 minut, torej je za
// vsak žig, ki ga v tem tiku rišemo, potreben isti prenos in isto dekodiranje —
// prenos pokrije robni predpomnilnik (cf.cacheTtl), dekodiranje pa ne. Brez
// memoja je vsak dorisan okvir plačal svoje dekodiranje cele animacije, kar je
// pri dorisovanju lukenj (spodaj) največji posamezen strošek CPU. Hranimo samo
// izluščene okvirje in paleto, ne surovega odgovora.
//
// Izmerjeno na posnetku z 10. 9. 2026 (Node, 26 klicev = celo okno animacije
// krat oba pogleda): brez memoja 26 prenosov in 4576 ms, z memojem 1 prenos in
// 531 ms. Ravno to je pred prehodom na plačljivi plan onemogočalo dorisovanje
// več kot dveh okvirjev na tik.
let _arsoGifMemo = null;

async function _arsoAnim() {
  if (_arsoGifMemo && Date.now() - _arsoGifMemo.ms < 60000) return _arsoGifMemo;
  const ctrl = new AbortController(); const tid = setTimeout(() => ctrl.abort(), 12000);
  const res = await fetch(RADAR_URL, { signal: ctrl.signal, cf: { cacheTtl: 60 } }).finally(() => clearTimeout(tid));
  if (!res.ok) return null;
  const lm = res.headers.get("last-modified");
  const lmMs = lm ? new Date(lm).getTime() : Date.now();
  const g = _gifDecodeFrames(new Uint8Array(await res.arrayBuffer()));
  if (!g.palette || !g.frames.length) return null;
  const frames = _radDistinct(g.frames, g.width);
  if (!frames.length) return null;
  _arsoGifMemo = { ms: Date.now(), lmMs, frames, lut: _radLut(g.palette), w: g.width, h: g.height };
  return _arsoGifMemo;
}

async function _compArso(stampMs) {
  try {
    const a = await _arsoAnim();
    if (!a) return null;
    // Starost se meri ob VSAKEM klicu, ne ob polnjenju memoja — sicer bi
    // minuto po tem, ko vir obstane, še vedno vračali okvirje kot sveže.
    if ((Date.now() - a.lmMs) / 60000 > RADAR_MAX_AGE_MIN) return null;   // animacija stoji

    const newestMs = Math.floor(a.lmMs / ARSO_STEP_MS) * ARSO_STEP_MS;
    const k = Math.round((newestMs - stampMs) / ARSO_STEP_MS);
    const i = a.frames.length - 1 - k;
    if (i < 0 || i >= a.frames.length) return null;      // zunaj 90-minutne animacije
    return { levels: _radLevels(a.frames[i], a.lut, a.w), w: a.w, h: a.h, zamikMin: k * 5 };
  } catch (_) { return null; }
}

function _compLevel(mmh) {
  const s = _COMP_SCALE.mmh;
  let L = 0;
  for (let i = 0; i < s.length; i++) if (mmh >= s[i]) L = i + 1;
  return L;
}

// Odbojnost v mm/h. NaN pomeni izmerjeno brez padavin, vrednost pod -1e5
// pa da radar tja ne vidi — to dvoje je treba ločiti, sicer bi luknje v
// pokritju zgladili v suho.
const _dbzMmh = (v) => Number.isNaN(v) ? 0 : Math.pow(Math.pow(10, v / 10) / 200, 1 / 1.6);

// Dvolinearno vzorčenje obroča. Mreža OPERA je 1 km, izris pa pol tega, zato
// najbližji sosed nariše vidne kvadratke; glajenje ne doda podatka, odstrani
// pa stopnice. Če je katerikoli od štirih sosedov zunaj pokritja, se vrnemo
// na najbližjega — drugače bi rob pokritja razmazali v padavine.
function _operaSample(win, fx, fy) {
  const x0 = Math.floor(fx), y0 = Math.floor(fy);
  const x1 = x0 + 1, y1 = y0 + 1;
  if (x0 < 0 || y0 < 0 || x1 >= win.w || y1 >= win.h) {
    const cx = Math.round(fx), cy = Math.round(fy);
    if (cx < 0 || cy < 0 || cx >= win.w || cy >= win.h) return -1;
    const v = win.data[cy * win.w + cx];
    return v < -1e5 ? -1 : _dbzMmh(v);
  }
  const a = win.data[y0 * win.w + x0], b = win.data[y0 * win.w + x1];
  const c = win.data[y1 * win.w + x0], d = win.data[y1 * win.w + x1];
  if (a < -1e5 || b < -1e5 || c < -1e5 || d < -1e5) {
    const v = win.data[Math.round(fy) * win.w + Math.round(fx)];
    return v < -1e5 ? -1 : _dbzMmh(v);
  }
  const tx = fx - x0, ty = fy - y0;
  return (_dbzMmh(a) * (1 - tx) + _dbzMmh(b) * tx) * (1 - ty)
       + (_dbzMmh(c) * (1 - tx) + _dbzMmh(d) * tx) * ty;
}

// Vzorčenje ARSO jedra. Pri gladkem načinu interpoliramo v mm/h in ne po
// stopnjah, ker je lestvica geometrijska in bi vmesne stopnje sicer preskakovale.
function _arsoSample(arso, fx, fy, gladko) {
  const g = (x, y) => { const L = arso.levels[y * arso.w + x]; return L ? RADAR_LEVEL_MMH[L - 1] : 0; };
  const x0 = Math.floor(fx), y0 = Math.floor(fy);
  if (!gladko || x0 < 0 || y0 < 0 || x0 + 1 >= arso.w || y0 + 1 >= arso.h) {
    const x = Math.round(fx), y = Math.round(fy);
    return (x < 0 || y < 0 || x >= arso.w || y >= arso.h) ? null : g(x, y);
  }
  const tx = fx - x0, ty = fy - y0;
  return (g(x0, y0) * (1 - tx) + g(x0 + 1, y0) * tx) * (1 - ty)
       + (g(x0, y0 + 1) * (1 - tx) + g(x0 + 1, y0 + 1) * tx) * ty;
}

// Okno v koordinatah mreže: projekcija ni poravnana z mrežo poldnevnikov,
// zato robove okna vzorčimo in vzamemo očrtani pravokotnik. Izluščeno iz
// _radarComposite, da si ga lahko izposodi tudi cron, kadar mora OPERA/ARSO
// prenesti vnaprej (glej _cronRenderRadarComposite).
function _compBBox(V) {
  const bb = { x0: Infinity, x1: -Infinity, y0: Infinity, y1: -Infinity };
  for (let i = 0; i <= 40; i++) {
    const t = i / 40;
    const la = V.lat0 + (V.lat1 - V.lat0) * t, lo = V.lon0 + (V.lon1 - V.lon0) * t;
    for (const [a, b] of [[la, V.lon0], [la, V.lon1], [V.lat0, lo], [V.lat1, lo]]) {
      const [x, y] = _laeaXY(a, b);
      bb.x0 = Math.min(bb.x0, x); bb.x1 = Math.max(bb.x1, x);
      bb.y0 = Math.min(bb.y0, y); bb.y1 = Math.max(bb.y1, y);
    }
  }
  return bb;
}

// Vrne PNG in podatke o obeh virih. Če OPERA odpove, narišemo samo ARSO
// jedro — nepopolna slika je še vedno boljša od napake. `sources`, če
// podan, je že prenesen [win, arso] par (deli ga s sledenjem nevihtnim
// celicam, da se za isti "sirok" izris ne prenese dvakrat).
async function _radarComposite(key, stampMs, view, sources) {
  const V = view || COMP_VIEWS[COMP_VIEW_DEFAULT];
  const W = V.w;
  const H = Math.round(W * (_mercY(V.lat1) - _mercY(V.lat0)) / ((V.lon1 - V.lon0) * Math.PI / 180));
  const y0 = _mercY(V.lat1), y1 = _mercY(V.lat0);

  const [win, arso] = sources || await Promise.all([
    _operaWindow(key, _compBBox(V)).catch(() => null),
    _compArso(stampMs),
  ]);
  if (!win && !arso) throw new Error("noben radarski vir ni dosegljiv");

  const idx = new Uint8Array(W * H);
  const NODATA = _COMP_SCALE.rgb.length + 1;
  const R2_JEDRO = COMP_R_JEDRO * COMP_R_JEDRO, R2_ROB = COMP_R_ROB * COMP_R_ROB;

  // Kar je odvisno samo od stolpca, izračunamo vnaprej — sicer bi sinus in
  // kosinus tekla stotisočkrat.
  const sinDl = new Float64Array(W), cosDl = new Float64Array(W);
  const arsoX = new Float64Array(W), dxKm = new Float64Array(W * COMP_SI_RADARJI.length);
  for (let x = 0; x < W; x++) {
    const lo = V.lon0 + (V.lon1 - V.lon0) * (x + 0.5) / W;
    const dl = (lo - LAEA.lon0) * Math.PI / 180;
    sinDl[x] = Math.sin(dl); cosDl[x] = Math.cos(dl);
    arsoX[x] = RAD_AX * lo + RAD_BX;
    COMP_SI_RADARJI.forEach(([, rlo], k) => { dxKm[k * W + x] = (lo - rlo) * COMP_KM_LON; });
  }

  let nBlind = 0;
  for (let y = 0; y < H; y++) {
    const la = _mercLat(y0 - (y0 - y1) * (y + 0.5) / H);
    const b = Math.asin(_LAEA.q(la * Math.PI / 180) / _LAEA.qp), sb = Math.sin(b), cb = Math.cos(b);
    const arsoY = RAD_AY * la + RAD_BY;
    const dyKm = COMP_SI_RADARJI.map(([rla]) => (la - rla) * COMP_KM_LAT);
    const row = y * W;

    for (let x = 0; x < W; x++) {
      let mmh = -1;                                  // -1 = nihče ne vidi

      if (win) {
        const B = _LAEA.Rq * Math.sqrt(2 / (1 + _LAEA.sinb0 * sb + _LAEA.cosb0 * cb * cosDl[x]));
        const fx = ((B * _LAEA.D * cb * sinDl[x] + LAEA.fe) - win.ox) / win.px - win.c0;
        const fy = (win.oy - ((B / _LAEA.D) * (_LAEA.cosb0 * sb - _LAEA.sinb0 * cb * cosDl[x]) + LAEA.fn)) / win.py - win.r0;
        mmh = _operaSample(win, fx, fy);             // Marshall-Palmer je v _dbzMmh
      }

      if (arso) {
        let d2 = Infinity;
        for (let k = 0; k < COMP_SI_RADARJI.length; k++) {
          const dx = dxKm[k * W + x], dy = dyKm[k];
          const s = dx * dx + dy * dy;
          if (s < d2) d2 = s;
        }
        if (d2 < R2_ROB) {
          const a = _arsoSample(arso, arsoX[x], arsoY, V.gladkoArso);
          // Znotraj dosega naših radarjev ima ARSO prednost (štirikrat boljša
          // ločljivost istih meritev), v prehodnem pasu vzamemo močnejšega od
          // obeh, da na šivu ne nastane luknja.
          if (a != null) {
            if (d2 <= R2_JEDRO) mmh = a;
            else mmh = Math.max(mmh, a);
          }
        }
      }

      if (mmh < 0) { idx[row + x] = NODATA; nBlind++; }
      else idx[row + x] = _compLevel(mmh);
    }
  }

  const png = await _pngIndexed(idx, W, H,
    [[0, 0, 0], ..._COMP_SCALE.rgb, [120, 125, 135]],
    [0, ..._COMP_SCALE.alpha, 45]);
  return { png, w: W, h: H, opera: !!win, arso: !!arso, brezPodatkov: nBlind / (W * H) };
}

// Vsak izrisan okvir hranimo v R2 pod svojim ključem, ker jih animacija
// potrebuje več hkrati. Za uro nazaj je to ~13 slik po 20 KB; starejše
// pobriše _radarCompositeUpkeep. Brez R2 se slika izriše ob vsakem zahtevku.
const COMP_R2_PREFIX = "radar/comp-";
const COMP_ANIM_MIN = 60;                       // dolžina animacije
const COMP_KEEP_MS = (COMP_ANIM_MIN + 20) * 60000;

async function _radarCompositeCached(env, stamp, viewId, sources) {
  const r2 = env?.PHOTOS_R2;
  const vid = COMP_VIEWS[viewId] ? viewId : COMP_VIEW_DEFAULT;
  if (!stamp) {
    const key = await _operaLatestKey();
    stamp = key ? _compStamp(key) : null;
    if (!stamp) {
      const arsoMs = await _arsoLatestMs();
      stamp = arsoMs ? _msToStamp(arsoMs) : null;
    }
    if (!stamp) throw new Error("noben radarski vir ni dosegljiv");
  }
  const r2key = `${COMP_R2_PREFIX}${vid}-${stamp}.png`;

  if (r2) {
    try {
      const o = await r2.get(r2key);
      if (o) return { body: await o.arrayBuffer(), stamp, meta: o.customMetadata || {}, cached: true };
    } catch (_) {}
  }

  const key = _operaKeyForStamp(stamp);
  if (!key) throw new Error("neveljaven časovni žig");
  const c = await _radarComposite(key, _compStampMs(stamp), COMP_VIEWS[vid], sources);
  const meta = {
    stamp, pogled: vid,
    opera: String(c.opera), arso: String(c.arso),
    brezPodatkov: c.brezPodatkov.toFixed(4),
    w: String(c.w), h: String(c.h),
  };
  if (r2) {
    try {
      await r2.put(r2key, c.png, { httpMetadata: { contentType: "image/png" }, customMetadata: meta });
    } catch (_) {}
  }
  return { body: c.png, stamp, meta, cached: false };
}

// Pobriši izrise, ki so padli iz animacije, in povej, kateri so ostali. Teče
// iz crona, da zahtevki po slikah ne plačujejo naštevanja vedra; en sam
// prehod seznama služi obojemu (čiščenju in iskanju lukenj), da doda nič
// zahtevkov. Vrne množico ključev "<pogled>-<žig>" ali null, če vedra ni.
async function _radarCompositeUpkeep(env) {
  const r2 = env?.PHOTOS_R2; if (!r2) return null;
  const cutoff = Date.now() - COMP_KEEP_MS;
  const imamo = new Set();
  try {
    const list = await r2.list({ prefix: COMP_R2_PREFIX, limit: 400 });
    for (const o of list.objects || []) {
      // Ključ je comp-<pogled>-<žig>.png; brez imena pogleda so ostanki
      // prejšnje sheme in gredo prav tako proč.
      const m = o.key.match(/comp-([a-z]+)-(\d{8}T\d{4})\.png$/);
      const ms = m ? _compStampMs(m[2]) : NaN;
      if (Number.isNaN(ms) || ms < cutoff) { await r2.delete(o.key); continue; }
      imamo.add(`${m[1]}-${m[2]}`);
    }
  } catch (_) { return null; }
  return imamo;
}

// ── ICON kratkoročna napoved (nadaljevanje radarske časovnice) ─────
// AROME (Météo-France) prek Open-Meteo ne pokriva Slovenije — preverjeno:
// meteofrance_arome_france_hd in _france oba vrneta prazno/napako za
// Rečico (150+ km od francoske meje). ICON (DWD, ~2 km) jo pokriva, zato
// po zadnji uri radarja nadaljuje isto animacijo s 6 urami napovedi, samo
// na pogledu "savinja". Open-Meteo nima gotove mreže — samo točkovni API —
// zato vzorčimo grobo mrežo točk v enem batch klicu (vejico ločeni
// latitude/longitude) in izrišemo enako kot kompozitni radar (ista paleta,
// isti PNG izpis), da je prehod iz radarja v napoved viden kot en trak.
const ICON_MODEL = "icon_d2";
const ICON_MODEL_FALLBACK = "icon_eu";
const ICON_HOURS = 6;
const ICON_GRID_NX = 8, ICON_GRID_NY = 6;   // 48 točk; en batch klic na urni tek
const ICON_GRID_INSET = 0.05;               // rahlo znotraj robov, brez ekstrapolacije
const ICON_R2_PREFIX = "icon/";

function _iconGrid(V) {
  const pts = [];
  for (let j = 0; j < ICON_GRID_NY; j++) {
    const lat = V.lat0 + (V.lat1 - V.lat0) * (ICON_GRID_INSET + (1 - 2 * ICON_GRID_INSET) * j / (ICON_GRID_NY - 1));
    for (let i = 0; i < ICON_GRID_NX; i++) {
      const lon = V.lon0 + (V.lon1 - V.lon0) * (ICON_GRID_INSET + (1 - 2 * ICON_GRID_INSET) * i / (ICON_GRID_NX - 1));
      pts.push([lon, lat]);
    }
  }
  return pts;
}

async function _iconFetchModel(pts, model) {
  const lats = pts.map((p) => p[1].toFixed(4)).join(",");
  const lons = pts.map((p) => p[0].toFixed(4)).join(",");
  const url = `https://api.open-meteo.com/v1/forecast?latitude=${lats}&longitude=${lons}`
    + `&hourly=precipitation&forecast_hours=${ICON_HOURS}&models=${model}&timezone=UTC`;
  let data;
  try {
    const ctrl = new AbortController(); const tid = setTimeout(() => ctrl.abort(), 15000);
    const res = await fetch(url, { signal: ctrl.signal }).finally(() => clearTimeout(tid));
    if (!res.ok) return null;
    data = await res.json();
  } catch (_) { return null; }
  const list = Array.isArray(data) ? data : [data];
  if (!list.length || list.every((d) => !d || d.error)) return null;
  // Vsako vrnjeno točko ujemi nazaj po njenih lastnih latitude/longitude
  // poljih, ne po vrstnem redu — Open-Meteo vrstnega reda znotraj batch
  // zahtevka ne dokumentira, poceni je biti defenziven.
  const out = pts.map(([lon, lat]) => {
    let best = null, bd = Infinity;
    for (const d of list) {
      if (!d || d.error || !d.hourly?.precipitation) continue;
      const dd = (d.latitude - lat) ** 2 + (d.longitude - lon) ** 2;
      if (dd < bd) { bd = dd; best = d; }
    }
    return best ? { lon, lat, precip: best.hourly.precipitation } : null;
  });
  return out.some((o) => o) ? out : null;
}

async function _iconFetch(V) {
  const pts = _iconGrid(V);
  return (await _iconFetchModel(pts, ICON_MODEL).catch(() => null))
    || (await _iconFetchModel(pts, ICON_MODEL_FALLBACK).catch(() => null));
}

// Dvolinearno vzorčenje grobe ICON mreže (enakomerna v lon/lat, torej brez
// LAEA/Mercator popravkov) — v slogu _arsoSample-a. Manjkajoče sosede
// nadomesti z najbližjim znanim, da rob mreže ne razmaže v ničlo.
function _iconSampleAt(grid, nx, ny, fx, fy, hourIdx) {
  const g = (gx, gy) => {
    const p = grid[gy * nx + gx];
    const v = p ? p.precip[hourIdx] : null;
    return v == null ? null : v;
  };
  const x0 = Math.max(0, Math.min(nx - 1, Math.floor(fx))), y0 = Math.max(0, Math.min(ny - 1, Math.floor(fy)));
  const x1 = Math.max(0, Math.min(nx - 1, x0 + 1)), y1 = Math.max(0, Math.min(ny - 1, y0 + 1));
  const a = g(x0, y0), b = g(x1, y0), c = g(x0, y1), d = g(x1, y1);
  if (a == null && b == null && c == null && d == null) return null;
  const av = a ?? b ?? c ?? d, bv = b ?? a ?? d ?? c, cv = c ?? d ?? a ?? b, dv = d ?? c ?? b ?? a;
  const tx = Math.max(0, Math.min(1, fx - x0)), ty = Math.max(0, Math.min(1, fy - y0));
  return (av * (1 - tx) + bv * tx) * (1 - ty) + (cv * (1 - tx) + dv * tx) * ty;
}

async function _iconFrame(grid, V, hourIdx) {
  const W = V.w;
  const H = Math.round(W * (_mercY(V.lat1) - _mercY(V.lat0)) / ((V.lon1 - V.lon0) * Math.PI / 180));
  const y0m = _mercY(V.lat1), y1m = _mercY(V.lat0);
  const idx = new Uint8Array(W * H);
  const NODATA = _COMP_SCALE.rgb.length + 1;
  const lonMin = V.lon0 + (V.lon1 - V.lon0) * ICON_GRID_INSET, lonSpan = (V.lon1 - V.lon0) * (1 - 2 * ICON_GRID_INSET);
  const latMin = V.lat0 + (V.lat1 - V.lat0) * ICON_GRID_INSET, latSpan = (V.lat1 - V.lat0) * (1 - 2 * ICON_GRID_INSET);
  for (let y = 0; y < H; y++) {
    const la = _mercLat(y0m - (y0m - y1m) * (y + 0.5) / H);
    const fy = ((la - latMin) / latSpan) * (ICON_GRID_NY - 1);
    const row = y * W;
    for (let x = 0; x < W; x++) {
      const lo = V.lon0 + (V.lon1 - V.lon0) * (x + 0.5) / W;
      const fx = ((lo - lonMin) / lonSpan) * (ICON_GRID_NX - 1);
      const mmh = _iconSampleAt(grid, ICON_GRID_NX, ICON_GRID_NY, fx, fy, hourIdx);
      idx[row + x] = mmh == null ? NODATA : _compLevel(mmh);
    }
  }
  return _pngIndexed(idx, W, H, [[0, 0, 0], ..._COMP_SCALE.rgb, [120, 125, 135]], [0, ..._COMP_SCALE.alpha, 45]);
}

// Uro zaokroženo v UTC — Open-Meteo objavlja nov ICON-D2 tek nekajkrat
// dnevno, worker pa nima zanesljivega vpogleda v urnik teka, zato je "urno
// osveževanje" doseženo posredno: manifest se ponovno izriše šele, ko se
// ura spremeni, kar drži cesta cron poceni na preostalih petminutnih tikih.
function _iconRunStamp() {
  const d = new Date(Math.floor(Date.now() / 3600000) * 3600000);
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getUTCFullYear()}${p(d.getUTCMonth() + 1)}${p(d.getUTCDate())}T${p(d.getUTCHours())}00`;
}

async function _iconCached(env) {
  const r2 = env?.PHOTOS_R2; if (!r2) return null;
  const runStamp = _iconRunStamp();
  const manifestKey = `${ICON_R2_PREFIX}latest.json`;
  try {
    const o = await r2.get(manifestKey);
    if (o) {
      const m = JSON.parse(await o.text());
      if (m.runStamp === runStamp) return m;
    }
  } catch (_) {}

  const V = COMP_VIEWS.savinja;
  const grid = await _iconFetch(V);
  if (!grid) return null;   // gladek propad — cron ne posodobi manifesta, prejšnji ostane veljaven do izteka starosti

  const okvirji = [];
  for (let h = 0; h < ICON_HOURS; h++) {
    const png = await _iconFrame(grid, V, h);
    const zig = `${runStamp}-h${h + 1}`;
    const cas = new Date(_compStampMs(runStamp) + (h + 1) * 3600000).toISOString();
    try {
      await r2.put(`${ICON_R2_PREFIX}frame-${zig}.png`, png, {
        httpMetadata: { contentType: "image/png" },
        customMetadata: { runStamp, h: String(h + 1), cas },
      });
    } catch (_) {}
    okvirji.push({ zig, cas });
  }
  const manifest = { runStamp, cas: new Date().toISOString(), okvirji };
  try { await r2.put(manifestKey, JSON.stringify(manifest), { httpMetadata: { contentType: "application/json" } }); } catch (_) {}
  return manifest;
}

// Vsak urni tek v celoti nadomesti prejšnjega (za razliko od kompozita, kjer
// vsak okvir predstavlja svoj resnični trenutek), zato tu ni časovnega
// cutoffa — zbrišemo preprosto vse, kar ni trenutni runStamp.
async function _iconPrune(env, keepRunStamp) {
  const r2 = env?.PHOTOS_R2; if (!r2) return 0;
  let n = 0;
  try {
    const list = await r2.list({ prefix: ICON_R2_PREFIX, limit: 200 });
    for (const o of list.objects || []) {
      if (o.key === `${ICON_R2_PREFIX}latest.json`) continue;
      const s = (o.key.match(/frame-(\d{8}T\d{4})-h\d+\.png$/) || [])[1];
      if (s !== keepRunStamp) { await r2.delete(o.key); n++; }
    }
  } catch (_) {}
  return n;
}

async function _cronRenderIcon(env) {
  try {
    const m = await _iconCached(env);
    if (m) await _iconPrune(env, m.runStamp);
    return true;
  } catch (_) { return false; }
}

// ── Sledenje nevihtnim celicam ──────────────────────────────
// Nowcast (zgoraj) oceni en skupen premik za celotno polje in ga uporabi na
// oknu okoli vsake vasi. Tu namesto tega prepoznamo posamezne konvektivne
// celice kot povezana območja nad pragom nevihte in jim sledimo med
// posnetki — nekaj, česar noben javni radar (ARSO, Windy) ne prikaže.
// Zaznavanje teče na lastni, enakomerni lon/lat mreži čez cel "sirok"
// izsek (ne na Web Mercator piksel-prostoru izrisa, kjer km/piksel ni
// enakomeren), da sledenje deluje neodvisno od tega, kateri pogled ima
// obiskovalec odprt.
const CELL_STORM_MMH = 15;    // = RADAR_LEVEL_MMH[RADAR_L_STORM - 1] (glej zgoraj) — obseg celice
const CELL_CORE_MMH = 50;     // = RADAR_LEVEL_MMH[RADAR_L_CORE - 1] — jedro, ki zmore točo
const CELL_MIN_AREA_KM2 = 1.5;  // isti koncept kot RADAR_CORE_MIN_PX, prenesen na to mrežo
const CELL_GRID_DEG = 0.015;    // ~420×230 mreža čez "sirok"; poviša (bolj grobo), če je cron počasen
const CELL_MATCH_RADIUS_KM = 20; // dovolj za nevihtno hitrost (~60 km/h) čez 5-minutni cron korak
const CELL_MAX_MISSES = 2;       // celica se opusti po ~2 zaporednih zgrešenih zaznavah (~10 min)
const CELL_TRAIL_MAX = 4;        // koliko zadnjih leg hrani sled vsake celice (vključno s trenutno)
const CELL_R2_STATE = "cells/state.json";
const CELL_R2_LATEST = "cells/latest.json";
const CELL_ETA_RADIUS_KM = 15;   // "gre proti dolini", če najbližji prehod pade znotraj tega
const CELL_ETA_MAX_MIN = 45;     // znižano z 90 (31. 8. 2026): pri toliko oddaljenem horizontu je
                                  // linearna ekstrapolacija smeri/hitrosti nezanesljiva (isto spoznanje
                                  // kot pri obzorju nowcasta zgoraj — "Kaj kaže preverjanje" v
                                  // docs/nowcast.md, kjer FAR za jedro pri 45 min že naraste na 0,60) —
                                  // pri 90 min je oddaljena (60-100+ km) in vizualno nikjer "blizu"
                                  // celica lahko sprožila push, še preden bi realno prišla v dolino.
const CELL_ETA_MIN_KMH = 3;      // pod tem je smer preveč šumna, da bi iz nje sklepali ETA

// Najbližji prehod (closest point of approach) premočrtne trajektorije
// celice mimo postaje. C0 = lega celice relativno na postajo (vzhod/sever,
// km), V = hitrostni vektor iz istega smer/kmh, ki ga uporablja tudi
// windDir() na frontendu (0 = sever, urno). Standardna CPA formula:
// t_cpa = -(V·C0)/|V|², minimizira |C0 + V·t|. t_cpa <= 0 pomeni, da se
// celica že oddaljuje (najbližji prehod je v preteklosti) — brez ETA.
function _cellEta(cell) {
  if (cell.kmh == null || cell.smer == null || cell.kmh < CELL_ETA_MIN_KMH) return null;
  const rad = cell.smer * Math.PI / 180;
  const vx = cell.kmh * Math.sin(rad), vy = cell.kmh * Math.cos(rad);   // vzhod, sever (km/h)
  // Postaja Rečica ob Savinji — isti koordinati kot povsod drugod v datoteki
  // (npr. NOWCAST_VASI "recica", worker.js:803), brez skupne konstante po
  // uveljavljeni konvenciji te datoteke.
  const c0x = (cell.lon - 14.9211) * COMP_KM_LON, c0y = (cell.lat - 46.3258) * COMP_KM_LAT;
  const vv = vx * vx + vy * vy;
  const tCpa = -(vx * c0x + vy * c0y) / vv;                             // ure
  if (tCpa <= 0) return null;
  const dx = c0x + vx * tCpa, dy = c0y + vy * tCpa;
  const distCpa = Math.hypot(dx, dy);
  if (distCpa > CELL_ETA_RADIUS_KM) return null;
  const etaMin = Math.round(tCpa * 60);
  if (etaMin > CELL_ETA_MAX_MIN) return null;
  // Razdalja ZDAJ (ne pri CPA) — brez nje pasica/push povesta samo ETA minute
  // in celica na 60-100 km stran je videti "blizu" (glej git zgodovino,
  // 31. 8. 2026: napačen vtis prihajajoče nevihte, ko na karti ni bilo nič v okolici).
  const nowKm = Math.round(Math.hypot(c0x, c0y) * 10) / 10;
  return { etaMin, etaKm: Math.round(distCpa * 10) / 10, nowKm };
}

// Ista projekcija in prioritetno pravilo (ARSO znotraj COMP_R_JEDRO, OPERA
// sicer) kot glavna izrisna zanka v _radarComposite, a po eni točki namesto
// po vrstici — koda je namerno vzporedna, ne deljena s tisto zanko, da izris
// kompozita ostane nedotaknjen. Če se prioritetno pravilo tam spremeni,
// uskladi tudi tu.
function _cellSample(win, arso, lon, lat) {
  let mmh = -1;
  if (win) {
    const [x, y] = _laeaXY(lat, lon);
    const fx = (x - win.ox) / win.px - win.c0;
    const fy = (win.oy - y) / win.py - win.r0;
    mmh = _operaSample(win, fx, fy);
  }
  if (arso) {
    const [ax, ay] = _radLonLat2Px(lon, lat);
    let d2 = Infinity;
    for (const [rla, rlo] of COMP_SI_RADARJI) {
      const dx = (lon - rlo) * COMP_KM_LON, dy = (lat - rla) * COMP_KM_LAT;
      const s = dx * dx + dy * dy;
      if (s < d2) d2 = s;
    }
    if (d2 < COMP_R_ROB * COMP_R_ROB) {
      const a = _arsoSample(arso, ax, ay, false);
      if (a != null) {
        if (d2 <= COMP_R_JEDRO * COMP_R_JEDRO) mmh = a;
        else mmh = Math.max(mmh, a);
      }
    }
  }
  return mmh < 0 ? 0 : mmh;   // za zaznavo celic je "ni podatka" enako "ni padavin"
}

function _cellField(win, arso) {
  const V = COMP_VIEWS.sirok;
  const nx = Math.max(2, Math.round((V.lon1 - V.lon0) / CELL_GRID_DEG));
  const ny = Math.max(2, Math.round((V.lat1 - V.lat0) / CELL_GRID_DEG));
  const field = new Float32Array(nx * ny);
  for (let j = 0; j < ny; j++) {
    const lat = V.lat0 + (V.lat1 - V.lat0) * (j + 0.5) / ny;
    for (let i = 0; i < nx; i++) {
      const lon = V.lon0 + (V.lon1 - V.lon0) * (i + 0.5) / nx;
      field[j * nx + i] = _cellSample(win, arso, lon, lat);
    }
  }
  return { field, nx, ny, V };
}

// Iterativno (eksplicit sklad, ne rekurzija — globina klicnega sklada je
// resnično tveganje na ~420×230 mreži) 8-povezano flood-fill nad pragom.
function _cellLabel(field, nx, ny, thresholdMmh) {
  const labels = new Int32Array(nx * ny);
  const stack = new Int32Array(nx * ny);
  const cells = [];
  let nextLabel = 0;
  for (let start = 0; start < nx * ny; start++) {
    if (labels[start] !== 0 || field[start] < thresholdMmh) continue;
    nextLabel++;
    let sp = 0;
    stack[sp++] = start;
    labels[start] = nextLabel;
    let pixelCount = 0, sumX = 0, sumY = 0, maxMmh = 0, corePixelCount = 0;
    while (sp > 0) {
      const p = stack[--sp];
      const py = Math.floor(p / nx), px = p - py * nx;
      pixelCount++; sumX += px; sumY += py;
      if (field[p] > maxMmh) maxMmh = field[p];
      if (field[p] >= CELL_CORE_MMH) corePixelCount++;
      for (let dy = -1; dy <= 1; dy++) {
        for (let dx = -1; dx <= 1; dx++) {
          if (!dx && !dy) continue;
          const qx = px + dx, qy = py + dy;
          if (qx < 0 || qy < 0 || qx >= nx || qy >= ny) continue;
          const q = qy * nx + qx;
          if (labels[q] === 0 && field[q] >= thresholdMmh) { labels[q] = nextLabel; stack[sp++] = q; }
        }
      }
    }
    cells.push({ pixelCount, sumX, sumY, maxMmh, corePixelCount });
  }
  return cells;
}

function _cellsFromField(win, arso) {
  const { field, nx, ny, V } = _cellField(win, arso);
  const cells = _cellLabel(field, nx, ny, CELL_STORM_MMH);
  const degLon = (V.lon1 - V.lon0) / nx, degLat = (V.lat1 - V.lat0) / ny;
  const km2PerPx = degLon * COMP_KM_LON * degLat * COMP_KM_LAT;
  const minPx = CELL_MIN_AREA_KM2 / km2PerPx;
  return cells.filter((c) => c.pixelCount >= minPx).map((c) => {
    const cx = c.sumX / c.pixelCount, cy = c.sumY / c.pixelCount;
    return {
      lon: V.lon0 + (V.lon1 - V.lon0) * (cx + 0.5) / nx,
      lat: V.lat0 + (V.lat1 - V.lat0) * (cy + 0.5) / ny,
      areaKm2: Math.round(c.pixelCount * km2PerPx * 10) / 10,
      // Marshall-Palmer (_dbzMmh) lahko na posameznem šumnem/anomalnem pikslu
      // vrne fizikalno nesmiselno visok mm/h; za prikaz porežemo na najvišjo
      // vrednost, ki jo pozna sama radarska lestvica (RADAR_LEVEL_MMH), ne
      // pustimo, da tak izjemek pride kot številka v oznako na karti.
      maxMmh: Math.min(RADAR_LEVEL_MMH[RADAR_LEVEL_MMH.length - 1], Math.round(c.maxMmh * 10) / 10),
      toca: c.maxMmh >= CELL_CORE_MMH && c.corePixelCount * km2PerPx >= CELL_MIN_AREA_KM2,
    };
  });
}

// Ujemanje med posnetki: pohlepno po najbližjem centroidu znotraj
// CELL_MATCH_RADIUS_KM, brez napovedi premika (pri 5-minutnem koraku in
// razumni nevihtni hitrosti je iskalni polmer sam po sebi dovolj — napoved
// premika bi zahtevala hranjenje celotnega prejšnjega polja samo za ta
// namen). Ni Madžarskega algoritma, samo "dovolj dobro, dokumentirana
// omejitev" — enako kot že drugod v tem cevovodu (glej docs/nowcast.md).
async function _cellTrack(env, newCells) {
  const r2 = env?.PHOTOS_R2;
  let state = { nextId: 1, ts: null, cells: [] };
  if (r2) {
    try { const o = await r2.get(CELL_R2_STATE); if (o) state = JSON.parse(await o.text()); } catch (_) {}
  }
  const elapsedMin = state.ts ? (Date.now() - state.ts) / 60000 : null;

  const pairs = [];
  state.cells.forEach((p, pi) => newCells.forEach((n, ni) => {
    const dKm = Math.hypot((n.lon - p.lon) * COMP_KM_LON, (n.lat - p.lat) * COMP_KM_LAT);
    if (dKm <= CELL_MATCH_RADIUS_KM) pairs.push({ pi, ni, dKm });
  }));
  pairs.sort((a, b) => a.dKm - b.dKm);

  const takenP = new Set(), takenN = new Set(), matched = [];
  for (const { pi, ni } of pairs) {
    if (takenP.has(pi) || takenN.has(ni)) continue;
    takenP.add(pi); takenN.add(ni);
    const prev = state.cells[pi], now = newCells[ni];
    let smer = prev.smer ?? null, kmh = prev.kmh ?? null;
    if (elapsedMin && elapsedMin > 0.5) {
      const dx = (now.lon - prev.lon) * COMP_KM_LON, dy = (now.lat - prev.lat) * COMP_KM_LAT;
      kmh = Math.round(Math.hypot(dx, dy) / (elapsedMin / 60) * 10) / 10;
      // dx/dy sta tu prava geografska km (vzhod/sever), za razliko od
      // _radMotion, kjer je dy v ARSO pikslih z obrnjenim predznakom
      // (piksel Y raste proti jugu) — zato tu BREZ negacije dy.
      smer = Math.round((Math.atan2(dx, dy) * 180 / Math.PI + 360) % 360);
    }
    const trail = [...(prev.trail || [[prev.lon, prev.lat]]), [now.lon, now.lat]].slice(-CELL_TRAIL_MAX);
    matched.push({ ...now, id: prev.id, missCount: 0, smer, kmh, trail });
  }
  state.cells.forEach((p, pi) => {
    if (takenP.has(pi)) return;
    // Zgrešena celica: pozicije ne poznamo na novo, zato sledi ne podaljšamo
    // (podvojena zadnja točka bi sled samo skrajšala na eno mesto).
    if ((p.missCount || 0) + 1 <= CELL_MAX_MISSES) matched.push({ ...p, missCount: (p.missCount || 0) + 1 });
  });
  newCells.forEach((n, ni) => {
    if (takenN.has(ni)) return;
    matched.push({ ...n, id: state.nextId++, missCount: 0, smer: null, kmh: null, trail: [[n.lon, n.lat]] });
  });

  const newState = {
    nextId: state.nextId, ts: Date.now(),
    cells: matched.map((c) => ({
      id: c.id, lon: c.lon, lat: c.lat, areaKm2: c.areaKm2, maxMmh: c.maxMmh, toca: c.toca,
      missCount: c.missCount, smer: c.smer, kmh: c.kmh, trail: c.trail,
    })),
  };
  if (r2) { try { await r2.put(CELL_R2_STATE, JSON.stringify(newState)); } catch (_) {} }
  return matched.filter((c) => c.missCount === 0);  // "zgrešene" celice ostanejo v stanju za ujemanje, a se ne kažejo
}

// Enako kot windDir() v app.js — tu ločeno, ker push besedilo sestavimo na
// strežniku, brez dostopa do frontend kode.
function _smerBesedilo(deg) {
  const d = ["S", "SSV", "SV", "VSV", "V", "VJV", "JV", "JJV", "J", "JJZ", "JZ", "ZJZ", "Z", "ZSZ", "SZ", "SSZ"];
  return d[Math.round(deg / 22.5) % 16];
}

// Push obvestilo, ko celica dobi veljaven ETA (glej _cellEta) — ne ob vsakem
// cron tiku, dokler je "na poti", sicer bi za eno nevihto poslali obvestilo
// vsakih 5 minut. cell.id se med sledenjem nikoli ne ponovi (glej
// state.nextId v _cellTrack), zato je "enkrat na id" pravi dedup ključ — a
// smer/hitrost (in s tem ETA) se ob vsakem tiku preračuna samo iz zadnjih
// DVEH centroidov (glej _cellTrack), kar je na eni 5-minutni legi šumno; ob
// aktivni večcelični nevihti to občasno da lažen "gre proti dolini" zadetek,
// in vsak kratek padec pod CELL_STORM_MMH (>2 zgrešena tika, glej
// CELL_MAX_MISSES) ali cepitev/združitev celice ustvari nov id za isto
// fizično nevihto — vsak tak "nov" id je spet sprožil svoj push. 10. 9. 2026:
// ~30 obvestil v eni uri med aktivnim večceličnim dogodkom. Zato ETA šteje
// šele, ko je veljaven DVA zaporedna tika (~10 min) za isti id — pravo
// približevanje to zlahka prestane, enotni šumni tik pa ne dobi push-a.
async function _cronPushCellEta(env, celice) {
  const r2 = env?.PHOTOS_R2; if (!r2 || !env.VAPID_PRIVATE) return;
  let state = {};
  try { const o = await r2.get("push/cell_eta_state.json"); state = o ? JSON.parse(await o.text()) : {}; } catch (_) {}

  const liveIds = new Set(celice.map((c) => c.id));
  let changed = false;
  for (const id of Object.keys(state)) {
    if (!liveIds.has(Number(id))) { delete state[id]; changed = true; }
  }

  for (const c of celice) {
    const prev = state[c.id] || { streak: 0, notified: false };
    if (c.eta_min == null) {
      if (prev.streak !== 0 || prev.notified) { delete state[c.id]; changed = true; }
      continue;
    }
    const streak = prev.streak + 1;
    if (prev.notified) { continue; }
    if (streak < 2) { state[c.id] = { streak, notified: false }; changed = true; continue; }
    await _pushAll(env, {
      title: "Meteorec — nevihta se približuje",
      body: "⛈️ Nevihtna celica prihaja proti Rečici ob Savinji čez ~" + c.eta_min + " min (trenutno ~"
        + c.zdaj_km + " km stran, " + Math.round(c.kmh) + " km/h, " + _smerBesedilo(c.smer) + ").",
      url: "/", tag: "wx-cell-" + c.id,
    });
    state[c.id] = { streak, notified: true };
    changed = true;
  }
  if (changed) { try { await r2.put("push/cell_eta_state.json", JSON.stringify(state), { httpMetadata: { contentType: "application/json" } }); } catch (_) {} }
}

async function _cronRenderRadarCells(env, win, arso) {
  try {
    if (!win && !arso) return false;
    const tracked = await _cellTrack(env, _cellsFromField(win, arso));
    const celice = tracked.map((c) => {
      const eta = _cellEta(c);
      return {
        id: c.id, lat: Math.round(c.lat * 1000) / 1000, lon: Math.round(c.lon * 1000) / 1000,
        povrsina_km2: c.areaKm2, mmh: c.maxMmh, toca: !!c.toca,
        smer: c.smer == null ? null : Math.round(c.smer), kmh: c.kmh == null ? null : c.kmh,
        eta_min: eta ? eta.etaMin : null, eta_km: eta ? eta.etaKm : null,
        zdaj_km: eta ? eta.nowKm : null,
        // [lat,lon] pari, najstarejši prvi — kratka sled zadnjih leg za izris
        // na karti namesto gole pike (glej CELL_TRAIL_MAX).
        sled: (c.trail || []).map(([lo, la]) => [Math.round(la * 1000) / 1000, Math.round(lo * 1000) / 1000]),
      };
    });
    // Najbolj nujna prihajajoča celica (najkrajši ETA) kot pripravljen povzetek
    // za banner — frontend se mu ni treba sam sprehoditi čez seznam. Polje se
    // namerno NE imenuje "opozorilo" — to ime že uporablja mehek odpovedni
    // odgovor spodaj (niz z razlogom), različna oblika bi zmedla odjemalca.
    const prihaja = celice.filter((c) => c.eta_min != null).sort((a, b) => a.eta_min - b.eta_min)[0] || null;
    const out = { cas: new Date().toISOString(), celice, prihaja };
    const r2 = env?.PHOTOS_R2;
    if (r2) await r2.put(CELL_R2_LATEST, JSON.stringify(out), { httpMetadata: { contentType: "application/json" } });
    await _cronPushCellEta(env, celice).catch(() => {});
    return true;
  } catch (_) { return false; }
}

// Koliko manjkajočih okvirjev sme cron dorisati v enem tiku. Zamujen tik (vseh
// šest opravil petminutnega crona si deli en proračun — glej opombo pri
// _cronRenderIconAndCells) pomeni mrzel okvir, ki ga mora izrisati šele prvi
// obiskovalec; tak izris je nekajkrat dražji od predpomnjenega in ob napaki
// ostane v animaciji luknja.
//
// Meja je bila 2, ker sta jo na brezplačnem planu držali dve meji: 10 ms CPU na
// invokacijo in 50 podzahtev nanjo (en okvir je glava OPERA + nekaj ploščic +
// ARSO). Na plačljivem planu (od 10. 9. 2026) sta to 30 s CPU in 1000
// podzahtev, zato zdaj pokrijemo celotno okno animacije v enem tiku: 13 žigov
// krat oba pogleda je 26 okvirjev. Luknja tako izgine ob prvem naslednjem
// tiku namesto čez pol ure.
const COMP_BACKFILL_MAX = 26;

// Časovni proračun dorisovanja. Meja po številu okvirjev ne pove nič o tem,
// koliko časa vzamejo — počasen vir (OPERA po prehodu polne ure) lahko vsak
// okvir vleče sekunde. Ker si vseh šest opravil tega crona deli proračun ene
// invokacije, se dorisovanje po tem času ustavi in preostanek prepusti
// naslednjemu tiku; opravila za obvestila in prebujanje LightningLoggerja so
// pomembnejša od tega, da je animacija cela že zdaj.
const COMP_BACKFILL_MS = 15000;

// Cron vsakih 5 minut izriše najnovejši okvir, da je animacija za obiskovalca
// že topla; sproti počisti stare in doriše okvirje, ki so v prejšnjih tikih
// izpadli. Za "sirok" pogled si vir OPERA/ARSO izposodi naprej v
// _radarComposite (da se v tej isti funkciji ne prenese dvakrat), a sledenje
// celicam TU ne teče več — glej opombo pri _cronRenderIconAndCells, zakaj je
// na ločenem urniku.
async function _cronRenderRadarComposite(env) {
  try {
    const stamps = (await _operaKeys()).map(_compStamp).filter(Boolean);
    const stamp = stamps.length ? stamps[stamps.length - 1] : null;
    for (const vid of Object.keys(COMP_VIEWS)) {
      if (vid === "sirok" && stamp) {
        const sirokSources = await Promise.all([
          _operaWindow(_operaKeyForStamp(stamp), _compBBox(COMP_VIEWS.sirok)).catch(() => null),
          _compArso(_compStampMs(stamp)),
        ]);
        await _radarCompositeCached(env, stamp, "sirok", sirokSources).catch(() => null);
        continue;
      }
      await _radarCompositeCached(env, stamp, vid).catch(() => null);
    }
    const imamo = await _radarCompositeUpkeep(env);
    // Doriši luknje v oknu animacije, od najnovejše proti najstarejši — te
    // obiskovalec vidi prej.
    if (imamo && stamp) {
      const od = _compStampMs(stamp) - COMP_ANIM_MIN * 60000;
      const okno = stamps.filter((s) => _compStampMs(s) >= od);
      const rok = Date.now() + COMP_BACKFILL_MS;
      let n = 0;
      for (let i = okno.length - 1; i >= 0 && n < COMP_BACKFILL_MAX && Date.now() < rok; i--) {
        for (const vid of Object.keys(COMP_VIEWS)) {
          if (imamo.has(`${vid}-${okno[i]}`)) continue;
          await _radarCompositeCached(env, okno[i], vid).catch(() => null);
          if (++n >= COMP_BACKFILL_MAX || Date.now() >= rok) break;
        }
      }
    }
    // Slika nastane tudi brez OPERE (samo ARSO jedro), zato izpad vira sam po sebi
    // ni viden: manjkajo obroč in nevihtne celice. Javimo ga v /health.
    if (!stamp) return { ok: false, reason: "OPERA: v arhivu ni posnetkov zadnjih ur (se je naslov preselil?)" };
    if (Date.now() - _compStampMs(stamp) > OPERA_IZPAD_MIN * 60000) return { ok: false, reason: `OPERA: zadnji posnetek je z ${stamp} UTC` };
    return true;
  } catch (_) { return false; }
}

// ICON napoved in sledenje celicam sta bila sprva na istem 5-minutnem
// urniku kot spodnja (že sama po sebi težka) opravila — v praksi se v
// produkciji nista nikoli izvedla (potrjeno: neposreden klic prek HTTP je
// deloval takoj in hitro, isti klic prek scheduled() pa ~40 min/8 tikov ni
// zapisal ničesar), najverjetneje ker si vsi ctx.waitUntil() znotraj ENE
// invokacije delijo en časovni/CPU proračun in so ta dva dodatka zadnja v
// vrsti. Zato tečeta na LASTNEM, za 2 min zamaknjenem cron urniku
// ("2-59/5 * * * *", wrangler.toml) — ločena invokacija scheduled() pomeni
// lasten proračun, brez tekmovanja s spodnjimi opravili. Cena: lasten
// (neshared) prenos OPERA/ARSO za "sirok" namesto souporabe s kompozitom —
// sprejemljivo, ker gre prek istega `cf:{cacheTtl}` robnega predpomnilnika.
//
// Prehod na plačljivi plan (10. 9. 2026) je prvotni vzrok odpravil — 30 s CPU
// na invokacijo namesto 10 ms pomeni, da bi vsa opravila najbrž pretekla tudi
// na skupnem urniku. Ločenega urnika kljub temu NE združuj nazaj: v produkciji
// je preverjeno delujoč, združitev pa bi za nazaj plačala isto napako, ki je
// osem tikov ni bilo videti (opravili sta tiho ne naredili ničesar, brez
// napake). Če ga kdaj vseeno združiš, najprej preveri debug/newradar-cron.json.
async function _cronRenderIconAndCells(env) {
  const t0 = Date.now();
  const iconOk = await _cronRenderIcon(env).catch(() => false);
  let cellsOk = false, cellsErr = null;
  try {
    const key = await _operaLatestKey();
    const stamp = key ? _compStamp(key) : null;
    if (stamp) {
      const [win, arso] = await Promise.all([
        _operaWindow(_operaKeyForStamp(stamp), _compBBox(COMP_VIEWS.sirok)).catch(() => null),
        _compArso(_compStampMs(stamp)),
      ]);
      cellsOk = await _cronRenderRadarCells(env, win, arso);
    }
  } catch (e) { cellsErr = String((e && e.message) || e); }
  const r2 = env?.PHOTOS_R2;
  if (r2) {
    try {
      await r2.put("debug/newradar-cron.json", JSON.stringify({
        cas: new Date().toISOString(), ms: Date.now() - t0, iconOk, cellsOk, cellsErr,
      }), { httpMetadata: { contentType: "application/json" } });
    } catch (_) {}
  }
  return cellsErr ? { ok: false, reason: "celice: " + cellsErr } : undefined;   // za _cronBeat
}

// ═══════════════════════════════════════════════════════════
//  Višina padavin (vrh radarskega odboja) za Radar v 3D
// ═══════════════════════════════════════════════════════════
// Kompozit je ploska slika. Višino dajo prostorski posnetki posameznih radarjev
// (ODIM HDF5, 9–10 naklonov na 5 minut). Slovenskih v odprtem arhivu ni, zato so
// tu trije hrvaški in madžarski Pogányvár. To je najvišja točka, kjer radar še vidi
// padavine, NE vrh oblaka; nad Rečico je najnižji snop na ~2,4 km.
//
// Isti izračun je v tools/build_radar3d.py (posnetek za prototip); usklajenost
// preverja tools/test_radar_vrh.py. Če spremeniš eno, spremeni drugo.
const VRH_RADARJI = [["HR", "hrpun"], ["HR", "hrbil"], ["HR", "hrgol"], ["HU", "hupog"]];
const VRH_MREZA = { lon0: 13.3, lon1: 16.7, nx: 240, lat0: 46.95, lat1: 45.35, ny: 90 };   // = radar-3d/teren.json
const VRH_Q_KM = 0.25;          // korak zapisa; 0 = višina ni znana
const VRH_DBZ = 7, VRH_RHO = 0.8, VRH_MAX_KM = 200, VRH_AE = 8495;
const VRH_R2 = "radar/vrh.json";
const VRH_OKNO_MIN = 70;        // animacija sega uro nazaj, kompozit zaostaja do 10 minut
const VRH_NA_TIK = 3;          // koliko terminov sme en tik izračunati (po izpadu se okno zapolni v ~30 min)
const VRH_IZPAD_MIN = 60;

// Najmanjši bralnik HDF5: superblok v0, objektne glave v1, skupine z B-drevesom,
// kosi z eno samo stopnjo stiskanja (deflate). Tako arhiv zapisuje vse štiri radarje;
// ob drugačni obliki vrže napako (vidna v /health), ne ugiba.
function _h5Odpri(buf) {
  const u8 = new Uint8Array(buf), dv = new DataView(buf);
  const u64 = (o) => dv.getUint32(o, true) + dv.getUint32(o + 4, true) * 4294967296;
  const ime = (o) => { let e = o; while (u8[e]) e++; return String.fromCharCode(...u8.subarray(o, e)); };
  const sig = (o, s) => { if (String.fromCharCode(u8[o], u8[o + 1], u8[o + 2], u8[o + 3]) !== s) throw new Error("HDF5: pričakovan " + s); };
  if (dv.getUint32(0) !== 0x89484446 || u8[8] !== 0 || u8[13] !== 8 || u8[14] !== 8) throw new Error("HDF5: nepodprt superblok");

  function sporocila(addr) {
    if (u8[addr] !== 1) throw new Error("HDF5: nepodprta glava objekta");
    let n = dv.getUint16(addr + 2, true);
    const out = [], bloki = [[addr + 16, dv.getUint32(addr + 8, true)]];
    while (bloki.length && n > 0) {
      let [o, len] = bloki.shift();
      const konec = o + len;
      while (o + 8 <= konec && n-- > 0) {
        const t = dv.getUint16(o, true), l = dv.getUint16(o + 2, true);
        if (t === 0x10) bloki.push([u64(o + 8), u64(o + 16)]); else out.push([t, o + 8]);
        o += 8 + l;
      }
    }
    return out;
  }
  function otroci(addr) {
    const m = sporocila(addr).find((x) => x[0] === 0x11), out = {};
    if (!m) return out;
    const kup = u64(m[1] + 8); sig(kup, "HEAP");
    const imena = u64(kup + 24);
    (function drevo(a) {
      sig(a, "TREE");
      for (let i = 0, n = dv.getUint16(a + 6, true); i < n; i++) {
        const c = u64(a + 32 + i * 16);
        if (u8[a + 5]) { drevo(c); continue; }
        sig(c, "SNOD");
        for (let k = 0, s = dv.getUint16(c + 6, true); k < s; k++) out[ime(imena + u64(c + 8 + k * 40))] = u64(c + 16 + k * 40);
      }
    })(u64(m[1]));
    return out;
  }
  // Število ali niz na naslovu `o`, tip opisan na `t`.
  function vrednost(t, o) {
    const cls = u8[t] & 15, le = !(u8[t + 1] & 1), n = dv.getUint32(t + 4, true);
    if (cls === 1) return n === 8 ? dv.getFloat64(o, le) : dv.getFloat32(o, le);
    if (cls === 0) { let v = 0; for (let i = 0; i < n; i++) v = v * 256 + u8[le ? o + n - 1 - i : o + i]; return (u8[t + 1] & 8) && v >= 2 ** (8 * n - 1) ? v - 2 ** (8 * n) : v; }
    if (cls === 3) return String.fromCharCode(...u8.subarray(o, o + n)).replace(/\0.*$/, "").trim();
    return null;
  }
  function atributi(addr) {
    const out = {};
    for (const [t, o] of sporocila(addr)) {
      if (t !== 0x0c) continue;
      const v = u8[o], a = dv.getUint16(o + 2, true), b = dv.getUint16(o + 4, true), c = dv.getUint16(o + 6, true);
      const p = (x) => v === 1 ? (x + 7) & ~7 : x, i = o + (v === 3 ? 9 : 8);
      out[ime(i)] = vrednost(i + p(a), i + p(a) + p(b) + p(c));
    }
    return out;
  }
  async function polje(addr) {
    let dim, tip, kosi, st;
    for (const [t, o] of sporocila(addr)) {
      if (t === 1) dim = [0, 1].map((k) => u64(o + (u8[o] === 1 ? 8 : 4) + k * 8));
      if (t === 3) tip = { n: dv.getUint32(o + 4, true), le: !(u8[o + 1] & 1) };
      if (t === 8) { if (u8[o] !== 3 || u8[o + 1] !== 2) throw new Error("HDF5: polje ni v kosih"); kosi = { a: u64(o + 3), d: [dv.getUint32(o + 11, true), dv.getUint32(o + 15, true)] }; }
      if (t === 11) st = u8[o + 1] === 1 && dv.getUint16(o + (u8[o] === 1 ? 8 : 2), true) === 1;
    }
    if (!dim || !tip || !kosi || !st || tip.n > 2) throw new Error("HDF5: nepodprta oblika polja");
    const [R, C] = dim, out = new Uint16Array(R * C), delo = [];
    (function drevo(a) {
      sig(a, "TREE");
      for (let i = 0, n = dv.getUint16(a + 6, true); i < n; i++) {
        const k = a + 24 + i * 40, c = u64(k + 32);     // ključ: velikost, maska, 3 odmiki (vrstica, stolpec, bajt)
        if (u8[a + 5]) drevo(c); else delo.push([c, dv.getUint32(k, true), u64(k + 8), u64(k + 16)]);
      }
    })(kosi.a);
    for (const [c, len, r0, c0] of delo) {
      const b = await _inflate(u8.subarray(c, c + len));
      for (let r = r0; r < Math.min(R, r0 + kosi.d[0]); r++) {
        for (let x = c0; x < Math.min(C, c0 + kosi.d[1]); x++) {
          const i = ((r - r0) * kosi.d[1] + x - c0) * tip.n;
          out[r * C + x] = tip.n === 1 ? b[i] : tip.le ? b[i] | b[i + 1] << 8 : b[i] << 8 | b[i + 1];
        }
      }
    }
    return out;
  }
  return { koren: u64(64), otroci, atributi, polje };
}

// Vrh odboja (km, NaN = ga radar ne vidi) in razdalja do radarja za vsako točko mreže.
async function _vrhRadar(buf) {
  const f = _h5Odpri(buf), k = f.otroci(f.koren), w = f.atributi(k.where), G = VRH_MREZA, N = G.nx * G.ny, rd = Math.PI / 180;
  const h0 = w.height / 1000, s = new Float64Array(N), az = new Float64Array(N);
  for (let i = 0; i < N; i++) {
    const la = G.lat0 + (G.lat1 - G.lat0) * Math.floor(i / G.nx) / (G.ny - 1), lo = G.lon0 + (G.lon1 - G.lon0) * (i % G.nx) / (G.nx - 1);
    const dy = (la - w.lat) * 111.32, dx = (lo - w.lon) * 111.32 * Math.cos((la + w.lat) / 2 * rd);
    s[i] = Math.hypot(dx, dy); az[i] = (Math.atan2(dx, dy) / rd + 360) % 360;
  }
  const skeni = [];
  for (const ime of Object.keys(k).filter((x) => x.startsWith("dataset"))) {
    const d = f.otroci(k[ime]), a = f.atributi(d.where), el = a.elangle * rd, pol = {};
    for (const x of Object.keys(d).filter((q) => q.startsWith("data"))) {
      const p = f.otroci(d[x]), m = f.atributi(p.what);
      if (m.quantity === "DBZH" || m.quantity === "RHOHV") pol[m.quantity] = { m, v: await f.polje(p.data) };
    }
    if (!pol.DBZH) continue;
    const z = new Float64Array(N).fill(NaN), h = new Float64Array(N);
    const beri = (q, i) => { const v = q.v[i]; return v === q.m.undetect || v === q.m.nodata ? NaN : v * q.m.gain + q.m.offset; };
    for (let i = 0; i < N; i++) {
      if (s[i] > VRH_MAX_KM) continue;
      const th = s[i] / VRH_AE, r = (VRH_AE + h0) * Math.sin(th) / Math.cos(el + th);
      h[i] = (VRH_AE + h0) * Math.cos(el) / Math.cos(el + th) - VRH_AE;
      const bin = Math.trunc((r - (a.rstart || 0)) * 1000 / a.rscale);
      if (bin < 0 || bin >= a.nbins) continue;
      const c = (Math.floor(az[i] / 360 * a.nrays) % a.nrays) * a.nbins + bin;
      const v = beri(pol.DBZH, c);
      z[i] = Number.isNaN(v) || (pol.RHOHV && !(beri(pol.RHOHV, c) >= VRH_RHO)) ? -20 : v;
    }
    skeni.push({ el, z, h });
  }
  if (!skeni.length) throw new Error("v posnetku ni odbojnosti");
  skeni.sort((a, b) => a.el - b.el);
  const top = new Float64Array(N).fill(NaN);
  for (let i = 0; i < N; i++) {
    // Od prvega snopa z odbojem navzgor do prve vrzeli; odboj nad suho vrzeljo je motnja.
    for (let e = 0; e < skeni.length; e++) {
      const v = skeni[e].z[i];
      if (!(v >= VRH_DBZ)) { if (!Number.isNaN(top[i])) break; continue; }
      const nad = skeni[e + 1], g = nad ? nad.z[i] : NaN;
      top[i] = skeni[e].h[i] + (g < VRH_DBZ ? (v - VRH_DBZ) / (v - g) * (nad.h[i] - skeni[e].h[i]) : 0);
    }
  }
  return { s, top };
}

// Združi radarje: v vsaki točki velja najbližji, ki tam vidi odboj; nato mediana 3 × 3.
function _vrhZdruzi(radarji) {
  const { nx, ny } = VRH_MREZA, N = nx * ny, top = new Float64Array(N).fill(NaN), naj = new Float64Array(N).fill(Infinity), out = new Uint8Array(N);
  for (const r of radarji) for (let i = 0; i < N; i++) if (!Number.isNaN(r.top[i]) && r.s[i] < naj[i]) { naj[i] = r.s[i]; top[i] = r.top[i]; }
  for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) {
    if (Number.isNaN(top[y * nx + x])) continue;
    const o = [];
    for (let b = Math.max(0, y - 1); b <= Math.min(ny - 1, y + 1); b++) for (let a = Math.max(0, x - 1); a <= Math.min(nx - 1, x + 1); a++) { const v = top[b * nx + a]; if (!Number.isNaN(v)) o.push(v); }
    o.sort((p, q) => p - q);
    const m = o.length >> 1, med = o.length % 2 ? o[m] : (o[m - 1] + o[m]) / 2;
    out[y * nx + x] = Math.max(1, Math.min(80, Math.round(med / VRH_Q_KM)));
  }
  return out;
}

const _b64 = (b) => { let s = ""; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192)); return btoa(s); };

// Ključi prostorskih posnetkov zadnjih dveh ur: { zig: { radar: ključ } }. Ime datoteke
// našteje naklone in ni napovedljivo, zato je potreben seznam.
async function _vrhKljuci() {
  const out = {};
  await Promise.all(VRH_RADARJI.flatMap(([drz, ime]) => [3600e3, 0].map(async (nazaj) => {
    const s = _msToStamp(Date.now() - nazaj), pfx = `${s.slice(0, 4)}/${s.slice(4, 6)}/${s.slice(6, 8)}/${drz}/${ime}/PVOL/${ime}@${s.slice(0, 11)}`;
    try {
      const r = await fetch(`${OPERA_S3}?list-type=2&prefix=${encodeURIComponent(pfx)}&max-keys=200`, { cf: { cacheTtl: 30 } });
      if (!r.ok) return;
      for (const m of (await r.text()).matchAll(/<Key>([^<]+@(\d{8}T\d{3}[05])@[^<]*DBZH[^<]*\.h5)<\/Key>/g)) {
        const t = out[m[2]] ||= {};
        if (!t[ime] || m[1].length > t[ime].length) t[ime] = m[1];     // daljše ime = več naklonov
      }
    } catch (_) {}
  })));
  return out;
}

async function _cronRadarVrh(env) {
  const r2 = env?.PHOTOS_R2;
  if (!r2) return { ok: false, reason: "ni shrambe" };
  let imamo = [];
  try { const o = await r2.get(VRH_R2); if (o) imamo = JSON.parse(await o.text()).okvirji || []; } catch (_) {}
  const od = Date.now() - VRH_OKNO_MIN * 60000;
  imamo = imamo.filter((f) => _compStampMs(f.zig) >= od);
  const kljuci = await _vrhKljuci();
  // Od najnovejšega nazaj; termin računamo znova, če je medtem prišel še kak radar.
  const cakajo = Object.keys(kljuci).filter((z) => _compStampMs(z) >= od).sort().reverse()
    .filter((z) => { const f = imamo.find((x) => x.zig === z); return !f || Object.keys(kljuci[z]).length > f.radarji.length; });
  let napaka = null, novih = 0;
  for (const zig of cakajo.slice(0, VRH_NA_TIK)) {
    const del = [], radarji = [];
    for (const [, ime] of VRH_RADARJI) {              // zaporedno: vsak posnetek je ~1 MB, razširjen nekajkrat več
      const kl = kljuci[zig][ime];
      if (!kl) continue;
      try {
        const r = await fetch(`${OPERA_S3}/${kl.split("/").map(encodeURIComponent).join("/")}`);
        if (!r.ok) throw new Error("HTTP " + r.status);
        del.push(await _vrhRadar(await r.arrayBuffer())); radarji.push(ime);
      } catch (e) { napaka = `${ime} ${zig}: ${String((e && e.message) || e)}`; }
    }
    if (!del.length) continue;
    imamo = imamo.filter((f) => f.zig !== zig);
    imamo.push({ zig, radarji, v: _b64(_vrhZdruzi(del)) }); novih++;
  }
  imamo.sort((a, b) => a.zig < b.zig ? -1 : 1);
  if (novih) await r2.put(VRH_R2, JSON.stringify({ mreza: VRH_MREZA, qv: VRH_Q_KM, okvirji: imamo }), { httpMetadata: { contentType: "application/json" } });
  if (napaka) return { ok: false, reason: napaka };
  const zadnji = imamo.length ? imamo[imamo.length - 1].zig : null;
  if (!zadnji || Date.now() - _compStampMs(zadnji) > VRH_IZPAD_MIN * 60000) return { ok: false, reason: "prostorskih radarskih posnetkov ni" + (zadnji ? ` od ${zadnji} UTC` : "") };
  return true;
}

// ── Varovalka za nezanesljiv GitHub Actions "schedule" prožilec ─────────────
// 31. 8. 2026 se je izkazalo, da GitHub cron dogodkov ne le zamuja, ampak jih
// nekaterim delovnim tokovom (storm-map.yml, vodostaj-forecast.yml) tisti dan
// ni dostavil sploh — kljub že obstoječim dvojnim terminom/oknu v teh delovnih
// tokovih (glej CLAUDE.md). Cloudflarov Cron Trigger teče na drugi
// infrastrukturi, zato tu deluje kot neodvisna varovalka: pokliče GitHub REST
// API workflow_dispatch prek istega ref (main), kot bi ga sprožil cron sam.
//
// - storm-map.yml dobi `force: "false"` — tools/storm_map_gate.py znotraj
//   delovnega toka sam presodi, ali je karta za danes že narejena (dedup) in
//   ali smo znotraj njegovega 6:00-8:00 okna; brez tega bi force:true lahko
//   podvojil FB/IG objavo, če je GitHubov lastni cron karto medtem že objavil.
// - vodostaj-forecast.yml nima gatea in ne objavlja nikamor (samo prepiše
//   stran in commita, če se je kaj spremenilo) — ponovni klic je neškodljiv,
//   zato brez posebnih vhodov.
const GITHUB_REPO = "ibanezar/weather-station";

async function _cronDispatchGithubWorkflow(env, workflowFile, inputs) {
  const token = env.GH_DISPATCH_TOKEN;
  if (!token) return { ok: false, reason: "manjka GH_DISPATCH_TOKEN" };
  try {
    const res = await fetch(
      `https://api.github.com/repos/${GITHUB_REPO}/actions/workflows/${workflowFile}/dispatches`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          Accept: "application/vnd.github+json",
          "User-Agent": "meteorec-cron-backstop",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ ref: "main", inputs: inputs || {} }),
      }
    );
    return { ok: res.status === 204, status: res.status };
  } catch (e) {
    return { ok: false, reason: String((e && e.message) || e) };
  }
}

// ── Zdravstveni zapis cron opravil ────────────────────────────────
// Večina _cron* opravil ob napaki ne naredi nič vidnega (prazen catch, »raje tiho
// kot podreti ostala«) — ravno tako je ostala neopažena varovalka, ki od 31. 8. ni
// poslala nobenega workflow_dispatch (manjkal je GH_DISPATCH_TOKEN). Zato vsako
// opravilo teče prek _cronBeat(), ki zapiše KV `cron:health:<ime>` {ts, ok, err, ms};
// GET /health jih vrne, tools/check_freshness.py (freshness-watch.yml) pa odpre issue,
// ko opravilo zastara ali javi napako. KV zapis le ob spremembi stanja ali vsakih
// 15 min (ne ob vsakem tiku): ~900 zapisov/dan.
const CRON_JOBS = {           // ime → največja dovoljena starost zadnjega teka (min)
  thresholds: 20, nowcast: 20, rain_start_stop: 20, fc_thresholds: 20, aurora: 20, crnivec: 20, migrena: 20, nebo: 20, snegofili: 20, ocene: 20,
  lightning: 20, radar_composite: 20, radar_vrh: 20, icon_cells: 20, varpolje_solar: 20, napoved_om: 20, elektrika: 20,
  score_napovej: 30 * 60, dispatch: 30 * 60, rr24h_snapshot: 30 * 60, dispatch_precip: 30 * 60, dispatch_prerender: 130, dispatch_zdrs: 30 * 60,
};
// Novo dnevno opravilo: do tega časa brez zapisa »čaka na prvi tek«, sicer bi varuh isti dan javil lažen izpad (`_since` je že star).
const CRON_PRVIC = { dispatch_zdrs: Date.UTC(2026, 11, 31) };
const CRON_BEAT_WRITE_MS = 15 * 60000;
async function _cronBeat(env, name, fn) {
  const t0 = Date.now();
  let ok = true, err = null;
  try {
    const r = await fn();
    if (r === false || (r && typeof r === "object" && r.ok === false)) {
      ok = false;
      err = String((r && (r.reason || r.status)) || "opravilo je javilo neuspeh").slice(0, 200);
    }
  } catch (e) {
    ok = false;
    err = String((e && e.message) || e).slice(0, 200);
  }
  const kv = env?.COUNTER_KV;
  if (kv) {
    try {
      const key = "cron:health:" + name;
      // Prvi zapis sploh: opravilo brez zapisa je »zastarelo« šele, ko je od tega minilo več, kot
      // dovoljuje njegov rok (sicer bi dnevna opravila po vsakem deployu en dan javljala lažen izpad).
      if (!(await kv.get("cron:health:_since"))) await kv.put("cron:health:_since", String(t0));
      const prev = JSON.parse((await kv.get(key)) || "null");
      if (!prev || prev.ok !== ok || prev.err !== err || t0 - prev.ts >= CRON_BEAT_WRITE_MS) {
        await kv.put(key, JSON.stringify({ ts: t0, ok, err, ms: Date.now() - t0 }), { expirationTtl: 7 * 86400 });
      }
    } catch (_) { /* zapis zdravja ne sme podreti opravila */ }
  }
  return ok;
}
async function _cronHealth(env) {
  const kv = env?.COUNTER_KV;
  const now = Date.now();
  const jobs = {};
  let since = null;
  try { since = kv ? Number(await kv.get("cron:health:_since")) || null : null; } catch (_) {}
  for (const [name, maxMin] of Object.entries(CRON_JOBS)) {
    let rec = null;
    try { rec = kv ? JSON.parse((await kv.get("cron:health:" + name)) || "null") : null; } catch (_) {}
    const age = rec ? Math.round((now - rec.ts) / 60000) : null;
    // brez zapisa: čakamo na prvi tek, dokler ni minil njegov rok od prvega zapisa kateregakoli opravila
    const waiting = !rec && since != null && ((now - since) / 60000 <= maxMin || now < (CRON_PRVIC[name] || 0));
    jobs[name] = { ok: waiting ? true : !!rec && rec.ok, err: rec ? rec.err : (waiting ? "čaka na prvi tek" : "ni zapisa"),
                   age_min: age, max_min: maxMin, stale: waiting ? false : (age == null || age > maxMin),
                   waiting, ms: rec ? rec.ms : null };
  }
  return { now: new Date(now).toISOString(), ok: Object.values(jobs).every(j => j.ok && !j.stale), jobs };
}

// ── ARSO 24-urne padavine: posnetek zjutraj ──────────────────────
// `rr24h_val` v observation_si_latest.xml je zapolnjen SAMO v jutranji meritvi
// (ob 8:00 CEST); v urnih meritvah čez dan je prazen. Padavinska karta
// (tools/generate_precip_map.py) je zato delovala samo, če je GitHubov cron
// tekel v oknu ~1 h po tej meritvi — od 11. 9. 2026 (cron zamuja 5-7 ur) nobenega
// dne več. Cloudflarov cron zjutraj prebere vir in posnetek hrani v KV, karta
// ga prebere prek /arso-rr24h kadarkoli čez dan. Brez posnetka generator pade
// nazaj na živi vir (staro vedenje).
function _parseArsoRr24h(xml) {
  const tag = (b, t) => { const m = b.match(new RegExp("<" + t + ">([\\s\\S]*?)</" + t + ">")); return m ? m[1].trim() : null; };
  const stations = [];
  for (const m of xml.matchAll(/<metData>([\s\S]*?)<\/metData>/g)) {
    const b = m[1];
    const name = tag(b, "domain_shortTitle") || tag(b, "domain_title");
    const la = parseFloat(tag(b, "domain_lat")), lo = parseFloat(tag(b, "domain_lon"));
    const rr = tag(b, "rr24h_val");
    if (!name || !isFinite(la) || !isFinite(lo) || rr == null || rr === "") continue;
    const mm = parseFloat(rr);
    if (!isFinite(mm)) continue;
    stations.push({ name, la, lo, mm });
  }
  const issued = (xml.match(/<tsValid_issued>([\s\S]*?)<\/tsValid_issued>/) || [])[1];
  return { stations, issued: issued ? issued.trim() : "" };
}
const ARSO_OBS_URL = "https://meteo.arso.gov.si/uploads/probase/www/observ/surface/text/sl/observation_si_latest.xml";
async function _cronSnapshotArsoRr24h(env) {
  const kv = env?.COUNTER_KV;
  if (!kv) return { ok: false, reason: "brez COUNTER_KV" };
  const datum = _ljDatum();
  const key = "arso_rr24h:" + datum;
  try {
    if (await kv.get(key)) return { ok: true, already: true };
    const res = await fetch(ARSO_OBS_URL, { headers: { "Accept": "application/xml,text/xml", "Referer": "https://meteo.arso.gov.si/" } });
    if (!res.ok) return { ok: false, status: res.status };
    const snap = _parseArsoRr24h(await res.text());
    if (snap.stations.length < 5) return { ok: true, pending: true, n: snap.stations.length };  // še ni jutranje meritve — ni napaka
    await kv.put(key, JSON.stringify({ datum, ...snap, saved_at: new Date().toISOString() }), { expirationTtl: 3 * 86400 });
    return { ok: true, n: snap.stations.length };
  } catch (e) { return { ok: false, reason: String((e && e.message) || e) }; }
}

async function _cronDispatchScheduledWorkflows(env) {
  const results = {
    cas: new Date().toISOString(),
    // storm-map.yml je na pavzi do aprila 2027 (28. 10. 2026) -- ob vklopu vrni:
    // "storm-map.yml": await _cronDispatchGithubWorkflow(env, "storm-map.yml", { force: "false" }),
    "vodostaj-forecast.yml": await _cronDispatchGithubWorkflow(env, "vodostaj-forecast.yml"),
    // Dnevna zgodba (14. 11. 2026): GitHubov cron zamuja 5–7 ur, okno zgodbe pa je 6:00–7:00 po naši
    // uri (story_gate.py), zato je kartica brez tega izpadala. Ta cron teče ob 4:10/4:40/5:10/5:40 UTC:
    // pozimi sta v oknu 5:10 in 5:40, poleti 4:10 in 4:40; ostale tri zavrne vrata, drugi v oknu pa
    // zgodbe ne objavi znova (stanje v tools/.story_state.json). `force: "false"` je OBVEZEN: pri ročnem
    // zagonu je privzeto "true", kar bi obšlo okno in objavilo ob vsakem klicu.
    "daily-story.yml": await _cronDispatchGithubWorkflow(env, "daily-story.yml", { force: "false" }),
    // Termika, nivo igre (19. 11. 2026, issue #1517): padalci-forecast.yml ima cron 3:45/4:45 UTC, GitHub pa ga zažene šele ob 12:00–13:30 UTC,
    // zunaj okna 5:00–12:00 (igra_gate.py), zato nivo od 14. 11. ni nastal. Okna NE širimo (kdor je igral zjutraj, ne sme zvečer dobiti drugega stropa),
    // ampak ga sprožimo v oknu, enako kot zgodbo. `force: "false"` je OBVEZEN (privzeto je "true" in obide okno); vrata dovolijo samo en nivo na dan.
    "padalci-forecast.yml": await _cronDispatchGithubWorkflow(env, "padalci-forecast.yml", { force: "false" }),
    // Zima + crnivec.si (26. 11. 2026): zima-forecast.yml ima en GitHubov cron (5:50 UTC), ki zamuja 8–11 ur, zato je bil crnivec.si
    // dopoldne star do 24 ur; ko je 25. 11. Open-Meteo izpadel, je ostal dva dni na podatkih z 24. 11. Posel `gate` (tools/zima_gate.py)
    // spusti skozi samo tek, ki podatkov danes še ni osvežil, zato je štirikratni klic varen in hkrati ponovni poskus.
    // `force: "false"` je OBVEZEN (privzeto je "true" in obide vrata).
    "zima-forecast.yml": await _cronDispatchGithubWorkflow(env, "zima-forecast.yml", { force: "false" }),
  };
  const r2 = env?.PHOTOS_R2;
  if (r2) {
    try {
      await r2.put("debug/github-dispatch-cron.json", JSON.stringify(results), {
        httpMetadata: { contentType: "application/json" },
      });
    } catch (_) {}
  }
  // Za _cronBeat: brez tega je izpad varovalke (manjka GH_DISPATCH_TOKEN) ostal viden samo v R2
  // datoteki, ki je nihče ne bere — od 31. 8. 2026 ni bilo niti enega uspešnega dispatcha.
  const bad = Object.entries(results).filter(([k, v]) => k !== "cas" && v && v.ok === false);
  return bad.length ? { ok: false, reason: bad.map(([k, v]) => `${k}: ${v.reason || v.status}`).join("; ") } : { ok: true };
}

// ── Stalno beleženje strel (Blitzortung) ──────────────────
// Klientska kartica ("Strele v bližini", app.js connectLightning/_ltgDecode)
// je vezana na odprt zavihek — ko ga ni, ni ne prikaza ne zapisa. Ta Durable
// Object drži lastno, trajno odhodno WebSocket povezavo na isto omrežje in
// vsako strelo znotraj 200 km od postaje zapiše v svoj SQLite — neodvisno od
// tega, ali ima kdo stran odprto. Cena tega je v wrangler.toml (ob
// [[durable_objects.bindings]] LIGHTNING_LOGGER) — DO se ne more hibernirati,
// dokler je odhodna povezava odprta, in se ves čas zaračunava po trajanju.
//
// _ltgDecode/_ltgDist sta namerna podvojitev istoimenskih/enakovrednih
// funkcij v app.js (haversine, LZW dekodiranje Blitzortung sporočil) — isto
// načelo kot _smerBesedilo zgoraj: strežnik nima dostopa do klientske kode.
function _ltgDecode(b) {
  var a, e = {}, d = b.split(""), c = d[0], f = c, g = [c], h = 256, o = h;
  for (let i = 1; i < d.length; i++) {
    a = d[i].charCodeAt(0);
    a = h > a ? d[i] : (e[a] ? e[a] : f + c);
    g.push(a); c = a.charAt(0); e[o] = f + c; o++; f = a;
  }
  return g.join("");
}
function _ltgDist(lat1, lon1, lat2, lon2) {
  const R = 6371, dLat = (lat2 - lat1) * Math.PI / 180, dLon = (lon2 - lon1) * Math.PI / 180;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) * Math.sin(dLon / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}
const LTG_HOSTS = ["ws1.blitzortung.org", "ws2.blitzortung.org", "ws7.blitzortung.org", "ws8.blitzortung.org"];
const LTG_RADIUS_KM = 200;       // isti obseg kot klientska kartica
const LTG_STALE_MS = 180000;      // povezava brez sporočila toliko časa je »zombi« (Blitzortung pošilja strele z vsega sveta)
const LTG_CONNECT_TIMEOUT_MS = 20000;   // WebSocket, ki se toliko časa ne odpre, se nadomesti
const LTG_RECONNECT_MS = 10000;   // ponovna vzpostavitev po prekinitvi (alarm), brez čakanja na 5-minutni cron
const LTG_SLOT_MS = 300000;      // pokritost beležimo v 5-minutnih režah (tok sporočil + cron keepAlive)
const LTG_CELL_LAT0 = 45.45, LTG_CELL_DLAT = 0.18, LTG_CELL_LON0 = 13.4, LTG_CELL_DLON = 0.22;  // mreža karte, glej generate_storm_map.py
const LTG_CELLS_SQL = "SELECT CAST(ROUND((lat - 45.45) / 0.18) AS INTEGER) AS k, CAST(ROUND((lon - 13.4) / 0.22) AS INTEGER) AS j, " +
  "COUNT(*) AS n, MIN(ts) AS t0, MAX(ts) AS t1 FROM strikes WHERE ts >= ? AND ts < ? GROUP BY k, j";
const LTG_RETENTION_DAYS = 14;   // surovi dogodki — isti rok kot stare karte/zgodbe drugod; dnevni povzetki ostanejo trajno

export class LightningLogger extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.ws = null;
    this.wsSince = 0;     // kdaj je bil trenutni WebSocket ustvarjen
    this.lastMsg = 0;     // zadnje prejeto sporočilo (katero koli, tudi zunaj radija)
    this.lastSlot = null; // zadnja reža pokritosti, zapisana iz toka sporočil
    this.hostIdx = 0;
    ctx.blockConcurrencyWhile(async () => {
      this.ctx.storage.sql.exec(`
        CREATE TABLE IF NOT EXISTS strikes (ts INTEGER NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL, dist_km REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_strikes_ts ON strikes(ts);
        CREATE TABLE IF NOT EXISTS daily (date TEXT PRIMARY KEY, count INTEGER NOT NULL, closest_km REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS uptime (slot INTEGER PRIMARY KEY);
      `);
    });
  }

  // Pokliče jo _cronKeepLightningAlive vsakih 5 minut — edini način, da se ta
  // DO sploh kdaj zbudi in vzpostavi/preveri povezavo, saj Durable Objecti
  // sicer čakajo na prvi dohodni klic. Klic je poceni (WS že odprt → takoj
  // vrne), zato pogostost ni problem.
  async keepAlive() {
    const retention = Date.now() - LTG_RETENTION_DAYS * 86400000;
    this.ctx.storage.sql.exec("DELETE FROM strikes WHERE ts < ?", retention);
    this.ctx.storage.sql.exec("DELETE FROM uptime WHERE slot < ?", Math.floor(retention / LTG_SLOT_MS));
    // Pokritost: ob vsakem klicu (5 min) zabeležimo, da je povezava živa.
    // Prazna ura v zapisu ("ni strel") je brez tega neločljiva od izpada
    // povezave -- preverjanje nevihtne karte (tools/verify_storm_map.py) zato
    // dneva z luknjami v pokritosti ne šteje.
    // Povezava, ki že dolgo ne prinese nobenega sporočila, ni »živa« (zombi) — _ensureConnected
    // jo zapre in odpre novo, zato se v pokritost šteje samo svež tok.
    const wasConnected = this._isLive();
    if (wasConnected) this.ctx.storage.sql.exec("INSERT OR IGNORE INTO uptime (slot) VALUES (?)", Math.floor(Date.now() / LTG_SLOT_MS));
    await this._ensureConnected();
    return { connected: this.ws?.readyState === 1, last_msg_age_s: this.lastMsg ? Math.round((Date.now() - this.lastMsg) / 1000) : null };
  }

  _isLive() {
    return this.ws?.readyState === 1 && (this.lastMsg === 0 || Date.now() - this.lastMsg <= LTG_STALE_MS);
  }

  // Alarm = ponovna vzpostavitev brez čakanja na naslednji 5-minutni cron: izpad povezave bi sicer
  // pomenil do 5 min izgubljenih strel ob vsaki prekinitvi (in po vsakem deployu).
  async alarm() {
    await this._ensureConnected();
    if (this.ws?.readyState !== 1) this._scheduleReconnect(LTG_RECONNECT_MS + 5000);   // še ni odprta: poskusi znova
  }

  _scheduleReconnect(ms) {
    try { this.ctx.storage.setAlarm(Date.now() + (ms || LTG_RECONNECT_MS)); } catch (_) {}
  }

  // Strele v časovnem oknu [od, do) združene po celicah mreže nevihtne karte
  // (generate_storm_map.build_grid: točke 45,45 + 0,18·k, 13,4 + 0,22·j), skupaj
  // s pokritostjo okna. SQL je v LTG_CELLS_SQL, da ga tools/test_storm_verify.py
  // požene nad sqlite3 in preveri enako združevanje kot v Pythonu.
  async cells(from, to) {
    const rows = this.ctx.storage.sql.exec(LTG_CELLS_SQL, from, to).toArray();
    const cells = rows.map(r => ({
      k: r.k, j: r.j, n: r.n, t0: r.t0, t1: r.t1,
      la: Math.round((LTG_CELL_LAT0 + LTG_CELL_DLAT * r.k) * 1000) / 1000,
      lo: Math.round((LTG_CELL_LON0 + LTG_CELL_DLON * r.j) * 1000) / 1000,
    }));
    const up = this.ctx.storage.sql.exec(
      "SELECT COUNT(*) AS n, MIN(slot) AS first FROM uptime WHERE slot >= ? AND slot < ?",
      Math.floor(from / LTG_SLOT_MS), Math.ceil(to / LTG_SLOT_MS)
    ).toArray()[0];
    const firstEver = this.ctx.storage.sql.exec("SELECT MIN(slot) AS first FROM uptime").toArray()[0];
    return {
      od: from, do: to, cells, total: cells.reduce((a, c) => a + c.n, 0),
      slots_connected: up.n, slots_total: Math.ceil(to / LTG_SLOT_MS) - Math.floor(from / LTG_SLOT_MS),
      uptime_since: firstEver && firstEver.first != null ? firstEver.first * LTG_SLOT_MS : null,
      connected: this.ws?.readyState === 1,
    };
  }

  async recent(hours, dailyDays) {
    const since = Date.now() - (hours || 1) * 3600000;
    const strikes = this.ctx.storage.sql.exec(
      "SELECT ts, lat, lon, dist_km AS dist FROM strikes WHERE ts > ? ORDER BY ts DESC LIMIT 300", since
    ).toArray();
    const daily = this.ctx.storage.sql.exec(
      "SELECT date, count, closest_km FROM daily ORDER BY date DESC LIMIT ?", dailyDays || 30
    ).toArray();
    return { strikes, daily, connected: this.ws?.readyState === 1 };
  }

  async _ensureConnected() {
    const now = Date.now();
    if (this.ws) {
      const st = this.ws.readyState;
      if (st === 1 && (this.lastMsg === 0 || now - this.lastMsg <= LTG_STALE_MS)) return;   // živa
      if (st === 0 && now - this.wsSince <= LTG_CONNECT_TIMEOUT_MS) return;                  // se še odpira
      // zombi (odprta, a tiha), zataknjeno odpiranje ali že zaprta: zapri in odpri novo (brez uhajanja vtičnic)
      try { this.ws.close(); } catch (_) {}
      this.ws = null;
    }
    try {
      const host = LTG_HOSTS[this.hostIdx++ % LTG_HOSTS.length];
      const ws = new WebSocket("wss://" + host);
      ws.addEventListener("open", () => { this.lastMsg = Date.now(); ws.send('{"a":111}'); });
      ws.addEventListener("message", (ev) => this._onMessage(ev.data));
      const dropped = () => { if (this.ws === ws) { this.ws = null; this._scheduleReconnect(LTG_RECONNECT_MS); } };
      ws.addEventListener("close", dropped);
      ws.addEventListener("error", dropped);
      this.ws = ws;
      this.wsSince = now;
    } catch (_) { this.ws = null; this._scheduleReconnect(LTG_RECONNECT_MS); }
  }

  _onMessage(raw) {
    this.lastMsg = Date.now();
    // Pokritost iz samega toka sporočil (enkrat na režo), ne le ob klicu crona: petminutni
    // cron si proračun deli z drugimi opravili in tike izpušča, zato je bila živa povezava
    // zapisana kot luknja (1. 10. 2026: 10 od 13 rež v uri). Blitzortung pošilja strele z vsega
    // sveta, zato ima vsaka reža z živo povezavo vsaj eno sporočilo.
    const slot = Math.floor(this.lastMsg / LTG_SLOT_MS);
    if (slot !== this.lastSlot) {
      this.lastSlot = slot;
      try { this.ctx.storage.sql.exec("INSERT OR IGNORE INTO uptime (slot) VALUES (?)", slot); } catch (_) {}
    }
    try {
      const d = JSON.parse(_ltgDecode(raw));
      if (!("lat" in d) || !("lon" in d)) return;
      let lat = Number(d.lat), lon = Number(d.lon);
      if (d.latc != null) lat += Number(d.latc);
      if (d.lonc != null) lon += Number(d.lonc);
      if (!Number.isFinite(lat) || !Number.isFinite(lon)) return;
      const dist = _ltgDist(46.3258, 14.9211, lat, lon);
      if (dist > LTG_RADIUS_KM) return;
      const ts = Date.now();
      this.ctx.storage.sql.exec("INSERT INTO strikes (ts, lat, lon, dist_km) VALUES (?, ?, ?, ?)", ts, lat, lon, dist);
      const day = new Date(ts).toISOString().slice(0, 10);
      this.ctx.storage.sql.exec(
        `INSERT INTO daily (date, count, closest_km) VALUES (?, 1, ?)
         ON CONFLICT(date) DO UPDATE SET count = count + 1, closest_km = MIN(closest_km, excluded.closest_km)`,
        day, dist
      );
    } catch (_) {}
  }
}

async function _cronKeepLightningAlive(env) {
  // Vrne {ok,reason} za _cronBeat: izpad povezave = izgubljeni zapis strel, ki ga ni mogoče
  // dobiti za nazaj (in dan brez pokritosti se pri preverjanju nevihtne karte ne šteje).
  try {
    if (!env?.LIGHTNING_LOGGER) return { ok: false, reason: "LIGHTNING_LOGGER ni vezan" };
    const stub = env.LIGHTNING_LOGGER.get(env.LIGHTNING_LOGGER.idFromName("global"));
    const r = await stub.keepAlive();
    if (!r || !r.connected) return { ok: false, reason: "ni povezave z Blitzortung (ponovna vzpostavitev v teku)" };
    if (r.last_msg_age_s != null && r.last_msg_age_s * 1000 > LTG_STALE_MS) return { ok: false, reason: `povezava je tiha ${r.last_msg_age_s} s (zombi, zamenjana)` };
    return { ok: true };
  } catch (e) { return { ok: false, reason: String((e && e.message) || e) }; }
}

// ── Lestvica igre »Prehiti model« (/napovej/) ────────────────
// Datum v času Europe/Ljubljana, ne v UTC (Worker sam teče v UTC) — mora se
// ujemati z danesISO() v napovej/napovej.js, sicer bi krog na strani in
// preverjanje tu gledala na dva različna "jutri" okoli polnoči.
const _ljDatum = (d) => (d || new Date()).toLocaleDateString("sv-SE", { timeZone: "Europe/Ljubljana" });

// ISO 8601 teden ("YYYY-Www") za datum "YYYY-MM-DD" — standardni algoritem
// (premik na četrtek istega tedna).
function _isoTeden(datum) {
  const d = new Date(datum + "T00:00:00Z");
  const dan = (d.getUTCDay() + 6) % 7;
  d.setUTCDate(d.getUTCDate() - dan + 3);
  const prviCet = new Date(Date.UTC(d.getUTCFullYear(), 0, 4));
  const fDan = (prviCet.getUTCDay() + 6) % 7;
  prviCet.setUTCDate(prviCet.getUTCDate() - fDan + 3);
  const teden = 1 + Math.round((d - prviCet) / 604800000);
  return `${d.getUTCFullYear()}-W${String(teden).padStart(2, "0")}`;
}

// Ocenjevanje je namerna PODVOJITEV oceni()/tocke() iz napovej/napovej.js —
// strežnik nima dostopa do klientske kode (isto načelo kot _smerBesedilo /
// _ltgDecode drugod v tej datoteki). Če spremeniš TOL_T ali formulo točk,
// spremeni na obeh mestih. Namerno meri SAMO temperaturi (glavna ocena v igri
// tudi), dež je tu izpuščen — lestvica meri isto, kar igralec vidi kot "skupaj".
const NAPOVEJ_TOL_T = 5;
function _napovejSkupaj(nap, dej) {
  if (!nap || !dej) return null;
  if (nap.tmax == null || nap.tmin == null || dej.tmax == null || dej.tmin == null) return null;
  const tTmax = Math.max(0, Math.round(100 * (1 - Math.abs(nap.tmax - dej.tmax) / NAPOVEJ_TOL_T)));
  const tTmin = Math.max(0, Math.round(100 * (1 - Math.abs(nap.tmin - dej.tmin) / NAPOVEJ_TOL_T)));
  return Math.round((tTmax + tTmin) / 2);
}

// Vsak dan ob 02:05 UTC, po tem, ko forecast-verify.yml (01:35 UTC) razreši
// včerajšnji dan in ga zapiše v forecast_verification.json (30 min pustimo za
// push + GitHub Pages redeploy — isti razlog kot čakanje na Pages pri dnevni
// zgodbi), ta cron prebere napovedi, ki so jih igralci oddali za ta datum
// (napovej:vnos:<datum>:<igralec>, zapisane prek POST /napovej/vnos ob
// zaklepu napovedi v napovej.js) in jih oceni proti ISTI meritvi, ki jo vidi
// tudi igralec na strani. Rezultat igralec sam nikoli ne odda — lestvica meri
// samo to, kar je bilo zaklenjeno pred razrešitvijo dneva.
async function _cronScoreNapovej(env) {
  const kv = env?.COUNTER_KV;
  if (!kv) return;
  try {
    const datum = _ljDatum(new Date(Date.now() - 86400000)); // dan, ki je bil pravkar razrešen
    const verResp = await fetch("https://meteorec.si/forecast_verification.json", { cf: { cacheTtl: 0 } });
    if (!verResp.ok) return;
    const ver = await verResp.json();
    const dej = ver?.[datum]?.actual;
    if (!dej || dej.tmax == null || dej.tmin == null) return; // dan (še) ni razrešen — nič za oceniti

    const predpona = `napovej:vnos:${datum}:`;
    const list = await kv.list({ prefix: predpona });
    if (!list.keys.length) return;

    const dnevniSeznam = [];
    for (const k of list.keys) {
      let vnos;
      try { vnos = JSON.parse(await kv.get(k.name)); } catch (_) { continue; }
      const skupaj = _napovejSkupaj(vnos, dej);
      if (skupaj === null) continue;
      dnevniSeznam.push({
        igralec: k.name.slice(predpona.length),
        ime: (vnos && vnos.ime) || "Anonimni",
        skupaj, datum,
      });
    }
    if (!dnevniSeznam.length) { await Promise.all(list.keys.map(k => kv.delete(k.name).catch(() => {}))); return; }
    dnevniSeznam.sort((a, b) => b.skupaj - a.skupaj);

    // Javni dan-seznam ne sme razkriti igralčevega KV ključa (naključen, a
    // vseeno ni namenjen javnosti) — samo vzdevek in točke.
    const javniDan = dnevniSeznam.map(v => ({ ime: v.ime, skupaj: v.skupaj, datum: v.datum }));
    await kv.put(`napovej:dan:${datum}`, JSON.stringify(javniDan.slice(0, 50)), { expirationTtl: 90 * 86400 });
    await kv.put("napovej:zadnji_dan", datum);

    // Teden in mesec: obdrži NAJBOLJŠI dan vsakega igralca v obdobju ("high
    // score", ne vsota) — ključan po igralcu (naključen id v localStorage), ne
    // po vzdevku, ker se vzdevek med dnevi lahko spremeni.
    const teden = _isoTeden(datum), mesec = datum.slice(0, 7);
    for (const [predponaObdobja, oznaka, ttl] of [
      ["napovej:teden:", teden, 90 * 86400],
      ["napovej:mesec:", mesec, 400 * 86400],
    ]) {
      const kljuc = predponaObdobja + oznaka;
      let obstojeci = {};
      try { obstojeci = JSON.parse(await kv.get(kljuc)) || {}; } catch (_) { obstojeci = {}; }
      for (const v of dnevniSeznam) {
        const prej = obstojeci[v.igralec];
        if (!prej || v.skupaj > prej.skupaj) {
          obstojeci[v.igralec] = { ime: v.ime, skupaj: v.skupaj, datum: v.datum };
        }
      }
      await kv.put(kljuc, JSON.stringify(obstojeci), { expirationTtl: ttl });
    }

    // Oddane napovedi za ta dan so ocenjene — počisti jih (imajo sicer tudi
    // svoj kratek TTL, glej POST /napovej/vnos spodaj, a raje takoj kot čez
    // nekaj dni).
    await Promise.all(list.keys.map(k => kv.delete(k.name).catch(() => {})));
  } catch (_) { /* lestvica je okras, ne sme podreti crona */ }
}

// ── Karte modelov (/modeli-karta.json) ─────────────────────────────────────
// Mreža 0,1° nad Slovenijo za ICON-D2, ICON-EU, ECMWF IFS (Open-Meteo) in C-LAEF
// AlpeAdria 1 km (GeoSphere Avstrija), vsake 3 ure do +48 h: skupne padavine od t0, temperatura
// in sunki. Brskalnik ne sme sam klicati 560 točk × 4 modelov (omejitve API-jev),
// zato jo sestavi worker enkrat na MK_TTL_MS in jo drži v KV. Endpoint, ki ga
// kliče brskalnik, tako nikoli ne dela zapisa ob vsakem klicu.
// Podatki nosijo svojo geometrijo (lat0, lon0, d, nx, ny), zato je stran ne podvaja.
const MK_LAT0 = 45.4, MK_LON0 = 13.3, MK_D = 0.1, MK_NY = 16, MK_NX = 35;
const MK_STEPS = 16, MK_STEP_H = 3;
// Vse tri karte (tudi SK_TTL_MS in MK2_TTL_MS) se izdelajo največ na 3 ure (28. 12. 2026): toliko pogosto pride nov tek ICON-D2, Open-Meteo pa
// šteje vsako točko mreže za svoj klic (560 + 560 + 1008 na izdelavo vseh treh; kvota je 10.000 na dan in 5000 na uro). Prej na 30–60 min: do 78.000 na dan.
const MK_TTL_MS = 3 * 3600 * 1000;
// v2: ključ modela je `claef` (do 4. 11. 2026 `arome`); stari predpomnjeni odgovori ga nimajo.
const MK_KEY = "modeli_karta_v2";
// Izdelava, pri kateri je kak vir odpovedal (`failed`), ne sme obstati ves TTL: nepopolna karta
// (npr. samo C-LAEF ob 429 pri Open-Meteo) bi se sicer 3 ure postregla vsem.
const MK_PARTIAL_TTL_MS = 5 * 60 * 1000;
function _mkFresh(d, ttl) {
  if (!d || !(Date.now() - d.generated < ttl)) return false;
  return !(d.failed && d.failed.length) || Date.now() - (d.tried || d.generated) < MK_PARTIAL_TTL_MS;
}
// Nepopolna izdelava, pri kateri manjka SAMO GeoSphere: polja Open-Meteo se obdržijo do izteka roka in ponovi se le GeoSphere.
// Prej je vsak ponovni poskus (na 5 min) znova prenesel tudi vso mrežo Open-Meteo.
function _mkKeep(prev, ttl) {
  return prev && prev.failed && prev.failed.length === 1 && prev.failed[0] === "geosphere" && Date.now() - prev.generated < ttl ? prev : null;
}
// Začetek kart je na skupni 3-urni mreži (0., 3., 6. … ura UTC), da se koraki vseh treh kart ujemajo tudi, če niso izdelane hkrati.
// Prvi koraki so zato lahko že mimo: odjemalci jih ob nalaganju odrežejo (_mmTrim v app.js, trimPast na straneh).
function _mkT0(now) { return Math.floor(now / (MK_STEP_H * 3600000)) * MK_STEP_H * 3600000; }
// Delo v ozadju (ctx.waitUntil) Cloudflare prekine 30 s po odgovoru. Prekinjena osvežitev ne shrani ničesar, zato bi vsak obisk
// potekle karte znova prenesel vso mrežo. Poskus se zato zapiše PRED začetkom: naslednji je mogoč šele po MK_PARTIAL_TTL_MS, za vse obiskovalce.
async function _mkClaim(env, key) {
  const k = key + "_poskus";
  try {
    if (Date.now() - Number(await env.COUNTER_KV.get(k, "json")) < MK_PARTIAL_TTL_MS) return false;
    await env.COUNTER_KV.put(k, String(Date.now()), { expirationTtl: 600 });
  } catch (_) {}
  return true;
}
let _mkInflight = null;

function _mkPoints() {
  const pts = [];
  for (let j = 0; j < MK_NY; j++)
    for (let i = 0; i < MK_NX; i++)
      pts.push([+(MK_LAT0 + j * MK_D).toFixed(2), +(MK_LON0 + i * MK_D).toFixed(2)]);
  return pts;
}
function _mkChunks(a, n) { const o = []; for (let i = 0; i < a.length; i += n) o.push(a.slice(i, i + n)); return o; }
function _mkR(x, d) { return x == null || isNaN(x) ? null : +x.toFixed(d); }

// Čakanje ob 429 po glavah Open-Meteo (8. 12. 2026: odgovori nosijo X-RateLimit-Limit/Remaining/Reset/Window,
// Reset je epoha v sekundah, okno 60 s). Če glave so, počakamo do konca okna (1–60 s), sicer privzeto.
// Vrednost pod 1e9 štejemo za sekunde do ponastavitve. Kopija: gobe_model.om_wait_seconds, winter_engine.om_wait_seconds.
function _omWaitMs(headers, dflt, nowMs) {
  const g = n => { try { return headers && headers.get ? headers.get(n) : null; } catch (_) { return null; } };
  const ra = parseFloat(g("Retry-After"));
  let sec = isFinite(ra) ? ra : NaN;
  if (!isFinite(sec)) {
    const rs = parseFloat(g("X-RateLimit-Reset"));
    if (isFinite(rs)) sec = rs > 1e9 ? rs - (nowMs == null ? Date.now() : nowMs) / 1000 : rs;
  }
  if (!isFinite(sec)) return dflt;
  return Math.round(Math.min(60, Math.max(1, sec + 1)) * 1000);
}
// Klic Open-Meteo s ponovitvijo: en spodleteli kos ne sme podreti cele karte. Ob 429 (minutna
// omejitev, skupna z vsemi kartami) se počaka do ponastavitve okna po glavah (rezerva 20 s oziroma 40 s), drugače 1,5 s oziroma 3 s.
async function _mkFetchOM(u) {
  let r = null;
  for (let a = 0; a < 3; a++) {
    try { r = await fetch(u, { headers: { "User-Agent": "meteorec-modeli-karta" } }); if (r.ok) return r; } catch (_) { r = null; }
    if (r && r.status === 429) {   // porabljena urna ali dnevna kvota: čakanje do minute ne pomaga, obiskovalec pa čaka
      let why = ""; try { why = String((await r.clone().json()).reason || ""); } catch (_) {}
      if (/hourly|daily|monthly/i.test(why)) throw new Error("open-meteo 429 " + why.slice(0, 80));
    }
    if (a < 2) await new Promise(res => setTimeout(res, r && r.status === 429 ? _omWaitMs(r.headers, 20000 * (a + 1)) : 1500 * (a + 1)));
  }
  throw new Error("open-meteo " + (r ? r.status : "povezava"));
}
// Model, ki nima nobene vrednosti (npr. GeoSphere vrne prazen seznam časov, ker je njegov tek star),
// ni model: odjemalec bi ga štel za veljavnega in narisal prazne karte.
function _mkHasData(m, fields) {
  return fields.some(f => (m[f] || []).some(row => row.some(v => v != null)));
}

// hourly: po urah {p (mm v uri), t, g} na oznakah ts (ms, UTC). Korak k pokrije
// (t0+3(k-1), t0+3k]; padavine so skupne od t0, sunek je največji v koraku.
function _mkReduce(ts, hourly, t0) {
  const idx = new Map(); ts.forEach((x, i) => idx.set(x, i));
  const out = [];
  let cum = 0, broken = false;
  for (let k = 1; k <= MK_STEPS; k++) {
    const end = t0 + k * MK_STEP_H * 3600000;
    let gmax = null;
    for (let h = 0; h < MK_STEP_H; h++) {
      const i = idx.get(end - h * 3600000);
      if (i == null || hourly.p[i] == null) { broken = true; continue; }
      cum += hourly.p[i];
      const g = hourly.g[i];
      if (g != null && (gmax == null || g > gmax)) gmax = g;
    }
    const ie = idx.get(end);
    out.push({ p: broken ? null : cum, t: ie == null ? null : hourly.t[ie], g: gmax });
  }
  return out;
}

async function _mkOpenMeteo(t0, pts) {
  const models = ["icon_d2", "icon_eu", "ecmwf_ifs025"];
  const res = {}; models.forEach(m => { res[m] = new Array(pts.length).fill(null); });
  const chunks = _mkChunks(pts.map((p, i) => [p, i]), 140);
  for (const ch of chunks) {
    const u = "https://api.open-meteo.com/v1/forecast?latitude=" + ch.map(c => c[0][0]).join(",")
      + "&longitude=" + ch.map(c => c[0][1]).join(",")
      + "&hourly=temperature_2m,precipitation,wind_gusts_10m&models=" + models.join(",")
      + "&forecast_days=3&timezone=UTC";
    const r = await _mkFetchOM(u);
    let j = await r.json(); if (!Array.isArray(j)) j = [j];
    j.forEach((loc, n) => {
      const H = loc.hourly, ts = H.time.map(x => Date.parse(x + ":00Z"));
      models.forEach(m => {
        res[m][ch[n][1]] = _mkReduce(ts, { p: H["precipitation_" + m], t: H["temperature_2m_" + m], g: H["wind_gusts_10m_" + m] }, t0);
      });
    });
  }
  return res;
}

// C-LAEF AlpeAdria 1 km (GeoSphere Austria, kontrolni tek, `nwp-v2-1h-1km`). Od 4. 11. 2026 je edini
// vir GeoSphere: AROME 2,5 km (`nwp-v1-1h-2500m`) je ugasnjen. Imena in enote iz `…/metadata`:
// `tp`/`rain`/`sf` so količine v zadnjem intervalu (kg/m² = mm, NE kumulativa kot `rr_acc` pri AROME),
// `2t` °C, `10fg` sunek v m/s (že skalar, ne komponenti), `10u`/`10v` m/s, `msl` Pa, `tcc` v %
// (AROME je imel delež 0–1), `cape` J/kg. Prva ura teka je pri intervalnih spremenljivkah NaN → null.
const CLAEF_URL = "https://dataset.api.hub.geosphere.at/v1/timeseries/forecast/nwp-v2-1h-1km";
function _claefP1(P) {
  return {
    p: P.tp.data.map(v => v == null ? null : Math.max(0, v)),
    t: P["2t"].data,
    g: P["10fg"].data.map(v => v == null ? null : v * 3.6),
  };
}
function _claefP2(P) {
  const U = P["10u"].data, V = P["10v"].data;
  return {
    w: U.map((u2, i) => { const v2 = V[i]; return u2 == null || v2 == null ? null : Math.sqrt(u2 * u2 + v2 * v2) * 3.6; }),
    // meteorološka smer: od kod piha (0° = sever, 90° = vzhod)
    d: U.map((u2, i) => { const v2 = V[i]; return u2 == null || v2 == null ? null : (Math.atan2(-u2, -v2) * 180 / Math.PI + 360) % 360; }),
    c: P.tcc.data,
    m: P.msl.data.map(v => v == null ? null : v / 100),
    e: P.cape.data,
  };
}
// Skupni prenos: točke po kosih (URL do ~2 KB, 5 zahtevkov/s in 240/uro pri GeoSphere), `conv` pretvori
// parametre ene točke, `reduce` jih zloži v korake karte.
// En rok za VES prenos (vsi kosi), krajši od 30 s za delo v ozadju: ostati mora čas za shranjevanje karte. Vir je 28. 12. 2026 odgovarjal
// šele po 125 s z napako 524; rok 30 s na kos (29. 12.) je bil na meji: osvežitev v ozadju se ni vedno shranila.
const CLAEF_ROK_MS = 20000;
async function _claefFetch(pts, params, t0, conv, reduce) {
  const signal = AbortSignal.timeout(CLAEF_ROK_MS);
  const res = new Array(pts.length).fill(null);
  let runIso = null;
  const chunks = _mkChunks(pts.map((p, i) => [p, i]), 100);
  for (let c = 0; c < chunks.length; c += 3) {
    await Promise.all(chunks.slice(c, c + 3).map(async ch => {
      const u = CLAEF_URL + "?parameters=" + params + "&output_format=geojson&"
        + ch.map(x => "lat_lon=" + x[0][0] + "," + x[0][1]).join("&");
      const r = await fetch(u, { headers: { "User-Agent": "meteorec-modeli-karta" }, signal });
      if (!r.ok) throw new Error("geosphere " + r.status);
      const j = await r.json();
      runIso = j.reference_time;
      if (!j.timestamps || !j.timestamps.length) throw new Error("geosphere: prazen tek " + runIso);
      const ts = j.timestamps.map(Date.parse);
      j.features.forEach((f, n) => { res[ch[n][1]] = reduce(ts, conv(f.properties.parameters), t0); });
    }));
  }
  return { cells: res, run: runIso };
}
function _mkClaef(t0, pts) { return _claefFetch(pts, "tp,2t,10fg", t0, _claefP1, _mkReduce); }

async function _mkBuild(prev) {
  const keep = _mkKeep(prev, MK_TTL_MS);
  const t0 = keep ? keep.t0 : _mkT0(Date.now());
  const pts = _mkPoints();
  const out = { generated: keep ? keep.generated : Date.now(), tried: Date.now(), t0, steps: MK_STEPS, stepH: MK_STEP_H, lat0: MK_LAT0, lon0: MK_LON0, d: MK_D, nx: MK_NX, ny: MK_NY, models: {} };
  const labels = { icon_d2: "ICON-D2", icon_eu: "ICON-EU", ecmwf_ifs025: "ECMWF IFS", claef: "C-LAEF 1 km" };
  if (keep) Object.assign(out.models, keep.models);
  const [om, ar] = await Promise.allSettled([keep ? {} : _mkOpenMeteo(t0, pts), _mkClaef(t0, pts)]);
  function pack(label, cells, run) {
    const m = { label, run: run || null, p: [], t: [], g: [] };
    for (let k = 0; k < MK_STEPS; k++) {
      m.p.push(cells.map(c => c && c[k] ? _mkR(c[k].p, 1) : null));
      m.t.push(cells.map(c => c && c[k] ? _mkR(c[k].t, 1) : null));
      m.g.push(cells.map(c => c && c[k] ? _mkR(c[k].g, 0) : null));
    }
    return m;
  }
  if (om.status === "fulfilled") Object.keys(om.value).forEach(k => { const m = pack(labels[k], om.value[k]); if (_mkHasData(m, ["p", "t", "g"])) out.models[k] = m; });
  if (ar.status === "fulfilled") { const m = pack(labels.claef, ar.value.cells, ar.value.run); if (_mkHasData(m, ["p", "t", "g"])) out.models.claef = m; }
  out.failed = [om.status === "rejected" ? "open-meteo" : null, ar.status === "rejected" ? "geosphere" : null].filter(Boolean);
  out.errors = [om.reason, ar.reason].filter(Boolean).map(e => String(e.message || e));
  if (!Object.keys(out.models).length) throw new Error("noben model ni dosegljiv: " + (om.reason || "") + " " + (ar.reason || ""));
  return out;
}

async function _modeliKarta(env, ctx) {
  let cached = null;
  try { cached = await env.COUNTER_KV.get(MK_KEY, "json"); } catch (_) {}
  if (_mkFresh(cached, MK_TTL_MS)) return cached;
  if (cached && !(await _mkClaim(env, MK_KEY))) return Object.assign({}, cached, { refreshing: true });
  if (!_mkInflight) {
    _mkInflight = _mkBuild(cached).then(async d => {
      try { await env.COUNTER_KV.put(MK_KEY, JSON.stringify(d), { expirationTtl: 6 * 3600 }); } catch (_) {}
      return d;
    }).finally(() => { _mkInflight = null; });
  }
  // Shranjena karta se postreže takoj, tudi potekla ali nepopolna, osvežitev teče v ozadju. Blokira samo obisk
  // brez shranjene karte (do 28. 12. 2026 tudi nepopolna: ob izpadu vira je vsak obiskovalec čakal več minut).
  if (cached && ctx && ctx.waitUntil) {
    ctx.waitUntil(_mkInflight.catch(() => {}));
    return Object.assign({}, cached, { refreshing: true });
  }
  try { return await _mkInflight; }
  catch (e) { if (cached) return Object.assign({}, cached, { stale: true }); throw e; }
}

// ── Snežna karta (/sneg-karta.json) ────────────────────────────────────────
// Mreža 0,1° nad Slovenijo (ista geometrija kot MK_*), ICON-D2 (Open-Meteo), urno do +48 h:
// sneženje (cm v uri), meja sneženja (m) in višina modelske celice. Brskalnik sešteva obdobja
// sam, zato je tu samo urni izhod. Isti vzorec kot _modeliKarta: sestavi ga worker enkrat na
// SK_TTL_MS in ga drži v KV, endpoint pa ob klicu ne dela zapisa.
// Meja sneženja = ničta izoterma − SK_SNOW_LINE_OFFSET_M (namerna podvojitev
// SNOW_LEVEL_OFFSET_M iz tools/winter_engine.py; preverja test_parity).
const SK_HOURS = 48;
const SK_TTL_MS = MK_TTL_MS;
const SK_KEY = "sneg_karta_v1";
const SK_SNOW_LINE_OFFSET_M = 250;
let _skInflight = null;

async function _skBuild() {
  const t0 = _mkT0(Date.now());
  const pts = _mkPoints();
  const sn = Array.from({ length: SK_HOURS }, () => new Array(pts.length).fill(null));
  const ln = Array.from({ length: SK_HOURS }, () => new Array(pts.length).fill(null));
  const z = new Array(pts.length).fill(null);
  const chunks = _mkChunks(pts.map((p, i) => [p, i]), 140);
  for (const ch of chunks) {
    const u = "https://api.open-meteo.com/v1/forecast?latitude=" + ch.map(c => c[0][0]).join(",")
      + "&longitude=" + ch.map(c => c[0][1]).join(",")
      + "&hourly=snowfall,freezing_level_height&models=icon_d2&forecast_days=3&timezone=UTC";
    const r = await fetch(u, { headers: { "User-Agent": "meteorec-sneg-karta" } });
    if (!r.ok) throw new Error("open-meteo " + r.status);
    let j = await r.json(); if (!Array.isArray(j)) j = [j];
    j.forEach((loc, n) => {
      const idx = ch[n][1], H = loc.hourly;
      const ts = new Map(); H.time.forEach((x, i) => ts.set(Date.parse(x + ":00Z"), i));
      z[idx] = _mkR(loc.elevation, 0);
      for (let k = 0; k < SK_HOURS; k++) {
        const i = ts.get(t0 + (k + 1) * 3600000);
        if (i == null) continue;
        const s = H.snowfall[i], f = H.freezing_level_height[i];
        sn[k][idx] = s == null ? null : Math.round(s * 10);                       // 0,1 cm
        ln[k][idx] = f == null ? null : Math.round((f - SK_SNOW_LINE_OFFSET_M) / 10); // 10 m
      }
    });
  }
  if (!sn.some(a => a.some(v => v != null))) throw new Error("ICON-D2 ni vrnil podatkov");
  return { generated: Date.now(), t0, hours: SK_HOURS, lat0: MK_LAT0, lon0: MK_LON0, d: MK_D, nx: MK_NX, ny: MK_NY,
           model: "ICON-D2", units: { sn: 0.1, ln: 10 }, z, sn, ln };
}

async function _snegKarta(env, ctx) {
  let cached = null;
  try { cached = await env.COUNTER_KV.get(SK_KEY, "json"); } catch (_) {}
  if (cached && Date.now() - cached.generated < SK_TTL_MS) return cached;
  if (cached && !(await _mkClaim(env, SK_KEY))) return Object.assign({}, cached, { refreshing: true });
  if (!_skInflight) {
    _skInflight = _skBuild().then(async d => {
      try { await env.COUNTER_KV.put(SK_KEY, JSON.stringify(d), { expirationTtl: 6 * 3600 }); } catch (_) {}
      return d;
    }).finally(() => { _skInflight = null; });
  }
  if (cached && ctx && ctx.waitUntil) {
    ctx.waitUntil(_skInflight.catch(() => {}));
    return Object.assign({}, cached, { refreshing: true });
  }
  try { return await _skInflight; }
  catch (e) { if (cached) return Object.assign({}, cached, { stale: true }); throw e; }
}

// ── Dodatne spremenljivke modelskih kart (/modeli-karta2.json) ──────────────
// Ista mreža in isti koraki kot _modeliKarta (MK_*), zato ju zavihek »Modelske karte« zloži eno
// na drugo: veter 10 m (km/h + smer, od kod piha), oblačnost (%), tlak na morski gladini (hPa),
// CAPE (J/kg, največ v 3-urnem koraku, ker nevihtni potencial ne sme izpasti med urami) in ničta
// izoterma (m). Vse ostalo je trenutna vrednost ob koncu koraka. Model, ki spremenljivke nima
// (C-LAEF nima ničte izoterme, IFS je nima), vrne null v
// polju — odjemalec ga za to spremenljivko izklopi in ne izmišlja vrednosti.
// Ločen KV ključ, isti rok kot osnovna karta.
const MK2_TTL_MS = MK_TTL_MS;
const MK2_KEY = "modeli_karta2_v2";
const MK2_VARS = ["w", "d", "c", "m", "e", "z"];
let _mk2Inflight = null;

// H: po urah {w, d, c, m, e, z} na oznakah ts (ms, UTC); korak k = (t0+3(k-1), t0+3k].
function _mk2Reduce(ts, H, t0) {
  const idx = new Map(); ts.forEach((x, i) => idx.set(x, i));
  const out = [];
  for (let k = 1; k <= MK_STEPS; k++) {
    const end = t0 + k * MK_STEP_H * 3600000;
    const ie = idx.get(end);
    const at = (a) => (ie == null || !a ? null : a[ie]);
    let emax = null;
    for (let h = 0; h < MK_STEP_H; h++) {
      const i = idx.get(end - h * 3600000);
      const v = i == null || !H.e ? null : H.e[i];
      if (v != null && (emax == null || v > emax)) emax = v;
    }
    out.push({ w: at(H.w), d: at(H.d), c: at(H.c), m: at(H.m), e: emax, z: at(H.z) });
  }
  return out;
}

async function _mk2OpenMeteo(t0, pts) {
  const models = ["icon_d2", "icon_eu", "ecmwf_ifs025"];
  const res = {}; models.forEach(m => { res[m] = new Array(pts.length).fill(null); });
  for (const ch of _mkChunks(pts.map((p, i) => [p, i]), 140)) {
    const u = "https://api.open-meteo.com/v1/forecast?latitude=" + ch.map(c => c[0][0]).join(",")
      + "&longitude=" + ch.map(c => c[0][1]).join(",")
      + "&hourly=wind_speed_10m,wind_direction_10m,cloud_cover,pressure_msl,cape,freezing_level_height"
      + "&models=" + models.join(",") + "&forecast_days=3&timezone=UTC";
    const r = await _mkFetchOM(u);
    let j = await r.json(); if (!Array.isArray(j)) j = [j];
    j.forEach((loc, n) => {
      const L = loc.hourly, ts = L.time.map(x => Date.parse(x + ":00Z"));
      models.forEach(m => {
        res[m][ch[n][1]] = _mk2Reduce(ts, {
          w: L["wind_speed_10m_" + m], d: L["wind_direction_10m_" + m], c: L["cloud_cover_" + m],
          m: L["pressure_msl_" + m], e: L["cape_" + m], z: L["freezing_level_height_" + m],
        }, t0);
      });
    });
  }
  return res;
}

// Ničte izoterme C-LAEF nima (`snowlmt` je meja sneženja, druga količina): `z` ostane null.
function _mk2Claef(t0, pts) { return _claefFetch(pts, "10u,10v,tcc,cape,msl", t0, _claefP2, _mk2Reduce); }

async function _mk2Build(prev) {
  const keep = _mkKeep(prev, MK2_TTL_MS);
  const t0 = keep ? keep.t0 : _mkT0(Date.now());
  const pts = _mkPoints();
  const out = { generated: keep ? keep.generated : Date.now(), tried: Date.now(), t0, steps: MK_STEPS, stepH: MK_STEP_H, lat0: MK_LAT0, lon0: MK_LON0, d: MK_D, nx: MK_NX, ny: MK_NY, models: {} };
  const labels = { icon_d2: "ICON-D2", icon_eu: "ICON-EU", ecmwf_ifs025: "ECMWF IFS", claef: "C-LAEF 1 km" };
  if (keep) Object.assign(out.models, keep.models);
  const [om, ar] = await Promise.allSettled([keep ? {} : _mk2OpenMeteo(t0, pts), _mk2Claef(t0, pts)]);
  function pack(label, cells, run) {
    const m = { label, run: run || null };
    MK2_VARS.forEach(v => {
      m[v] = [];
      for (let k = 0; k < MK_STEPS; k++) {
        m[v].push(cells.map(c => c && c[k] ? _mkR(c[k][v], v === "m" ? 1 : 0) : null));
      }
    });
    return m;
  }
  if (om.status === "fulfilled") Object.keys(om.value).forEach(k => { const m = pack(labels[k], om.value[k]); if (_mkHasData(m, MK2_VARS)) out.models[k] = m; });
  if (ar.status === "fulfilled") { const m = pack(labels.claef, ar.value.cells, ar.value.run); if (_mkHasData(m, MK2_VARS)) out.models.claef = m; }
  out.failed = [om.status === "rejected" ? "open-meteo" : null, ar.status === "rejected" ? "geosphere" : null].filter(Boolean);
  out.errors = [om.reason, ar.reason].filter(Boolean).map(e => String(e.message || e));
  if (!Object.keys(out.models).length) throw new Error("noben model ni dosegljiv: " + (om.reason || "") + " " + (ar.reason || ""));
  return out;
}

function _mk2Refresh(env, prev) {
  if (!_mk2Inflight) {
    _mk2Inflight = (async () => {
      const d = await _mk2Build(prev);   // koraki sovpadajo s karto padavin/temperature/sunkov: obe začneta na mreži _mkT0()
      try { await env.COUNTER_KV.put(MK2_KEY, JSON.stringify(d), { expirationTtl: 6 * 3600 }); } catch (_) {}
      return d;
    })().finally(() => { _mk2Inflight = null; });
  }
  return _mk2Inflight;
}

async function _modeliKarta2(env, ctx) {
  let cached = null;
  try { cached = await env.COUNTER_KV.get(MK2_KEY, "json"); } catch (_) {}
  if (_mkFresh(cached, MK2_TTL_MS)) return cached;
  if (cached && !(await _mkClaim(env, MK2_KEY))) return Object.assign({}, cached, { refreshing: true });
  // Izdelava traja 15–60 s (560 točk, ob 429 s čakanjem): shranjeno karto postrežemo takoj
  // in osvežimo v ozadju; blokira samo obisk brez shranjene karte.
  if (cached && ctx && ctx.waitUntil) {
    ctx.waitUntil(_mk2Refresh(env, cached).catch(() => {}));
    return Object.assign({}, cached, { refreshing: true });
  }
  try { return await _mk2Refresh(env, cached); }
  catch (e) { if (cached) return Object.assign({}, cached, { stale: true }); throw e; }
}

// Pritoki Savinje, ki jih ARSO utegne meriti (normalizirano, brez šumnikov). Namerna podvojitev
// s TRIB_RIVERS v tools/generate_vodostaj_page.py (preverja test_parity.vodostaj_pritoki).
const ARSO_PRITOKI = ["dreta", "lucnica", "bolska", "paka", "loznica", "hudinja", "voglajna", "mozirnica", "ljubnica", "rinka"];

export default {
  async scheduled(event, env, ctx) {
    if (event.cron === "30 6-7 * * *") {
      // Padavinska karta potrebuje jutranjo 24-urno vsoto ARSO, ki obstaja šele po meritvi
      // ob 06:00 UTC — zato jo sproži ta cron takoj za posnetkom, ne skupni dispatch ob 4:10–5:40
      // UTC (vsi štirje teki 2. 10. 2026 so padli z »ni nobene postaje z rr24h_val«).
      ctx.waitUntil((async () => {
        await _cronBeat(env, "rr24h_snapshot", () => _cronSnapshotArsoRr24h(env));
        let snap = null;
        try { snap = await env.COUNTER_KV?.get("arso_rr24h:" + _ljDatum()); } catch (_) {}
        if (snap) await _cronBeat(env, "dispatch_precip", () => _cronDispatchGithubWorkflow(env, "precip-map.yml", { force: "false" }));
      })());
      return;
    }
    if (event.cron === "10,40 4-5 * * *") {
      ctx.waitUntil(_cronBeat(env, "dispatch", () => _cronDispatchScheduledWorkflows(env)));
      return;
    }
    if (event.cron === "18 * * * *") {
      // Osvežitev naslovnice (29. 12. 2026): prerender-current.yml ima urni GitHubov cron, ki dejansko teče na 4–8 ur.
      // Meritev v HTML je bila zato stara, prostor za pasico opozoril (data-pasica, velja 150 min) pa je potekel
      // in stran se je med nalaganjem premaknila (CLS 0,05–0,07). Workflow nima vrat in ničesar ne objavlja drugam.
      ctx.waitUntil(_cronBeat(env, "dispatch_prerender", () => _cronDispatchGithubWorkflow(env, "prerender-current.yml")));
      // Časovni zdrs kamere za včeraj: GitHubov cron (02:20 UTC) je tekel šele ob 8:40–9:50 UTC, ko je kamera že dolgo vidna.
      // Dvakrat (2. in 3. ura UTC), ker že sestavljen dan drugi tek preskoči: drugi je ponovni poskus.
      if ([2, 3].includes(new Date(event.scheduledTime).getUTCHours())) {
        ctx.waitUntil(_cronBeat(env, "dispatch_zdrs", () => _cronDispatchGithubWorkflow(env, "cam-timelapse.yml")));
      }
      // Koš galerije Ježkovega kviza: izbrisane risbe po 30 dneh dokončno izginejo.
      if (new Date(event.scheduledTime).getUTCHours() === 1) ctx.waitUntil(_jkPocistiKos(env).catch(() => 0));
      return;
    }
    if (event.cron === "2-59/5 * * * *") {
      ctx.waitUntil(_cronBeat(env, "icon_cells", () => _cronRenderIconAndCells(env)));
      return;
    }
    if (event.cron === "1-59/5 * * * *") {            // lasten urnik: do 8 MB prenosa in razširjanja na tik
      ctx.waitUntil(_cronBeat(env, "radar_vrh", () => _cronRadarVrh(env)));
      return;
    }
    if (event.cron === "5 2 * * *") {
      ctx.waitUntil(_cronBeat(env, "score_napovej", () => _cronScoreNapovej(env)));
      return;
    }
    ctx.waitUntil(_cronBeat(env, "thresholds", () => _cronCheckThresholds(env)));
    // Radarski nowcast nadomesti modelski; na model pademo le, če radar odpove,
    // sicer bi za isti dogodek poslali dve obvestili.
    ctx.waitUntil(_cronBeat(env, "nowcast", async () => {
      const ok = await _cronCheckRadarNowcast(env).catch(() => false);
      if (!ok) await _cronCheckPrecipNowcast(env);
    }));
    ctx.waitUntil(_cronBeat(env, "rain_start_stop", () => _cronCheckRainStartStop(env)));
    ctx.waitUntil(_cronBeat(env, "fc_thresholds", () => _cronCheckForecastThresholds(env)));   // sam se omeji na enkrat na uro
    ctx.waitUntil(_cronBeat(env, "aurora", () => _cronCheckAurora(env)));
    ctx.waitUntil(_cronBeat(env, "crnivec", () => _cronCheckCrnivec(env)));
    ctx.waitUntil(_cronBeat(env, "migrena", () => _cronCheckMigrena(env)));
    ctx.waitUntil(_cronBeat(env, "nebo", () => _cronCheckNebo(env)));          // sam se omeji na večer in enkrat na uro
    ctx.waitUntil(_cronBeat(env, "elektrika", () => _cronElektrika(env)));     // vir kliče samo, ko manjkajo cene
    ctx.waitUntil(_cronBeat(env, "snegofili", () => _cronCheckSnegofili(env)));   // sam se omeji na dan in enkrat na uro
    ctx.waitUntil(_cronBeat(env, "varpolje_solar", () => _cronVarpoljeSolar(env)));
    ctx.waitUntil(_cronBeat(env, "napoved_om", () => _cronNapovedOm(env)));    // sam se omeji na ~15 min
    ctx.waitUntil(_cronBeat(env, "ocene", () => _cronCheckOcene(env)));        // sam se omeji na enkrat na uro   // sam se omeji na enkrat na uro
    // Prebujanje LightningLoggerja gre PRED kompozit radarja: je najcenejše od
    // teh opravil (en klic v Durable Object) in edino, katerega izpad pomeni
    // izgubljen zapis, ki ga ni mogoče dobiti za nazaj — okvir radarja doriše
    // naslednji tik, strela, ki je nihče ni poslušal, pa je ni več. Vsa
    // opravila se sicer zaženejo sočasno; vrstni red odloča le, kdo prvi pride
    // do svoje prve zahteve, ko je proračun invokacije tesen.
    ctx.waitUntil(_cronBeat(env, "lightning", () => _cronKeepLightningAlive(env)));
    ctx.waitUntil(_cronBeat(env, "radar_composite", () => _cronRenderRadarComposite(env)));
  },
  async fetch(request, env, ctx) {
    if (request.method === "OPTIONS") {
      // Max-Age: brskalnik sicer preflight ponovi pred vsakim POST-om (privzeto samo 5 s), vsak preflight pa je
      // ločena, plačljiva invokacija workerja. Chrome omeji vrednost na 2 uri, Firefox na 24 ur.
      return new Response(null, { status: 204, headers: { ...CORS_ALLOWED, "Access-Control-Max-Age": "7200" } });
    }

    // ── /tv-api/* na meteorec.si (route v wrangler.toml) ────────────────────
    // Stran /tv/ (televizor) bere podatke prek lastne domene: TV ali omrežje, ki blokira
    // workers.dev (filter DNS, star nabor korenskih certifikatov), do tam ne pride, do meteorec.si pa
    // že. Prepis poti je samo za bran javnih podatkov: seznam končnih točk je izrecen, vse ostalo 404.
    // Prejšnja pot (workers.dev) deluje naprej nespremenjena.
    if (new URL(request.url).pathname.startsWith("/tv-api/")) {
      const u2 = new URL(request.url);
      const inner = u2.pathname.slice("/tv-api".length);
      if ((request.method !== "GET" && request.method !== "HEAD") || !TV_API_PATHS.includes(inner)) {
        return new Response("Not found", { status: 404, headers: { "Cache-Control": "no-store" } });
      }
      u2.pathname = inner;
      request = new Request(u2.toString(), request);
    }

    const url  = new URL(request.url);
    // Vse na api.meteorec.si/crnivec/… prestreže preusmeritev v coni meteorec.si (301 na crnivec.si),
    // še preden zahteva pride do workerja. Zato odjemalci kličejo /crnivec-api/…, tu pa postane /crnivec/….
    const path = url.pathname.replace(/^\/crnivec-api\//, "/crnivec/");

    // ── /vreme/YYYY/MM/ — edge-rendered current month archive page ─────────
    // Only intercepts when Worker is deployed as a route on meteorec.si.
    // Pass-through (fetch(request)) lets GitHub Pages serve historical months.
    const vremeMonthMatch = path.match(/^\/vreme\/(\d{4})\/(\d{2})\/?$/);
    if (vremeMonthMatch) {
      const [, yr, mo] = vremeMonthMatch;
      const now = new Date();
      const isCurrentMonth = (parseInt(yr) === now.getUTCFullYear() &&
                              parseInt(mo) === now.getUTCMonth() + 1);
      if (!isCurrentMonth) {
        return fetch(request);
      }
      try {
        const histResp = await fetch("https://meteorec.si/history.json",
          { cf: { cacheTtl: 3600, cacheEverything: true } });
        if (!histResp.ok) return fetch(request);
        const hist = await histResp.json();
        const prefix = `${yr}-${mo}`;
        const days = Object.entries(hist)
          .filter(([d]) => d.startsWith(prefix))
          .sort(([a], [b]) => a < b ? -1 : 1);
        if (!days.length) return fetch(request);
        const html = renderCurrentMonthPage(yr, mo, days);
        return new Response(html, {
          headers: {
            "Content-Type": "text/html; charset=utf-8",
            "Cache-Control": "s-maxage=3600, stale-while-revalidate=86400",
            "X-Rendered-By": "worker",
          },
        });
      } catch (_) {
        return fetch(request);
      }
    }

    // /detektiv/vreme — zadnjih 7 dni z IREICA1 za igro Gobarski detektiv. Bere history.json (rob
    // ga predpomni 1 h), ne Ecowitta, zato ne more vrniti notranjih meritev. Brez podatka vrne
    // {ok:false}: igra kartice ne pokaže, nikoli ne izmisli vrednosti.
    if (path === "/detektiv/vreme") {
      const h = { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=1800" };
      try {
        const r = await fetch("https://meteorec.si/history.json", { cf: { cacheTtl: 3600, cacheEverything: true } });
        if (!r.ok) return new Response(JSON.stringify({ ok: false }), { headers: h });
        const danes = new Date().toISOString().slice(0, 10);
        const days = _detektivVreme(await r.json(), danes);
        return new Response(JSON.stringify(days ? { ok: true, station: "IREICA1", days } : { ok: false }), { headers: h });
      } catch (_) {
        return new Response(JSON.stringify({ ok: false }), { headers: h });
      }
    }

    // /debug-headers — returns all incoming request headers as JSON (no auth required)
    if (path === "/debug-headers") {
      const headers = {};
      for (const [k, v] of request.headers.entries()) headers[k] = v;
      return new Response(JSON.stringify({ headers, origin: request.headers.get("Origin"), referer: request.headers.get("Referer"), allowed: isAllowedOrigin(request) }, null, 2), {
        headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" }
      });
    }

    // /ai-debug is openable directly in a browser for troubleshooting.
    // /daily-post/* is opened from e-mail clients (Gmail pošlje tuj Referer)
    // in zavarovan s skrivnostjo oz. HMAC podpisom, ne z Origin kontrolo.
    if (!isAllowedOrigin(request) && path !== "/ai-debug" && !path.startsWith("/daily-post/")) {
      return new Response(
        JSON.stringify({ error: "Nepooblaščen dostop", code: 403 }),
        { status: 403, headers: { ...CORS_DENY, "Content-Type": "application/json" } }
      );
    }

    try {
      if (path.startsWith("/jk-risbe/")) return await _jkRisbe(request, env, url);

      // ── /napoved-om ────────────────────────────────────────
      // Rezerva za klic Open-Meteo iz brskalnika (app.js fetchComingUp): ob 429 zaradi omejitve po IP
      // ostanejo graf na heroju, 7 dni in obeti prazni. URL je STALEN (OM_NAPOVED_URL, brez parametrov obiskovalca),
      // rob živ odgovor drži 10 min; odgovor z napako se ne predpomni.
      if (path === "/napoved-om") {
        const send = (j, src, ageMin) => new Response(JSON.stringify(j), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=300",
                     "X-Napoved-Vir": src, "X-Napoved-Starost-Min": String(ageMin) }
        });
        // Najprej kopija, ki jo osvežuje cron (_cronNapovedOm), šele nato živ klic: ta je odvisen od vozlišča,
        // prek katerega pride obiskovalec (28. 12. 2026: iz ZDA 502, cron je isti čas delal).
        const kopija = await _omKopija(env);
        const age = kopija ? Date.now() - kopija.ts : Infinity;
        if (age < OM_KOPIJA_SVEZA_MS) return send(kopija.data, "kopija", Math.round(age / 60000));
        try {
          return send(await _omNapoved({ cf: { cacheEverything: true, cacheTtlByStatus: { "200-299": 600, "400-599": 0 } } }), "zivo", 0);
        } catch (e) {
          if (age < OM_KOPIJA_MAX_MS) return send(kopija.data, "stara-kopija", Math.round(age / 60000));
          return new Response(JSON.stringify({ error: true, reason: "open_meteo_unreachable", detail: String((e && e.message) || e).slice(0, 160) }), {
            status: 502, headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" }
          });
        }
      }

      // ── /elektrika ─────────────────────────────────────────
      // Cena za dan vnaprej (SI): samo shranjena kopija, vir kliče cron (_cronElektrika).
      if (path === "/elektrika") {
        const k = await _elBeri(env, EL_KEY, {}), ok = k.ok === true && Array.isArray(k.tocke) && k.tocke.length > 0;
        return new Response(JSON.stringify(ok ? { ok, ts: k.ts, enota: "EUR/MWh", vir: k.vir || "Energy-Charts", licenca: k.licenca, tocke: k.tocke } : { ok: false }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": ok ? "max-age=300" : "no-store" }
        });
      }

      // ── /arso-toca ─────────────────────────────────────────
      // Trenutna verjetnost toče po pokrajinah (ARSO radar). Pokrajine vzporedno, rob predpomni
      // 5 min (ARSO osvežuje na ~10 min), tako da ARSO dobi največ en krog klicev na 5 min.
      // Pokrajina brez odgovora ima level:null — NIKOLI ne izpisujemo »ni toče«, če vira nismo prebrali.
      if (path === "/arso-toca") {
        const rows = await Promise.all(TOCA_REGIJE.map(async ([name, id]) => {
          try {
            const r = await fetch(`https://meteo.arso.gov.si/uploads/probase/www/warning/text/sl/warning_hp_${id}_latest.rss`, {
              headers: { "User-Agent": "Mozilla/5.0", "Referer": "https://meteo.arso.gov.si/" },
              cf: { cacheTtl: 300, cacheEverything: true },
            });
            if (!r.ok) throw new Error("HTTP " + r.status);
            const p = _parseArsoToca(await r.text());
            if (!p) throw new Error("neznana oblika");
            return { id, name, level: p.level, text: p.text, issued: p.issued, ok: true };
          } catch (e) {
            return { id, name, level: null, text: "ni podatkov", issued: null, ok: false };
          }
        }));
        return new Response(JSON.stringify({ regions: rows, source: "ARSO", updatedAt: new Date().toISOString() }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=300" }
        });
      }

      // ── /arso-warning ─────────────────────────────────────
      // ARSO uradna vremensko opozorila — ATOM feed (strukturiran, zanesljiv)
      // Regija za Rečico ob Savinji: SLOVENIA_NORTH-EAST
      if (path === "/arso-warning") {
        // Primary: vreme.arso.gov.si JSON API — same host as text forecast, reliable from CF Workers
        try {
          const { alerts, issued } = await fetchArsoWarnings();
          return new Response(JSON.stringify({ alerts, issued, source: "arso-api" }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=300" }
          });
        } catch (e) {
          // Fallback: ARSO ATOM feed (may be blocked on some CF edge nodes)
          const region = url.searchParams.get("region") || "SLOVENIA_NORTH-EAST";
          const atomUrl = `https://meteo.arso.gov.si/uploads/probase/www/warning/text/sl/warning_${region}_latest.atom`;
          try {
            const r = await fetch(atomUrl, {
              headers: {
                "User-Agent": "Mozilla/5.0",
                "Referer": "https://meteo.arso.gov.si/",
                "Accept": "application/atom+xml,application/xml,text/xml,*/*",
              }
            });
            if (!r.ok) throw new Error("ATOM HTTP " + r.status);
            const text = await r.text();
            const alerts = [];
            // Čas izdaje opozorila (15. člen ZDMHS) -- prvi <updated> pred
            // prvim <entry> je datum vira, ne posameznega opozorila.
            const feedHead = text.split(/<entry[\s>]/i)[0];
            const issued = (feedHead.match(/<updated[^>]*>([\s\S]*?)<\/updated>/i)?.[1] || '').trim() || null;
            const entryRx = /<entry[\s>]([\s\S]*?)<\/entry>/gi;
            let m;
            while ((m = entryRx.exec(text)) !== null) {
              const entry = m[1];
              const title   = (entry.match(/<title[^>]*>([\s\S]*?)<\/title>/i)  ?.[1] || '').replace(/<[^>]+>/g,' ').replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>').trim();
              const summary = (entry.match(/<summary[^>]*>([\s\S]*?)<\/summary>/i)?.[1] || '').replace(/<[^>]+>/g,' ').replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>').trim();
              const content = title + ' ' + summary;
              let level = null;
              const capSev = (entry.match(/<cap:severity[^>]*>([\s\S]*?)<\/cap:severity>/i)?.[1] || '').trim().toLowerCase();
              if      (capSev === 'extreme')                        level = 'red';
              else if (capSev === 'severe')                         level = 'orange';
              else if (capSev === 'moderate' || capSev === 'minor') level = 'yellow';
              if (!level) {
                if      (/(rdeče?\s*opozorilo|red\s*warning)/i.test(content))    level = 'red';
                else if (/(oranžno?\s*opozorilo|orange\s*warning)/i.test(content)) level = 'orange';
                else if (/(rumeno?\s*opozorilo|yellow\s*warning)/i.test(content))  level = 'yellow';
              }
              if (level) alerts.push({ level, text: (summary || title).slice(0, 600) });
            }
            return new Response(JSON.stringify({ alerts, issued, source: "arso-atom" }), {
              headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=300" }
            });
          } catch (e2) {
            return new Response(JSON.stringify({ alerts: [], error: e.message + " / " + e2.message }), {
              headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
            });
          }
        }
      }

      // ── /google-weather-alerts ───────────────────────────
      // Google Maps Weather API — publicAlerts za koordinate postaje
      // Zahteva: GET /google-weather-alerts
      // Vrne: JSON z alerts[] po Google Weather API formatu
      if (path === "/google-weather-alerts") {
        if (!GOOGLE_WEATHER_KEY || GOOGLE_WEATHER_KEY.startsWith("REPLACE")) {
          // 200, ne 503: manjkajoč ključ je stanje nastavitve, ne izpad. Odjemalec že bere `error: "no_key"`
          // v telesu, 503 pa je ob vsakem nalaganju strani pustil napako v konzoli (Lighthouse: Best Practices)
          // in za nič porabil zahtevo na worker. Kratek predpomnilnik, da brskalnik ne sprašuje znova.
          return new Response(JSON.stringify({ error: "no_key", alerts: [] }),
            { status: 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=3600" } });
        }
        const gwUrl = `https://weather.googleapis.com/v1/publicAlerts:lookup?key=${GOOGLE_WEATHER_KEY}&location.latitude=46.325779&location.longitude=14.921137`;
        const gwRes = await fetch(gwUrl, { headers: { "Accept": "application/json" } });
        if (!gwRes.ok) {
          return new Response(JSON.stringify({ error: "Google Weather HTTP " + gwRes.status, alerts: [] }),
            { status: gwRes.status, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        const gwData = await gwRes.json();
        return new Response(JSON.stringify(gwData), {
          headers: {
            ...CORS_ALLOWED,
            "Content-Type": "application/json",
            "Cache-Control": "public, max-age=600",
          }
        });
      }

      // ── /meteoalarm ───────────────────────────────────────
      // MeteoAlarm legacy Atom feed (aktiven), fallback na ARSO ATOM
      if (path === "/meteoalarm") {
        const sources = [
          "https://feeds.meteoalarm.org/feeds/meteoalarm-legacy-atom-slovenia",
          "https://meteo.arso.gov.si/uploads/probase/www/warning/text/sl/warning_SLOVENIA_NORTH-EAST_latest.atom",
        ];
        for (const src of sources) {
          try {
            const ctrl = new AbortController();
            const tid  = setTimeout(() => ctrl.abort(), 5000);
            const r = await fetch(src, {
              headers: { "Accept": "application/atom+xml,application/xml,text/xml", "User-Agent": "Mozilla/5.0" },
              signal: ctrl.signal,
            });
            clearTimeout(tid);
            if (!r.ok) continue;
            const text = await r.text();
            if (!text.includes("<entry>") && !text.includes("<item>")) continue;
            return new Response(text, {
              headers: {
                ...CORS_ALLOWED,
                "Content-Type": "application/xml; charset=utf-8",
                "Cache-Control": "public, max-age=600",
              }
            });
          } catch (_) { continue; }
        }
        // Vsi viri so nedostopni — vrni prazen atom
        return new Response(
          '<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><title>MeteoAlarm SI</title></feed>',
          { headers: { ...CORS_ALLOWED, "Content-Type": "application/xml; charset=utf-8" } }
        );
      }

      // ── /counter ──────────────────────────────────────────
      // Persistentni counter zahteva KV binding. Brez KV vrne in-memory vrednost.
      if (path === "/counter") {
        let count = _memCount;
        if (env?.COUNTER_KV) {
          // S KV bindingom: shrani persistentno
          const stored = await env.COUNTER_KV.get("visits");
          count = (parseInt(stored || "0") || _memCount) + 1;
          await env.COUNTER_KV.put("visits", String(count));
        } else {
          _memCount++;
          count = _memCount;
        }
        return new Response(
          JSON.stringify({ count }),
          { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" } }
        );
      }

      // ── /online — UKINJEN 9. 9. 2026 ──────────────────────
      // Widget "koliko je trenutno online" je odstranjen, ker je bil daleč
      // največji porabnik dnevne kvote (utrip vsakih 25 s na zavihek, poleg
      // tega KV put + KV list ob VSAKEM klicu — KV ima na brezplačnem planu
      // 1000 zapisov in 1000 list operacij na dan). Glej CLAUDE.md, razdelek
      // "Dnevne meje Cloudflare". Odgovor obdržimo samo zato, da stari
      // predpomnjeni odjemalci ne dobijo napake; nič ne zapiše in nič ne bere.
      if (path === "/online") {
        return new Response(JSON.stringify({ stevilo: null }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=86400" },
        });
      }

      // ── /like ─────────────────────────────────────────────
      // Všečki na blog posta. Ključ v KV: "like:<slug>".
      // GET  /like?slug=xxx            → { slug, count }
      // GET  /like?slugs=a,b,c         → { likes: { a:N, b:N, … } }  (bulk, za seznam bloga)
      // POST /like?slug=xxx&delta=1|-1 → poveča/zmanjša in vrne { slug, count }
      // Persistenca zahteva KV binding COUNTER_KV; brez njega vrne in-memory vrednost.
      if (path === "/like") {
        if (request.method === "GET" && url.searchParams.get("slugs") !== null) {
          const wanted = url.searchParams.get("slugs").split(",").map(s => s.trim().toLowerCase())
            .filter(s => /^[a-z0-9-]{1,120}$/.test(s)).slice(0, 60);
          const likes = {};
          if (env?.COUNTER_KV) {
            await Promise.all(wanted.map(async s => {
              likes[s] = parseInt((await env.COUNTER_KV.get("like:" + s)) || "0") || 0;
            }));
          } else {
            wanted.forEach(s => { likes[s] = _memLikes["like:" + s] || 0; });
          }
          return new Response(JSON.stringify({ likes }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "s-maxage=300" }
          });
        }
        const slug = (url.searchParams.get("slug") || "").toLowerCase();
        // dovolimo le varne sluge (mala črka, številka, vezaj) do 120 znakov
        if (!/^[a-z0-9-]{1,120}$/.test(slug)) {
          return new Response(
            JSON.stringify({ error: "neveljaven slug" }),
            { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
          );
        }
        const key = "like:" + slug;
        let count;
        if (env?.COUNTER_KV) {
          count = parseInt((await env.COUNTER_KV.get(key)) || "0") || 0;
          if (request.method === "POST") {
            const delta = url.searchParams.get("delta") === "-1" ? -1 : 1;
            count = Math.max(0, count + delta);
            await env.COUNTER_KV.put(key, String(count));
          }
        } else {
          _memLikes[key] = _memLikes[key] || 0;
          if (request.method === "POST") {
            const delta = url.searchParams.get("delta") === "-1" ? -1 : 1;
            _memLikes[key] = Math.max(0, _memLikes[key] + delta);
          }
          count = _memLikes[key];
        }
        return new Response(
          JSON.stringify({ slug, count }),
          { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" } }
        );
      }

      // ── /views ────────────────────────────────────────────
      // Ogledi blog člankov. Ključ v KV: "views:<slug>".
      // GET  /views?slug=xxx     → { slug, count }
      // GET  /views?slugs=a,b,c  → { views: { a:N, b:N, … } }  (bulk, za seznam bloga)
      // POST /views?slug=xxx     → poveča za 1 in vrne { slug, count }
      //
      // Ponavljajoče se štetje istega bralca prepreči odjemalec (blog/views.js
      // pošlje POST samo enkrat na 12 ur na napravo in slug, sicer bere z GET).
      // To hkrati drži število KV zapisov nizko — vsak POST je en zapis.
      // Persistenca zahteva KV binding COUNTER_KV; brez njega vrne in-memory vrednost.
      if (path === "/views") {
        if (request.method === "GET" && url.searchParams.get("slugs") !== null) {
          const wanted = url.searchParams.get("slugs").split(",").map(s => s.trim().toLowerCase())
            .filter(s => /^[a-z0-9-]{1,120}$/.test(s)).slice(0, 60);
          const views = {};
          if (env?.COUNTER_KV) {
            await Promise.all(wanted.map(async s => {
              views[s] = parseInt((await env.COUNTER_KV.get("views:" + s)) || "0") || 0;
            }));
          } else {
            wanted.forEach(s => { views[s] = _memViews["views:" + s] || 0; });
          }
          return new Response(JSON.stringify({ views }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "s-maxage=300" }
          });
        }
        const slug = (url.searchParams.get("slug") || "").toLowerCase();
        if (!/^[a-z0-9-]{1,120}$/.test(slug)) {
          return new Response(
            JSON.stringify({ error: "neveljaven slug" }),
            { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
          );
        }
        const key = "views:" + slug;
        const bump = request.method === "POST";
        let count;
        if (env?.COUNTER_KV) {
          count = parseInt((await env.COUNTER_KV.get(key)) || "0") || 0;
          if (bump) {
            count += 1;
            await env.COUNTER_KV.put(key, String(count));
          }
        } else {
          _memViews[key] = _memViews[key] || 0;
          if (bump) _memViews[key] += 1;
          count = _memViews[key];
        }
        return new Response(
          JSON.stringify({ slug, count }),
          {
            headers: {
              ...CORS_ALLOWED, "Content-Type": "application/json",
              // Branje sme biti kratko predpomnjeno na robu (števec ogledov ne
              // rabi biti na sekundo točen), odgovor na POST pa nikoli.
              "Cache-Control": bump ? "no-store" : "s-maxage=60"
            }
          }
        );
      }

      // ── /poll ─────────────────────────────────────────────
      // Dnevna mikroanketa skupnosti o počutju vremena.
      // Ključ v KV: "poll:YYYY-MM-DD". Vrednost: JSON { perfect, sticky, chilly, raw }.
      // GET  /poll               → { date, counts }
      // POST /poll?option=perfect|sticky|chilly|raw → { date, counts }
      // Persistenca zahteva KV binding COUNTER_KV; brez njega vrne in-memory vrednost.
      if (path === "/poll") {
        const POLL_OPTIONS = ["perfect", "sticky", "chilly", "raw"];
        const today = fmtDate(new Date());
        const key = "poll:" + today;
        let counts;
        if (env?.COUNTER_KV) {
          try { counts = JSON.parse(await env.COUNTER_KV.get(key)) || {}; } catch (_) { counts = {}; }
          if (request.method === "POST") {
            const option = url.searchParams.get("option") || "";
            if (!POLL_OPTIONS.includes(option)) {
              return new Response(
                JSON.stringify({ error: "neveljavna možnost" }),
                { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
              );
            }
            counts[option] = (counts[option] || 0) + 1;
            await env.COUNTER_KV.put(key, JSON.stringify(counts), { expirationTtl: 3 * 86400 });
          }
        } else {
          _memPoll[key] = _memPoll[key] || {};
          if (request.method === "POST") {
            const option = url.searchParams.get("option") || "";
            if (!POLL_OPTIONS.includes(option)) {
              return new Response(
                JSON.stringify({ error: "neveljavna možnost" }),
                { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
              );
            }
            _memPoll[key][option] = (_memPoll[key][option] || 0) + 1;
          }
          counts = _memPoll[key];
        }
        const full = {};
        POLL_OPTIONS.forEach(o => full[o] = counts[o] || 0);
        return new Response(
          JSON.stringify({ date: today, counts: full }),
          { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" } }
        );
      }

      // ── /crnivec/glas ────────────────────────────────────────
      // Dnevno glasovanje skupnosti na humorni strani /crnivec/ ("Kako je čez
      // Črnivec?"): "se ti zdi indeks danes pošten?". Namerno LOČENO od
      // izračunanega kazalca (data/winter-data.json prek
      // generate_crnivec_page.py) — ravno razkorak med izračunom in tem, kar
      // pravijo ljudje, JE bistvo strani (glej citate tam). Isti vzorec kot
      // /poll zgoraj: dnevni ključ (_ljDatum, ne fmtDate — Ljubljana, ne UTC),
      // brez prijave, brez omejitve enega glasu na obiskovalca (klient sam
      // prek localStorage prepreči ponavljanje, glej crnivec/index.html —
      // strežnik tega ne uveljavlja, to je vzdušje, ne meritev).
      // Ključ v KV: "crnivec_glas:YYYY-MM-DD". Vrednost: { gre, ne }. TTL
      // 400 dni (ne 3 kot prej) — tools/generate_crnivec_page.py ob vsakem
      // dnevnem teku prebere VČERAJŠNJI (zaključen) dan in ga arhivira v
      // data/crnivec-history.json (glej opombo tam); daljši TTL je varovalka,
      // če ta korak kdaj izpade, ne primarna hramba.
      // GET  /crnivec/glas?datum=YYYY-MM-DD  → { datum, counts } (datum
      //      neobvezen, samo za branje pretekle statistike — privzeto danes)
      // POST /crnivec/glas?option=gre|ne     → { datum, counts } (vedno
      //      danes, ?datum= se pri POST ignorira -- glasov ni mogoče datirati
      //      nazaj)
      if (path === "/crnivec/glas") {
        const CRN_GLAS_OPTIONS = ["gre", "ne"];
        const datumQ = url.searchParams.get("datum") || "";
        const datum = (request.method === "GET" && /^\d{4}-\d{2}-\d{2}$/.test(datumQ)) ? datumQ : _ljDatum();
        const key = "crnivec_glas:" + datum;
        let counts;
        if (env?.COUNTER_KV) {
          try { counts = JSON.parse(await env.COUNTER_KV.get(key)) || {}; } catch (_) { counts = {}; }
          if (request.method === "POST") {
            const option = url.searchParams.get("option") || "";
            if (!CRN_GLAS_OPTIONS.includes(option)) {
              return new Response(
                JSON.stringify({ error: "neveljavna možnost" }),
                { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
              );
            }
            counts[option] = (counts[option] || 0) + 1;
            await env.COUNTER_KV.put(key, JSON.stringify(counts), { expirationTtl: 400 * 86400 });
          }
        } else {
          _memCrnGlas[key] = _memCrnGlas[key] || {};
          if (request.method === "POST") {
            const option = url.searchParams.get("option") || "";
            if (!CRN_GLAS_OPTIONS.includes(option)) {
              return new Response(
                JSON.stringify({ error: "neveljavna možnost" }),
                { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
              );
            }
            _memCrnGlas[key][option] = (_memCrnGlas[key][option] || 0) + 1;
          }
          counts = _memCrnGlas[key];
        }
        const full = {};
        CRN_GLAS_OPTIONS.forEach(o => full[o] = counts[o] || 0);
        return new Response(
          JSON.stringify({ datum, counts: full }),
          { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" } }
        );
      }

      // ── Poročila s Črnivca (crowdsourced) + šaljive značke ───
      // Bogatejše od /crnivec/glas zgoraj (ki je samo dnevno da/ne
      // razpoloženje): tu obiskovalec pove, katero CONO je dejansko naletel
      // (isti štirje ID-ji kot ZONES v tools/crnivec_zones.py — namerna
      // podvojitev, worker Python kode ne more uvoziti, isto načelo kot
      // IGRA_KORIDORJI_KM zgoraj) + neobvezno opombo. Javno, brez prijave.
      // Isti R2/feedback vzorec kot /gobe/opazovanje (honeypot, dedup,
      // kapica na dolžino seznama).
      //
      // Značka je ŠTEVILO doslej oddanih poročil TEGA (anonimnega)
      // porocevalca — naključen ID v localStorage na strani, isti vzorec kot
      // igralecId() v igra/igra.js. Čisto za hec, ne resna lestvica: brisanje
      // localStorage šteje nazaj na nič, in to je v redu.
      //
      // Vzdevek (ime) je okras za javno lestvico, ne identiteta — isto
      // načelo kot pri /napovej/ in /igra/. crnivec_lestvica v KV je EN
      // JSON blob { [porocevalec]: {ime, stevilo} } (ne posamezni ključi na
      // porocevalca kot prej) — samo tako lahko /crnivec/lestvica prebere
      // top 10 v enem branju namesto s KV `list`, ki bi bil počasnejši in
      // dražji vzorec za nekaj deset/sto vnosov.
      //   GET  /crnivec/porocila?dni=3 → { porocila:[…], total, updatedAt }
      //   POST /crnivec/porocilo { zona, opomba?, porocevalec, ime?, website? }
      //        → { ok:true, stevilo, znacka:{naziv,opis} }
      //   GET  /crnivec/lestvica → { lestvica:[{ime,stevilo,znacka},…] }
      if (path === "/crnivec/porocila" || path === "/crnivec/porocilo" || path === "/crnivec/lestvica") {
        const r2 = env?.PHOTOS_R2;
        // Lokalna _json() — ni v skupnem obsegu na tem mestu v datoteki
        // (obstaja samo znotraj poznejših /premium/* in /gobe/* blokov).
        function _json(obj, status) {
          return new Response(JSON.stringify(obj), { status: status || 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        const POR_KEY = "feedback/crnivec-porocila.json";
        const POR_MAX_DNI = 30;
        const POR_STORE_CAP = 1000;
        const POR_LIST_CAP = 100;
        const LESTVICA_KEY = "crnivec_lestvica";
        const LESTVICA_CAP = 300; // koliko RAZLIČNIH porocevalcev obdržimo, glej _lestvicaWrite
        // Prve štiri so cone merilnika, zadnje štiri dodatne izbire poročevalca
        // (REPORT_EXTRA v generate_crnivec_page.py; test_parity jih primerja).
        const CRN_ZONE_IDS = ["sonce", "nekaj", "verige", "spolzko", "megla", "mokro", "sneg", "veter"];
        // Pragovi so namenoma rastoči in vedno bolj smešni — enkratno
        // poročilo že šteje (namig na to, da je večina ljudi raje vpraša,
        // kot da bi enkrat pogledala, glej opombo na vrhu
        // generate_crnivec_page.py).
        const CRN_BADGES = [
          { min: 1, naziv: "🔍 Prvi izvidnik", opis: "Enkrat si pogledal, namesto da bi vprašal." },
          { min: 3, naziv: "📡 Redni opazovalec", opis: "Skupina te še ne pozna, ampak ti nje že." },
          { min: 7, naziv: "🔭 Črnivski izvidnik", opis: "Ljudje bi lahko že vprašali tebe." },
          { min: 15, naziv: "🏔️ Legenda prelaza", opis: "Cesta te pozna po imenu. Verjetno." },
          { min: 30, naziv: "👑 Uradni Črnivec (neuradno)", opis: "Nihče te ni imenoval, a nihče te tudi ne izpodbija." },
        ];
        function _znackaZa(stevilo) {
          return CRN_BADGES.slice().reverse().find(b => stevilo >= b.min) || CRN_BADGES[0];
        }

        async function _porRead() {
          if (!r2) return [];
          try {
            const obj = await r2.get(POR_KEY);
            if (!obj) return [];
            return JSON.parse(await obj.text());
          } catch (_) { return []; }
        }

        if (path === "/crnivec/porocila" && request.method === "GET") {
          const dni = Math.min(POR_MAX_DNI, Math.max(1, parseInt(url.searchParams.get("dni")) || 3));
          const all = await _porRead();
          const now = Date.now();
          const fresh = all.filter(i => now - new Date(i.ts).getTime() < dni * 86400000);
          const pub = fresh.slice(0, POR_LIST_CAP).map(i => ({ id: i.id, ts: i.ts, zona: i.zona, opomba: i.opomba || null }));
          return _json({ porocila: pub, total: fresh.length, updatedAt: new Date().toISOString() });
        }

        if (path === "/crnivec/lestvica" && request.method === "GET") {
          const kv = env?.COUNTER_KV;
          let lestvica = {};
          if (kv) {
            try { lestvica = JSON.parse(await kv.get(LESTVICA_KEY)) || {}; } catch (_) { lestvica = {}; }
          }
          const top = Object.values(lestvica)
            .sort((a, b) => b.stevilo - a.stevilo)
            .slice(0, 10)
            .map(r => ({ ime: r.ime, stevilo: r.stevilo, znacka: _znackaZa(r.stevilo).naziv }));
          return _json({ lestvica: top });
        }

        if (path === "/crnivec/porocilo" && request.method === "POST") {
          if (!r2) return _json({ error: "Shramba ni dosegljiva" }, 503);
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          if (!body || typeof body !== "object") return _json({ error: "Napačni podatki" }, 400);
          if (body.website) return _json({ ok: true }); // honeypot — boti izpolnijo skrito polje

          const zona = CRN_ZONE_IDS.includes(body.zona) ? body.zona : null;
          const opomba = String(body.opomba || "").trim().slice(0, 140);
          const porocevalec = (body.porocevalec || "").trim();
          // Prazen niz šteje kot "brez vzdevka" -- pusti "Anonimni" spodaj,
          // ne prazno vrstico na lestvici.
          let ime = (body.ime || "").trim().slice(0, 24);
          if (!ime) ime = "Anonimni";
          if (!zona) return _json({ error: "Izberi, kakšno je bilo stanje" }, 400);
          if (!/^[a-zA-Z0-9_-]{8,40}$/.test(porocevalec)) return _json({ error: "Neveljaven odjemalec" }, 400);

          // Blag ščit pred skriptnim poplavljanjem — isto načelo kot
          // gobe_obs_rl (per-IP, ne per-porocevalec, ker slednjega ni težko
          // ponarediti).
          const kv = env?.COUNTER_KV;
          if (kv) {
            const ip = request.headers.get("CF-Connecting-IP") || "unknown";
            const rlKey = "crn_rep_rl:" + ip;
            const count = parseInt((await kv.get(rlKey)) || "0") || 0;
            if (count >= 20) return _json({ error: "Preveč poročil v kratkem času — poskusi kasneje" }, 429);
            await kv.put(rlKey, String(count + 1), { expirationTtl: 3600 });
          }

          const all = await _porRead();
          const now = Date.now();
          // Isti dvojni-klik ščit kot pri /gobe/opazovanje: enak porocevalec
          // v zadnji minuti.
          const dup = all.some(i => i.porocevalec === porocevalec && (now - new Date(i.ts).getTime()) < 60000);
          if (dup) return _json({ ok: true });

          const entry = { id: crypto.randomUUID().split("-")[0], ts: new Date().toISOString(),
            zona, opomba: opomba || undefined, porocevalec };
          all.unshift(entry);
          await r2.put(POR_KEY, JSON.stringify(all.slice(0, POR_STORE_CAP)), {
            httpMetadata: { contentType: "application/json" }
          });

          let stevilo = 1;
          if (kv) {
            let lestvica = {};
            try { lestvica = JSON.parse(await kv.get(LESTVICA_KEY)) || {}; } catch (_) { lestvica = {}; }
            stevilo = ((lestvica[porocevalec] || {}).stevilo || 0) + 1;
            lestvica[porocevalec] = { ime, stevilo };
            // Kapica na ŠTEVILO SLEDENIH porocevalcev, ne na velikost datoteke
            // neposredno -- brez tega bi blob čez leta neomejeno rasel. Vrže
            // tiste z najmanj poročili, ki so tako ali tako najmanj verjetni
            // za top 10 (glej GET zgoraj).
            const kljuci = Object.keys(lestvica);
            if (kljuci.length > LESTVICA_CAP) {
              kljuci.sort((a, b) => lestvica[a].stevilo - lestvica[b].stevilo);
              for (const k of kljuci.slice(0, kljuci.length - LESTVICA_CAP)) delete lestvica[k];
            }
            await kv.put(LESTVICA_KEY, JSON.stringify(lestvica));
          }
          const znacka = _znackaZa(stevilo);
          return _json({ ok: true, porocilo: entry, stevilo, znacka: { naziv: znacka.naziv, opis: znacka.opis } });
        }
      }

      // ── /crnivec/znacka.svg ──────────────────────────────────
      // Vstavljiva značka za DRUGE strani ("<img src=…>", isto načelo kot
      // shields.io) — namesto da si stran samo deli, jo ljudje lahko
      // vgradijo vase (FB skupina, hribi.net, gostišče GTC 902 …), kar je
      // širši doseg kot "Deli kot sliko". NAMERNA TRETJA PODVOJITEV
      // lapse-rate/snow_fraction formule iz compute_pass_weather() v
      // winter_engine.py — poleg tools/crnivec_zones.py (Python stran) in
      // klientskega JS na sami strani (SHARE_JS_TEMPLATE v
      // generate_crnivec_page.py). Worker ne more uvoziti niti enega od
      // njiju, zato: če spremeniš LAPSE_RATE/SNOW_* konstante ali formulo,
      // popravi na VSEH TREH mestih.
      //
      // Open-Meteo pokličemo največ enkrat na CRN_BADGE_CACHE_MS (10 min) --
      // vstavljena značka je lahko na katerikoli strani z lastnim,
      // nenadzorovanim prometom, zato en sam Open-Meteo klic na obisk ni
      // sprejemljivo (isto skrb kot "noben klic pogosteje kot na 5 minut"
      // drugod v repozitoriju, tu še ostreje, ker prometa ne nadzorujemo).
      // GET /crnivec/znacka.svg → image/svg+xml
      if (path === "/crnivec/znacka.svg") {
        const CRN_BADGE_CACHE_MS = 10 * 60 * 1000;
        const CRN_BADGE_KEY = "crnivec_znacka_cache";
        const kv = env?.COUNTER_KV;

        function badgeSvg(label, value, color) {
          const fLab = 6.9, fVal = 7.3; // groba povprečna širina znaka (px) pri font-size 11 Verdana --
          // namenoma radodarna ocena (izmerjeno na "tak-tak"/"spolzko", ki sta
          // najširša pričakovana vrednosti): brez merjenja pravega širine
          // znakov (Worker nima canvasa/DOM-a) je varneje pustiti nekaj px
          // praznega prostora ob robu kot odrezati zadnjo črko.
          const wLab = Math.round(label.length * fLab) + 24;
          const wVal = Math.round(value.length * fVal) + 24;
          const w = wLab + wVal;
          return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="20" role="img" aria-label="${label}: ${value}">` +
            `<linearGradient id="s" x2="0" y2="100%"><stop offset="0" stop-color="#bbb" stop-opacity=".1"/><stop offset="1" stop-opacity=".1"/></linearGradient>` +
            `<clipPath id="r"><rect width="${w}" height="20" rx="3" fill="#fff"/></clipPath>` +
            `<g clip-path="url(#r)"><rect width="${wLab}" height="20" fill="#111"/><rect x="${wLab}" width="${wVal}" height="20" fill="${color}"/><rect width="${w}" height="20" fill="url(#s)"/></g>` +
            `<g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11">` +
            `<text x="${wLab / 2}" y="14">${label}</text><text x="${wLab + wVal / 2}" y="14">${value}</text></g></svg>`;
        }

        try {
          let cached = null;
          if (kv) {
            try { cached = JSON.parse(await kv.get(CRN_BADGE_KEY)); } catch (_) { cached = null; }
          }
          let svg;
          if (cached && (Date.now() - cached.ts) < CRN_BADGE_CACHE_MS) {
            svg = cached.svg;
          } else {
            const params = new URLSearchParams({
              latitude: "46.325779", longitude: "14.921137",
              hourly: "temperature_2m,precipitation,freezing_level_height",
              timezone: "Europe/Ljubljana", forecast_days: "2",
            });
            const omRes = await fetch("https://api.open-meteo.com/v1/forecast?" + params.toString());
            if (!omRes.ok) throw new Error("Open-Meteo HTTP " + omRes.status);
            const om = await omRes.json();
            const times = (om.hourly && om.hourly.time) || [];
            const temps = (om.hourly && om.hourly.temperature_2m) || [];
            if (!times.length || !temps.length) throw new Error("prazen odgovor Open-Meteo");
            const t0 = Date.parse(times[0] + ":00Z");
            const nowShifted = Date.now() + (om.utc_offset_seconds || 0) * 1000;
            const idx = Math.max(0, Math.min(Math.round((nowShifted - t0) / 3600000), times.length - 1));
            const tNow = temps[idx];
            const LAPSE = 0.65, STATION_ELEV = 366, PASS_ELEV = 902;
            const SNOW_OFFSET = 250, SNOW_HALFWIDTH = 100;
            // Temperatura: izmerjena na prelazu (DRSI), kadar je sveža — isto
            // kot with_measurement() v tools/crnivec_zones.py; sicer model.
            const drsi = await _drsiCrnivec();
            const tempC = (drsi && drsi.temp_c != null) ? drsi.temp_c
              : (tNow == null ? null : (tNow - LAPSE * (PASS_ELEV - STATION_ELEV) / 100));
            const precip = om.hourly.precipitation || [];
            const fl = om.hourly.freezing_level_height || [];
            let snowCm = 0;
            for (let i = idx; i < Math.min(idx + 24, times.length); i++) {
              const flv = fl[i];
              let frac = 0;
              if (flv != null) {
                const eff = flv - SNOW_OFFSET, lo = eff - SNOW_HALFWIDTH, hi = eff + SNOW_HALFWIDTH;
                frac = PASS_ELEV <= lo ? 0 : PASS_ELEV >= hi ? 1 : (PASS_ELEV - lo) / (hi - lo);
              }
              snowCm += (precip[i] || 0) * frac;
            }
            let zoneLabel, zoneColor;
            if (snowCm >= 2) { zoneLabel = "verige"; zoneColor = "#ea580c"; }
            else if (tempC != null && tempC <= 0) { zoneLabel = "spolzko"; zoneColor = "#dc2626"; }
            else if (tempC != null && tempC > 5) {
              // Ob megli (vlaga na prelazu >= 97 %) tak-tak, kot FOG_RH_STOP v crnivec_zones.py.
              if (drsi && drsi.vlaga_pct != null && drsi.vlaga_pct >= 97) { zoneLabel = "tak-tak"; zoneColor = "#eab308"; }
              else { zoneLabel = "suho"; zoneColor = "#16a34a"; }
            }
            else { zoneLabel = "tak-tak"; zoneColor = "#eab308"; }
            svg = badgeSvg("črnivec", zoneLabel, zoneColor);
            if (kv) await kv.put(CRN_BADGE_KEY, JSON.stringify({ ts: Date.now(), svg }), { expirationTtl: 3600 });
          }
          return new Response(svg, {
            headers: { ...CORS_ALLOWED, "Content-Type": "image/svg+xml", "Cache-Control": "public, max-age=300" }
          });
        } catch (e) {
          // Rezervna nevtralna značka namesto HTTP napake -- vgrajena slika,
          // ki na tuji strani nenadoma izgine, je slabša izkušnja kot ena, ki
          // enkrat pokaže "?" (isto načelo "raje star/nevtralen podatek kot
          // prazna stran" kot drugod v repozitoriju).
          return new Response(badgeSvg("črnivec", "?", "#6b7280"), {
            headers: { ...CORS_ALLOWED, "Content-Type": "image/svg+xml", "Cache-Control": "public, max-age=60" }
          });
        }
      }

      // ── /android-poll ───────────────────────────────────────
      // Anketa: "Bi si namestil/a pravo Android aplikacijo za Meteorec?"
      // Ključ v KV: "poll:android-app" (trajen, brez izteka). Vrednost: { da, ne }.
      // GET  /android-poll                     → { counts }
      // POST /android-poll?option=da|ne        → { counts }
      // Persistenca zahteva KV binding COUNTER_KV; brez njega vrne in-memory vrednost.
      if (path === "/android-poll") {
        const ANDROID_POLL_OPTIONS = ["da", "ne"];
        const key = "poll:android-app";
        let counts;
        if (env?.COUNTER_KV) {
          try { counts = JSON.parse(await env.COUNTER_KV.get(key)) || {}; } catch (_) { counts = {}; }
          if (request.method === "POST") {
            const option = url.searchParams.get("option") || "";
            if (!ANDROID_POLL_OPTIONS.includes(option)) {
              return new Response(
                JSON.stringify({ error: "neveljavna možnost" }),
                { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
              );
            }
            counts[option] = (counts[option] || 0) + 1;
            await env.COUNTER_KV.put(key, JSON.stringify(counts));
          }
        } else {
          if (request.method === "POST") {
            const option = url.searchParams.get("option") || "";
            if (!ANDROID_POLL_OPTIONS.includes(option)) {
              return new Response(
                JSON.stringify({ error: "neveljavna možnost" }),
                { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
              );
            }
            _memAndroidPoll[option] = (_memAndroidPoll[option] || 0) + 1;
          }
          counts = _memAndroidPoll;
        }
        const full = {};
        ANDROID_POLL_OPTIONS.forEach(o => full[o] = counts[o] || 0);
        return new Response(
          JSON.stringify({ counts: full }),
          { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" } }
        );
      }

      // ── /napovej/vnos ─────────────────────────────────────
      // Igra »Prehiti model« (/napovej/): igralec ob ZAKLEPU napovedi (isti
      // trenutek kot shrani() v napovej.js, preden je dan razrešen) odda tudi
      // sem — to je edini način, da lestvica lahko kdaj oceni rezultat, ki ga
      // ni sestavil sam igralec. Rezultata NE računamo tu: _cronScoreNapovej
      // ga naslednje jutro oceni proti dejanski meritvi (glej tam). En vnos na
      // (datum, igralec), ni popravljiv — enako pravilo kot v napovej.js.
      // POST /napovej/vnos?datum=YYYY-MM-DD&igralec=<id>&tmax=&tmin=&dez=&ime=
      if (path === "/napovej/vnos" && request.method === "POST") {
        const kv = env?.COUNTER_KV;
        if (!kv) {
          return new Response(JSON.stringify({ error: "lestvica trenutno ni na voljo" }),
            { status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        // Brez omejitve bi skripta z mrežo napovedi (vsaka z drugim id-jem) vedno zadela blizu meritve in zasedla vrh.
        if (await _ipLimited(env, request, "napovej_vnos_rl", 10, 86400)) {
          return new Response(JSON.stringify({ error: "preveč napovedi z tega naslova danes" }),
            { status: 429, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        const p = url.searchParams;
        const datum = p.get("datum") || "";
        const igralec = p.get("igralec") || "";
        const tmax = Number(p.get("tmax"));
        const tmin = Number(p.get("tmin"));
        const dez = Number(p.get("dez"));
        // Krog sprejema napoved samo za JUTRI (glede na Ljubljano) — enako
        // pravilo kot odprt() v napovej.js. Napoved za pretekli ali tekoči dan
        // ne bi bila napoved.
        if (datum !== _ljDatum(new Date(Date.now() + 86400000))) {
          return new Response(JSON.stringify({ error: "krog za ta datum ni odprt" }),
            { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        if (!/^[a-zA-Z0-9_-]{8,40}$/.test(igralec)) {
          return new Response(JSON.stringify({ error: "neveljaven igralec" }),
            { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        if (!isFinite(tmax) || tmax < -30 || tmax > 45 ||
            !isFinite(tmin) || tmin < -35 || tmin > 35 || tmin > tmax ||
            !isFinite(dez) || dez < 0 || dez > 200) {
          return new Response(JSON.stringify({ error: "napoved izven dovoljenega obsega" }),
            { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        // Vzdevek je okras za lestvico, ne identiteta — obreži in nikoli ne
        // pusti praznega (prazen niz bi na lestvici izginil).
        let ime = (p.get("ime") || "").trim().slice(0, 24);
        if (!ime) ime = "Anonimni";

        const kljuc = `napovej:vnos:${datum}:${igralec}`;
        if ((await kv.get(kljuc)) !== null) {
          return new Response(JSON.stringify({ error: "napoved za ta dan je že oddana" }),
            { status: 409, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        // TTL 4 dni: _cronScoreNapovej vnos oceni in počisti naslednje jutro;
        // to je samo varovalka, če cron kdaj izpade.
        await kv.put(kljuc, JSON.stringify({ tmax, tmin, dez, ime }), { expirationTtl: 4 * 86400 });
        return new Response(JSON.stringify({ ok: true }),
          { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" } });
      }

      // ── /napovej/lestvica ─────────────────────────────────
      // Javna lestvica igre »Prehiti model«: NAJBOLJŠI rezultat vsakega
      // igralca v obdobju ("high score", ne vsota) — glej _cronScoreNapovej,
      // ki te tri KV zapise vsak dan zgradi/posodobi.
      // GET /napovej/lestvica?obdobje=dan|teden|mesec → { obdobje, oznaka, lestvica }
      if (path === "/napovej/lestvica") {
        const kv = env?.COUNTER_KV;
        const obdobje = url.searchParams.get("obdobje") || "dan";
        if (!kv || !["dan", "teden", "mesec"].includes(obdobje)) {
          return new Response(JSON.stringify({ obdobje, oznaka: null, lestvica: [] }),
            { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" } });
        }
        let oznaka = null, lestvica = [];
        if (obdobje === "dan") {
          oznaka = await kv.get("napovej:zadnji_dan");
          if (oznaka) {
            try { lestvica = JSON.parse(await kv.get(`napovej:dan:${oznaka}`)) || []; } catch (_) { lestvica = []; }
          }
        } else {
          oznaka = obdobje === "teden" ? _isoTeden(_ljDatum()) : _ljDatum().slice(0, 7);
          let obj = {};
          try { obj = JSON.parse(await kv.get(`napovej:${obdobje}:${oznaka}`)) || {}; } catch (_) { obj = {}; }
          lestvica = Object.values(obj).sort((a, b) => b.skupaj - a.skupaj);
        }
        lestvica = lestvica.slice(0, 10).map(r => ({ ime: r.ime, skupaj: r.skupaj, datum: r.datum }));
        return new Response(JSON.stringify({ obdobje, oznaka, lestvica }),
          { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "s-maxage=300" } });
      }

      // ── Lestvica igre »Termika« (/igra/) ───────────────────
      // Za razliko od /napovej/ tu ni jutranjega crona, ki bi rezultat oceni
      // proti izmerjenemu dnevu — igra je čisto klientska fizikalna
      // simulacija (igra/igra.js), ne primerjava z resničnostjo, zato tega ni
      // proti čemu preveriti. Edino, kar strežnik lahko preveri, je, da
      // prijavljena razdalja ne presega dolžine koridorja. To NI enaka raven
      // zaupanja kot pri /napovej/ — kdor si priredi odjemalca, lahko prijavi
      // poljubno število do meje koridorja. Stran to pove odkrito (glej FAQ na
      // /igra/), namesto da bi se delala varna.
      //
      // Dolžine koridorjev so namerna PODVOJITEV igra/koridorji.json (isto
      // polje `konec_km` na vsakem koridorju) — worker te javne datoteke ne
      // bere ob vsakem vnosu, da POST ne bi rabil zunanjega klica. Koridorji
      // so nastali z ENKRATNIM tools/build_igra_corridors.py in se ne
      // spreminjajo; če jih kdaj znova zgradiš z drugačno geometrijo, popravi
      // tudi tukaj.
      const IGRA_KORIDORJI_KM = { celje: 44.57, solcava: 21.03, kamnik: 27.41, crna: 13.97 };

      // POST /igra/rezultat?koridor=<id>&km=<n>&datum=YYYY-MM-DD&igralec=<id>&ime=
      // Ob vsakem pristanku (glej posljiRezultat() v igra.js). Strežnik obdrži
      // samo NAJBOLJŠI rezultat vsakega igralca — tako za danes kot za "vse
      // čase" po koridorju (isto načelo kot teden/mesec pri /napovej/vnos).
      if (path === "/igra/rezultat" && request.method === "POST") {
        const kv = env?.COUNTER_KV;
        if (!kv) {
          return new Response(JSON.stringify({ error: "lestvica trenutno ni na voljo" }),
            { status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        if (await _ipLimited(env, request, "igra_rez_rl", 60, 3600)) {
          return new Response(JSON.stringify({ error: "preveč rezultatov v kratkem času" }),
            { status: 429, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        const p = url.searchParams;
        const koridor = p.get("koridor") || "";
        const datum = p.get("datum") || "";
        const igralec = p.get("igralec") || "";
        const km = Number(p.get("km"));
        // Igralec lahko poleg vetrom izbrane proge dneva poskusi tudi eno od
        // preostalih treh (glej switchCorridor() v igra.js) -- tak rezultat
        // gre naprej v "vsi časi" po koridorju, NE pa v dnevno lestvico, ker
        // bi ta sicer mešala proge različnih dolžin. Namerno opt-OUT: brez
        // tega zastavka (star odjemalec) se rezultat šteje za dnevnega, kot
        // doslej.
        const bonus = p.get("bonus") === "1";
        const maxKm = IGRA_KORIDORJI_KM[koridor];
        if (!maxKm) {
          return new Response(JSON.stringify({ error: "neznan koridor" }),
            { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        // Nivo velja za DANES (ne "jutri" kot pri /napovej/) — igra se igra
        // isti dan, ko se nivo objavi.
        if (datum !== _ljDatum()) {
          return new Response(JSON.stringify({ error: "rezultat ni za današnji nivo" }),
            { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        if (!/^[a-zA-Z0-9_-]{8,40}$/.test(igralec)) {
          return new Response(JSON.stringify({ error: "neveljaven igralec" }),
            { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        if (!isFinite(km) || km <= 0 || km > maxKm + 0.05) {
          return new Response(JSON.stringify({ error: "razdalja izven dovoljenega obsega" }),
            { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        let ime = (p.get("ime") || "").trim().slice(0, 24);
        if (!ime) ime = "Anonimni";
        const kmR = Math.round(km * 10) / 10;

        // "Vsi časi" po koridorju je trajen (brez TTL) — to je pravi rekord,
        // ne sme sam po sebi izginiti. Dan je ephemeren (TTL), tako kot
        // napovej:dan zgoraj.
        const kljuci = [[`igra:rekord:${koridor}`, null]];
        if (!bonus) kljuci.push([`igra:dan:${datum}`, 60 * 86400]);
        for (const [kljuc, ttl] of kljuci) {
          let obstojeci = {};
          try { obstojeci = JSON.parse(await kv.get(kljuc)) || {}; } catch (_) { obstojeci = {}; }
          const prej = obstojeci[igralec];
          if (!prej || kmR > prej.km) {
            obstojeci[igralec] = { ime, km: kmR, datum, koridor };
            obstojeci = _capPlayers(obstojeci, 1000, (a, b) => b.km - a.km);
            await kv.put(kljuc, JSON.stringify(obstojeci), ttl ? { expirationTtl: ttl } : undefined);
          }
        }
        return new Response(JSON.stringify({ ok: true }),
          { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" } });
      }

      // GET /igra/lestvica?obdobje=dan               → danes (kateri koridor je danes na vrsti, pove nivo.json)
      // GET /igra/lestvica?koridor=celje|solcava|kamnik|crna → "vsi časi" za ta koridor
      if (path === "/igra/lestvica") {
        const kv = env?.COUNTER_KV;
        const koridorQ = url.searchParams.get("koridor");
        const obdobje = koridorQ ? "koridor" : "dan";
        if (!kv) {
          return new Response(JSON.stringify({ obdobje, oznaka: null, lestvica: [] }),
            { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" } });
        }
        let kljuc, oznaka;
        if (obdobje === "koridor") {
          if (!IGRA_KORIDORJI_KM[koridorQ]) {
            return new Response(JSON.stringify({ error: "neznan koridor" }),
              { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          kljuc = `igra:rekord:${koridorQ}`;
          oznaka = koridorQ;
        } else {
          oznaka = _ljDatum();
          kljuc = `igra:dan:${oznaka}`;
        }
        let obj = {};
        try { obj = JSON.parse(await kv.get(kljuc)) || {}; } catch (_) { obj = {}; }
        const lestvica = Object.values(obj)
          .sort((a, b) => b.km - a.km)
          .slice(0, 10)
          .map(r => ({ ime: r.ime, km: r.km, datum: r.datum }));
        return new Response(JSON.stringify({ obdobje, oznaka, lestvica }),
          { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "s-maxage=120" } });
      }

      // ── Lestvica igre »Čez Črnivec« (crnivec.si/igra/) ─────────
      // Isti vzorec kot /igra/rezultat zgoraj: igra je klientska simulacija,
      // strežnik preveri samo, da je rezultat za DANAŠNJI nivo in da čas ni
      // krajši od najkrajšega mogočega. CRN_IGRA_MIN_S je namerna PODVOJITEV
      // L / VMAX iz crnivec-igra/voznja.js (proga.json: 3400 m / 25 m/s = 136 s,
      // z rezervo); če spremeniš dolžino proge (build_crnivec_igra_proga.py)
      // ali največjo hitrost, popravi tudi tu. Stran (FAQ) odkrito pove, da lestvica ni zaščitena.
      // POST /crnivec/igra/rezultat?datum=YYYY-MM-DD&cas=<s>&verige=0|1&igralec=<id>&ime=
      // GET  /crnivec/igra/lestvica → { datum, lestvica:[{ime,cas,verige},…] } (top 10, danes)
      const CRN_IGRA_MIN_S = 130;
      if (path === "/crnivec/igra/rezultat" && request.method === "POST") {
        const kv = env?.COUNTER_KV;
        const hdr = { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" };
        if (!kv) return new Response(JSON.stringify({ error: "lestvica trenutno ni na voljo" }), { status: 503, headers: hdr });
        if (await _ipLimited(env, request, "crn_igra_rl", 60, 3600)) {
          return new Response(JSON.stringify({ error: "preveč rezultatov v kratkem času" }), { status: 429, headers: hdr });
        }
        const p = url.searchParams;
        const datum = p.get("datum") || "";
        const igralec = p.get("igralec") || "";
        const cas = Number(p.get("cas"));
        if (datum !== _ljDatum()) {
          return new Response(JSON.stringify({ error: "rezultat ni za današnji nivo" }), { status: 400, headers: hdr });
        }
        if (!/^[a-zA-Z0-9_-]{8,40}$/.test(igralec)) {
          return new Response(JSON.stringify({ error: "neveljaven igralec" }), { status: 400, headers: hdr });
        }
        if (!isFinite(cas) || cas < CRN_IGRA_MIN_S || cas > 3600) {
          return new Response(JSON.stringify({ error: "čas izven dovoljenega obsega" }), { status: 400, headers: hdr });
        }
        let ime = (p.get("ime") || "").trim().slice(0, 24);
        if (!ime) ime = "Anonimni";
        const casR = Math.round(cas * 10) / 10;
        const kljuc = `crnivec_igra:dan:${datum}`;
        let obstojeci = {};
        try { obstojeci = JSON.parse(await kv.get(kljuc)) || {}; } catch (_) { obstojeci = {}; }
        const prej = obstojeci[igralec];
        if (!prej || casR < prej.cas) {
          obstojeci[igralec] = { ime, cas: casR, verige: p.get("verige") === "1" };
          obstojeci = _capPlayers(obstojeci, 1000, (a, b) => a.cas - b.cas);
          await kv.put(kljuc, JSON.stringify(obstojeci), { expirationTtl: 60 * 86400 });
        }
        return new Response(JSON.stringify({ ok: true }), { headers: hdr });
      }
      if (path === "/crnivec/igra/lestvica") {
        const kv = env?.COUNTER_KV;
        const datum = _ljDatum();
        let obj = {};
        if (kv) { try { obj = JSON.parse(await kv.get(`crnivec_igra:dan:${datum}`)) || {}; } catch (_) { obj = {}; } }
        const lestvica = Object.values(obj).sort((a, b) => a.cas - b.cas).slice(0, 10)
          .map(r => ({ ime: r.ime, cas: r.cas, verige: !!r.verige }));
        return new Response(JSON.stringify({ datum, lestvica }),
          { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "s-maxage=60" } });
      }

      // ── /ecowitt-history ──────────────────────────────────
      if (path === "/ecowitt-history") {
        const now   = new Date();
        const start = url.searchParams.get("start") || fmtDate(new Date(now - 30*864e5));
        const end   = url.searchParams.get("end")   || fmtDate(now);
        const data  = await fetchEcowitt(start, end, env);
        if (!data) {
          return new Response(
            JSON.stringify({ error: "Ecowitt application_key ni nastavljen" }),
            { status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
          );
        }
        return new Response(
          JSON.stringify({ summaries: normalize(data) }),
          { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" } }
        );
      }

      // ── /ecowitt-current ──────────────────────────────────
      if (path === "/ecowitt-current") {
        const ewAuth = ecowittAuth(env);
        if (!ewAuth) {
          return new Response(JSON.stringify({error:"no_key"}),
            {status:503, headers:{...CORS_ALLOWED,"Content-Type":"application/json"}});
        }
        const ewUrl = "https://api.ecowitt.net/api/v3/device/real_time?" + new URLSearchParams({
          ...ewAuth,
          call_back: "all", temp_unitid: "1", pressure_unitid: "3",
          wind_speed_unitid: "7", rainfall_unitid: "12", solar_irradiance_unitid: "16",
        });
        const ewRes = await fetch(ewUrl);
        const ewData = await ewRes.json();
        // Postaja meri tudi v hiši. To je zasebno in ne sodi ven — niti na
        // stran, niti v članke, niti komurkoli, ki ta endpoint pokliče.
        // Režemo tu, pri viru, da noben odjemalec tega sploh ne more videti.
        if (ewData && ewData.data) delete ewData.data.indoor;
        // Glej RAIN_TEST_OFFSET zgoraj — enkraten popravek testa dežemera.
        if (ewData?.data?.rainfall?.daily?.value != null) {
          ewData.data.rainfall.daily.value = String(
            _stripRainTestOffset(parseFloat(ewData.data.rainfall.daily.value))
          );
        }
        return new Response(JSON.stringify(ewData), {
          headers: {...CORS_ALLOWED, "Content-Type":"application/json", "Cache-Control":"max-age=120"}
        });
      }

      // ── /varpolje-current ─────────────────────────────────
      // Sosednja postaja IREICA7 (Varpolje). Prijateljev strežnik ne pošilja
      // glave CORS, zato je brskalnik na meteorec.si ne sme brati neposredno
      // in gre poizvedba prek nas.
      //
      // Zasebnost velja tudi za sosedovo hišo: če bi se v odgovoru kdaj
      // pojavile notranje meritve, jih režemo tu, pri viru, tako da jih noben
      // odjemalec ne dobi (isto načelo kot pri /ecowitt-current, CLAUDE.md).
      if (path === "/varpolje-current") {
        try {
          const vpRes = await fetch(VARPOLJE_URL, { headers: { "Accept": "application/json" } });
          if (!vpRes.ok) throw new Error("HTTP " + vpRes.status);
          const vpData = await vpRes.json();
          delete vpData.indoor;
          if (vpData && vpData.current) delete vpData.current.indoor;
          return new Response(JSON.stringify(vpData), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=120" }
          });
        } catch (e) {
          return new Response(
            JSON.stringify({ ok: false, error: "varpolje_unreachable", detail: String(e) }),
            { status: 502, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
          );
        }
      }

      // ── /varpolje-solar.json ─────────────────────────────────
      // Zadnjih 72 h sevanja sosednje postaje (zapisuje _cronVarpoljeSolar), samo sevanje/UV/temperatura. Bere ga
      // tools/log_varpolje_solar.py (dnevni korak v test-napovedi-daily.yml). Navedba vira: varpolje.si (IREICA7).
      if (path === "/varpolje-solar.json") {
        let rows = []; try { const o = env?.PHOTOS_R2 ? await env.PHOTOS_R2.get(VPS_KEY) : null; rows = o ? JSON.parse(await o.text()) : []; } catch (_) {}
        return new Response(JSON.stringify({ ok: true, source: "varpolje.si (IREICA7)", cols: ["t_unix", "solar_wm2", "uv", "temp_c"], rows }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=300" }
        });
      }

      // ── /modeli-karta.json ───────────────────────────────────
      // Mreža modelov za karte na /primerjava-modelov/, glej _modeliKarta().
      if (path === "/modeli-karta.json") {
        try {
          const d = await _modeliKarta(env, ctx);
          return new Response(JSON.stringify(d), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=600" }
          });
        } catch (e) {
          return new Response(JSON.stringify({ ok: false, error: "modeli_unreachable", detail: String(e) }),
            { status: 502, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
      }

      // ── /modeli-karta2.json ──────────────────────────────────
      // Veter, oblačnost, tlak, CAPE in ničta izoterma na isti mreži, glej _modeliKarta2().
      if (path === "/modeli-karta2.json") {
        try {
          const d = await _modeliKarta2(env, ctx);
          return new Response(JSON.stringify(d), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=600" }
          });
        } catch (e) {
          return new Response(JSON.stringify({ ok: false, error: "modeli_unreachable", detail: String(e) }),
            { status: 502, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
      }

      // ── /sneg-karta.json ─────────────────────────────────────
      // Urno sneženje in meja sneženja nad Slovenijo za /zima/snezna-karta/, glej _snegKarta().
      if (path === "/sneg-karta.json") {
        try {
          const d = await _snegKarta(env, ctx);
          return new Response(JSON.stringify(d), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=600" }
          });
        } catch (e) {
          return new Response(JSON.stringify({ ok: false, error: "sneg_unreachable", detail: String(e) }),
            { status: 502, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
      }

      // ── /crnivec-drsi ─────────────────────────────────────
      // Izmerjeno stanje s cestnih vremenskih postaj DRSI na Črnivcu in v
      // Gornjem Gradu za seznam "Čez Črnivec zdaj" na /crnivec/ (glej
      // DRSI_POSTAJE_URL zgoraj). ceste.si ne pošilja glave CORS, zato gre
      // prek nas (isto načelo kot /varpolje-current). Navedba vira (DRSI) je
      // na strani obvezna — pogoji promet.si za razvijalce.
      if (path === "/crnivec-drsi") {
        try {
          const [postaje, trend] = await Promise.all([_drsiSeznam(), _drsiTrend(DRSI_POSTAJE.crnivec)]);
          return new Response(JSON.stringify({ ok: true, vir: "DRSI (ceste.si)", postaje, trend }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=120" }
          });
        } catch (e) {
          return new Response(
            JSON.stringify({ ok: false, error: "drsi_unreachable", detail: String(e) }),
            { status: 502, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
          );
        }
      }

      // ── /crnivec-zapore ──────────────────────────────────────
      // Zapore/dela/dogodki na R1-225 čez Črnivec, glej _crnivecZapore().
      if (path === "/crnivec-zapore") {
        try {
          const z = await _crnivecZapore(env);
          return new Response(JSON.stringify(z), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=120" }
          });
        } catch (e) {
          return new Response(
            JSON.stringify({ ok: false, razlog: "nap_unreachable", detail: String(e) }),
            { status: 502, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
          );
        }
      }

      // ── /hmeljar-raba ────────────────────────────────────────
      // Hmeljiške parcele (MKGP RABA_ID=1160, uradni GIS sloj RABA) za
      // MeteoHmeljar zemljevid, omejeno na Zgornjo Savinjsko dolino
      // (RABA_BBOX). Uradni geohub.gov.si strežnik ne pošilja
      // Access-Control-Allow-Origin, zato ga brskalnik ne sme brati
      // neposredno (isto načelo kot /varpolje-current) — gre prek nas.
      // RABA se osveži nekajkrat na leto, ne v realnem času, zato dolg
      // predpomnilnik.
      if (path === "/hmeljar-raba") {
        try {
          const rabaUrl = "https://geohub.gov.si/ags/rest/services/TEMELJNE_VSEBINE/GH_MKGP_GERK_RABA/MapServer/1551/query"
            + "?where=RABA_ID%3D1160&outFields=RABA_PID,POVRSINA"
            + "&geometry=" + encodeURIComponent(RABA_BBOX)
            + "&geometryType=esriGeometryEnvelope&inSR=4326&spatialRel=esriSpatialRelIntersects"
            + "&returnGeometry=true&outSR=4326&f=geojson";
          const rabaRes = await fetch(rabaUrl, { headers: { "Accept": "application/geo+json" } });
          if (!rabaRes.ok) throw new Error("HTTP " + rabaRes.status);
          const rabaData = await rabaRes.text();
          return new Response(rabaData, {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/geo+json", "Cache-Control": "max-age=86400" }
          });
        } catch (e) {
          return new Response(
            JSON.stringify({ ok: false, error: "raba_unreachable", detail: String(e) }),
            { status: 502, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
          );
        }
      }

      // ── /health ───────────────────────────────────────────
      // Zdravje cron opravil (glej _cronBeat). Javno, brez občutljivih podatkov.
      if (path === "/health") {
        const h = await _cronHealth(env);
        return new Response(JSON.stringify(h), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" } });
      }

      // ── /arso-rr24h ───────────────────────────────────────
      // Jutranji posnetek 24-urnih padavin (glej _cronSnapshotArsoRr24h).
      // ?datum=YYYY-MM-DD (privzeto danes po naši uri).
      if (path === "/arso-rr24h") {
        const datum = /^\d{4}-\d{2}-\d{2}$/.test(url.searchParams.get("datum") || "") ? url.searchParams.get("datum") : _ljDatum();
        const raw = env?.COUNTER_KV ? await env.COUNTER_KV.get("arso_rr24h:" + datum) : null;
        if (!raw) {
          return new Response(JSON.stringify({ error: "ni posnetka", datum }), {
            status: 404, headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=60" } });
        }
        return new Response(raw, { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=300" } });
      }

      // ── /arso-obs ─────────────────────────────────────────
      if (path === "/arso-obs") {
        const arsoRes = await fetch(
          "https://meteo.arso.gov.si/uploads/probase/www/observ/surface/text/sl/observation_si_latest.xml",
          {headers:{"Accept":"application/xml,text/xml"}}
        );
        const text = await arsoRes.text();
        return new Response(text, {
          headers: {...CORS_ALLOWED, "Content-Type":"application/xml;charset=utf-8", "Cache-Control":"max-age=600"}
        });
      }

      // ── /ai-brief ─────────────────────────────────────────
      if (path === "/ai-brief" && request.method === "POST") {
        if (!ANTHROPIC_KEY || ANTHROPIC_KEY.startsWith("REPLACE")) {
          // 200, ne 503: glej /google-weather-alerts. app.js ob `error:"no_key"` uporabi lokalni generator.
          return new Response(JSON.stringify({error:"no_key"}),
            {status:200, headers:{...CORS_ALLOWED,"Content-Type":"application/json"}});
        }
        const body = await request.json();
        const prompt = `Si vremenski asistent za makro fotografa Filipa na Rečici ob Savinji, Slovenija (dolina Savinje, 366 m n.v.).

Trenutne razmere: ${body.temp}°C, vlaga ${body.hum}%, veter ${body.wind} km/h, ${body.rain > 0 ? body.rain + ' mm/h dežja' : 'brez dežja'}, ${body.cond}.
GDD letos: ${body.gdd} (fenofaza: ${body.phenoPhase}).
Zlata ura: ↑ ${body.goldAM} / ↓ ${body.goldPM}. Sonce: ${body.sunrise} – ${body.sunset}.
Luna: ${body.moon} (${body.moonIllum}% osvetljenosti). Čas: ${body.timeStr}.

Sestavi KRATEK osebni fotografski brief (3–4 kratki stavki) v slovenščini. Vključi:
1. Kateri makro subjekti so danes verjetno aktivni (specifično: žuželke, pajki, rastline glede na GDD in temperature)
2. Najboljši čas za izhod danes (glede na zlato uro in temperature)
3. Konkretno lokacijo v dolini Savinje (reka Savinja, mokrotni travniki, gozdni rob)
4. En specifičen fotografski nasvet za današnje pogoje

Ton: navdušujoč, konkreten, praktičen. Max 4 stavki skupaj.`;

        const aiRes = await fetch("https://api.anthropic.com/v1/messages", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "x-api-key": ANTHROPIC_KEY,
            "anthropic-version": "2023-06-01",
          },
          body: JSON.stringify({
            model: "claude-sonnet-4-20250514",
            max_tokens: 300,
            messages: [{ role: "user", content: prompt }],
          }),
        });
        const aiData = await aiRes.json();
        const text = aiData.content?.[0]?.text || "";
        return new Response(JSON.stringify({brief: text}),
          {headers:{...CORS_ALLOWED,"Content-Type":"application/json","Cache-Control":"no-cache"}});
      }

      // ── /ai-forecast ─────────────────────────────────────
      // yr.no (AROME/MEPS 2.5 km) → daily summaries + besedilna napoved.
      // Besedilo: poskusi uradno ARSO napoved, sicer sestavi popoln opis
      // iz yr.no podatkov (brez AI, brez omejitve dolžine).
      if (path === "/ai-forecast") {
        // Ljubljana UTC offset (UTC+1 winter, UTC+2 summer)
        const ljOff = (() => {
          const d = new Date();
          const jan = new Date(d.getFullYear(), 0, 1);
          const jul = new Date(d.getFullYear(), 6, 1);
          const stdOff = Math.max(jan.getTimezoneOffset(), jul.getTimezoneOffset());
          return d.getTimezoneOffset() < stdOff ? 2 : 1;
        })();

        // Fetch yr.no forecast + ARSO official text in parallel
        const ctrl = new AbortController();
        setTimeout(() => ctrl.abort(), 8000);
        const [yrRes, arsoTry] = await Promise.allSettled([
          fetch(
            "https://api.met.no/weatherapi/locationforecast/2.0/compact?lat=46.3258&lon=14.9211&altitude=366",
            { signal: ctrl.signal, headers: {
              "User-Agent": "Meteorec/1.0 github.com/ibanezar/weather-station filip.eremita@gmail.com",
              "Accept": "application/json",
            } }
          ),
          fetchArsoText(),
        ]);

        if (yrRes.status !== "fulfilled" || !yrRes.value.ok) throw new Error("yr.no nedostopen");
        const yrData = await yrRes.value.json();
        const timeseries = yrData.properties?.timeseries || [];

        // Aggregate hourly → daily (Ljubljana local time)
        const days = {};
        for (const ts of timeseries) {
          const local = new Date(new Date(ts.time).getTime() + ljOff * 3600000);
          const date = local.toISOString().slice(0, 10);
          const hour = local.getUTCHours();
          if (!days[date]) days[date] = { temps: [], winds: [], rain: 0, syms: [], noonSym: null, firstHour: hour };
          const det = ts.data.instant.details;
          days[date].temps.push(det.air_temperature);
          days[date].winds.push(det.wind_speed * 3.6);
          // Po ~60 h yr.no podatke da samo še na 6 ur (brez next_1_hours): brez rezerve bi bili tisti dnevi vedno »suho«.
          const p = ts.data.next_1_hours?.details?.precipitation_amount
            ?? ts.data.next_6_hours?.details?.precipitation_amount;
          if (p != null) days[date].rain += p;
          const sym = ts.data.next_1_hours?.summary?.symbol_code || ts.data.next_6_hours?.summary?.symbol_code;
          if (sym) {
            days[date].syms.push(sym);
            if (hour >= 11 && hour <= 13) days[date].noonSym = sym;
          }
        }

        const SL_DAYS = ['nedelja','ponedeljek','torek','sreda','četrtek','petek','sobota'];
        const SL_SYM = {
          clearsky:'jasno',fair:'pretežno jasno',partlycloudy:'delno oblačno',cloudy:'oblačno',
          fog:'megleno',lightrain:'rahel dež',rain:'dež',heavyrain:'močan dež',
          lightrainshowers:'manjše plohe',rainshowers:'plohe',heavyrainshowers:'močne plohe',
          lightsnow:'rahel sneg',snow:'sneg',heavysnow:'močan sneg',
          sleet:'dež s snegom',lightsleet:'rahel dež s snegom',
          thunderstorm:'nevihta',lightrainandthunder:'dež z grmevino',rainandthunder:'nevihte z dežjem',
        };
        const symLabel = c => {
          const b = (c||'').replace(/_day|_night|_polartwilight/g,'');
          return SL_SYM[b] || b.replace(/_/g,' ');
        };

        const todayKey = new Date(Date.now() + ljOff * 3600000).toISOString().slice(0, 10);
        const tomorrowKey = new Date(Date.now() + ljOff * 3600000 + 86400000).toISOString().slice(0, 10);

        // yr.no vrne časovno vrsto od TRENUTNE ure naprej, zato je "današnji"
        // max zvečer le max preostalih ur dneva (ob 22h npr. 26 °C na dan, ko
        // je postaja izmerila 36,8 °C). Ko je dnevni vrh mimo, ploščice ne
        // označimo več kot "danes", ampak kot "nocoj" — in takrat potrebujemo
        // pravi nočni minimum, ki sega čez polnoč do jutranjih ur.
        const todayFirstHour = days[todayKey]?.firstHour ?? 0;
        const partialToday = todayFirstHour >= 16;
        let nightMin = null;
        if (partialToday) {
          const nightTemps = [];
          for (const ts of timeseries) {
            const local = new Date(new Date(ts.time).getTime() + ljOff * 3600000);
            const date = local.toISOString().slice(0, 10);
            const hour = local.getUTCHours();
            if (date === todayKey || (date === tomorrowKey && hour <= 8)) {
              nightTemps.push(ts.data.instant.details.air_temperature);
            }
          }
          if (nightTemps.length) nightMin = Math.round(Math.min(...nightTemps));
        }

        const summaries = Object.entries(days)
          .filter(([d]) => d >= todayKey)
          .sort(([a],[b]) => a < b ? -1 : 1)
          .slice(0, 7)
          .map(([date, d]) => {
            const dt = new Date(date + 'T12:00:00');
            let rawSym = d.noonSym || d.syms[Math.floor(d.syms.length/2)] || 'partlycloudy_day';
            // Opoldanski simbol je lahko suh, čeprav dan prinese dež (3. 11. 2026: »oblačno« z 1,5 mm): ob ≥ 1 mm
            // vzemi najpogostejši mokri simbol dneva.
            if (d.rain >= 1 && !/rain|sleet|snow|thunder/.test(rawSym)) {
              const wet = d.syms.filter(x => /rain|sleet|snow|thunder/.test(x));
              if (wet.length) {
                const cnt = {};
                for (const x of wet) cnt[x] = (cnt[x] || 0) + 1;
                rawSym = Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a])[0];
              }
            }
            const isToday = date === todayKey;
            const isPartial = isToday && partialToday;
            return {
              date,
              dayName: isPartial ? 'nocoj' : isToday ? 'danes' : SL_DAYS[dt.getDay()],
              // Pri nepopolnem dnevu je max zavajajoč — vrh je že mimo.
              tmax: isPartial ? null : d.temps.length ? Math.round(Math.max(...d.temps)) : null,
              tmin: isPartial ? nightMin : d.temps.length ? Math.round(Math.min(...d.temps)) : null,
              partial: isPartial || undefined,
              windMax: d.winds.length ? Math.round(Math.max(...d.winds)) : null,
              rain: Math.round(d.rain * 10) / 10,
              symbol: rawSym,        // raw yr.no code (frontend maps to emoji)
              symbolText: symLabel(rawSym),
            };
          });

        if (!summaries.length) throw new Error("yr.no: no data");

        // 1) Lokalno besedilo za Rečico iz yr.no — to je vodilni odstavek
        // kartice. Zavihek se imenuje "Lokalna napoved", zato mora obiskovalec
        // najprej prebrati nekaj o Rečici, ne o Sloveniji.
        const parts = [];
        const s0 = summaries[0];
        if (s0) {
          if (s0.partial) {
            let p = `Nocoj bo na Rečici ob Savinji ${symLabel(s0.symbol)}`;
            if (s0.tmin != null) p += `, najnižja temperatura okoli ${s0.tmin} °C`;
            if (s0.rain >= 0.5) p += `, skupaj okoli ${s0.rain} mm padavin`;
            parts.push(p + ".");
          } else {
            let p = `Danes bo na Rečici ob Savinji ${symLabel(s0.symbol)}, s temperaturo med ${s0.tmin} in ${s0.tmax} °C`;
            if (s0.rain >= 0.5) p += `, skupaj okoli ${s0.rain} mm padavin`;
            if (s0.windMax >= 30) p += `, veter v sunkih do ${s0.windMax} km/h`;
            parts.push(p + ".");
          }
        }
        const s1 = summaries[1];
        if (s1) {
          let p = `Jutri ${symLabel(s1.symbol)}, ${s1.tmin}–${s1.tmax} °C`;
          if (s1.rain >= 0.5) p += `, dež ${s1.rain} mm`;
          parts.push(p + ".");
        }
        // Brief outlook for the rest of the period
        const rest = summaries.slice(2, 5);
        if (rest.length) {
          const trend = rest.map(s => `${s.dayName} ${symLabel(s.symbol)} (${s.tmax}°)`).join(", ");
          parts.push(`V nadaljevanju: ${trend}.`);
        }
        const local = parts.join(" ");

        // 2) Uradna ARSO napoved za Slovenijo — ločeno polje, da ne izrine
        // lokalnega besedila. Opozorila fetchArsoText() ne vrača; ta so v
        // traku na vrhu strani.
        let arso = null, arsoTitle = null;
        if (arsoTry.status === "fulfilled" && arsoTry.value?.text) {
          arso = arsoTry.value.text;
          arsoTitle = arsoTry.value.title || "ARSO";
        }

        return new Response(JSON.stringify({
          summaries, local, arso, arsoTitle, source: "yr.no",
          text: local,   // združljivost s starimi predpomnjenimi odjemalci
        }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" }
        });
      }

      // ── /ai-debug ─────────────────────────────────────────
      // Diagnostics: per-endpoint status + sample + extracted prose.
      if (path === "/ai-debug") {
        const out = [];
        for (const url of ARSO_TEXT_ENDPOINTS) {
          const rec = { url };
          try {
            const r = await _arsoFetch(url);
            rec.status = r.status;
            rec.contentType = r.headers.get("content-type") || "";
            const body = await r.text();
            rec.bodyLength = body.length;
            rec.bodyHead = body.slice(0, 700);
            rec.extracted = _arsoExtractProse(body, rec.contentType).slice(0, 3);
            // Naslovi sekcij, ki jih vidi _arsoFcastSections(). Če ARSO
            // preimenuje "NAPOVED ZA SLOVENIJO", se tu takoj vidi, zakaj je
            // napovedna kartica ostala prazna.
            if (/json/i.test(rec.contentType) || /^\s*[\{\[]/.test(body)) {
              try {
                const groups = _arsoFcastSections(JSON.parse(body));
                rec.sections = Object.fromEntries(
                  Object.entries(groups).map(([k, v]) => [k, { paras: v.length, head: (v[0] || "").slice(0, 120) }])
                );
              } catch (e) { rec.sectionsError = String(e); }
            }
          } catch (e) { rec.error = String(e); }
          out.push(rec);
        }
        // Also show raw warnings structure for debugging
        const warningsDebug = { url: "https://vreme.arso.gov.si/api/1.0/nonlocation/" };
        try {
          const r = await _arsoFetch("https://vreme.arso.gov.si/api/1.0/nonlocation/");
          warningsDebug.status = r.status;
          if (r.ok) {
            const data = await r.json();
            warningsDebug.topLevelKeys = Object.keys(data || {});
            // Show first 2000 chars of warning_si
            const wsi = data?.warning_si;
            warningsDebug.warning_si_raw = wsi
              ? JSON.stringify(wsi).slice(0, 2000)
              : "field 'warning_si' not found";
            try { warningsDebug.parsed = await fetchArsoWarnings(); } catch(e2) { warningsDebug.parseError = String(e2); }
          }
        } catch(e) { warningsDebug.error = String(e); }
        return new Response(JSON.stringify({ textEndpoints: out, warningsDebug }, null, 2), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" }
        });
      }

      // ── /metar ────────────────────────────────────────────
      if (path === "/metar") {
        const station = url.searchParams.get("ids") || "LJLJ";
        const hours   = url.searchParams.get("hours") || "2";
        // taf=true doda polje rawTaf: uradno letališko napoved za naslednjih
        // 24-30 ur. Stran je doslej brala samo trenutno stanje (rawOb).
        const metarUrl = `https://aviationweather.gov/api/data/metar?ids=${encodeURIComponent(station)}&format=json&taf=true&hours=${hours}`;
        const metarRes = await fetch(metarUrl, {
          headers: { "Accept": "application/json", "User-Agent": "meteorec.si/1.0" },
          cf: { cacheTtl: 600, cacheEverything: true },
        });
        if (!metarRes.ok) throw new Error("METAR HTTP " + metarRes.status);
        const metarData = await metarRes.text();
        return new Response(metarData, {
          headers: {
            ...CORS_ALLOWED,
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": "public, max-age=600",
          },
        });
      }

      // ── /pozari ───────────────────────────────────────────
      // NASA FIRMS — dejansko zaznana požarišča (MODIS/VIIRS).
      // Stran indeks FWI že računa po metodologiji EFFIS iz modelskih
      // podatkov; to je torej ocena *nevarnosti*. FIRMS pove, ali kaj v resnici
      // gori — torej modelirano tveganje in resnično stanje eno ob drugem.
      //
      // Zahteva brezplačen MAP_KEY (skrivnost FIRMS_MAP_KEY v Cloudflare).
      // Brez njega vrnemo { configured: false } s statusom 200, da ospredje
      // kartico preprosto skrije, namesto da bi kazalo napako.
      if (path === "/pozari") {
        const KEY = env?.FIRMS_MAP_KEY;
        if (!KEY) {
          return new Response(JSON.stringify({ configured: false }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=3600" }
          });
        }
        const BBOX = "13.3,45.4,16.7,46.9";   // zahod,jug,vzhod,sever — Slovenija
        const DAYS = 3;                        // FIRMS dovoli 1–5
        const SOURCES = ["VIIRS_SNPP_NRT", "VIIRS_NOAA20_NRT"];

        const rows = [];
        const seen = new Set();
        for (const src of SOURCES) {
          const u = `https://firms.modaps.eosdis.nasa.gov/api/area/csv/${KEY}/${src}/${BBOX}/${DAYS}`;
          let txt;
          try {
            const r = await fetch(u, { cf: { cacheTtl: 1800, cacheEverything: true } });
            if (!r.ok) continue;
            txt = await r.text();
          } catch (_) { continue; }
          // Ob neveljavnem ključu FIRMS vrne navadno besedilo, ne CSV.
          if (!txt || !/^latitude,/i.test(txt.trim())) continue;
          const lines = txt.trim().split("\n");
          const head = lines[0].split(",").map(s => s.trim());
          const ix = name => head.indexOf(name);
          const iLat = ix("latitude"), iLon = ix("longitude"), iDate = ix("acq_date"),
                iTime = ix("acq_time"), iConf = ix("confidence"), iFrp = ix("frp"),
                iDn = ix("daynight");
          if (iLat < 0 || iLon < 0) continue;
          for (let i = 1; i < lines.length; i++) {
            const c = lines[i].split(",");
            const lat = parseFloat(c[iLat]), lon = parseFloat(c[iLon]);
            if (!isFinite(lat) || !isFinite(lon)) continue;
            // Isti požar zaznata oba satelita; združimo po grobi celici in času.
            const k = lat.toFixed(3) + "," + lon.toFixed(3) + "," + (c[iDate] || "") + "," + (c[iTime] || "");
            if (seen.has(k)) continue;
            seen.add(k);
            rows.push({
              lat, lon,
              date: c[iDate] || null,
              time: c[iTime] || null,
              conf: iConf >= 0 ? (c[iConf] || "").trim() : null,
              frp: iFrp >= 0 ? parseFloat(c[iFrp]) : null,
              night: iDn >= 0 ? (c[iDn] || "").trim().toUpperCase() === "N" : null,
            });
          }
        }

        // Razdalja od postaje (haversine) — bralca zanima predvsem, kaj je blizu.
        const LAT0 = 46.325779, LON0 = 14.921137;
        const rad = d => d * Math.PI / 180;
        for (const f of rows) {
          const dLat = rad(f.lat - LAT0), dLon = rad(f.lon - LON0);
          const a = Math.sin(dLat / 2) ** 2 + Math.cos(rad(LAT0)) * Math.cos(rad(f.lat)) * Math.sin(dLon / 2) ** 2;
          f.dist = Math.round(2 * 6371 * Math.asin(Math.sqrt(a)));
        }
        rows.sort((a, b) => a.dist - b.dist);
        // VIIRS označuje zaupanje s črkami l/n/h, MODIS s številko 0–100.
        const isLow = f => f.conf === "l" || (/^\d+$/.test(f.conf || "") && Number(f.conf) < 30);
        const solid = rows.filter(f => !isLow(f));

        return new Response(JSON.stringify({
          configured: true,
          total: rows.length,
          confident: solid.length,
          nearest: solid[0] || rows[0] || null,
          within50: solid.filter(f => f.dist <= 50).length,
          fires: rows.slice(0, 40),
          days: DAYS,
          source: "NASA FIRMS · VIIRS S-NPP + NOAA-20",
        }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=1800" }
        });
      }

      // ── /sondaza ──────────────────────────────────────────
      // Radiosondaža: izmerjen navpični profil ozračja.
      //
      // Slovenija nima operativne radiosondaže — Ljubljana (WMO 14015) pri
      // UWYO vrne "Unable to retrieve the data" — zato beremo Zagreb (najbližja,
      // ~100 km JV), z Videmom/Rivolto kot rezervo (~150 km Z, gorvodno ob
      // jugozahodnem dotoku).
      //
      // UWYO je vmes prenovil naslove (stari /cgi-bin/sounding vrača 404, nov
      // je /wsgi/sounding) in v besedilnem izpisu ne vrača več izračunanih
      // indeksov, ampak samo profil. CAPE stran že ima iz modela Open-Meteo,
      // zato tu računamo tisto, česar drugje ni in je neposredno berljivo iz
      // meritve: vsebnost vode v stolpcu, temperaturni gradient, višine izoterm
      // (cona rasti toče) in strižni veter.
      if (path === "/sondaza") {
        const STATIONS = [
          { id: "14240", name: "Zagreb", full: "Zagreb/Maksimir", dist: 100, dir: "JV" },
          { id: "16045", name: "Videm",  full: "Udine/Rivolto",   dist: 150, dir: "Z"  },
        ];
        // Sondaže ob 00 in 12 UTC so dosegljive približno dve uri po spustu.
        const now = new Date();
        const cands = [];
        for (let back = 0; back < 3; back++) {
          const d = new Date(now.getTime() - back * 12 * 3600 * 1000);
          const hh = d.getUTCHours() >= 14 ? 12 : d.getUTCHours() >= 2 ? 0 : 12;
          const day = new Date(d);
          if (d.getUTCHours() < 2) day.setUTCDate(day.getUTCDate() - 1);
          const ds = day.toISOString().slice(0, 10);
          const key = ds + " " + String(hh).padStart(2, "0") + ":00:00";
          if (!cands.includes(key)) cands.push(key);
        }

        const parseRows = (html) => {
          const m = html.match(/<PRE>([\s\S]*?)<\/PRE>/i);
          if (!m) return [];
          const rows = [];
          for (const line of m[1].replace(/&[a-z]+;/g, " ").split("\n")) {
            if (!/^\s*\d/.test(line)) continue;
            // Izpis ima fiksne širine 7 znakov; prazno polje pomeni manjkajočo meritev.
            const col = i => { const s = line.slice(i * 7, i * 7 + 7).trim(); return s === "" ? null : parseFloat(s); };
            const r = { p: col(0), z: col(1), t: col(2), td: col(3), mixr: col(5), dir: col(6), spd: col(7) };
            if (r.p == null || r.z == null || !isFinite(r.p) || !isFinite(r.z)) continue;
            rows.push(r);
          }
          return rows;
        };
        const atP = (rows, p, key) => {
          for (let i = 1; i < rows.length; i++) {
            const a = rows[i - 1], b = rows[i];
            if (a[key] == null || b[key] == null) continue;
            if (a.p >= p && b.p <= p) {
              const f = (Math.log(a.p) - Math.log(p)) / (Math.log(a.p) - Math.log(b.p));
              return a[key] + f * (b[key] - a[key]);
            }
          }
          return null;
        };
        const levelOfT = (rows, target) => {
          for (let i = 1; i < rows.length; i++) {
            const a = rows[i - 1], b = rows[i];
            if (a.t == null || b.t == null) continue;
            if (a.t >= target && b.t <= target) {
              const f = (a.t - target) / (a.t - b.t);
              return a.z + f * (b.z - a.z);
            }
          }
          return null;
        };
        // PWAT = (1/(g·ρw))·∫w dp; z mixr v g/kg in dp v hPa se to skrči na Σ(mixr·dp)/98,1 [mm].
        const pwat = (rows) => {
          let s = 0;
          for (let i = 1; i < rows.length; i++) {
            const a = rows[i - 1], b = rows[i];
            if (a.mixr == null || b.mixr == null) continue;
            const dp = a.p - b.p;
            if (dp <= 0) continue;
            s += ((a.mixr + b.mixr) / 2) * dp;
          }
          return s / 98.1;
        };
        const windAt = (rows, z) => {
          let best = null, bd = 1e9;
          for (const r of rows) {
            if (r.spd == null || r.dir == null) continue;
            const d = Math.abs(r.z - z);
            if (d < bd) { bd = d; best = r; }
          }
          if (!best || bd > 600) return null;
          const rad = best.dir * Math.PI / 180;
          return { u: -best.spd * Math.sin(rad), v: -best.spd * Math.cos(rad) };
        };

        let used = null, rows = [];
        outer:
        for (const st of STATIONS) {
          for (const when of cands) {
            const u = "https://weather.uwyo.edu/wsgi/sounding?datetime=" + encodeURIComponent(when)
                    + "&id=" + st.id + "&type=TEXT:LIST&src=UNKNOWN";
            let r;
            try { r = await fetch(u, { headers: { "User-Agent": "meteorec.si/1.0" }, cf: { cacheTtl: 3600, cacheEverything: true } }); }
            catch (_) { continue; }
            if (!r.ok) continue;
            const html = await r.text();
            const parsed = parseRows(html);
            // Kratek profil pomeni okrnjen spust; tak ni uporaben za višinske izoterme.
            if (parsed.length < 200) continue;
            rows = parsed; used = { ...st, when };
            break outer;
          }
        }
        if (!used) {
          return new Response(JSON.stringify({ error: "Sondaža trenutno ni dosegljiva" }), {
            status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
          });
        }

        const sfc = rows[0];
        const t850 = atP(rows, 850, "t"), t500 = atP(rows, 500, "t");
        const z850 = atP(rows, 850, "z"), z500 = atP(rows, 500, "z");
        const lapse = (t850 != null && t500 != null && z850 != null && z500 != null && z500 > z850)
          ? (t850 - t500) / ((z500 - z850) / 1000) : null;
        const fz = levelOfT(rows, 0), m10 = levelOfT(rows, -10), m30 = levelOfT(rows, -30);
        const w0 = windAt(rows, sfc.z), w6 = windAt(rows, sfc.z + 6000);
        const shear = (w0 && w6) ? Math.hypot(w6.u - w0.u, w6.v - w0.v) : null;
        const r1 = v => v == null ? null : Math.round(v * 10) / 10;

        return new Response(JSON.stringify({
          station: used.name, stationFull: used.full, dist: used.dist, dirFrom: used.dir,
          time: used.when, levels: rows.length,
          sfcTemp: r1(sfc.t), sfcDew: r1(sfc.td),
          t850: r1(t850), t500: r1(t500),
          lapse: r1(lapse),
          pwat: r1(pwat(rows)),
          freezing: fz == null ? null : Math.round(fz),
          hailFrom: m10 == null ? null : Math.round(m10),
          hailTo:   m30 == null ? null : Math.round(m30),
          shear: r1(shear), shearKmh: shear == null ? null : Math.round(shear * 3.6),
          source: "University of Wyoming · radiosondaža",
        }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=3600" }
        });
      }

      // ── /vesoljsko-vreme ──────────────────────────────────
      // NOAA SWPC — planetarni indeks Kp in verjetnost polarnega sija.
      // Brez ključa. Kp forecast vsebuje tako izmerjene kot napovedane
      // tritourne vrednosti, zato zadošča en klic.
      //
      // Verjetnosti sija NE računamo iz lastne tabele Kp→širina, ampak jo
      // preberemo iz OVATION modela za točko nad Slovenijo. Datoteka je ~900 kB,
      // zato jo obdela worker, brskalniku pa pošlje samo izvleček.
      if (path === "/vesoljsko-vreme") {
        const SI_LAT = 46, SI_LON = 15;
        const [kpRes, ovRes] = await Promise.all([
          fetch("https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json",
            { cf: { cacheTtl: 900, cacheEverything: true } }),
          fetch("https://services.swpc.noaa.gov/json/ovation_aurora_latest.json",
            { cf: { cacheTtl: 900, cacheEverything: true } }).catch(() => null),
        ]);
        if (!kpRes.ok) throw new Error("SWPC Kp HTTP " + kpRes.status);
        const kpRaw = await kpRes.json();
        const rows = (Array.isArray(kpRaw) ? kpRaw : []).filter(r => r && r.time_tag && r.kp != null);
        const observed  = rows.filter(r => r.observed === "observed");
        const predicted = rows.filter(r => r.observed !== "observed");
        const now = observed.length ? observed[observed.length - 1] : null;
        // Najvišja napovedana vrednost pove, ali se sploh splača spremljati.
        let peak = null;
        for (const r of predicted) if (!peak || Number(r.kp) > Number(peak.kp)) peak = r;

        let auroraProb = null, ovTime = null;
        try {
          if (ovRes && ovRes.ok) {
            const ov = await ovRes.json();
            ovTime = ov["Forecast Time"] || ov["Observation Time"] || null;
            for (const p of (ov.coordinates || [])) {
              if (p[1] === SI_LAT && p[0] === SI_LON) { auroraProb = p[2]; break; }
            }
          }
        } catch (_) { /* Kp je uporaben tudi brez OVATION */ }

        // Kp je logaritemska lestvica; pragovi so postavljeni po tem, kaj je
        // s 46° s. š. res vidno. Sij nad Slovenijo je izjemen dogodek —
        // maja 2024 (Kp 9) je bil viden kot rdeč sij nizko nad severnim obzorjem.
        const kpNow = now ? Number(now.kp) : null;
        const kpPeak = peak ? Number(peak.kp) : null;
        const level = k =>
          k == null ? { key: "unknown", label: "ni podatka",        si: "—" } :
          k >= 8    ? { key: "extreme", label: "huda nevihta",      si: "Rdeč sij nizko nad severnim obzorjem je mogoč — kot maja 2024." } :
          k >= 7    ? { key: "strong",  label: "močna nevihta",     si: "Zelo majhna možnost šibkega sija nizko na severu." } :
          k >= 5    ? { key: "storm",   label: "geomagnetna nevihta", si: "S Slovenije sij še ni viden; oval je nad Skandinavijo." } :
          k >= 4    ? { key: "active",  label: "aktivno",           si: "Sij ni viden pri nas." } :
                      { key: "quiet",   label: "mirno",             si: "Sij ni viden pri nas." };
        return new Response(JSON.stringify({
          kpNow, kpNowTime: now?.time_tag || null,
          kpPeak, kpPeakTime: peak?.time_tag || null,
          nowLevel: level(kpNow), peakLevel: level(kpPeak),
          auroraProb, auroraTime: ovTime,
          history: observed.slice(-16).map(r => ({ t: r.time_tag, kp: Number(r.kp) })),
          forecast: predicted.slice(0, 24).map(r => ({ t: r.time_tag, kp: Number(r.kp) })),
          source: "NOAA SWPC · planetarni Kp + OVATION",
        }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=900" }
        });
      }

      // ── /satelit-sonce ────────────────────────────────────
      // Open-Meteo Satellite Radiation API (EUMETSAT SARAH-3 / MSG, DWD MTG).
      // Za razliko od napovednega obsevanja je to *izmerjeno* s satelita.
      // Vrne dnevno energijo in indeks jasnine (dejansko/ob jasnem nebu) ter
      // današnjo urno krivuljo, poravnano s postajnim senzorjem.
      //
      // POZOR pri primerjavi s postajo: WU poroča solarRadiationHigh, torej
      // urni MAKSIMUM, satelit pa urno POVPREČJE. Ti dve količini nista
      // primerljivi: ob spremenljivi oblačnosti je maksimum znotraj ure lahko
      // 30–40 % nad povprečjem, ob jasnem nebu pa le nekaj odstotkov. Razlika
      // torej meri variabilnost oblačnosti, ne razlike med satelitom in tlemi,
      // zato iz nje NE računamo nobenega kazalnika. Postajno vrsto vrnemo samo
      // za vizualno primerjavo v grafu, izrecno označeno kot urni maksimum.
      if (path === "/satelit-sonce") {
        const satUrl = "https://satellite-api.open-meteo.com/v1/archive"
          + "?latitude=46.325779&longitude=14.921137"
          + "&hourly=shortwave_radiation,shortwave_radiation_clear_sky,sunshine_duration"
          + "&models=satellite_radiation_seamless&past_days=7&forecast_days=1"
          + "&timezone=Europe%2FLjubljana";
        const [satRes, wuRes] = await Promise.all([
          fetch(satUrl, { cf: { cacheTtl: 1800, cacheEverything: true } }),
          fetch(wuHourlyUrl(env),{ headers: { "Accept": "application/json" } }).catch(() => null),
        ]);
        if (!satRes.ok) throw new Error("Satellite API HTTP " + satRes.status);
        const sat = await satRes.json();
        const H = sat.hourly || {};
        const times = H.time || [], ghi = H.shortwave_radiation || [],
              clr = H.shortwave_radiation_clear_sky || [], sun = H.sunshine_duration || [];

        // Postajni senzor po urah: ključ "YYYY-MM-DDTHH:00". WU žigosa meritev
        // na koncu ure (HH:59), zato jo pripišemo uri, ki se takrat izteka.
        const stByHour = {};
        try {
          const wu = wuRes && wuRes.ok ? await wuRes.json() : null;
          for (const o of (wu?.observations || [])) {
            const v = o?.solarRadiationHigh;
            if (v == null || !o.obsTimeLocal) continue;
            stByHour[o.obsTimeLocal.slice(0, 13).replace(" ", "T") + ":00"] = v;
          }
        } catch (_) { /* postaja ni nujna — satelit deluje sam zase */ }

        const days = {};
        const todayStr = new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Ljubljana" });
        const todayHours = [];
        for (let i = 0; i < times.length; i++) {
          const t = times[i], d = t.slice(0, 10), hr = parseInt(t.slice(11, 13), 10);
          const g = ghi[i], c = clr[i];
          if (g == null || c == null) continue;
          const st = stByHour[t] ?? null;
          if (!days[d]) days[d] = { date: d, ghi: 0, clear: 0, sunSec: 0 };
          const D = days[d];
          D.ghi += g; D.clear += c; D.sunSec += (sun[i] || 0);
          if (d === todayStr) todayHours.push({ h: hr, ghi: Math.round(g), clear: Math.round(c), station: st != null ? Math.round(st) : null });
        }
        const daily = Object.values(days).sort((a, b) => a.date < b.date ? -1 : 1).map(D => ({
          date: D.date,
          kwh:   Math.round(D.ghi) / 1000,           // Wh/m² → kWh/m²
          // Indeks jasnine je razmerje, zato je smiseln tudi za tekoči dan;
          // energija in ure sonca pa se do konca dneva še naberejo.
          index: D.clear > 0 ? Math.round(D.ghi / D.clear * 100) / 100 : null,
          sunHours: Math.round(D.sunSec / 360) / 10,
          partial: D.date === todayStr,
        }));
        return new Response(JSON.stringify({
          daily, today: todayHours,
          source: "Open-Meteo Satellite Radiation · EUMETSAT/DWD",
        }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=1800" }
        });
      }

      // ── /cezmejno ─────────────────────────────────────────
      // GeoSphere Austria (TAWES, 10-min) — čezmejni "gorvodni" signal.
      // Rečica leži južno od Karavank/Kamniško-Savinjskih Alp; ob severnem
      // dotoku zrak pride čez greben. Postaje severno od grebena zato
      // povedo, kaj prihaja, uro ali dve preden to izmerimo doma.
      // Ključ ni potreben. GET /cezmejno → { stations: [...], updatedAt }
      if (path === "/cezmejno") {
        // loc = sklanjano ime za stavke, dist = zračna razdalja od IREICA1,
        // role pojasni, zakaj je postaja na seznamu.
        const AT_STATIONS = [
          { id: "11234", name: "Železna Kapla",  at: "Bad Eisenkappel", alt: 623,  dist: 31, role: "greben" },
          { id: "11232", name: "Pliberk",        at: "Feistritz o. Bleiburg", alt: 522, dist: 29, role: "dolina" },
          { id: "11217", name: "Ljubelj",        at: "Loibl/Tunnel",   alt: 1097, dist: 53, role: "prelaz" },
          { id: "11331", name: "Celovec",        at: "Klagenfurt",     alt: 450,  dist: 58, role: "kotlina" },
          { id: "11214", name: "Preitenegg",     at: "Preitenegg",     alt: 1059, dist: 68, role: "greben" },
        ];
        const PARAMS = "TL,RF,FF,FFX,DD,P,RR,SO";
        const gsUrl = "https://dataset.api.hub.geosphere.at/v1/station/current/tawes-v1-10min"
          + "?station_ids=" + AT_STATIONS.map(s => s.id).join(",")
          + "&parameters=" + PARAMS;
        const gsRes = await fetch(gsUrl, {
          headers: { "Accept": "application/json", "User-Agent": "meteorec.si/1.0" },
          cf: { cacheTtl: 300, cacheEverything: true },
        });
        if (!gsRes.ok) throw new Error("GeoSphere HTTP " + gsRes.status);
        const gs = await gsRes.json();
        // Zadnji časovni korak je pogosto še nepopoln (null), zato za vsak
        // parameter vzamemo zadnjo vrednost, ki ni null.
        const lastVal = p => {
          const arr = p?.data || [];
          for (let i = arr.length - 1; i >= 0; i--) if (arr[i] !== null) return arr[i];
          return null;
        };
        const byId = {};
        for (const f of (gs.features || [])) byId[String(f.properties?.station)] = f.properties?.parameters || {};
        const stations = AT_STATIONS.map(s => {
          const p = byId[s.id] || {};
          const ms = lastVal(p.FF), gust = lastVal(p.FFX);
          return {
            ...s,
            temp:     lastVal(p.TL),
            humidity: lastVal(p.RF),
            // TAWES poroča veter v m/s; doma povsod uporabljamo km/h.
            wind:     ms   != null ? Math.round(ms   * 3.6 * 10) / 10 : null,
            gust:     gust != null ? Math.round(gust * 3.6 * 10) / 10 : null,
            dir:      lastVal(p.DD),
            pressure: lastVal(p.P),
            rain10:   lastVal(p.RR),
          };
        });
        return new Response(JSON.stringify({
          stations,
          updatedAt: (gs.timestamps || []).slice(-1)[0] || null,
          source: "GeoSphere Austria · TAWES",
        }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=300" }
        });
      }

      // ── /radar-composite ──────────────────────────────────
      // Lasten kompozit padavin (ARSO jedro + OPERA obroč) kot paletni PNG v
      // Web Mercatorju; .json vrne meje, legendo in čas posnetka.
      if (path === "/radar-composite" || path === "/radar-composite.json") {
        const vid = COMP_VIEWS[url.searchParams.get("pogled")] ? url.searchParams.get("pogled") : COMP_VIEW_DEFAULT;
        const V = COMP_VIEWS[vid];
        if (path.endsWith(".json")) {
          const keys = await _operaKeys();
          let stamps = keys.map(_compStamp).filter(Boolean);
          // OPERA je zunanji vir in včasih obstane za ure; ARSO pa v tem
          // primeru večinoma teče naprej, zato brez OPERA sestavimo
          // časovnico kar iz njega (glej _arsoLatestMs).
          if (!stamps.length) {
            const arsoMs = await _arsoLatestMs();
            if (arsoMs) {
              stamps = [];
              for (let t = arsoMs - (COMP_ANIM_MIN - 5) * 60000; t <= arsoMs; t += ARSO_STEP_MS) {
                stamps.push(_msToStamp(t));
              }
            }
          }
          const stamp = stamps.length ? stamps[stamps.length - 1] : null;
          const ms = stamp ? _compStampMs(stamp) : NaN;
          // Okvirji animacije: zadnja ura, od najstarejšega proti zdaj.
          const od = ms - COMP_ANIM_MIN * 60000;
          const okvirji = stamps.filter(s => _compStampMs(s) >= od).map(s => ({
            zig: s, cas: new Date(_compStampMs(s)).toISOString(),
          }));
          // Nadaljevanje časovnice z ICON napovedjo — samo na pogledu
          // "savinja" in samo če ni starejša od 90 min (glej _cronRenderIcon).
          let napoved = null;
          if (vid === "savinja") {
            try {
              const o = await env?.PHOTOS_R2?.get(`${ICON_R2_PREFIX}latest.json`);
              if (o) {
                const m = JSON.parse(await o.text());
                const genMs = new Date(m.cas).getTime();
                if (!Number.isNaN(genMs) && Date.now() - genMs < 90 * 60000) {
                  napoved = { slika: "/icon-precip", okvirji: m.okvirji, korak_min: 60 };
                }
              }
            } catch (_) {}
          }
          return new Response(JSON.stringify({
            slika: "/radar-composite",
            cas: Number.isNaN(ms) ? null : new Date(ms).toISOString(),
            starost_min: Number.isNaN(ms) ? null : Math.round((Date.now() - ms) / 60000),
            okvirji,
            napoved,
            korak_min: 5,
            pogled: vid,
            pogledi: Object.entries(COMP_VIEWS).map(([id, v]) => ({
              id, ime: v.ime,
              meje: [[v.lat0, v.lon0], [v.lat1, v.lon1]],
              km_px: Number(((v.lon1 - v.lon0) * COMP_KM_LON / v.w).toFixed(3)),
            })),
            meje: [[V.lat0, V.lon0], [V.lat1, V.lon1]],
            projekcija: "EPSG:3857",
            sirina: V.w,
            legenda: COMP_MMH.map((mmh, i) => ({
              mmh,
              barva: "#" + COMP_RGB[i].map(v => v.toString(16).padStart(2, "0")).join(""),
            })),
            viri: [
              { ime: "ARSO", opis: "kompozit padavin, ~0,5 km", vloga: "Slovenija in 120 km naokoli" },
              { ime: "EUMETNET OPERA", opis: "CIRRUS DBZH, 1 km, CC BY 4.0", vloga: "širša okolica" },
            ],
          }), { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=120" } });
        }
        // ?t=YYYYMMDDThhmm izriše določen okvir animacije; brez njega zadnjega.
        // Starih okvirjev ne dovolimo poljubno daleč nazaj, ker bi vsak zgrešen
        // ključ pomenil nov izris.
        const tParam = url.searchParams.get("t");
        if (tParam && !/^\d{8}T\d{4}$/.test(tParam)) {
          return new Response(JSON.stringify({ error: "neveljaven t" }), {
            status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" },
          });
        }
        if (tParam) {
          const ms = _compStampMs(tParam);
          if (Number.isNaN(ms) || Date.now() - ms > COMP_KEEP_MS || ms > Date.now() + 6e5) {
            return new Response(JSON.stringify({ error: "t je zunaj animacije" }), {
              status: 404, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" },
            });
          }
        }
        const c = await _radarCompositeCached(env, tParam, vid);
        return new Response(c.body, {
          headers: {
            ...CORS_ALLOWED,
            "Content-Type": "image/png",
            // Star okvir se ne spremeni več, zato ga sme brskalnik hraniti dolgo.
            "Cache-Control": tParam ? "public, max-age=86400, immutable" : "public, max-age=120",
            "X-Radar-Stamp": c.stamp || "",
            "X-Radar-Viri": `arso=${c.meta?.arso ?? "?"} opera=${c.meta?.opera ?? "?"}`,
            "X-Radar-Pogled": vid,
            "X-Radar-Cache": c.cached ? "hit" : "miss",
          },
        });
      }

      // ── /icon-precip ────────────────────────────────────────
      // Nadaljevanje radarske časovnice: 6h ICON napoved padavin za dolino
      // (samo pogled "savinja"), izrisana z isto paleto kot kompozit. ?t=
      // je obvezen, oblika <runStamp>-h<N> — iz /radar-composite.json →
      // napoved.okvirji.
      if (path === "/icon-precip") {
        const t = url.searchParams.get("t");
        if (!t || !/^\d{8}T\d{4}-h[1-6]$/.test(t)) {
          return new Response(JSON.stringify({ error: "neveljaven t" }), {
            status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" },
          });
        }
        const r2 = env?.PHOTOS_R2;
        const o = r2 ? await r2.get(`${ICON_R2_PREFIX}frame-${t}.png`).catch(() => null) : null;
        if (!o) {
          return new Response(JSON.stringify({ error: "okvir ni na voljo" }), {
            status: 404, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" },
          });
        }
        return new Response(o.body, {
          headers: { ...CORS_ALLOWED, "Content-Type": "image/png", "Cache-Control": "public, max-age=86400, immutable" },
        });
      }

      // ── /radar-cells.json ────────────────────────────────────
      // Sledenje posameznim nevihtnim celicam (za razliko od nowcasta, ki
      // oceni en skupen premik polja): id, lega, površina, jakost, smer in
      // hitrost vsake celice nad pragom nevihte, osveženo vsakih 5 minut
      // skupaj s "sirok" kompozitom.
      if (path === "/radar-cells.json") {
        const r2 = env?.PHOTOS_R2;
        let data = null;
        try {
          const o = r2 ? await r2.get(CELL_R2_LATEST) : null;
          if (o) data = JSON.parse(await o.text());
        } catch (_) {}
        const genMs = data ? new Date(data.cas).getTime() : NaN;
        if (!data || Number.isNaN(genMs) || Date.now() - genMs > 15 * 60000) {
          return new Response(JSON.stringify({ celice: [], cas: null, prihaja: null, opozorilo: "celice trenutno niso na voljo" }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=60" },
          });
        }
        return new Response(JSON.stringify(data), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=120" },
        });
      }

      // ── /radar-vrh.json ──────────────────────────────────────
      // Višina padavin (vrh radarskega odboja) zadnje ure za Radar v 3D: vsak okvir
      // je base64 mreže nx × ny, bajt = višina v korakih qv (km), 0 = ni znana.
      if (path === "/radar-vrh.json") {
        const o = await env?.PHOTOS_R2?.get(VRH_R2).catch(() => null);
        return new Response(o ? await o.text() : JSON.stringify({ mreza: VRH_MREZA, qv: VRH_Q_KM, okvirji: [] }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": `public, max-age=${o ? 120 : 60}` },
        });
      }

      // ── /strele-zgodovina.json ──────────────────────────────
      // Zgodovina strel iz LightningLogger (glej razdelek "Stalno beleženje
      // strel" zgoraj) — za razliko od klientske kartice (app.js, samo
      // dokler je stran odprta) gre za trajen zapis. ?ur= (privzeto 1) je
      // okno za surove dogodke, ?dni= (privzeto 30) za dnevne povzetke.
      if (path === "/strele-zgodovina.json") {
        try {
          if (!env?.LIGHTNING_LOGGER) throw new Error("LIGHTNING_LOGGER ni vezan");
          const ur = Math.min(24, Math.max(1, Number(url.searchParams.get("ur")) || 1));
          const dni = Math.min(365, Math.max(1, Number(url.searchParams.get("dni")) || 30));
          const stub = env.LIGHTNING_LOGGER.get(env.LIGHTNING_LOGGER.idFromName("global"));
          // ?celice=1&od=<ms>&do=<ms>: strele okna po celicah karte + pokritost
          // (za tools/verify_storm_map.py). Okno največ 36 h, največ 14 dni nazaj.
          if (url.searchParams.get("celice") === "1") {
            const now = Date.now();
            const od = Math.max(now - LTG_RETENTION_DAYS * 86400000, Number(url.searchParams.get("od")) || 0);
            const do_ = Math.min(now, Number(url.searchParams.get("do")) || now);
            if (!(do_ > od) || do_ - od > 36 * 3600000) {
              return new Response(JSON.stringify({ error: "okno mora biti 0–36 h" }), {
                status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
            }
            const cells = await stub.cells(od, do_);
            return new Response(JSON.stringify(cells), {
              headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=300" },
            });
          }
          const data = await stub.recent(ur, dni);
          return new Response(JSON.stringify(data), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=60" },
          });
        } catch (e) {
          return new Response(JSON.stringify({ strikes: [], daily: [], connected: false, error: String(e.message || e) }), {
            status: 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=60" },
          });
        }
      }

      // ── /arso-radar ───────────────────────────────────────
      if (path === "/arso-radar") {
        const radarRes = await fetch(
          "https://meteo.arso.gov.si/uploads/probase/www/observ/radar/si0-rm-anim.gif",
          { headers: { "Referer": "https://meteo.arso.gov.si/" } }
        );
        if (!radarRes.ok) throw new Error("ARSO radar HTTP " + radarRes.status);
        const buf = await radarRes.arrayBuffer();
        return new Response(buf, {
          headers: { ...CORS_ALLOWED, "Content-Type": "image/gif", "Cache-Control": "public, max-age=300" }
        });
      }

      // ── /windy-thumb ──────────────────────────────────────
      // ?id=<Windy id kamere> -> {id, preview, thumbnail} (naslovi s časovnim žetonom, ~10 min). Samo kamere s seznama točk.
      // Brez ključa ali ob napaki vrne 200 z `error` (stran pusti ploščico brez slike), nikoli ne izmisli slike.
      if (path === "/windy-thumb") {
        const hdr = { ...CORS_ALLOWED, "Content-Type": "application/json" };
        const id = String(url.searchParams.get("id") || "");
        if (!/^\d{1,12}$/.test(id)) return new Response(JSON.stringify({ error: "bad_id" }), { status: 400, headers: hdr });
        if (!env.WINDY_API_KEY) return new Response(JSON.stringify({ error: "no_key" }), { headers: { ...hdr, "Cache-Control": "public, max-age=60" } });
        const allowed = await _windyAllowedIds();
        if (!allowed) return new Response(JSON.stringify({ error: "no_list" }), { headers: { ...hdr, "Cache-Control": "no-store" } });
        if (!allowed.has(id)) return new Response(JSON.stringify({ error: "unknown_cam" }), { status: 404, headers: hdr });
        const body = await _windyThumb(env, id);
        return new Response(JSON.stringify(body), { headers: { ...hdr, "Cache-Control": body.error ? "public, max-age=60" : "public, max-age=240" } });
      }

      // ── /arso-cam ─────────────────────────────────────────
      // ARSO ne objavlja več slike na stalnem naslovu. Posnetki so zdaj
      // časovno žigosani (siwc_YYYYMMDD-HHMM_POSTAJA_smer.jpg) in edini način,
      // da dobiš zadnjega, je seznam webcam_list — ta pove tudi, katera
      // postajna oznaka trenutno velja (CELJE je npr. postal CELJE_MEDLOG).
      //
      // ?kamera= sprejme ime kraja ali ARSO oznako, ?smer= stran neba.
      // Privzeta je Logarska dolina — edina kamera v naši dolini.
      if (path === "/arso-cam") {
        const wanted = (url.searchParams.get("kamera") || url.searchParams.get("station") || "Logarska dolina").toLowerCase();
        const wantDir = (url.searchParams.get("smer") || url.searchParams.get("dir") || "").replace(/[^a-z]/gi, "").toLowerCase();

        const listRes = await fetch("https://vreme.arso.gov.si/api/1.0/webcam_list/?lang=sl", {
          headers: { "User-Agent": "Mozilla/5.0", "Referer": "https://vreme.arso.gov.si/" },
          cf: { cacheTtl: 300, cacheEverything: true },
        });
        if (!listRes.ok) throw new Error("Seznam kamer ni dostopen: HTTP " + listRes.status);
        const list = await listRes.json();

        const cams = list?.webcam_list?.features ?? [];

        // Zadnji posnetek kamere; vrne null, če jih nima nobenih. directions
        // našteje vse smeri, ki jih kamera premore, webcam_list pa skoraj
        // vedno nosi posnetke le za eno od njih (48 od 51 kamer), zato se
        // zahtevana smer upošteva le, kadar posnetke res ima.
        const zadnji = (f, prefDir) => {
          const dirs = f.properties?.directions ?? [];
          const framesFor = (dd) => list[`webcam_${f.properties.id}${dd}_data.json`] ?? [];
          const dd = (dirs.includes(prefDir) && framesFor(prefDir).length)
            ? prefDir
            : dirs.find((x) => framesFor(x).length);
          if (!dd) return null;
          const fr = framesFor(dd);
          const l = fr[fr.length - 1];
          return l?.path ? { smer: dd, ...l } : null;
        };

        const opis = (f, z) => ({
          kamera: f.properties.title,
          obmocje: f.properties.parent_title || "",
          smer: z.smer,
          posnet: z.valid || null,
          slika: `/arso-cam?kamera=${encodeURIComponent(f.properties.title)}&smer=${z.smer}`,
        });

        // ?obmocje= vrne vse kamere regije, ki posnetek res imajo — stran tako
        // z eno zahtevo dobi celotno mrežo, namesto po ena na kamero.
        const obmocje = url.searchParams.get("obmocje");
        if (obmocje) {
          const o = obmocje.toLowerCase();
          const kamere = cams
            .filter((f) => (f.properties?.parent_title || "").toLowerCase() === o)
            .map((f) => { const z = zadnji(f, wantDir); return z ? opis(f, z) : null; })
            .filter(Boolean);
          return new Response(JSON.stringify({ obmocje, kamere }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=300" }
          });
        }

        const cam = cams.find((f) => (f.properties?.title || "").toLowerCase() === wanted)
          || cams.find((f) => (f.properties?.id || "").toLowerCase() === wanted)
          || cams.find((f) => (f.properties?.title || "").toLowerCase().includes(wanted));
        if (!cam) {
          return new Response(JSON.stringify({
            error: "Kamera ni najdena",
            nakamere: cams.map((f) => f.properties?.title).filter(Boolean),
          }), { status: 404, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }

        const last = zadnji(cam, wantDir);
        if (!last) {
          // Nekaj kamer (npr. Ptuj, Bovec) je v seznamu, a brez posnetkov.
          return new Response(JSON.stringify({
            error: "Kamera trenutno nima posnetkov",
            kamera: cam.properties.title,
          }), { status: 404, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        const dir = last.smer;

        // ?format=json vrne le opis posnetka. Stran ga potrebuje za podnapis
        // (kdaj je bil posnet), sliko pa naloži z <img> na isti endpoint —
        // brskalnik custom glav navzkrižno tako ali tako ne sme brati.
        if (url.searchParams.get("format") === "json") {
          return new Response(JSON.stringify(opis(cam, last)), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=300" }
          });
        }

        const camRes = await fetch("https://vreme.arso.gov.si" + last.path, {
          headers: { "User-Agent": "Mozilla/5.0", "Referer": "https://vreme.arso.gov.si/" },
        });
        if (!camRes.ok) throw new Error("Kamera ni dostopna: HTTP " + camRes.status);
        return new Response(await camRes.arrayBuffer(), {
          headers: {
            ...CORS_ALLOWED,
            "Content-Type": "image/jpeg",
            "Cache-Control": "public, max-age=300",
            "X-Kamera": cam.properties.title,
            "X-Smer": dir || "",
            "X-Posnet": last.valid || "",
          }
        });
      }

      // ── /nasa-power ──────────────────────────────────────
      if (path === "/nasa-power") {
        const qtype = new URL(request.url).searchParams.get("type") || "solar";
        const BASE = "https://power.larc.nasa.gov/api/temporal";
        const LAT_P = "46.3258", LON_P = "14.9211";
        const yr = new Date().getFullYear();
        const urlMap = {
          solar: [
            `${BASE}/monthly/point?parameters=ALLSKY_SFC_SW_DWN&latitude=${LAT_P}&longitude=${LON_P}&start=${yr-1}&end=${yr}&community=RE&format=JSON`,
            `${BASE}/climatology/point?parameters=ALLSKY_SFC_SW_DWN&latitude=${LAT_P}&longitude=${LON_P}&community=RE&format=JSON`,
          ],
          baselines: [
            `${BASE}/climatology/point?parameters=T2M,T2M_MAX,T2M_MIN,PRECTOTCORR&latitude=${LAT_P}&longitude=${LON_P}&community=AG&format=JSON`,
          ],
          agro: [
            `${BASE}/climatology/point?parameters=EVPTRNS,ALLSKY_SFC_PAR_TOT,FROST_DAYS&latitude=${LAT_P}&longitude=${LON_P}&community=AG&format=JSON`,
          ],
        };
        const urls = urlMap[qtype] || urlMap.solar;
        try {
          const grab = u => fetch(u, { headers: { "User-Agent": "Mozilla/5.0" } })
            .then(r => r.ok ? r.json() : null)
            .catch(() => null);
          const results = await Promise.all(urls.map(grab));
          // POWER mesečne agregate objavlja z zamikom več mesecev. Če zahtevamo
          // končno leto, ki ga še ni, zavrne CELOTNO zahtevo (422), ne le
          // manjkajočega dela — zato ob neuspehu poskusimo še z letom prej.
          if (qtype === "solar" && !results[0]) {
            // Cel par premaknemo leto nazaj, ne le konca — sicer bi ostalo eno
            // samo leto in primerjava "isti mesec lani" ne bi imela s čim.
            results[0] = await grab(urls[0].replace(`start=${yr - 1}`, `start=${yr - 2}`)
                                           .replace(`end=${yr}`, `end=${yr - 1}`));
          }
          // Namenoma NE uporabimo filter(Boolean): ta ob neuspehu prvega klica
          // premakne indekse, ospredje pa bi klimatologijo prebralo kot mesečni
          // niz in tiho narisalo prazen graf. Mesta zato ohranimo.
          return new Response(JSON.stringify(results.map(r => r ?? null)), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=14400" },
          });
        } catch(e) {
          return new Response(JSON.stringify({ error: e.message }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json" },
          });
        }
      }

      // ── /pvgis ───────────────────────────────────────────
      if (path === "/pvgis") {
        // API v5_2 baze PVGIS-SARAH3 ne pozna (dovoli le NSRDB/ERA5/SARAH2) in
        // vrne 400; SARAH3 je na voljo šele od v5_3 naprej.
        // Brez horirrad=1 MRcalc vrne zapise samo z letnico in mesecem, brez
        // vrednosti obsevanja.
        const pvgisUrl = `https://re.jrc.ec.europa.eu/api/v5_3/MRcalc?lat=46.3258&lon=14.9211&outputformat=json&raddatabase=PVGIS-SARAH3&horirrad=1&browser=0`;
        try {
          const r = await fetch(pvgisUrl, { headers: { "User-Agent": "Mozilla/5.0" } });
          if (!r.ok) throw new Error("HTTP " + r.status);
          const raw = await r.json();
          // MRcalc vrne ~19 let posameznih mesecev v kWh/m² na MESEC, ospredje
          // pa riše 12-mesečno klimatologijo v kWh/m² na DAN. Povprečimo čez
          // leta in delimo z dolžino meseca, ter oddamo v obliki, ki jo
          // ospredje že zna izrisati.
          const DPM = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
          const sums = Array.from({ length: 12 }, () => ({ s: 0, n: 0 }));
          for (const rec of (raw?.outputs?.monthly || [])) {
            const mo = Number(rec?.month), v = Number(rec?.["H(h)_m"]);
            if (!(mo >= 1 && mo <= 12) || !isFinite(v)) continue;
            sums[mo - 1].s += v; sums[mo - 1].n++;
          }
          const fixed = sums.map((o, i) => ({
            month: i + 1,
            H_h: o.n ? Math.round((o.s / o.n / DPM[i]) * 1000) / 1000 : null,
          }));
          const withData = fixed.filter(m => m.H_h != null);
          // Letno povprečje dnevnega obsevanja: vsota mesečnih vsot / 365.
          const annualDaily = withData.length === 12
            ? Math.round(fixed.reduce((a, m, i) => a + m.H_h * DPM[i], 0) / 365.25 * 1000) / 1000
            : null;
          const data = {
            outputs: {
              monthly: { fixed },
              totals: { fixed: annualDaily != null ? { H_h: annualDaily } : {} },
            },
            meta: { years: raw?.inputs?.meteo_data, database: "PVGIS-SARAH3", api: "v5_3" },
          };
          return new Response(JSON.stringify(data), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=604800" },
          });
        } catch(e) {
          return new Response(JSON.stringify({ error: e.message }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json" },
          });
        }
      }

      // ── /enso ────────────────────────────────────────────
      // ── /nao ──────────────────────────────────────────────
      // Severnoatlantska oscilacija. Za srednjeevropske zime pomeni bistveno
      // več kot ENSO, ki ga stran že prikazuje: pozitivna faza prinaša
      // zahodnik in milejše, vlažnejše zime, negativna pa blokade in vdore
      // celinskega mraza. Datoteka je v enaki obliki kot oni.ascii.txt
      // (leto, mesec, vrednost), le brez glave.
      if (path === "/nao") {
        const naoUrl = "https://www.cpc.ncep.noaa.gov/products/precip/CWlink/pna/norm.nao.monthly.b5001.current.ascii";
        try {
          const r = await fetch(naoUrl, { headers: { "User-Agent": "Mozilla/5.0" }, cf: { cacheTtl: 86400, cacheEverything: true } });
          if (!r.ok) throw new Error("HTTP " + r.status);
          const text = await r.text();
          const records = [];
          for (const line of text.trim().split("\n")) {
            const p = line.trim().split(/\s+/);
            if (p.length < 3) continue;
            const y = parseInt(p[0], 10), m = parseInt(p[1], 10), v = parseFloat(p[2]);
            if (!isFinite(y) || !(m >= 1 && m <= 12) || !isFinite(v) || v === -99.9) continue;
            records.push({ y, m, v: Math.round(v * 100) / 100 });
          }
          return new Response(JSON.stringify(records.slice(-36)), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=86400" },
          });
        } catch (e) {
          return new Response(JSON.stringify({ error: e.message }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json" },
          });
        }
      }

      // ── /senzorji ─────────────────────────────────────────
      // Sensor.Community — občanski senzorji delcev. Kakovost zraka ima stran
      // iz modela Open-Meteo; to so dejanske meritve v okolici, torej isto
      // razmerje kot pri WU postajah proti modelu.
      // Brez ključa; zahteva pa lasten User-Agent.
      if (path === "/senzorji") {
        const RADIUS = 40; // km — širše zajame dolino, ožje ostane brez senzorjev
        const scUrl = `https://data.sensor.community/airrohr/v1/filter/area=46.3258,14.9211,${RADIUS}`;
        try {
          const r = await fetch(scUrl, {
            headers: { "User-Agent": "meteorec.si/1.0", "Accept": "application/json" },
            cf: { cacheTtl: 600, cacheEverything: true },
          });
          if (!r.ok) throw new Error("HTTP " + r.status);
          const raw = await r.json();
          // Ena lokacija ima več senzorjev (delci, temperatura, tlak), vsak s
          // svojim zapisom, zato jih združimo po lokaciji.
          const byLoc = {};
          for (const rec of (Array.isArray(raw) ? raw : [])) {
            const L = rec?.location; if (!L) continue;
            if (Number(L.indoor) === 1) continue;   // notranji senzorji niso primerljivi
            const lat = parseFloat(L.latitude), lon = parseFloat(L.longitude);
            if (!isFinite(lat) || !isFinite(lon)) continue;
            const id = String(L.id);
            const o = byLoc[id] || (byLoc[id] = { id, lat, lon, country: L.country || null, ts: rec.timestamp || null });
            if (rec.timestamp && (!o.ts || rec.timestamp > o.ts)) o.ts = rec.timestamp;
            for (const v of (rec.sensordatavalues || [])) {
              const val = parseFloat(v.value);
              if (!isFinite(val)) continue;
              if (v.value_type === "P1") o.pm10 = val;
              else if (v.value_type === "P2") o.pm25 = val;
              else if (v.value_type === "temperature") o.temp = val;
              else if (v.value_type === "humidity") o.hum = val;
            }
          }
          const LAT0 = 46.325779, LON0 = 14.921137, rad = d => d * Math.PI / 180;
          const list = Object.values(byLoc).map(o => {
            const dLat = rad(o.lat - LAT0), dLon = rad(o.lon - LON0);
            const a = Math.sin(dLat / 2) ** 2 + Math.cos(rad(LAT0)) * Math.cos(rad(o.lat)) * Math.sin(dLon / 2) ** 2;
            return { ...o, dist: Math.round(2 * 6371 * Math.asin(Math.sqrt(a))) };
          }).filter(o => o.pm10 != null || o.pm25 != null)
            .sort((a, b) => a.dist - b.dist);
          const pm25 = list.map(o => o.pm25).filter(v => v != null);
          const pm10 = list.map(o => o.pm10).filter(v => v != null);
          const avg = a => a.length ? Math.round(a.reduce((x, y) => x + y, 0) / a.length * 10) / 10 : null;
          return new Response(JSON.stringify({
            radius: RADIUS,
            count: list.length,
            avgPm25: avg(pm25), avgPm10: avg(pm10),
            sensors: list.slice(0, 12),
            source: "Sensor.Community",
          }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "public, max-age=600" },
          });
        } catch (e) {
          return new Response(JSON.stringify({ error: e.message }), {
            status: 502, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" },
          });
        }
      }

      if (path === "/enso") {
        const oniUrl = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt";
        try {
          const r = await fetch(oniUrl, { headers: { "User-Agent": "Mozilla/5.0" } });
          if (!r.ok) throw new Error("HTTP " + r.status);
          const text = await r.text();
          const records = [];
          for (const line of text.trim().split('\n').slice(1)) {
            const p = line.trim().split(/\s+/);
            if (p.length < 3) continue;
            const v = parseFloat(p[2]);
            if (!isNaN(v) && v !== -99.9) records.push({ s: p[0], y: parseInt(p[1]), a: v });
          }
          return new Response(JSON.stringify(records.slice(-36)), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=86400" },
          });
        } catch(e) {
          return new Response(JSON.stringify({ error: e.message }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json" },
          });
        }
      }

      // ── /arso-forecast ───────────────────────────────────
      // ARSO krajevna napoved za dolino. Rečice ob Savinji na ARSO seznamu
      // krajev ni (API vrne 404), zato jemljemo najbližje kraje, ki na njem
      // so — Ljubno je ~9 km po dolini navzgor in v isti kotlini.
      if (path === "/arso-forecast") {
        const num = (v) => {
          if (v == null || v === "") return null;
          const n = Number(v);
          return Number.isFinite(n) ? n : null;
        };

        // forecast24h ima txsyn/tnsyn — dnevni maksimum in minimum naravnost
        // od ARSO, brez sklepanja iz vmesnih terminov.
        const daysFrom24h = (props) => (props?.days ?? []).map((day) => {
          const t = (day.timeline || [])[0] || {};
          return {
            valid_date: day.date,
            tmax: num(t.txsyn),
            tmin: num(t.tnsyn),
            precip: num(t.tp_24h_acc),
            shortFcst_sl: t.clouds_shortText_wwsyn_shortText || t.clouds_shortText || t.wwsyn_shortText || "",
          };
        }).filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d.valid_date || ""));

        // Rezerva, če bi ARSO kdaj nehal pošiljati forecast24h: dnevni
        // ekstrem sestavimo iz 3- oz. 6-urnih terminov.
        const daysFromSlots = (props) => {
          const map = {};
          for (const day of props?.days ?? []) {
            for (const slot of day.timeline || []) {
              const d = day.date;
              if (!/^\d{4}-\d{2}-\d{2}$/.test(d || "")) continue;
              if (!map[d]) map[d] = { temps: [], slots: [] };
              const t = num(slot.t);
              if (t != null) map[d].temps.push(t);
              map[d].slots.push(slot);
            }
          }
          return Object.entries(map).sort((a, b) => (a[0] < b[0] ? -1 : 1)).map(([date, { temps, slots }]) => {
            // Opoldanski termin je najbolj reprezentativen za opis dneva.
            const noon = slots.find((s) => (s.valid || "").includes("T12:00"))
              || slots[Math.floor(slots.length / 2)] || slots[0] || {};
            return {
              valid_date: date,
              tmax: temps.length ? Math.max(...temps) : null,
              tmin: temps.length ? Math.min(...temps) : null,
              precip: null,
              shortFcst_sl: noon.clouds_shortText_wwsyn_shortText || noon.clouds_shortText || "",
            };
          });
        };

        const arsoLocations = ["Ljubno ob Savinji", "Gornji Grad", "Luče", "Celje"];
        for (const locName of arsoLocations) {
          const arsoUrl = "https://vreme.arso.gov.si/api/1.0/location/?location="
            + encodeURIComponent(locName) + "&lang=sl";
          try {
            const ctrl = new AbortController();
            const tid = setTimeout(() => ctrl.abort(), 8000);
            const r = await fetch(arsoUrl, {
              headers: {
                "User-Agent": "Mozilla/5.0",
                "Accept": "application/json,*/*",
                "Referer": "https://vreme.arso.gov.si/",
              },
              signal: ctrl.signal,
            });
            clearTimeout(tid);
            if (!r.ok) continue;
            const json = await r.json();
            const props24 = json?.forecast24h?.features?.[0]?.properties;
            let days = daysFrom24h(props24);
            let props = props24;
            if (!days.length) {
              props = json?.forecast6h?.features?.[0]?.properties
                || json?.forecast3h?.features?.[0]?.properties;
              days = daysFromSlots(props);
            }
            if (!days.length) continue;
            const loc = { title: props?.title || locName, name: props?.title || locName, id: props?.id };
            return new Response(JSON.stringify({ location: loc, days, source: arsoUrl }), {
              headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=1800" }
            });
          } catch (_) { continue; }
        }
        return new Response(JSON.stringify({ error: "ARSO napoved nedostopna" }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
      }

      // ── /arso-water ───────────────────────────────────────
      // ARSO hidrološke postaje vzdolž Savinje — vodostaj, pretok in
      // temperatura vode (temp_vode). Primarni vir je uradni ARSO XML, ki
      // dejansko vsebuje izmerjeno temperaturo vode; GeoJSON WebService je
      // rezervni vir (pogosto vrača prazno).
      if (path === "/arso-water") {
        // Referenčna lokacija (Rečica ob Savinji) za razvrščanje po bližini
        const REF_LAT = 46.3258, REF_LON = 14.9211;
        const dist2 = (lat, lon) => (lat - REF_LAT) ** 2 + (lon - REF_LON) ** 2;

        // ── Primarni vir: ARSO XML ──────────────────────────
        try {
          const ctrl = new AbortController();
          const tid = setTimeout(() => ctrl.abort(), 7000);
          const r = await fetch("https://www.arso.gov.si/xml/vode/hidro_podatki_zadnji.xml", {
            headers: { "User-Agent": "Mozilla/5.0", "Accept": "application/xml,text/xml,*/*", "Referer": "https://www.arso.gov.si/" },
            signal: ctrl.signal,
          });
          clearTimeout(tid);
          if (r.ok) {
            const xml = await r.text();
            const decode = (s) => (s || "")
              .replace(/&#x([0-9a-fA-F]+);/g, (_, h) => String.fromCharCode(parseInt(h, 16)))
              .replace(/&#(\d+);/g, (_, d) => String.fromCharCode(parseInt(d, 10)))
              .replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"');
            const field = (block, tag) => {
              const m = block.match(new RegExp("<" + tag + ">([\\s\\S]*?)</" + tag + ">"));
              return m ? decode(m[1]).trim() : null;
            };
            const num = (v) => (v == null || v === "" ? null : Number(v));
            const blocks = xml.match(/<postaja\b[\s\S]*?<\/postaja>/g) || [];
            const features = [];
            for (const b of blocks) {
              const lat = num((b.match(/wgs84_sirina="([\d.]+)"/) || [])[1]);
              const lon = num((b.match(/wgs84_dolzina="([\d.]+)"/) || [])[1]);
              if (lat == null || lon == null) continue;
              features.push({
                type: "Feature",
                geometry: { type: "Point", coordinates: [lon, lat] },
                properties: {
                  sifra: (b.match(/sifra="(\d+)"/) || [])[1] || null,
                  reka: field(b, "reka"),
                  merilno_mesto: field(b, "merilno_mesto"),
                  postaja: field(b, "ime_kratko") || field(b, "merilno_mesto"),
                  vodostaj: num(field(b, "vodostaj")),
                  pretok: num(field(b, "pretok")),
                  temperatura: num(field(b, "temp_vode")),
                  datum: field(b, "datum"),
                  // Uradni pragovi visokih voda ZA TO POSTAJO in ARSO-jeva
                  // lastna oznaka pretoka. Brez njih je vsaka ocena stanja
                  // umerjena na eno postajo in za ostale napačna: prvi prag
                  // je pri Solčavi 56 m³/s, pri Letušu 360.
                  vv1: num(field(b, "prvi_vv_pretok")),
                  vv2: num(field(b, "drugi_vv_pretok")),
                  vv3: num(field(b, "tretji_vv_pretok")),
                  znacilni: field(b, "pretok_znacilni"),
                },
              });
            }
            // Filter: v bližini Rečice, prednost rekam Savinjske doline
            const nearby = features.filter(f => {
              const [lon, lat] = f.geometry.coordinates;
              return lat > 46.0 && lat < 46.7 && lon > 14.3 && lon < 15.5;
            });
            const savinja = nearby.filter(f => /savinj/i.test(f.properties.reka || ""));
            // ?pritoki=1: vsa Savinja + znani pritoki (stran /vodostaj-savinje/, živa struga).
            // Od izvira proti Celju (po zemljepisni dolžini); brez omejitve na 6 postaj.
            if (url.searchParams.get("pritoki") === "1") {
              const normR = (s) => (s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
              const basin = nearby
                .filter(f => /savinj/i.test(f.properties.reka || "") || ARSO_PRITOKI.includes(normR(f.properties.reka)))
                .sort((a, b) => a.geometry.coordinates[0] - b.geometry.coordinates[0]);
              if (basin.length) {
                return new Response(JSON.stringify({ stations: basin, total: features.length, source: "arso-xml", pritoki: true }), {
                  headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=300" }
                });
              }
            }
            const out = (savinja.length ? savinja : nearby)
              .sort((a, b) => dist2(a.geometry.coordinates[1], a.geometry.coordinates[0])
                            - dist2(b.geometry.coordinates[1], b.geometry.coordinates[0]))
              .slice(0, 6);
            if (out.length) {
              return new Response(JSON.stringify({ stations: out, total: features.length, source: "arso-xml" }), {
                headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=300" }
              });
            }
          }
        } catch (_) { /* pade na GeoJSON rezervo */ }

        // ── Rezervni vir: GeoJSON WebService ────────────────
        const candidates = [
          "https://vode.arso.gov.si/hidWebService.aspx?POST_IZMERJENI_PODATKI_VODOSTAJ_GEOJSON_T=1&rb_Pq=Q%2CTW",
          "https://vode.arso.gov.si/hidWebService.aspx?POST_IZMERJENI_PODATKI_VODOSTAJ_GEOJSON_T=1&rb_Pq=Q",
          "https://vode.arso.gov.si/hidWebService.aspx?POST_IZMERJENI_PODATKI_VODOSTAJ_GEOJSON_T=1",
        ];
        for (const arsoUrl of candidates) {
          try {
            const ctrl = new AbortController();
            const tid = setTimeout(() => ctrl.abort(), 7000);
            const r = await fetch(arsoUrl, {
              headers: { "User-Agent": "Mozilla/5.0", "Accept": "application/json,*/*", "Referer": "https://vode.arso.gov.si/" },
              signal: ctrl.signal,
            });
            clearTimeout(tid);
            if (!r.ok) continue;
            const text = await r.text();
            // Try JSON parse
            let geojson;
            try { geojson = JSON.parse(text); } catch(_) { continue; }
            const features = geojson?.features || geojson?.Features || [];
            // Filter: near Rečica (lat 46.1–46.6, lon 14.4–15.4), prefer Savinja
            const nearby = features.filter(f => {
              const coords = f.geometry?.coordinates;
              if (!coords) return false;
              const [lon, lat] = coords;
              return lat > 46.0 && lat < 46.7 && lon > 14.3 && lon < 15.5;
            });
            const savinja = nearby.filter(f => {
              const p = f.properties || {};
              const txt = JSON.stringify(p).toLowerCase();
              return txt.includes("savinja") || txt.includes("mozirje") || txt.includes("letuš") || txt.includes("letus") || txt.includes("nazarje");
            });
            const out = (savinja.length ? savinja : nearby).slice(0, 6);
            if (!out.length) continue; // brez rezultatov → poskusi naslednji URL
            return new Response(JSON.stringify({ stations: out, total: features.length, source: arsoUrl }), {
              headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=300" }
            });
          } catch (_) { continue; }
        }
        return new Response(JSON.stringify({ stations: [], error: "ARSO vode nedostopen" }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
      }

      // ── /wu-nearby — bližnje WU postaje ──────────────────
      if (path === "/wu-nearby") {
        const lat = url.searchParams.get("lat") || "46.3258";
        const lon = url.searchParams.get("lon") || "14.9211";
        // Try v3 first (more reliable), then v2 fallback
        const urls = [
          `https://api.weather.com/v3/location/near?geocode=${lat},${lon}&product=pws&format=json&language=en-US&apiKey=${wuKey(env)}`,
          `https://api.weather.com/v2/pws/nearby?geocode=${lat},${lon}&format=json&units=m&apiKey=${wuKey(env)}`,
        ];
        for (const nearUrl of urls) {
          const ctrl = new AbortController();
          const tid = setTimeout(() => ctrl.abort(), 8000);
          try {
            const r = await fetch(nearUrl, { signal: ctrl.signal }).finally(() => clearTimeout(tid));
            if (!r.ok) continue;
            const data = await r.json();
            // Normalize: extract station list from either v3 or v2 format
            const loc = data.location || {};
            const ids = loc.stationIdentifier || loc.stationId || [];
            if (!ids.length) continue;
            return new Response(JSON.stringify(data), {
              headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=300" }
            });
          } catch (_) { continue; }
        }
        return new Response(JSON.stringify({ error: "WU nearby nedostopen", _debug: "tried v3+v2" }), {
          status: 502, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
      }

      // ── /wu-station-history?id=XXX — 7-dnevna zgodovina ─────────
      if (path === "/wu-station-history") {
        const stationId = url.searchParams.get("id");
        if (!stationId) return new Response(JSON.stringify({ error: "id required" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        const histUrl = `https://api.weather.com/v2/pws/observations/daily/7day?stationId=${stationId}&format=json&units=m&apiKey=${wuKey(env)}&numericPrecision=decimal`;
        const ctrl = new AbortController();
        const tid = setTimeout(() => ctrl.abort(), 8000);
        try {
          const r = await fetch(histUrl, { signal: ctrl.signal }).finally(() => clearTimeout(tid));
          const data = await r.json();
          return new Response(JSON.stringify(data), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=3600" }
          });
        } catch (e) {
          return new Response(JSON.stringify({ error: e.message }), {
            status: 502, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
          });
        }
      }

      // ── /wu-station?id=XXX — trenutni podatki za poljubno postajo ──
      if (path === "/wu-station") {
        const stationId = url.searchParams.get("id");
        if (!stationId) return new Response(JSON.stringify({ error: "id required" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        const stUrl = `https://api.weather.com/v2/pws/observations/current?stationId=${stationId}&format=json&units=m&apiKey=${wuKey(env)}&numericPrecision=decimal`;
        const ctrl = new AbortController();
        const tid = setTimeout(() => ctrl.abort(), 8000);
        try {
          const r = await fetch(stUrl, { signal: ctrl.signal }).finally(() => clearTimeout(tid));
          const data = await r.json();
          return new Response(JSON.stringify(data), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=300" }
          });
        } catch (e) {
          return new Response(JSON.stringify({ error: e.message }), {
            status: 502, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
          });
        }
      }

      // ── /feedback ─────────────────────────────────────────
      // GET  ?date=YYYY-MM-DD → { items, stats: { day: { avg, count }, total } }
      // POST { rating, comment, author, forecast, date? } → { ok: true }
      // Storage: feedback/items.json in PHOTOS_R2
      if (path === "/feedback") {
        const r2 = env?.PHOTOS_R2;

        async function _fbRead() {
          if (!r2) return [];
          try {
            const obj = await r2.get("feedback/items.json");
            if (!obj) return [];
            return JSON.parse(await obj.text());
          } catch (_) { return []; }
        }

        async function _fbWrite(items) {
          if (!r2) return;
          await r2.put("feedback/items.json", JSON.stringify(items), {
            httpMetadata: { contentType: "application/json" }
          });
        }

        if (request.method === "GET") {
          const items = await _fbRead();
          const reqDate = url.searchParams.get("date") || new Date().toISOString().slice(0, 10);
          const dayItems = items.filter(i => i.date === reqDate);
          const dayAvg = dayItems.length
            ? dayItems.reduce((s, i) => s + i.rating, 0) / dayItems.length
            : null;
          return new Response(JSON.stringify({
            items: items.slice(0, 60),
            stats: { day: { avg: dayAvg, count: dayItems.length, date: reqDate }, total: items.length }
          }), { headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" } });
        }

        if (request.method === "POST") {
          if (!r2) return new Response(JSON.stringify({ error: "Shramba ni dosegljiva" }), {
            status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
          });
          let body;
          try { body = await request.json(); } catch (_) {
            return new Response(JSON.stringify({ error: "Napačni podatki" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          const rating = parseInt(body.rating);
          if (!rating || rating < 1 || rating > 5) {
            return new Response(JSON.stringify({ error: "Ocena mora biti med 1 in 5" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          // Allow rating for past 2 days; reject anything older
          const nowDate = new Date().toISOString().slice(0, 10);
          const minDate = new Date(); minDate.setDate(minDate.getDate() - 2);
          const minStr  = minDate.toISOString().slice(0, 10);
          const entryDate = (body.date && /^\d{4}-\d{2}-\d{2}$/.test(body.date) && body.date >= minStr)
            ? body.date : nowDate;
          const entry = {
            id: crypto.randomUUID().split("-")[0],
            ts: new Date().toISOString(),
            date: entryDate,
            rating,
            comment: (body.comment || "").slice(0, 300),
            author: (body.author || "Anonimno").slice(0, 60),
            forecast: (body.forecast || "").slice(0, 100),
          };
          const items = await _fbRead();
          items.unshift(entry);
          await _fbWrite(items.slice(0, 200));
          return new Response(JSON.stringify({ ok: true }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
          });
        }
      }

      // ── /observations ──────────────────────────────────────
      // GET  → { counts: {soncno:3, dezuje:1, …}, total, updatedAt }
      // POST { type } → { ok: true }
      // Items expire after 3h; stored in R2 as feedback/observations.json
      if (path === "/observations") {
        const r2 = env?.PHOTOS_R2;
        const OBS_TYPES = ['soncno','oblacno','dezuje','nevihta','megleno','snezi','vetrovno'];
        const OBS_TTL   = 3 * 3600 * 1000;

        async function _obsRead() {
          if (!r2) return [];
          try {
            const obj = await r2.get("feedback/observations.json");
            if (!obj) return [];
            return JSON.parse(await obj.text());
          } catch (_) { return []; }
        }

        // Groba lokacija (za zasebnost zaokrožena na ~1.1 km) — samo znotraj Zgornje Savinjske / Slovenije
        const SI_BOUNDS = { latMin: 45.3, latMax: 47.0, lonMin: 13.2, lonMax: 16.7 };
        function _obsCoord(body) {
          const lat = Number(body?.lat), lon = Number(body?.lon);
          if (!Number.isFinite(lat) || !Number.isFinite(lon)) return null;
          if (lat < SI_BOUNDS.latMin || lat > SI_BOUNDS.latMax || lon < SI_BOUNDS.lonMin || lon > SI_BOUNDS.lonMax) return null;
          return { lat: Math.round(lat * 100) / 100, lon: Math.round(lon * 100) / 100 };
        }

        if (request.method === "GET") {
          const all   = await _obsRead();
          const now   = Date.now();
          const fresh = all.filter(i => now - new Date(i.ts).getTime() < OBS_TTL);
          const counts = {};
          OBS_TYPES.forEach(t => { counts[t] = 0; });
          fresh.forEach(i => { if (counts[i.type] !== undefined) counts[i.type]++; });
          const reports = fresh
            .filter(i => i.lat != null && i.lon != null)
            .map(i => ({ type: i.type, lat: i.lat, lon: i.lon, ts: i.ts }));
          return new Response(JSON.stringify({ counts, total: fresh.length, reports, updatedAt: new Date().toISOString() }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" }
          });
        }

        if (request.method === "POST") {
          if (!r2) return new Response(JSON.stringify({ error: "Shramba ni dosegljiva" }), {
            status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
          });
          let body;
          try { body = await request.json(); } catch (_) {
            return new Response(JSON.stringify({ error: "Napačni podatki" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          if (!body || typeof body !== "object" || !OBS_TYPES.includes(body.type)) {
            return new Response(JSON.stringify({ error: "Neznana vrsta opazovanja" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          // Opažanja so javna in štejejo v števce na strani: brez omejitve po IP bi jih en naslov izrinil (shramba hrani 500).
          if (await _ipLimited(env, request, "obs_rl", 10, 3600)) {
            return new Response(JSON.stringify({ error: "Preveč opažanj v kratkem času — poskusi kasneje" }), { status: 429, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          const coord = _obsCoord(body);
          const all   = await _obsRead();
          const now   = Date.now();
          const fresh = all.filter(i => now - new Date(i.ts).getTime() < 6 * 3600 * 1000);
          fresh.unshift({ type: body.type, ts: new Date().toISOString(), ...(coord || {}) });
          await r2.put("feedback/observations.json", JSON.stringify(fresh.slice(0, 500)), {
            httpMetadata: { contentType: "application/json" }
          });
          return new Response(JSON.stringify({ ok: true }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
          });
        }
      }

      // ── Gobji alarm: dnevni klic iz gobe-forecast.yml (po /premium/data) ──
      //   POST /gobe/alarm-notify  Bearer PREMIUM_SYNC_KEY
      if (path === "/gobe/alarm-notify" && request.method === "POST") {
        const secret = env.PREMIUM_SYNC_KEY;
        const auth = request.headers.get("Authorization") || "";
        const j = (o, st) => new Response(JSON.stringify(o), { status: st || 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        if (!secret || !_safeEq(auth, `Bearer ${secret}`)) return j({ error: "Nedovoljeno" }, 401);
        const digest = await env.COUNTER_KV?.get("premium:today", { type: "json" });
        if (!digest) return j({ error: "Ni podatkov" }, 503);
        return j({ ok: true, ...(await _gobeAlarmNotify(env, digest)) });
      }

      // ── Gobarska opažanja (crowdsourced sightings) ───────────
      // Ločeno od "Gobarjev dnevnik" v app-u gobarske strani (ta je izrecno
      // zaseben, samo localStorage — glej CLAUDE.md). Opažanje je namenoma
      // vedno javno: bralec pove, katero vrsto je dejansko našel, kje (eno od
      // znanih nabiralnih območij modela, NE GPS — nabiralci so zaščitniški
      // do točnih lokacij) in koliko, drugi obiskovalci in kasneje model to
      // vidijo kot dodaten, resničen signal poleg izračunanega indeksa.
      // Isti R2/feedback vzorec kot /observations in /blog-comments zgoraj
      // (honeypot, dedup, kapica na dolžino seznama) — samo zbiranje in
      // prikaz za zdaj, brez povratne vezave v gobe_model.py (ta pride šele,
      // ko se nabere dovolj podatkov).
      //   GET  /gobe/opazovanja?dni=14 → { opazovanja:[…], total, updatedAt }
      //   POST /gobe/opazovanje { vrsta, obmocje, kolicina, opomba?, website? }
      if (path === "/gobe/opazovanja" || path === "/gobe/opazovanje") {
        const r2 = env?.PHOTOS_R2;
        // Lokalna _json() — ni v skupnem obsegu na tem mestu v datoteki
        // (obstaja samo znotraj poznejših /premium/* blokov).
        function _json(obj, status) {
          return new Response(JSON.stringify(obj), { status: status || 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        const OPZ_KEY = "feedback/gobe-opazovanja.json";
        const OPZ_MAX_DNI = 30;       // dlje od tega se opažanje ne šteje več kot "nedavno"
        const OPZ_STORE_CAP = 1000;   // koliko vnosov obdržimo v datoteki (ne vseh se vrne)
        const OPZ_LIST_CAP = 200;     // koliko jih vrne GET
        const KOLICINE = ["posamezno", "nekaj", "obilo", "nic"]; // "nic" = iskal sem, a nisem našel (negativen podatek)

        async function _opzRead() {
          if (!r2) return [];
          try {
            const obj = await r2.get(OPZ_KEY);
            if (!obj) return [];
            return JSON.parse(await obj.text());
          } catch (_) { return []; }
        }

        if (path === "/gobe/opazovanja" && request.method === "GET") {
          const dni = Math.min(OPZ_MAX_DNI, Math.max(1, parseInt(url.searchParams.get("dni")) || 14));
          const all = await _opzRead();
          const now = Date.now();
          const fresh = all.filter(i => now - new Date(i.ts).getTime() < dni * 86400000);
          const pub = fresh.slice(0, OPZ_LIST_CAP).map(i => ({
            id: i.id, ts: i.ts, vrsta: i.vrsta, obmocje: i.obmocje, kolicina: i.kolicina, opomba: i.opomba || null
          }));
          return _json({ opazovanja: pub, total: fresh.length, updatedAt: new Date().toISOString() });
        }

        if (path === "/gobe/opazovanje" && request.method === "POST") {
          if (!r2) return _json({ error: "Shramba ni dosegljiva" }, 503);
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          if (!body || typeof body !== "object") return _json({ error: "Napačni podatki" }, 400);
          if (body.website) return _json({ ok: true }); // honeypot — boti izpolnijo skrito polje

          const vrsta = String(body.vrsta || "").trim().slice(0, 60);
          const obmocje = String(body.obmocje || "").trim().slice(0, 80);
          const kolicina = KOLICINE.includes(body.kolicina) ? body.kolicina : null;
          const opomba = String(body.opomba || "").trim().slice(0, 200);
          if (!vrsta || !obmocje || !kolicina) {
            return _json({ error: "Izberi vrsto, območje in količino" }, 400);
          }

          // Blag ščit pred skriptnim poplavljanjem — isto načelo kot
          // premium_login_rl zgoraj (per-IP, ne per-email, ker opažanje ne
          // zahteva e-naslova).
          const kv = env?.COUNTER_KV;
          if (kv) {
            const ip = request.headers.get("CF-Connecting-IP") || "unknown";
            const rlKey = "gobe_obs_rl:" + ip;
            const count = parseInt((await kv.get(rlKey)) || "0") || 0;
            if (count >= 20) return _json({ error: "Preveč opažanj v kratkem času — poskusi kasneje" }, 429);
            await kv.put(rlKey, String(count + 1), { expirationTtl: 3600 });
          }

          const all = await _opzRead();
          const now = Date.now();
          // Isti dvojni-klik ščit kot pri /blog-comments: enak vnos v zadnji minuti.
          const dup = all.some(i => i.vrsta === vrsta && i.obmocje === obmocje && i.kolicina === kolicina
            && (now - new Date(i.ts).getTime()) < 60000);
          if (dup) return _json({ ok: true });

          const entry = { id: crypto.randomUUID().split("-")[0], ts: new Date().toISOString(),
            vrsta, obmocje, kolicina, opomba: opomba || undefined };
          all.unshift(entry);
          await r2.put(OPZ_KEY, JSON.stringify(all.slice(0, OPZ_STORE_CAP)), {
            httpMetadata: { contentType: "application/json" }
          });
          return _json({ ok: true, opazovanje: entry });
        }
      }

      // ── Anketa obiskovalcev (popup od 2. obiska, 22. 10. 2026) ──
      // Anonimno: ne shranimo IP ne user-agenta (IP je samo v KV števcu omejitve, TTL 1 h).
      // Javnega branja ni — rezultate bere samo admin (Bearer DELETE_SECRET).
      //   POST /anketa            { q1?, q2?, q3?, q4?, q5?, website? }
      //   GET  /anketa/rezultati  → admin
      // ANKETA_Q1/Q2/Q3/Q5 so namerna podvojitev z SURVEY_OPTS v app.js (preverja tools/test_parity.py).
      if (path === "/anketa" || path === "/anketa/rezultati") {
        const r2 = env?.PHOTOS_R2;
        function _json(obj, status) {
          return new Response(JSON.stringify(obj), { status: status || 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" } });
        }
        const AN_KEY = "feedback/anketa.json";
        const AN_STORE_CAP = 2000;
        const ANKETA_Q1 = ["trenutno", "napoved", "gobe", "nevihte", "crnivec", "drugo"];
        const ANKETA_Q2 = ["trenutno", "napoved", "radar", "gobe", "nevihte", "crnivec", "igre", "drugo"];
        const ANKETA_Q3 = ["google", "facebook", "instagram", "prijatelj", "drugo"];
        const ANKETA_Q5 = ["android", "iphone", "oba", "ne"];   // ali si želi aplikacijo

        async function _anRead() {
          if (!r2) return [];
          try {
            const obj = await r2.get(AN_KEY);
            if (!obj) return [];
            return JSON.parse(await obj.text());
          } catch (_) { return []; }
        }

        if (path === "/anketa" && request.method === "POST") {
          if (!r2) return _json({ error: "Shramba ni dosegljiva" }, 503);
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          if (!body || typeof body !== "object") return _json({ error: "Napačni podatki" }, 400);
          if (body.website) return _json({ ok: true }); // honeypot
          const q1 = ANKETA_Q1.includes(body.q1) ? body.q1 : undefined;
          const q2 = ANKETA_Q2.includes(body.q2) ? body.q2 : undefined;
          const q3 = ANKETA_Q3.includes(body.q3) ? body.q3 : undefined;
          const q5 = ANKETA_Q5.includes(body.q5) ? body.q5 : undefined;
          const q4 = (typeof body.q4 === "string" ? body.q4 : "").trim().slice(0, 300) || undefined;
          if (!q1 && !q2 && !q3 && !q4 && !q5) return _json({ error: "Odgovori vsaj na eno vprašanje" }, 400);

          const kv = env?.COUNTER_KV;
          if (kv) {
            const ip = request.headers.get("CF-Connecting-IP") || "unknown";
            const rlKey = "anketa_rl:" + ip;
            const count = parseInt((await kv.get(rlKey)) || "0") || 0;
            if (count >= 5) return _json({ error: "Preveč odgovorov v kratkem času — poskusi kasneje" }, 429);
            await kv.put(rlKey, String(count + 1), { expirationTtl: 3600 });
          }
          const all = await _anRead();
          const now = Date.now();
          const dup = all.some(i => i.q1 === q1 && i.q2 === q2 && i.q3 === q3 && i.q4 === q4 && i.q5 === q5
            && (now - new Date(i.ts).getTime()) < 60000);
          if (dup) return _json({ ok: true });
          all.unshift({ id: crypto.randomUUID().split("-")[0], ts: new Date().toISOString(), v: "2026-10", q1, q2, q3, q4, q5 });
          await r2.put(AN_KEY, JSON.stringify(all.slice(0, AN_STORE_CAP)), { httpMetadata: { contentType: "application/json" } });
          return _json({ ok: true });
        }

        if (path === "/anketa/rezultati" && request.method === "GET") {
          // Isti zaklep kot galerija in poročila o neurjih (gal_admin_fail:<ip>).
          const secret = env.DELETE_SECRET;
          const auth = request.headers.get("Authorization") || "";
          let okAdmin = false;
          if (secret) {
            const kv = env.COUNTER_KV;
            const ip = request.headers.get("CF-Connecting-IP") || "unknown";
            const lockKey = "gal_admin_fail:" + ip;
            if (kv) {
              const fails = parseInt((await kv.get(lockKey)) || "0") || 0;
              if (fails < 8) {
                if (_safeEq(auth, "Bearer " + secret)) { await kv.delete(lockKey); okAdmin = true; }
                else await kv.put(lockKey, String(fails + 1), { expirationTtl: 900 });
              }
            } else okAdmin = _safeEq(auth, "Bearer " + secret);
          }
          if (!okAdmin) return _json({ error: "Nepooblaščen dostop" }, 401);
          return _json({ odgovori: await _anRead() });
        }
      }

      // ── Zbor Rečiški pobi: dnevnik zamud (Zamudometer, /reciskipobi/, 25. 11. 2026) ──
      // Zasebno orodje zbora: VSI klici zahtevajo geslo zbora (Bearer ZBOR_GESLO). Brez nastavljene skrivnosti je
      // vse zaprto (503), nikoli odprto. Stran je javna datoteka, podatki so samo za strežnikom. IP in user-agent se
      // ne shranita (IP je samo v KV števcu zaklepa/omejitve). Zaklep po IP: 10 napačnih gesel → 15 min.
      //   GET  /zbor/zamude    → { zapisi: [...] }  (najnovejši prvi)
      //   POST /zbor/zamuda    { kdo, zakaj, datum, dogodek, minute, izostal?, kazen?, website? }
      //                        ali { tip:"pravocasen", kdo, datum, dogodek } (pohvala: brez minut in izgovora, en zapis na osebo/dan/dogodek)
      //   POST /zbor/izbrisi   { id }
      //   POST /zbor/placilo   { ids:[id,…] (največ 50), placano:true|false }  (kazenska blagajna: kazen poravnana ali spet odprta)
//   GET  /zbor/dogodki   → { dogodki: [...] }  (prihajajoči termini: najbližji prvi; 28. 11. 2026)
//   POST /zbor/dogodek   { dogodek, datum, ura:"HH:MM", kje?, opomba?, website? }  (en termin na datum + dogodek + uro; datum ni v preteklosti)
//   POST /zbor/dogodek-izbrisi { id }
      // ZBOR_DOGODKI je namerna podvojitev z izbirnikom dogodka v reciskipobi/index.html (preverja tools/test_zbor.mjs).
      if (path === "/zbor/zamude" || path === "/zbor/zamuda" || path === "/zbor/izbrisi" || path === "/zbor/placilo"
          || path === "/zbor/dogodki" || path === "/zbor/dogodek" || path === "/zbor/dogodek-izbrisi") {
        const r2 = env?.PHOTOS_R2;
        function _json(obj, status) {
          return new Response(JSON.stringify(obj), { status: status || 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" } });
        }
        const ZB_KEY = "feedback/zbor-zamude.json";
        const ZB_STORE_CAP = 3000;
        const ZB_DOG_KEY = "feedback/zbor-dogodki.json";   // prihajajoči termini (vaje, nastopi …), ločeno od dnevnika zamud
        const ZB_DOG_CAP = 200;
        const ZB_FAIL_MAX = 10;
        const ZBOR_DOGODKI = ["vaja", "nastop", "gostovanje", "druzenje"];

        const zbGeslo = env.ZBOR_GESLO;
        if (!zbGeslo) return _json({ error: "Geslo zbora še ni nastavljeno na strežniku" }, 503);
        const zbKv = env.COUNTER_KV;
        const zbAuth = request.headers.get("Authorization") || "";
        let zbOk = false;
        if (zbKv) {
          const zbLock = "zbor_fail:" + (request.headers.get("CF-Connecting-IP") || "unknown");
          const fails = parseInt((await zbKv.get(zbLock)) || "0") || 0;
          if (fails < ZB_FAIL_MAX) {
            if (_safeEq(zbAuth, "Bearer " + zbGeslo)) { if (fails) await zbKv.delete(zbLock); zbOk = true; }
            else await zbKv.put(zbLock, String(fails + 1), { expirationTtl: 900 });
          }
        } else zbOk = _safeEq(zbAuth, "Bearer " + zbGeslo);
        if (!zbOk) return _json({ error: "Napačno geslo (po preveč poskusih počakaj 15 minut)" }, 401);
        if (!r2) return _json({ error: "Shramba ni dosegljiva" }, 503);

        // null = shramba obstaja, a ni berljiva: nikoli je ne prepišemo z praznim seznamom.
        async function _zbRead(key) {
          try {
            const obj = await r2.get(key || ZB_KEY);
            if (!obj) return [];
            const v = JSON.parse(await obj.text());
            return Array.isArray(v) ? v : null;
          } catch (_) { return null; }
        }
        async function _zbWrite(all, key, cap) {
          await r2.put(key || ZB_KEY, JSON.stringify(all.slice(0, cap || ZB_STORE_CAP)), { httpMetadata: { contentType: "application/json" } });
        }
        const expected = { "/zbor/zamude": "GET", "/zbor/zamuda": "POST", "/zbor/izbrisi": "POST", "/zbor/placilo": "POST",
          "/zbor/dogodki": "GET", "/zbor/dogodek": "POST", "/zbor/dogodek-izbrisi": "POST" }[path];
        if (request.method !== expected) return _json({ error: "Metoda ni dovoljena" }, 405);

        if (path === "/zbor/zamude") {
          const all = await _zbRead();
          if (!all) return _json({ error: "Shramba je poškodovana" }, 500);
          return _json({ zapisi: all });
        }

        if (path === "/zbor/dogodki") {
          const all = await _zbRead(ZB_DOG_KEY);
          if (!all) return _json({ error: "Shramba je poškodovana" }, 500);
          return _json({ dogodki: all.slice().sort((a, b) => (a.datum + a.ura).localeCompare(b.datum + b.ura)) });
        }

        let body;
        try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
        if (!body || typeof body !== "object") return _json({ error: "Napačni podatki" }, 400);

        if (path === "/zbor/izbrisi") {
          const id = typeof body.id === "string" ? body.id : "";
          const all = await _zbRead();
          if (!all) return _json({ error: "Shramba je poškodovana" }, 500);
          const rest = all.filter(i => i.id !== id);
          if (!id || rest.length === all.length) return _json({ error: "Zapisa ni" }, 404);
          await _zbWrite(rest);
          return _json({ ok: true, ostalo: rest.length });
        }

        if (path === "/zbor/dogodek-izbrisi") {
          const id = typeof body.id === "string" ? body.id : "";
          const all = await _zbRead(ZB_DOG_KEY);
          if (!all) return _json({ error: "Shramba je poškodovana" }, 500);
          const rest = all.filter(i => i.id !== id);
          if (!id || rest.length === all.length) return _json({ error: "Termina ni" }, 404);
          await _zbWrite(rest, ZB_DOG_KEY, ZB_DOG_CAP);
          return _json({ ok: true, ostalo: rest.length });
        }

        if (path === "/zbor/dogodek") {
          if (body.website) return _json({ ok: true }); // honeypot
          const cl = (s, max) => (typeof s === "string" ? s.replace(/\s+/g, " ").trim().slice(0, max) : "");
          const datum = typeof body.datum === "string" ? body.datum : "";
          const dObj = /^\d{4}-\d{2}-\d{2}$/.test(datum) ? new Date(datum + "T00:00:00Z") : null;
          if (!dObj || isNaN(dObj) || dObj.toISOString().slice(0, 10) !== datum) return _json({ error: "Datum ni veljaven" }, 400);
          if (datum < _ljDatum()) return _json({ error: "Ta datum je že mimo" }, 400);
          if (datum > new Date(Date.now() + 730 * 86400000).toISOString().slice(0, 10)) return _json({ error: "Datum je predaleč" }, 400);
          if (!ZBOR_DOGODKI.includes(body.dogodek)) return _json({ error: "Neznan dogodek" }, 400);
          const ura = typeof body.ura === "string" ? body.ura : "";
          if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(ura)) return _json({ error: "Ura mora biti oblike 15:00" }, 400);
          if (await _ipLimited(env, request, "zbor_rl", 60, 3600)) return _json({ error: "Preveč vnosov v kratkem času — poskusi kasneje" }, 429);
          const all = await _zbRead(ZB_DOG_KEY);
          if (!all) return _json({ error: "Shramba je poškodovana" }, 500);
          if (all.some(i => i.datum === datum && i.dogodek === body.dogodek && i.ura === ura)) return _json({ ok: true });
          const entry = { id: crypto.randomUUID().split("-")[0], ts: new Date().toISOString(), dogodek: body.dogodek, datum, ura };
          const kje = cl(body.kje, 60), opomba = cl(body.opomba, 140);
          if (kje) entry.kje = kje;
          if (opomba) entry.opomba = opomba;
          // pretekle termine (starejše od 14 dni) ob vsakem zapisu odrežemo; zapisi zamud so ločeni in se ne brišejo
          const meja = new Date(Date.now() - 14 * 86400000).toISOString().slice(0, 10);
          const ostali = all.filter(i => i.datum >= meja);
          ostali.push(entry);
          await _zbWrite(ostali, ZB_DOG_KEY, ZB_DOG_CAP);
          return _json({ ok: true, dogodek: entry });
        }

        if (path === "/zbor/placilo") {
          const ids = Array.isArray(body.ids) ? body.ids.filter(x => typeof x === "string" && x) : [];
          if (!ids.length || ids.length > 50 || typeof body.placano !== "boolean") return _json({ error: "Napačni podatki" }, 400);
          if (await _ipLimited(env, request, "zbor_rl", 60, 3600)) return _json({ error: "Preveč vnosov v kratkem času — poskusi kasneje" }, 429);
          const all = await _zbRead();
          if (!all) return _json({ error: "Shramba je poškodovana" }, 500);
          const set = new Set(ids), ts = new Date().toISOString();
          let n = 0;
          for (const i of all) {
            if (!set.has(i.id) || i.tip === "pravocasen") continue;   // pohvala nima kazni
            if (body.placano) { i.placano = true; i.placanoTs = ts; } else { delete i.placano; delete i.placanoTs; }
            n++;
          }
          if (!n) return _json({ error: "Zapisa ni" }, 404);
          await _zbWrite(all);
          return _json({ ok: true, spremenjenih: n });
        }

        // POST /zbor/zamuda
        if (body.website) return _json({ ok: true }); // honeypot
        const clean = (s, max) => (typeof s === "string" ? s.replace(/\s+/g, " ").trim().slice(0, max) : "");
        const kdo = clean(body.kdo, 40), zakaj = clean(body.zakaj, 200), kazen = clean(body.kazen, 140);
        const pravocasen = body.tip === "pravocasen";
        if (!kdo) return _json({ error: pravocasen ? "Vpiši, kdo je bil pravočasen" : "Vpiši, kdo je zamudil" }, 400);
        if (!pravocasen && !zakaj) return _json({ error: "Brez izgovora ni zapisa" }, 400);
        const datum = typeof body.datum === "string" ? body.datum : "";
        const dObj = /^\d{4}-\d{2}-\d{2}$/.test(datum) ? new Date(datum + "T00:00:00Z") : null;
        const najpozneje = new Date(Date.now() + 2 * 86400000).toISOString().slice(0, 10);   // rezerva za časovni pas
        if (!dObj || isNaN(dObj) || dObj.toISOString().slice(0, 10) !== datum || datum < "2020-01-01" || datum > najpozneje)
          return _json({ error: "Datum ni veljaven" }, 400);
        if (!ZBOR_DOGODKI.includes(body.dogodek)) return _json({ error: "Neznan dogodek" }, 400);
        const izostal = !pravocasen && body.izostal === true;
        const minute = (izostal || pravocasen) ? 0 : Math.round(Number(body.minute));
        if (!izostal && !pravocasen && !(minute >= 1 && minute <= 240)) return _json({ error: "Zamuda mora biti od 1 do 240 minut" }, 400);

        if (await _ipLimited(env, request, "zbor_rl", 60, 3600)) return _json({ error: "Preveč vnosov v kratkem času — poskusi kasneje" }, 429);
        const all = await _zbRead();
        if (!all) return _json({ error: "Shramba je poškodovana" }, 500);
        const now = Date.now();
        const dup = pravocasen
          // pohvala: ena na osebo, dan in dogodek (brez časovnega okna: dvakrat pravočasen na isti vaji ni mogoč)
          ? all.some(i => i.tip === "pravocasen" && i.kdo.toLowerCase() === kdo.toLowerCase() && i.datum === datum && i.dogodek === body.dogodek)
          : all.some(i => i.tip !== "pravocasen" && i.kdo.toLowerCase() === kdo.toLowerCase() && i.datum === datum && i.dogodek === body.dogodek
            && i.zakaj === zakaj && i.minute === minute && (now - new Date(i.ts).getTime()) < 60000);
        if (dup) return _json({ ok: true });
        const entry = { id: crypto.randomUUID().split("-")[0], ts: new Date().toISOString(), kdo, datum, dogodek: body.dogodek, minute, izostal, zakaj };
        if (pravocasen) { entry.tip = "pravocasen"; entry.zakaj = ""; }
        else if (kazen) entry.kazen = kazen;
        all.unshift(entry);
        await _zbWrite(all);
        return _json({ ok: true, zapis: entry });
      }

      // ── Anonimno štetje iger 365-0 (/365-0/, 8. 11. 2026) ──
      // Igra ob začetku in koncu igre pove, katera tema je bila, ali je dnevna ali poljubna in (ob koncu) ocena.
      // Brez oznake igralca, brez IP (ta je samo v KV števcu omejitve, TTL 1 h), strežnik hrani samo vsote za mesec.
      // Vsote so PRIBLIŽNE: KV ni atomaren, vzporedni zapisi izgubijo kak poziv. Namen je uravnoteženje igre, ne obračun.
      //   POST /365-0/stat   { ev:"start"|"finish", mode:"daily"|"endless", chase, grade?, rerolls? }
//                      ali { ev, mode:"mystery", points? } za dnevno uganko (brez teme)
      //   GET  /365-0/stat?mesec=YYYY-MM  → admin (Bearer DELETE_SECRET): { mesec, stevci:{ "start.daily.sun": n, … } }
      // G365_CHASES/G365_GRADES sta namerna podvojitev z 365-0-game/src/engine (chase.ts, grades.ts):
      // preverja ju tools/test_g365_stat.mjs.
      if (path === "/365-0/stat") {
        const G365_CHASES = ["sun", "snow", "rain", "storm", "heat"];
        const G365_GRADES = ["stormbound", "umbrella-carrier", "drizzle-dodger", "fair-weather-friend", "sun-chaser", "climate-sage", "perfect-forecast"];
        const hdr = { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" };
        const out = (obj, status) => new Response(JSON.stringify(obj), { status: status || 200, headers: hdr });
        const kv = env?.COUNTER_KV;
        if (!kv) return out({ error: "Shramba ni dosegljiva" }, 503);

        if (request.method === "POST") {
          let body;
          try { body = JSON.parse(await request.text()); } catch (_) { return out({ error: "Napačni podatki" }, 400); }
          if (!body || typeof body !== "object" || Array.isArray(body)) return out({ error: "Napačni podatki" }, 400);
          const { ev, mode, chase } = body;
          // Dnevna uganka (»Kje je to bilo?«) nima teme: štejeta se samo začetek/konec in točke 0-4.
          const mystery = mode === "mystery";
          if ((ev !== "start" && ev !== "finish") || (mode !== "daily" && mode !== "endless" && !mystery) || (!mystery && !G365_CHASES.includes(chase))) {
            return out({ error: "Napačni podatki" }, 400);
          }
          if (await _ipLimited(env, request, "g365_rl", 120, 3600)) return out({ error: "Preveč zahtev v kratkem času" }, 429);
          const inc = mystery ? { [ev + ".mystery"]: 1 } : { [ev + "." + mode + "." + chase]: 1 };
          if (ev === "finish") {
            if (mystery) {
              const pts = Number(body.points);
              if (Number.isInteger(pts) && pts >= 0 && pts <= 4) inc["points.mystery." + pts] = 1;
            } else {
              if (G365_GRADES.includes(body.grade)) inc["grade." + mode + "." + chase + "." + body.grade] = 1;
              const rr = Number(body.rerolls);
              if (Number.isInteger(rr) && rr >= 0 && rr <= 12) inc["rerolls." + mode + "." + chase] = rr;
            }
          }
          const key = "g365:" + _ljDatum().slice(0, 7);
          let counts = {};
          try { counts = JSON.parse((await kv.get(key)) || "{}") || {}; } catch (_) { counts = {}; }
          for (const [k, n] of Object.entries(inc)) counts[k] = (counts[k] || 0) + n;
          await kv.put(key, JSON.stringify(counts));
          return out({ ok: true });
        }

        if (request.method === "GET") {
          // Isti zaklep kot galerija, anketa in poročila o neurjih (gal_admin_fail:<ip>).
          const secret = env.DELETE_SECRET;
          const auth = request.headers.get("Authorization") || "";
          let okAdmin = false;
          if (secret) {
            const ip = request.headers.get("CF-Connecting-IP") || "unknown";
            const lockKey = "gal_admin_fail:" + ip;
            const fails = parseInt((await kv.get(lockKey)) || "0") || 0;
            if (fails < 8) {
              if (_safeEq(auth, "Bearer " + secret)) { await kv.delete(lockKey); okAdmin = true; }
              else await kv.put(lockKey, String(fails + 1), { expirationTtl: 900 });
            }
          }
          if (!okAdmin) return out({ error: "Nepooblaščen dostop" }, 401);
          const mesec = /^\d{4}-\d{2}$/.test(url.searchParams.get("mesec") || "") ? url.searchParams.get("mesec") : _ljDatum().slice(0, 7);
          let stevci = {};
          try { stevci = JSON.parse((await kv.get("g365:" + mesec)) || "{}") || {}; } catch (_) { stevci = {}; }
          return out({ mesec, stevci });
        }
      }

      // ── Povpraševanja podjetij (/podjetja/, 30. 10. 2026) ──────
      // Obrazec »Zahtevajte ponudbo po meri«. Vsebuje osebne podatke (kontakt), zato:
      // brez IP in user-agenta v zapisu, branje samo z Bearer DELETE_SECRET (zaklep po IP),
      // e-obvestilo lastniku prek Resend (isti vzorec kot /blog-comments).
      //   POST /api/povprasevanje  { firma, kraj, dejavnost, postaj, spremljati[], wifi, opomba?,
      //                              kontakt, soglasje:true, t (ms od izrisa), website (honeypot),
      //                              paket?, povezava?, segment?, utm_*?, fbclid? }
      //   GET  /api/povprasevanje  → admin
      // POV_* so namerna podvojitev z obrazcem (tools/generate_podjetja_page.py); preverja jih
      // tools/test_podjetja.py.
      if (path === "/api/povprasevanje") {
        const r2 = env?.PHOTOS_R2;
        function _json(obj, status) {
          return new Response(JSON.stringify(obj), { status: status || 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" } });
        }
        const POV_KEY = "feedback/povprasevanja.json";
        const POV_STORE_CAP = 500;
        const POV_MIN_MS = 3000;     // hitrejše oddaje so boti
        const POV_DEJAVNOSTI = ["Kmetijstvo, sadjarstvo, vinogradništvo", "Gradbeništvo", "Turizem in gostinstvo",
          "Prireditve in šport", "Občina ali javna ustanova", "Komunala in javne službe",
          "Zimska služba in vzdrževanje cest", "Drugo"];
        const POV_POSTAJ = ["1", "2 do 3", "4 ali več"];
        const POV_SPREMLJATI = ["pozeba", "veter", "dež in toča", "vlaga tal", "strele", "požarna ogroženost", "višina vode", "mraz in poledica",
          "temperatura in megla"];
        const POV_WIFI = ["Da, WiFi je na voljo", "Ne, potreben je mobilni internet", "Ne vem, preverite z mano"];
        const POV_PAKETI = ["osnovni", "pro", "premium", "po-meri"];
        const POV_POVEZAVE = ["wifi", "sim"];
        const POV_SEGMENTI = ["kmetija", "kamp", "gradbenistvo", "obcina", "hmelj", "komunala", "zimska"];

        async function _povRead() {
          if (!r2) return [];
          try {
            const obj = await r2.get(POV_KEY);
            if (!obj) return [];
            return JSON.parse(await obj.text());
          } catch (_) { return []; }
        }

        if (request.method === "POST") {
          if (!r2) return _json({ error: "Shramba ni dosegljiva" }, 503);
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          if (!body || typeof body !== "object" || Array.isArray(body)) return _json({ error: "Napačni podatki" }, 400);
          if (body.website) return _json({ ok: true });                              // honeypot
          const t = Number(body.t);
          if (!Number.isFinite(t) || t < POV_MIN_MS) return _json({ ok: true });     // prehitro = bot

          const str = (v, n) => (typeof v === "string" ? v : "").replace(/[\u0000-\u001f\u007f]+/g, " ").trim().slice(0, n);
          const firma = str(body.firma, 120);
          const kraj = str(body.kraj, 160);
          const opomba = str(body.opomba, 1000);
          const kontakt = str(body.kontakt, 120);
          if (!firma) return _json({ error: "Vpišite podjetje ali kmetijo" }, 400);
          if (!kraj) return _json({ error: "Vpišite kraj in lokacijo postaje" }, 400);
          const jeEposta = /^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]{2,}$/.test(kontakt);
          const jeTel = /^[+()\d\s/.-]{6,}$/.test(kontakt) && (kontakt.match(/\d/g) || []).length >= 6;
          if (!jeEposta && !jeTel) return _json({ error: "Vpišite veljaven e-naslov ali telefonsko številko" }, 400);
          if (body.soglasje !== true) return _json({ error: "Potrebna je privolitev v obdelavo podatkov" }, 400);
          if (!POV_DEJAVNOSTI.includes(body.dejavnost)) return _json({ error: "Izberite dejavnost" }, 400);
          if (!POV_POSTAJ.includes(body.postaj)) return _json({ error: "Izberite število postaj" }, 400);
          if (!POV_WIFI.includes(body.wifi)) return _json({ error: "Izberite, ali je na lokaciji WiFi" }, 400);
          const spremljati = (Array.isArray(body.spremljati) ? body.spremljati : []).filter(x => POV_SPREMLJATI.includes(x));
          const meta = {};
          for (const k of ["utm_source", "utm_medium", "utm_campaign", "utm_content"]) { const s = str(body[k], 100); if (s) meta[k] = s; }
          const fbclid = str(body.fbclid, 300); if (fbclid) meta.fbclid = fbclid;
          if (POV_PAKETI.includes(body.paket)) meta.paket = body.paket;
          if (POV_POVEZAVE.includes(body.povezava)) meta.povezava = body.povezava;
          if (POV_SEGMENTI.includes(body.segment)) meta.segment = body.segment;

          if (await _ipLimited(env, request, "povprasevanje_rl", 5, 3600))
            return _json({ error: "Preveč oddaj v kratkem času – poskusite pozneje" }, 429);

          const all = await _povRead();
          const now = Date.now();
          if (all.some(i => i.firma === firma && i.kontakt === kontakt && (now - new Date(i.ts).getTime()) < 60000))
            return _json({ ok: true });
          const entry = { id: crypto.randomUUID().split("-")[0], ts: new Date().toISOString(),
            firma, kraj, dejavnost: body.dejavnost, postaj: body.postaj, spremljati, wifi: body.wifi, opomba, kontakt, ...meta };
          all.unshift(entry);
          await r2.put(POV_KEY, JSON.stringify(all.slice(0, POV_STORE_CAP)), { httpMetadata: { contentType: "application/json" } });

          if (env?.RESEND_API_KEY) {
            const esc = s => String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
            const vrstice = [["Podjetje", entry.firma], ["Lokacija", entry.kraj], ["Dejavnost", entry.dejavnost],
              ["Število postaj", entry.postaj], ["Spremljati", spremljati.join(", ") || "-"], ["WiFi", entry.wifi],
              ["Kontakt", entry.kontakt], ["Opombe", entry.opomba || "-"],
              ["Paket / povezava / segment", [meta.paket, meta.povezava, meta.segment].filter(Boolean).join(" / ") || "-"],
              ["Oglas", [meta.utm_source, meta.utm_campaign, meta.utm_content].filter(Boolean).join(" / ") || "-"]];
            const html = "<p><strong>Novo povpraševanje (Meteorec za podjetja)</strong></p>" +
              vrstice.map(([k, v]) => `<p style="margin:.2rem 0"><strong>${esc(k)}:</strong> ${esc(v)}</p>`).join("");
            ctx.waitUntil(fetch("https://api.resend.com/emails", {
              method: "POST",
              headers: { "Authorization": `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
              body: JSON.stringify({
                from: env.NOTIFY_FROM || "Meteorec povpraševanja <onboarding@resend.dev>",
                to: env.NOTIFY_EMAIL || "filip.eremita@gmail.com",
                subject: `Povpraševanje: ${entry.firma}`.slice(0, 120),
                html,
              }),
            }).catch(() => {}));
          }
          return _json({ ok: true });
        }

        if (request.method === "GET") {
          // Isti zaklep kot galerija in anketa (gal_admin_fail:<ip>).
          const secret = env.DELETE_SECRET;
          const auth = request.headers.get("Authorization") || "";
          let okAdmin = false;
          if (secret) {
            const kv = env.COUNTER_KV;
            const ip = request.headers.get("CF-Connecting-IP") || "unknown";
            const lockKey = "gal_admin_fail:" + ip;
            if (kv) {
              const fails = parseInt((await kv.get(lockKey)) || "0") || 0;
              if (fails < 8) {
                if (_safeEq(auth, "Bearer " + secret)) { await kv.delete(lockKey); okAdmin = true; }
                else await kv.put(lockKey, String(fails + 1), { expirationTtl: 900 });
              }
            } else okAdmin = _safeEq(auth, "Bearer " + secret);
          }
          if (!okAdmin) return _json({ error: "Nepooblaščen dostop" }, 401);
          return _json({ povprasevanja: await _povRead() });
        }
      }

      // ── Poročila o neurjih (moderirana, javna) ────────────────
      // Ideja po neurje.si (prijavljanje toče, nalivov, vetra …), narejena po
      // našem vzorcu: isti R2/feedback kot /gobe/opazovanje, a z MODERACIJO —
      // poročilo je do odobritve skrito (status "cakajoce"), javen GET vrača
      // samo odobrena. Brez fotografij in brez GPS (kraj + regija), ker
      // fotografije terjajo svojo moderacijo in odstranjevanje EXIF.
      //   GET  /nevihte/porocila?ur=48      → odobrena poročila
      //   POST /nevihte/porocilo            → { tip, regija, kraj, opis?, website? }
      //   GET  /nevihte/porocila/cakajoca   → admin (Bearer DELETE_SECRET)
      //   POST /nevihte/porocila/moderacija → admin { id, odlocitev: odobri|zavrni }
      // TIPI in REGIJE sta namerna podvojitev s tools/generate_nevihte_porocila_page.py
      // (preverja tools/test_parity.py).
      if (path === "/nevihte/porocila" || path === "/nevihte/porocilo"
          || path === "/nevihte/porocila/cakajoca" || path === "/nevihte/porocila/moderacija") {
        const r2 = env?.PHOTOS_R2;
        function _json(obj, status) {
          return new Response(JSON.stringify(obj), { status: status || 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" } });
        }
        const NP_KEY = "feedback/nevihte-porocila.json";
        const NP_STORE_CAP = 500;
        const NP_MAX_UR = 168;
        const NP_LIST_CAP = 100;
        const NP_TIPI = ["naliv", "veter", "strele", "toca", "nevihta", "tornado"];
        const NP_REGIJE = ["Savinjska", "Koroška", "Gorenjska", "Osrednjeslovenska", "Zasavska", "Posavska",
          "Jugovzhodna Slovenija", "Primorsko-notranjska", "Goriška", "Obalno-kraška", "Podravska", "Pomurska"];

        async function _npRead() {
          if (!r2) return [];
          try {
            const obj = await r2.get(NP_KEY);
            if (!obj) return [];
            return JSON.parse(await obj.text());
          } catch (_) { return []; }
        }
        async function _npWrite(all) {
          await r2.put(NP_KEY, JSON.stringify(all.slice(0, NP_STORE_CAP)), { httpMetadata: { contentType: "application/json" } });
        }
        // Isti ključ za zaklep kot galerija (gal_admin_fail:<ip>) — en napadalec, ena meja.
        async function _npAdmin() {
          const secret = env.DELETE_SECRET;
          const auth = request.headers.get("Authorization") || "";
          if (!secret) return false;
          const kv = env.COUNTER_KV;
          const ip = request.headers.get("CF-Connecting-IP") || "unknown";
          const lockKey = "gal_admin_fail:" + ip;
          if (kv) {
            const fails = parseInt((await kv.get(lockKey)) || "0") || 0;
            if (fails >= 8) return false;
            if (!_safeEq(auth, "Bearer " + secret)) { await kv.put(lockKey, String(fails + 1), { expirationTtl: 900 }); return false; }
            await kv.delete(lockKey);
            return true;
          }
          return _safeEq(auth, "Bearer " + secret);
        }

        if (path === "/nevihte/porocila" && request.method === "GET") {
          const ur = Math.min(NP_MAX_UR, Math.max(1, parseInt(url.searchParams.get("ur")) || 48));
          const all = await _npRead();
          const now = Date.now();
          const pub = all
            .filter(i => i.status === "odobreno" && now - new Date(i.ts).getTime() < ur * 3600000)
            .slice(0, NP_LIST_CAP)
            .map(i => ({ id: i.id, ts: i.ts, tip: i.tip, regija: i.regija, kraj: i.kraj, opis: i.opis || null }));
          return _json({ porocila: pub, updatedAt: new Date().toISOString() });
        }

        if (path === "/nevihte/porocilo" && request.method === "POST") {
          if (!r2) return _json({ error: "Shramba ni dosegljiva" }, 503);
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          if (!body || typeof body !== "object") return _json({ error: "Napačni podatki" }, 400);
          if (body.website) return _json({ ok: true }); // honeypot
          const tip = NP_TIPI.includes(body.tip) ? body.tip : null;
          const regija = NP_REGIJE.includes(body.regija) ? body.regija : null;
          const kraj = String(body.kraj || "").trim().slice(0, 60);
          const opis = String(body.opis || "").trim().slice(0, 300);
          if (!tip || !regija || !kraj) return _json({ error: "Izberi pojav, regijo in vpiši kraj" }, 400);

          const kv = env?.COUNTER_KV;
          if (kv) {
            const ip = request.headers.get("CF-Connecting-IP") || "unknown";
            const rlKey = "nevihte_porocilo_rl:" + ip;
            const count = parseInt((await kv.get(rlKey)) || "0") || 0;
            if (count >= 10) return _json({ error: "Preveč poročil v kratkem času — poskusi kasneje" }, 429);
            await kv.put(rlKey, String(count + 1), { expirationTtl: 3600 });
          }
          const all = await _npRead();
          const now = Date.now();
          const dup = all.some(i => i.tip === tip && i.kraj === kraj && (now - new Date(i.ts).getTime()) < 120000);
          if (dup) return _json({ ok: true, status: "cakajoce" });
          const entry = { id: crypto.randomUUID().split("-")[0], ts: new Date().toISOString(),
            tip, regija, kraj, opis: opis || undefined, status: "cakajoce" };
          all.unshift(entry);
          await _npWrite(all);
          return _json({ ok: true, status: "cakajoce" });
        }

        if (path === "/nevihte/porocila/cakajoca" && request.method === "GET") {
          if (!(await _npAdmin())) return _json({ error: "Nepooblaščen dostop" }, 401);
          const all = await _npRead();
          return _json({ cakajoca: all.filter(i => i.status === "cakajoce") });
        }

        if (path === "/nevihte/porocila/moderacija" && request.method === "POST") {
          if (!(await _npAdmin())) return _json({ error: "Nepooblaščen dostop" }, 401);
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          const nov = body.odlocitev === "odobri" ? "odobreno" : body.odlocitev === "zavrni" ? "zavrnjeno" : null;
          if (!nov || !body.id) return _json({ error: "Manjka id ali odločitev" }, 400);
          const all = await _npRead();
          const it = all.find(i => i.id === body.id);
          if (!it) return _json({ error: "Poročila ni" }, 404);
          it.status = nov;
          it.moderatedAt = new Date().toISOString();
          await _npWrite(all);
          return _json({ ok: true, id: it.id, status: nov });
        }
      }

      // ── Ugibalnik zmrzali (/ugibalnik-zmrzal/), 19. 11. 2026 ──
      // Obiskovalec ugiba datum prve zmrzali sezone (najnižja temperatura dneva <= 0 °C na IREICA1, od 1. septembra); resnica je dogodek
      // `prva-zmrzal-<sezona>` v novosti.json, ki ga tools/zmrzal_ugibalnik_resolve.py prepiše v data/zmrzal-ugibalnik.json. Isto pravilo
      // in ista oblika kot snežni ugibalnik (spodaj), samo sezona: odpre se 1. avgusta, datum ugiba je od 1. septembra do 31. decembra.
      //   GET  /zmrzal/ugibanja[?igralec=id] → vsi ugibi sezone (brez id-jev) + moj
      //   POST /zmrzal/ugibanje              → { igralec, datum, ime?, website? }; ugibanje je zaklenjeno, ko je prva zmrzal že bila
      // `_zSezona` ↔ SEASON_MONTH v tools/zmrzal_ugibalnik_resolve.py in data-season-month na strani (tools/test_zmrzal_ugibalnik.mjs).
      if (path === "/zmrzal/ugibanja" || path === "/zmrzal/ugibanje") {
        const r2 = env?.PHOTOS_R2;
        const _zj = (obj, status, cache) => new Response(JSON.stringify(obj), { status: status || 200,
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": cache || "no-cache" } });
        const ZUGIB_CAP = 3000;
        const _zSezona = () => { const d = new Date(); return d.getUTCMonth() >= 7 ? d.getUTCFullYear() : d.getUTCFullYear() - 1; };
        const _zDanes = () => new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Ljubljana" });
        const ZKEY = s => "feedback/zmrzal-ugibalnik-" + s + ".json";
        async function _zr2json(key) {
          if (!r2) return [];
          try { const o = await r2.get(key); return o ? JSON.parse(await o.text()) : []; } catch (_) { return []; }
        }

        if (path === "/zmrzal/ugibanja" && request.method === "GET") {
          const sezona = _zSezona();
          const all = await _zr2json(ZKEY(sezona));
          const igr = (url.searchParams.get("igralec") || "").slice(0, 40);
          const moj = igr ? (all.find(i => i.id === igr) || null) : null;
          return _zj({ sezona, n: all.length, ugibi: all.slice(0, 2000).map(i => [i.datum, i.ime || "", i.ts]),
            moj: moj ? { datum: moj.datum, ts: moj.ts } : null }, 200, "public, max-age=60");
        }

        if (path === "/zmrzal/ugibanje" && request.method === "POST") {
          if (!r2) return _zj({ error: "Shramba ni dosegljiva" }, 503);
          let body;
          try { body = await request.json(); } catch (_) { return _zj({ error: "Napačni podatki" }, 400); }
          if (!body || typeof body !== "object") return _zj({ error: "Napačni podatki" }, 400);
          if (body.website) return _zj({ ok: true }); // honeypot
          const id = typeof body.igralec === "string" && /^[A-Za-z0-9_-]{8,40}$/.test(body.igralec) ? body.igralec : null;
          const datum = typeof body.datum === "string" && /^\d{4}-\d{2}-\d{2}$/.test(body.datum) ? body.datum : null;
          if (!id || !datum) return _zj({ error: "Napačni podatki" }, 400);
          const sezona = _zSezona(), danes = _zDanes();
          const dt = new Date(datum + "T00:00:00Z");
          if (isNaN(dt) || dt.toISOString().slice(0, 10) !== datum) return _zj({ error: "Neveljaven datum" }, 400);
          if (danes > sezona + "-12-31") return _zj({ error: "Ugibanje je mimo. Nova igra se začne 1. avgusta." }, 409);
          const lo = danes > sezona + "-09-01" ? danes : sezona + "-09-01";
          if (datum < lo || datum > sezona + "-12-31") return _zj({ error: "Datum mora biti od " + lo.slice(8, 10).replace(/^0/, "") + ". " + Number(lo.slice(5, 7)) + ". do 31. decembra" }, 400);
          const ime = String(body.ime || "").replace(/[\u0000-\u001f<>]/g, "").trim().slice(0, 20);
          // Če je prva zmrzal že bila, ugibanje ni več mogoče (najboljši poskus: statična datoteka se predpomni 5 min).
          try {
            const rr = await fetch("https://meteorec.si/data/zmrzal-ugibalnik.json", { cf: { cacheTtl: 300, cacheEverything: true } });
            if (rr.ok) { const st = await rr.json(); if (st && st.sezona === sezona && st.prva_zmrzal) return _zj({ error: "Prva zmrzal je že bila, ugibanje je zaprto." }, 409); }
          } catch (_) { /* brez vira ne zapiramo; lestvica ugibe po zmrzali v vsakem primeru izloči */ }
          if (await _ipLimited(env, request, "zmrzal_ugib_rl", 10, 86400)) return _zj({ error: "Preveč ugibanj v kratkem času" }, 429);
          const all = await _zr2json(ZKEY(sezona));
          const ex = all.find(i => i.id === id);
          if (ex) return _zj({ error: "Že si ugibal.", datum: ex.datum }, 409);
          all.unshift({ id, ts: new Date().toISOString().slice(0, 19) + "Z", datum, ime: ime || undefined });
          await r2.put(ZKEY(sezona), JSON.stringify(all.slice(0, ZUGIB_CAP)), { httpMetadata: { contentType: "application/json" } });
          return _zj({ ok: true, datum });
        }
      }

      // ── Poročila o snegu (/zima/sneg-porocila/) in snežni ugibalnik (/zima/sneg-ugibalnik/), 18. 11. 2026 ──
      // Postaja IREICA1 snega ne meri, zato nimamo izmerjene resnice za MTR sneg. Obiskovalci pošljejo en dotik:
      // stanje (sneg leži / sneži / dež s snegom / brez snega), višinski pas in regija. BREZ prostega besedila, GPS,
      // IP-ja in id-ja v zapisu (zato brez moderacije); javni so samo AGREGATI po celici (regija × pas), sodba šele
      // od SNEG_MIN_N poročil, od katerih jih vsaj SNEG_MIN_SHARE pove isto. Poročilo bralca ni meritev in ni uradno.
      //   GET  /sneg/porocila?ur=24        → agregati po celicah
      //   POST /sneg/porocilo              → { stanje, pas, regija, website? }
      //   GET  /sneg/ugibanja[?igralec=id] → vsi ugibi sezone (brez id-jev) + moj
      //   POST /sneg/ugibanje              → { igralec, datum, ime?, website? }; ugibanje je zaklenjeno, ko je prvi sneg padel
      // STANJA/PASOVI/REGIJE sta namerna podvojitev s tools/generate_sneg_porocila_page.py (tools/test_parity.py).
      if (path === "/sneg/porocila" || path === "/sneg/porocilo" || path === "/sneg/ugibanja" || path === "/sneg/ugibanje") {
        const r2 = env?.PHOTOS_R2;
        const _sj = (obj, status, cache) => new Response(JSON.stringify(obj), { status: status || 200,
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": cache || "no-cache" } });
        const SNEG_STANJA = ["lezi", "pada", "dez-sneg", "brez"];
        const SNEG_PASOVI = ["p0", "p1", "p2", "p3"];   // do 400 m, 400–700 m, 700–1000 m, nad 1000 m
        const SNEG_REGIJE = ["Savinjska", "Koroška", "Gorenjska", "Osrednjeslovenska", "Zasavska", "Posavska",
          "Jugovzhodna Slovenija", "Primorsko-notranjska", "Goriška", "Obalno-kraška", "Podravska", "Pomurska"];
        const SNEG_KEY = "feedback/sneg-porocila.json";
        const SNEG_STORE_CAP = 5000;
        const SNEG_MAX_UR = 72;
        const SNEG_MIN_N = 3;
        const SNEG_MIN_SHARE = 0.6;
        const UGIB_CAP = 3000;
        const _sezona = () => { const d = new Date(); return d.getUTCMonth() >= 6 ? d.getUTCFullYear() : d.getUTCFullYear() - 1; };
        const _danesLj = () => new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Ljubljana" });
        async function _r2json(key) {
          if (!r2) return [];
          try { const o = await r2.get(key); return o ? JSON.parse(await o.text()) : []; } catch (_) { return []; }
        }

        if (path === "/sneg/porocila" && request.method === "GET") {
          const ur = Math.min(SNEG_MAX_UR, Math.max(1, parseInt(url.searchParams.get("ur")) || 24));
          const all = await _r2json(SNEG_KEY);
          const od = Date.now() - ur * 3600000;
          const cells = new Map();
          for (const i of all) {
            const t = new Date(i.ts).getTime();
            if (!(t >= od) || !SNEG_STANJA.includes(i.stanje) || !SNEG_PASOVI.includes(i.pas) || !SNEG_REGIJE.includes(i.regija)) continue;
            const k = i.regija + "|" + i.pas;
            let c = cells.get(k);
            if (!c) { c = { regija: i.regija, pas: i.pas, n: 0, stanja: { lezi: 0, pada: 0, "dez-sneg": 0, brez: 0 }, zadnje: i.ts }; cells.set(k, c); }
            c.n++; c.stanja[i.stanje]++;
            if (i.ts > c.zadnje) c.zadnje = i.ts;
          }
          const out = [...cells.values()].map(c => {
            let top = null, topN = 0;
            for (const s of SNEG_STANJA) if (c.stanja[s] > topN) { top = s; topN = c.stanja[s]; }
            c.sodba = (c.n >= SNEG_MIN_N && topN / c.n >= SNEG_MIN_SHARE) ? top : null;
            return c;
          }).sort((a, b) => (b.zadnje < a.zadnje ? -1 : 1));
          return _sj({ celice: out, skupaj: out.reduce((s, c) => s + c.n, 0), ur, minN: SNEG_MIN_N, updatedAt: new Date().toISOString() }, 200, "public, max-age=60");
        }

        if (path === "/sneg/porocilo" && request.method === "POST") {
          if (!r2) return _sj({ error: "Shramba ni dosegljiva" }, 503);
          let body;
          try { body = await request.json(); } catch (_) { return _sj({ error: "Napačni podatki" }, 400); }
          if (!body || typeof body !== "object") return _sj({ error: "Napačni podatki" }, 400);
          if (body.website) return _sj({ ok: true }); // honeypot
          const stanje = SNEG_STANJA.includes(body.stanje) ? body.stanje : null;
          const pas = SNEG_PASOVI.includes(body.pas) ? body.pas : null;
          const regija = SNEG_REGIJE.includes(body.regija) ? body.regija : null;
          if (!stanje || !pas || !regija) return _sj({ error: "Izberi stanje, višinski pas in regijo" }, 400);
          const kv = env?.COUNTER_KV;
          if (kv) {
            // Ista celica (regija × pas) največ enkrat na 2 uri po IP: en dotik ne sme biti glas, ki ga ena naprava ponovi.
            const ip = request.headers.get("CF-Connecting-IP") || "unknown";
            const cellKey = "sneg_cell:" + ip + ":" + regija + ":" + pas;
            if (await kv.get(cellKey)) return _sj({ error: "Za to območje si že poročal. Novo poročilo je mogoče čez 2 uri." }, 429);
            if (await _ipLimited(env, request, "sneg_porocilo_rl", 30, 3600)) return _sj({ error: "Preveč poročil v kratkem času" }, 429);
            await kv.put(cellKey, "1", { expirationTtl: 7200 });
          }
          const od = Date.now() - SNEG_MAX_UR * 3600000;
          const all = (await _r2json(SNEG_KEY)).filter(i => new Date(i.ts).getTime() >= od);
          all.unshift({ ts: new Date().toISOString().slice(0, 16) + ":00Z", regija, pas, stanje });
          await r2.put(SNEG_KEY, JSON.stringify(all.slice(0, SNEG_STORE_CAP)), { httpMetadata: { contentType: "application/json" } });
          return _sj({ ok: true });
        }

        const UGIB_KEY = (s) => "feedback/sneg-ugibalnik-" + s + ".json";

        if (path === "/sneg/ugibanja" && request.method === "GET") {
          const sezona = _sezona();
          const all = await _r2json(UGIB_KEY(sezona));
          const igr = (url.searchParams.get("igralec") || "").slice(0, 40);
          const moj = igr ? (all.find(i => i.id === igr) || null) : null;
          return _sj({ sezona, n: all.length, ugibi: all.slice(0, 2000).map(i => [i.datum, i.ime || "", i.ts]),
            moj: moj ? { datum: moj.datum, ts: moj.ts } : null }, 200, "public, max-age=60");
        }

        if (path === "/sneg/ugibanje" && request.method === "POST") {
          if (!r2) return _sj({ error: "Shramba ni dosegljiva" }, 503);
          let body;
          try { body = await request.json(); } catch (_) { return _sj({ error: "Napačni podatki" }, 400); }
          if (!body || typeof body !== "object") return _sj({ error: "Napačni podatki" }, 400);
          if (body.website) return _sj({ ok: true }); // honeypot
          const id = typeof body.igralec === "string" && /^[A-Za-z0-9_-]{8,40}$/.test(body.igralec) ? body.igralec : null;
          const datum = typeof body.datum === "string" && /^\d{4}-\d{2}-\d{2}$/.test(body.datum) ? body.datum : null;
          if (!id || !datum) return _sj({ error: "Napačni podatki" }, 400);
          const sezona = _sezona();
          const dt = new Date(datum + "T00:00:00Z");
          if (isNaN(dt) || dt.toISOString().slice(0, 10) !== datum) return _sj({ error: "Neveljaven datum" }, 400);
          if (datum < _danesLj() || datum > (sezona + 1) + "-04-30") return _sj({ error: "Datum mora biti od danes do konca aprila" }, 400);
          const ime = String(body.ime || "").replace(/[\u0000-\u001f<>]/g, "").trim().slice(0, 20);
          // Če je prvi sneg že padel, ugibanje ni več mogoče (najboljši poskus: statična datoteka se predpomni 5 min).
          try {
            const rr = await fetch("https://meteorec.si/data/sneg-ugibalnik.json", { cf: { cacheTtl: 300, cacheEverything: true } });
            if (rr.ok) { const st = await rr.json(); if (st && st.sezona === sezona && st.prvi_sneg) return _sj({ error: "Prvi sneg je že padel, ugibanje je zaprto." }, 409); }
          } catch (_) { /* brez vira ne zapiramo; lestvica ugibe po prvem snegu v vsakem primeru izloči */ }
          if (await _ipLimited(env, request, "sneg_ugib_rl", 10, 86400)) return _sj({ error: "Preveč ugibanj v kratkem času" }, 429);
          const all = await _r2json(UGIB_KEY(sezona));
          const ex = all.find(i => i.id === id);
          if (ex) return _sj({ error: "Že si ugibal.", datum: ex.datum }, 409);
          all.unshift({ id, ts: new Date().toISOString().slice(0, 19) + "Z", datum, ime: ime || undefined });
          await r2.put(UGIB_KEY(sezona), JSON.stringify(all.slice(0, UGIB_CAP)), { httpMetadata: { contentType: "application/json" } });
          return _sj({ ok: true, datum });
        }
      }

      // ── Gallery / photo endpoints ──────────────────────────
      // Vsi galerijski objekti živijo pod ključem "photos/…" v istem R2
      // bucketu kot radar cache, feedback in subscriber podatki — list()
      // MORA imeti prefix, sicer se te interne datoteke izlistajo v javnem
      // odgovoru (zgodilo se je, glej git zgodovino).
      const GALLERY_ADMIN_LOCKOUT_MAX = 8;
      const GALLERY_ADMIN_LOCKOUT_TTL = 15 * 60; // sekund
      async function _galleryAdminAuthed(request, env) {
        const secret = env.DELETE_SECRET;
        const auth = request.headers.get("Authorization") || "";
        if (!secret) return { ok: false, status: 401, error: "Nepooblaščen dostop" };
        if (env.COUNTER_KV) {
          const ip = request.headers.get("CF-Connecting-IP") || "unknown";
          const lockKey = "gal_admin_fail:" + ip;
          const fails = parseInt((await env.COUNTER_KV.get(lockKey)) || "0") || 0;
          if (fails >= GALLERY_ADMIN_LOCKOUT_MAX) {
            return { ok: false, status: 429, error: "Preveč neuspešnih poskusov, poskusi kasneje." };
          }
          if (!_safeEq(auth, "Bearer " + secret)) {
            await env.COUNTER_KV.put(lockKey, String(fails + 1), { expirationTtl: GALLERY_ADMIN_LOCKOUT_TTL });
            return { ok: false, status: 401, error: "Nepooblaščen dostop" };
          }
          await env.COUNTER_KV.delete(lockKey);
          return { ok: true };
        }
        if (!_safeEq(auth, "Bearer " + secret)) return { ok: false, status: 401, error: "Nepooblaščen dostop" };
        return { ok: true };
      }

      if (path === "/gallery") {
        if (!env.PHOTOS_R2) return new Response(JSON.stringify({ photos: [], error: "R2 not bound" }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const categoryFilter = url.searchParams.get("category");
        const cursor = url.searchParams.get("cursor") || undefined;
        const listed = await env.PHOTOS_R2.list({
          prefix: "photos/", limit: 100, cursor, include: ["customMetadata", "httpMetadata"]
        });
        let photos = listed.objects
          .filter(obj => (obj.customMetadata?.status || "approved") !== "pending")
          .sort((a, b) => new Date(b.uploaded) - new Date(a.uploaded))
          .map(obj => ({
            key: obj.key,
            size: obj.size,
            uploaded: obj.uploaded,
            contentType: obj.httpMetadata?.contentType || "image/jpeg",
            category: obj.customMetadata?.category || "general",
            ...(obj.customMetadata || {})
          }));
        if (categoryFilter) photos = photos.filter(p => p.category === categoryFilter);
        return new Response(JSON.stringify({
          photos, truncated: listed.truncated, cursor: listed.truncated ? listed.cursor : null
        }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" }
        });
      }

      if (path === "/gallery/pending") {
        if (!env.PHOTOS_R2) return new Response(JSON.stringify({ error: "R2 not bound" }), {
          status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const auth = await _galleryAdminAuthed(request, env);
        if (!auth.ok) return new Response(JSON.stringify({ error: auth.error }), {
          status: auth.status, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const listed = await env.PHOTOS_R2.list({
          prefix: "photos/", limit: 100, include: ["customMetadata", "httpMetadata"]
        });
        const photos = listed.objects
          .filter(obj => obj.customMetadata?.status === "pending")
          .sort((a, b) => new Date(b.uploaded) - new Date(a.uploaded))
          .map(obj => ({
            key: obj.key,
            size: obj.size,
            uploaded: obj.uploaded,
            contentType: obj.httpMetadata?.contentType || "image/jpeg",
            ...(obj.customMetadata || {})
          }));
        return new Response(JSON.stringify({ photos }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" }
        });
      }

      if (path.startsWith("/gallery/approve/") && request.method === "POST") {
        if (!env.PHOTOS_R2) return new Response(JSON.stringify({ error: "R2 not bound" }), {
          status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const auth = await _galleryAdminAuthed(request, env);
        if (!auth.ok) return new Response(JSON.stringify({ error: auth.error }), {
          status: auth.status, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const key = decodeURIComponent(path.slice("/gallery/approve/".length));
        if (!key.startsWith("photos/")) return new Response(JSON.stringify({ error: "Neveljaven ključ" }), {
          status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const obj = await env.PHOTOS_R2.get(key);
        if (!obj) return new Response(JSON.stringify({ error: "Ni najdeno" }), {
          status: 404, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        await env.PHOTOS_R2.put(key, obj.body, {
          httpMetadata: obj.httpMetadata,
          customMetadata: { ...(obj.customMetadata || {}), status: "approved" }
        });
        return new Response(JSON.stringify({ ok: true }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
      }

      if (path.startsWith("/gallery/recategorize/") && request.method === "POST") {
        if (!env.PHOTOS_R2) return new Response(JSON.stringify({ error: "R2 not bound" }), {
          status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const auth = await _galleryAdminAuthed(request, env);
        if (!auth.ok) return new Response(JSON.stringify({ error: auth.error }), {
          status: auth.status, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const key = decodeURIComponent(path.slice("/gallery/recategorize/".length));
        if (!key.startsWith("photos/")) return new Response(JSON.stringify({ error: "Neveljaven ključ" }), {
          status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const category = (url.searchParams.get("category") || "general").slice(0, 30);
        const obj = await env.PHOTOS_R2.get(key);
        if (!obj) return new Response(JSON.stringify({ error: "Ni najdeno" }), {
          status: 404, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        await env.PHOTOS_R2.put(key, obj.body, {
          httpMetadata: obj.httpMetadata,
          customMetadata: { ...(obj.customMetadata || {}), category }
        });
        return new Response(JSON.stringify({ ok: true }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
      }

      // Zamenja binarno vsebino obstoječe fotke (npr. klientsko pomanjšana
      // različica) ob ohranitvi customMetadata (title/caption/author/status
      // ...) — uporablja galleryOptimizeExisting() v app.js za enkratno
      // zmanjšanje že naloženih (prevelikih) fotk brez potrebe po ločenem
      // "izbriši + znova naloži" koraku, ki bi izgubil odobritev/opis.
      if (path.startsWith("/gallery/replace/") && request.method === "POST") {
        if (!env.PHOTOS_R2) return new Response(JSON.stringify({ error: "R2 not bound" }), {
          status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const auth = await _galleryAdminAuthed(request, env);
        if (!auth.ok) return new Response(JSON.stringify({ error: auth.error }), {
          status: auth.status, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const key = decodeURIComponent(path.slice("/gallery/replace/".length));
        if (!key.startsWith("photos/")) return new Response(JSON.stringify({ error: "Neveljaven ključ" }), {
          status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const existing = await env.PHOTOS_R2.head(key);
        if (!existing) return new Response(JSON.stringify({ error: "Ni najdeno" }), {
          status: 404, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        let fd;
        try { fd = await request.formData(); } catch (e) {
          return new Response(JSON.stringify({ error: "Napačni podatki" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        const file = fd.get("photo");
        if (!file || !file.size) return new Response(JSON.stringify({ error: "Ni datoteke" }), {
          status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        if (file.size > 20 * 1024 * 1024) return new Response(JSON.stringify({ error: "Datoteka je prevelika (max 20 MB)" }), {
          status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        await env.PHOTOS_R2.put(key, file.stream(), {
          httpMetadata: { contentType: file.type || existing.httpMetadata?.contentType },
          customMetadata: existing.customMetadata
        });
        return new Response(JSON.stringify({ ok: true }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
      }

      if (path === "/gallery/upload" && request.method === "POST") {
        if (!env.PHOTOS_R2) return new Response(JSON.stringify({ error: "R2 not bound" }), {
          status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        let fd;
        try { fd = await request.formData(); } catch (e) {
          return new Response(JSON.stringify({ error: "Napačni podatki" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        const file = fd.get("photo");
        if (!file || !file.size) return new Response(JSON.stringify({ error: "Ni datoteke" }), {
          status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const allowed = ["image/jpeg", "image/png", "image/webp", "image/heic", "image/heif"];
        if (!allowed.includes(file.type)) return new Response(JSON.stringify({ error: "Podprti formati: JPEG, PNG, WebP" }), {
          status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        if (file.size > 20 * 1024 * 1024) return new Response(JSON.stringify({ error: "Datoteka je prevelika (max 20 MB)" }), {
          status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const ext = file.type === "image/png" ? "png" : file.type === "image/webp" ? "webp" : "jpg";
        const uuid = crypto.randomUUID().split("-")[0];
        const key = `photos/${Date.now()}-${uuid}.${ext}`;
        const category = (fd.get("category") || "general").slice(0, 30);
        await env.PHOTOS_R2.put(key, file.stream(), {
          httpMetadata: { contentType: file.type },
          customMetadata: {
            title:      (fd.get("title")   || "").slice(0, 120),
            caption:    (fd.get("caption") || "").slice(0, 500),
            author:     (fd.get("author")  || "Anonimno").slice(0, 60),
            weather:    (fd.get("weather") || "").slice(0, 200),
            category,
            location:   (fd.get("location") || "").slice(0, 120),
            uploadedAt: new Date().toISOString(),
            status:     "pending"
          }
        });
        return new Response(JSON.stringify({ ok: true, key }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
      }

      if (path.startsWith("/gallery/img/")) {
        if (!env.PHOTOS_R2) return new Response("R2 not bound", { status: 503 });
        const key = decodeURIComponent(path.slice("/gallery/img/".length));
        if (!key.startsWith("photos/")) return new Response("Not found", { status: 404 });
        const obj = await env.PHOTOS_R2.get(key);
        if (!obj) return new Response("Not found", { status: 404 });
        return new Response(obj.body, {
          headers: {
            ...CORS_ALLOWED,
            "Content-Type": obj.httpMetadata?.contentType || "image/jpeg",
            "Cache-Control": "public, max-age=31536000, immutable",
          }
        });
      }

      if (path.startsWith("/gallery/delete/") && request.method === "DELETE") {
        if (!env.PHOTOS_R2) return new Response(JSON.stringify({ error: "R2 not bound" }), {
          status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const auth = await _galleryAdminAuthed(request, env);
        if (!auth.ok) return new Response(JSON.stringify({ error: auth.error }), {
          status: auth.status, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const key = decodeURIComponent(path.slice("/gallery/delete/".length));
        if (!key.startsWith("photos/")) return new Response(JSON.stringify({ error: "Neveljaven ključ" }), {
          status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        await env.PHOTOS_R2.delete(key);
        return new Response(JSON.stringify({ ok: true }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
      }

      // ── /blog-comments ─────────────────────────────────────
      // Komentarji + ocene pod blog članki, shranjeni v R2 po slug-u
      // (blog-comments/{slug}.json).
      //   GET  ?slug=…  → { comments:[…], rating:{avg,count} }
      //   POST { slug, comment, author?, rating? } → { ok:true }
      if (path === "/blog-comments") {
        const r2 = env?.PHOTOS_R2;
        const SLUG_RE = /^[a-z0-9][a-z0-9-]{0,80}$/;

        const _key = slug => `blog-comments/${slug}.json`;

        async function _cRead(slug) {
          if (!r2) return [];
          try {
            const obj = await r2.get(_key(slug));
            if (!obj) return [];
            return JSON.parse(await obj.text());
          } catch (_) { return []; }
        }
        async function _cWrite(slug, items) {
          if (!r2) return;
          await r2.put(_key(slug), JSON.stringify(items), {
            httpMetadata: { contentType: "application/json" }
          });
        }
        function _stats(items) {
          const rated = items.filter(i => i.rating);
          const avg = rated.length
            ? rated.reduce((s, i) => s + i.rating, 0) / rated.length
            : null;
          return { avg, count: rated.length };
        }

        if (request.method === "GET") {
          // Bulk povprečne ocene za več člankov naenkrat (za seznam blogov):
          //   ?slugs=a,b,c → { ratings: { a:{avg,count}, … } }
          const slugsParam = url.searchParams.get("slugs");
          if (slugsParam !== null) {
            const wanted = slugsParam.split(",").map(s => s.trim())
              .filter(s => SLUG_RE.test(s)).slice(0, 60);
            const ratings = {};
            const comments = {};
            await Promise.all(wanted.map(async s => {
              const items = await _cRead(s);
              ratings[s] = _stats(items);
              comments[s] = items.filter(i => i.comment && i.comment.length).length;
            }));
            return new Response(JSON.stringify({ ratings, comments }), {
              headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "s-maxage=300" }
            });
          }
          const slug = url.searchParams.get("slug") || "";
          if (!SLUG_RE.test(slug)) {
            return new Response(JSON.stringify({ comments: [], rating: { avg: null, count: 0 } }), {
              headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" }
            });
          }
          const items = await _cRead(slug);
          // Ne razkrivamo honeypota/skritih polj — vrni le javne dele
          const pub = items.map(i => ({
            id: i.id, ts: i.ts, author: i.author, comment: i.comment, rating: i.rating || null
          }));
          return new Response(JSON.stringify({ comments: pub.slice(0, 200), rating: _stats(items) }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" }
          });
        }

        if (request.method === "POST") {
          if (!r2) return new Response(JSON.stringify({ error: "Shramba ni dosegljiva" }), {
            status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
          });
          let body;
          try { body = await request.json(); } catch (_) {
            return new Response(JSON.stringify({ error: "Napačni podatki" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          if (!body || typeof body !== "object") {
            return new Response(JSON.stringify({ error: "Napačni podatki" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          const slug = String(body.slug || "").trim();
          if (!SLUG_RE.test(slug)) {
            return new Response(JSON.stringify({ error: "Neznan članek" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          // Honeypot — boti izpolnijo skrito polje "website"
          if (body.website) {
            return new Response(JSON.stringify({ ok: true }), { headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          const comment = String(body.comment || "").trim();
          const rating  = body.rating ? parseInt(body.rating) : null;
          if (!comment && !rating) {
            return new Response(JSON.stringify({ error: "Napiši komentar ali oddaj oceno" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          if (comment.length > 1500) {
            return new Response(JSON.stringify({ error: "Komentar je predolg (največ 1500 znakov)" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          if (rating !== null && (rating < 1 || rating > 5)) {
            return new Response(JSON.stringify({ error: "Ocena mora biti med 1 in 5" }), { status: 400, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          // Vsak komentar pošlje lastniku e-pošto (Resend) in šteje v oceno članka: brez omejitve po IP bi ga skripta zasula.
          if (await _ipLimited(env, request, "blog_comment_rl", 15, 3600)) {
            return new Response(JSON.stringify({ error: "Preveč komentarjev v kratkem času — poskusi kasneje" }), { status: 429, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          const items = await _cRead(slug);
          // Preprosta zaščita pred podvajanjem: isti komentar v zadnji minuti
          const now = Date.now();
          const dup = items.some(i =>
            i.comment === comment && (now - new Date(i.ts).getTime()) < 60000);
          if (dup) {
            return new Response(JSON.stringify({ ok: true }), { headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
          }
          const entry = {
            id: crypto.randomUUID().split("-")[0],
            ts: new Date().toISOString(),
            author: String(body.author || "Anonimno").slice(0, 60).trim() || "Anonimno",
            comment: comment.slice(0, 1500),
            rating: rating,
          };
          items.unshift(entry);
          await _cWrite(slug, items.slice(0, 500));

          // E-obvestilo lastniku ob novem komentarju (v ozadju).
          // Zahteva skrivnost RESEND_API_KEY (Cloudflare → Settings → Variables).
          // Neobvezno: NOTIFY_EMAIL (prejemnik), NOTIFY_FROM (pošiljatelj).
          if (env?.RESEND_API_KEY) {
            const to   = env.NOTIFY_EMAIL || "filip.eremita@gmail.com";
            const from = env.NOTIFY_FROM  || "Meteorec komentarji <onboarding@resend.dev>";
            const artUrl = `https://meteorec.si/blog/${slug}.html#komentarji`;
            const esc = s => String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
            const ratingLine = entry.rating ? `<p>Ocena: ${"★".repeat(entry.rating)}${"☆".repeat(5 - entry.rating)} (${entry.rating}/5)</p>` : "";
            const html =
              `<p><strong>${esc(entry.author)}</strong> je komentiral članek <a href="${artUrl}">${esc(slug)}</a>:</p>` +
              ratingLine +
              (entry.comment ? `<blockquote style="border-left:3px solid #4d9ff8;margin:0;padding:.2rem 0 .2rem 1rem;color:#333">${esc(entry.comment)}</blockquote>` : "") +
              `<p><a href="${artUrl}">Odpri komentarje →</a></p>`;
            ctx.waitUntil(
              fetch("https://api.resend.com/emails", {
                method: "POST",
                headers: { "Authorization": `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
                body: JSON.stringify({
                  from, to,
                  subject: `Nov komentar na blogu: ${slug}`,
                  html,
                }),
              }).catch(() => {})
            );
          }

          return new Response(JSON.stringify({ ok: true, comment: {
            id: entry.id, ts: entry.ts, author: entry.author, comment: entry.comment, rating: entry.rating
          }, rating: _stats(items) }), {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
          });
        }

        return new Response(JSON.stringify({ error: "Nedovoljena metoda" }), {
          status: 405, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
      }

      // ── /blog-subscribe (+ /confirm, /unsubscribe, /notify) ─────
      // E-prijava na nove blog članke z dvojnim opt-in.
      //   POST /blog-subscribe               { email }         → pošlje potrditveno e-pošto
      //   GET  /blog-subscribe/confirm?token=…                 → potrdi naročnino (HTML)
      //   GET  /blog-subscribe/unsubscribe?token=…             → odjava (HTML)
      //   POST /blog-subscribe/notify        { secret, slug? } → obvesti vse naročnike
      // Shramba v R2: subscribers/pending.json + subscribers/confirmed.json
      if (path === "/blog-subscribe" || path.startsWith("/blog-subscribe/")) {
        const r2 = env?.PHOTOS_R2;
        const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
        const base = url.origin;

        async function _read(key) {
          if (!r2) return [];
          try { const o = await r2.get(key); return o ? JSON.parse(await o.text()) : []; }
          catch (_) { return []; }
        }
        async function _write(key, arr) {
          if (!r2) return;
          await r2.put(key, JSON.stringify(arr), { httpMetadata: { contentType: "application/json" } });
        }
        function _esc(s) {
          return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
        }
        function _page(title, body) {
          return `<!doctype html><html lang="sl"><head><meta charset="utf-8">` +
            `<meta name="viewport" content="width=device-width,initial-scale=1">` +
            `<title>${_esc(title)} · Meteorec</title>` +
            `<style>body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;` +
            `background:#04070e;color:#e8edf8;font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;padding:1.5rem}` +
            `.card{max-width:440px;background:rgba(10,15,28,.94);border:1px solid rgba(255,255,255,.11);` +
            `border-radius:16px;padding:2rem;text-align:center;box-shadow:0 4px 28px rgba(0,0,0,.3)}` +
            `h1{font-size:1.3rem;margin:0 0 .6rem}p{color:#adc0d8;line-height:1.6;margin:.4rem 0}` +
            `a{color:#4d9ff8;text-decoration:none}</style></head>` +
            `<body><div class="card">${body}<p style="margin-top:1.2rem"><a href="https://meteorec.si/blog/">← Na blog</a></p></div></body></html>`;
        }
        function _htmlResp(html, status) {
          return new Response(html, { status: status || 200, headers: { ...CORS_ALLOWED, "Content-Type": "text/html; charset=utf-8" } });
        }
        function _json(obj, status) {
          return new Response(JSON.stringify(obj), { status: status || 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        }
        function _sendMail(to, subject, html) {
          if (!env?.RESEND_API_KEY) return Promise.resolve();
          const from = env.SUBSCRIBE_FROM || env.NOTIFY_FROM || "Meteorec <onboarding@resend.dev>";
          return fetch("https://api.resend.com/emails", {
            method: "POST",
            headers: { "Authorization": `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
            body: JSON.stringify({ from, to, subject, html }),
          }).catch(() => {});
        }

        // ── POST /blog-subscribe → nova prijava (pending + potrditvena e-pošta)
        if (path === "/blog-subscribe" && request.method === "POST") {
          if (!r2) return _json({ error: "Shramba ni dosegljiva" }, 503);
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          if (!body || typeof body !== "object") return _json({ error: "Napačni podatki" }, 400);
          if (body.website) return _json({ ok: true }); // honeypot
          const email = (body.email || "").trim().toLowerCase();
          if (!EMAIL_RE.test(email) || email.length > 120) return _json({ error: "Neveljaven e-naslov" }, 400);

          const confirmed = await _read("subscribers/confirmed.json");
          if (confirmed.some(s => s.email === email)) return _json({ ok: true, already: true });

          const pending = await _read("subscribers/pending.json");
          let rec = pending.find(s => s.email === email);
          if (!rec) {
            rec = { email, token: crypto.randomUUID().replace(/-/g, ""), ts: new Date().toISOString() };
            pending.unshift(rec);
            await _write("subscribers/pending.json", pending.slice(0, 2000));
          }
          const link = `${base}/blog-subscribe/confirm?token=${rec.token}`;
          ctx.waitUntil(_sendMail(email, "Potrdi naročnino na Meteorec blog",
            `<p>Pozdravljen!</p><p>Za dokončanje naročnine na nove članke bloga <strong>Meteorec</strong> potrdi svoj e-naslov:</p>` +
            `<p><a href="${link}" style="display:inline-block;background:#4d9ff8;color:#04070e;padding:.6rem 1.2rem;border-radius:8px;text-decoration:none;font-weight:600">Potrdi naročnino</a></p>` +
            `<p style="color:#888;font-size:.85rem">Če se nisi prijavil, to sporočilo preprosto prezri.</p>`));
          return _json({ ok: true });
        }

        // ── GET /blog-subscribe/confirm?token=…
        if (path === "/blog-subscribe/confirm" && request.method === "GET") {
          const token = url.searchParams.get("token") || "";
          if (!token) return _htmlResp(_page("Napaka", "<h1>Neveljavna povezava</h1><p>Manjka žeton za potrditev.</p>"), 400);
          const pending = await _read("subscribers/pending.json");
          const idx = pending.findIndex(s => s.token === token);
          if (idx === -1) {
            // morda že potrjeno
            const confirmed0 = await _read("subscribers/confirmed.json");
            if (confirmed0.some(s => s.token === token))
              return _htmlResp(_page("Že potrjeno", "<h1>Naročnina je že aktivna ✅</h1><p>Hvala, tvoj e-naslov je že potrjen.</p>"));
            return _htmlResp(_page("Napaka", "<h1>Povezava ni veljavna</h1><p>Žeton ne obstaja ali je potekel.</p>"), 404);
          }
          const rec = pending.splice(idx, 1)[0];
          await _write("subscribers/pending.json", pending);
          const confirmed = await _read("subscribers/confirmed.json");
          if (!confirmed.some(s => s.email === rec.email)) {
            confirmed.unshift({ email: rec.email, token: rec.token, ts: new Date().toISOString() });
            await _write("subscribers/confirmed.json", confirmed);
          }
          return _htmlResp(_page("Potrjeno", "<h1>Naročnina potrjena 🎉</h1><p>Odslej boš ob vsakem novem članku prejel e-obvestilo. Hvala!</p>"));
        }

        // ── GET /blog-subscribe/unsubscribe?token=…
        if (path === "/blog-subscribe/unsubscribe" && request.method === "GET") {
          const token = url.searchParams.get("token") || "";
          const confirmed = await _read("subscribers/confirmed.json");
          const next = confirmed.filter(s => s.token !== token);
          if (next.length !== confirmed.length) await _write("subscribers/confirmed.json", next);
          return _htmlResp(_page("Odjava", "<h1>Odjavljen 👋</h1><p>Ne bomo ti več pošiljali obvestil o novih člankih. Kadarkoli se lahko znova prijaviš.</p>"));
        }

        // ── POST /blog-subscribe/notify { secret, slug? } → obvesti naročnike
        if (path === "/blog-subscribe/notify" && request.method === "POST") {
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          const secret = env.SUBSCRIBE_SECRET || env.DELETE_SECRET;
          if (!secret || !_safeEq(body.secret, secret)) return _json({ error: "Nedovoljeno" }, 401);

          // Metapodatke lahko podamo neposredno (body.post) — tako ni odvisnosti
          // od že objavljenega blog.json (npr. tik po objavi, pred osvežitvijo Pages).
          let post = null;
          if (body.post && body.post.slug && body.post.title) {
            post = body.post;
          } else {
            let posts = [];
            try { posts = await (await fetch("https://meteorec.si/blog.json", { cf: { cacheTtl: 60 } })).json(); }
            catch (_) { return _json({ error: "blog.json ni dosegljiv" }, 502); }
            post = body.slug ? posts.find(p => p.slug === body.slug) : posts[0];
          }
          if (!post) return _json({ error: "Članek ni najden" }, 404);

          const confirmed = await _read("subscribers/confirmed.json");
          const artUrl = "https://meteorec.si" + (post.url && post.url.startsWith("/") ? post.url : "/blog/" + post.slug + ".html");
          ctx.waitUntil((async () => {
            for (const s of confirmed) {
              const unsub = `${base}/blog-subscribe/unsubscribe?token=${s.token}`;
              await _sendMail(s.email, "Nov članek na Meteorec blogu: " + post.title,
                `<h2 style="margin:0 0 .5rem">${_esc(post.title)}</h2>` +
                (post.summary ? `<p style="color:#444">${_esc(post.summary)}</p>` : "") +
                `<p><a href="${artUrl}" style="display:inline-block;background:#4d9ff8;color:#04070e;padding:.6rem 1.2rem;border-radius:8px;text-decoration:none;font-weight:600">Preberi članek →</a></p>` +
                `<hr style="border:none;border-top:1px solid #eee;margin:1.5rem 0"><p style="color:#999;font-size:.8rem">Prejemaš, ker si naročen na Meteorec blog. <a href="${unsub}" style="color:#999">Odjava</a></p>`);
            }
          })());
          return _json({ ok: true, sent: confirmed.length, post: post.slug });
        }

        return _json({ error: "Nedovoljena metoda ali pot" }, 405);
      }

      // ── /tedenski: e-poštni povzetek »Dolina v tednu« (/dolina-v-tednu/, 18. 11. 2026) ──
      // LOČEN seznam od naročnine na nove članke (/blog-subscribe): drug namen, druga privolitev. Dvojni opt-in, odjava z enim klikom.
      //   POST /tedenski/prijava   { email, website? }              → potrditvena e-pošta (5/uro po IP)
      //   GET  /tedenski/potrdi?token=…                              → potrdi
      //   GET  /tedenski/odjava?token=…                              → odjava
      //   POST /tedenski/poslji    { secret, week, subject, html }   → razpošlje potrjenim; html mora vsebovati {{ODJAVA}};
      //                                                               en teden se pošlje enkrat (KV tedenski_poslano:<week>)
      // R2: subscribers/tedenski-pending.json, subscribers/tedenski-confirmed.json (e-naslov, žeton, čas; nič drugega).
      if (path.startsWith("/tedenski/")) {
        const r2 = env?.PHOTOS_R2;
        const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
        const base = url.origin;
        const PEND = "subscribers/tedenski-pending.json", CONF = "subscribers/tedenski-confirmed.json";
        const TD_PEND_CAP = 2000, TD_CONF_CAP = 5000, TD_HTML_MAX = 100000;
        const _rd = async (key) => { if (!r2) return []; try { const o = await r2.get(key); return o ? JSON.parse(await o.text()) : []; } catch (_) { return []; } };
        const _wr = async (key, arr) => { if (r2) await r2.put(key, JSON.stringify(arr), { httpMetadata: { contentType: "application/json" } }); };
        const _e = (s) => String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
        const _pg = (title, body, status) => new Response(
          `<!doctype html><html lang="sl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${_e(title)} · Meteorec</title>` +
          `<style>body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#04070e;color:#e8edf8;font-family:system-ui,sans-serif;padding:1.5rem}` +
          `.c{max-width:440px;background:#0a0f1c;border:1px solid rgba(255,255,255,.11);border-radius:16px;padding:2rem;text-align:center}h1{font-size:1.3rem;margin:0 0 .6rem}p{color:#adc0d8;line-height:1.6}a{color:#4d9ff8}</style></head>` +
          `<body><div class="c">${body}<p><a href="https://meteorec.si/dolina-v-tednu/">← Dolina v tednu</a></p></div></body></html>`,
          { status: status || 200, headers: { ...CORS_ALLOWED, "Content-Type": "text/html; charset=utf-8" } });
        const _js = (obj, status) => new Response(JSON.stringify(obj), { status: status || 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        const _mail = (to, subject, html, headers) => {
          if (!env?.RESEND_API_KEY) return Promise.resolve(false);
          const from = env.SUBSCRIBE_FROM || env.NOTIFY_FROM || "Meteorec <onboarding@resend.dev>";
          return fetch("https://api.resend.com/emails", { method: "POST",
            headers: { "Authorization": `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
            body: JSON.stringify({ from, to, subject, html, ...(headers ? { headers } : {}) }) }).then(r => r.ok).catch(() => false);
        };

        if (path === "/tedenski/prijava" && request.method === "POST") {
          if (!r2) return _js({ error: "Shramba ni dosegljiva" }, 503);
          let body;
          try { body = await request.json(); } catch (_) { return _js({ error: "Napačni podatki" }, 400); }
          if (!body || typeof body !== "object") return _js({ error: "Napačni podatki" }, 400);
          if (body.website) return _js({ ok: true }); // honeypot
          const email = String(body.email || "").trim().toLowerCase();
          if (!EMAIL_RE.test(email) || email.length > 120) return _js({ error: "Neveljaven e-naslov" }, 400);
          if (await _ipLimited(env, request, "tedenski_rl", 5, 3600)) return _js({ error: "Preveč prijav v kratkem času, poskusite pozneje." }, 429);
          const confirmed = await _rd(CONF);
          if (confirmed.some(s => s.email === email)) return _js({ ok: true, already: true });
          const pending = await _rd(PEND);
          let rec = pending.find(s => s.email === email);
          if (!rec) {
            rec = { email, token: crypto.randomUUID().replace(/-/g, ""), ts: new Date().toISOString() };
            pending.unshift(rec);
            await _wr(PEND, pending.slice(0, TD_PEND_CAP));
          }
          const link = `${base}/tedenski/potrdi?token=${rec.token}`;
          ctx.waitUntil(_mail(email, "Potrdite prijavo na »Dolina v tednu«",
            `<p>Pozdravljeni!</p><p>Za prejemanje tedenskega povzetka vremena na Rečici ob Savinji (vsak ponedeljek) potrdite e-naslov:</p>` +
            `<p><a href="${link}" style="display:inline-block;background:#2563eb;color:#fff;padding:.6rem 1.2rem;border-radius:8px;text-decoration:none;font-weight:600">Potrdi prijavo</a></p>` +
            `<p style="color:#888;font-size:.85rem">Če se niste prijavili, sporočilo prezrite: brez potrditve ne prejmete ničesar.</p>`));
          return _js({ ok: true });
        }

        if (path === "/tedenski/potrdi" && request.method === "GET") {
          const token = url.searchParams.get("token") || "";
          if (!token) return _pg("Napaka", "<h1>Neveljavna povezava</h1><p>Manjka žeton.</p>", 400);
          const pending = await _rd(PEND);
          const i = pending.findIndex(s => s.token === token);
          if (i === -1) {
            if ((await _rd(CONF)).some(s => s.token === token)) return _pg("Že potrjeno", "<h1>Prijava je že aktivna</h1><p>Hvala, e-naslov je že potrjen.</p>");
            return _pg("Napaka", "<h1>Povezava ni veljavna</h1><p>Žeton ne obstaja ali je potekel.</p>", 404);
          }
          const rec = pending.splice(i, 1)[0];
          await _wr(PEND, pending);
          const confirmed = await _rd(CONF);
          if (!confirmed.some(s => s.email === rec.email)) { confirmed.unshift({ email: rec.email, token: rec.token, ts: new Date().toISOString() }); await _wr(CONF, confirmed.slice(0, TD_CONF_CAP)); }
          return _pg("Potrjeno", "<h1>Prijava potrjena</h1><p>Prvi povzetek prejmete v ponedeljek. Odjava je v vsakem sporočilu z enim klikom.</p>");
        }

        if (path === "/tedenski/odjava" && request.method === "GET") {
          const token = url.searchParams.get("token") || "";
          const confirmed = await _rd(CONF);
          const next = confirmed.filter(s => !token || s.token !== token);
          if (token && next.length !== confirmed.length) await _wr(CONF, next);
          const pending = await _rd(PEND);
          const np = pending.filter(s => s.token !== token);
          if (token && np.length !== pending.length) await _wr(PEND, np);
          return _pg("Odjava", "<h1>Odjavljeni</h1><p>Tedenskih povzetkov ne boste več prejemali. Kadarkoli se lahko znova prijavite.</p>");
        }

        if (path === "/tedenski/poslji" && request.method === "POST") {
          let body;
          try { body = await request.json(); } catch (_) { return _js({ error: "Napačni podatki" }, 400); }
          const secret = env.SUBSCRIBE_SECRET || env.DELETE_SECRET;
          if (!body || !secret || !_safeEq(body.secret, secret)) return _js({ error: "Nedovoljeno" }, 401);
          const week = String(body.week || ""), subject = String(body.subject || "").trim(), html = typeof body.html === "string" ? body.html : "";
          if (!/^\d{4}-\d{2}-\d{2}$/.test(week) || !subject || subject.length > 150 || !html || html.length > TD_HTML_MAX || !html.includes("{{ODJAVA}}"))
            return _js({ error: "Neveljavna vsebina (teden, zadeva ali html brez {{ODJAVA}})" }, 400);
          const kv = env?.COUNTER_KV, key = "tedenski_poslano:" + week;
          if (kv && !body.force && await kv.get(key)) return _js({ ok: true, sent: 0, already: true });
          const confirmed = await _rd(CONF);
          if (!confirmed.length) return _js({ ok: true, sent: 0 });
          if (kv) await kv.put(key, new Date().toISOString(), { expirationTtl: 30 * 86400 });
          ctx.waitUntil((async () => {
            for (const s of confirmed) {
              const unsub = `${base}/tedenski/odjava?token=${s.token}`;
              await _mail(s.email, subject, html.split("{{ODJAVA}}").join(unsub), { "List-Unsubscribe": `<${unsub}>` });
            }
          })());
          return _js({ ok: true, sent: confirmed.length, week });
        }
        return _js({ error: "Nedovoljena metoda ali pot" }, 405);
      }

      // ── /premium (gobarska napoved — plačljivi dostop) ──────
      //   POST /premium/data      Bearer PREMIUM_SYNC_KEY → store forecast JSON (from GitHub Action);
      //                           telo je gzipano (X-Premium-Gzip: 1), ?kind=today shrani dnevni izvleček
      //   POST /premium/webhook   Paddle Billing notification (signature-verified)
      //   POST /premium/login     { email } → magic link via Resend. Ko je
      //                           env.PREMIUM_FREE_LAUNCH="true" in (e)poštni
      //                           naslov (še) nima aktivne naročnine, se mu tu
      //                           samodejno podeli brezplačna ("brezplacno",
      //                           glej FREE_LAUNCH_DAYS spodaj) — brez Paddla.
      //                           To je edini vratar za forecast/identify/
      //                           diary/alerts (vsi gredo skozi _authedSub()),
      //                           zato ta zastavica med sezonskim zagonom
      //                           odpre vse premium zmožnosti — brezplačno,
      //                           a šele po vpisu e-naslova.
      //   GET  /premium/subscribers Bearer DELETE_SECRET (admin) → list vseh naročnikov
      //   GET  /premium/verify    Bearer token → { ok, plan, expires }
      //   GET  /premium/forecast  Bearer token → premium forecast JSON
      //   GET  /premium/alerts    Bearer token → saved custom alert rules
      //   POST /premium/alerts    Bearer token → replace custom alert rules
      //   POST /premium/notify    Bearer PREMIUM_SYNC_KEY → per-subscriber rule check + email (from CI, daily)
      // Storage (COUNTER_KV):
      //   premium:data              — latest premium forecast JSON (gzip, metadata.gzip=true)
      //   premium:today             — day-0 digest (plain JSON) for /premium/notify + rule validation
      //   premium:sub:<email>       — { email, plan, expires, customer_id, updated }
      //   premium:tok:<token>       — { email, ts }  (TTL 90 days; sub expiry re-checked on every read)
      //   premium:alertrules:<email> — [{ species_id, location, min_elev_m, threshold }, …] (max 5)
      //   premium:alertstate:<email> — { date } — last day this subscriber's alert fired (cooldown)
      if (path.startsWith("/premium/")) {
        const kv = env?.COUNTER_KV;
        const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
        const PAGE_URL = "https://meteorec.si/gobarska-napoved/";
        const TOKEN_TTL_S = 60 * 60 * 24 * 90;
        const LOGIN_RL_MAX = 5;
        const LOGIN_RL_TTL_S = 15 * 60; // sekund — isto okno kot gallery admin lockout
        // Sezonski zagon — glej PREMIUM_FREE_LAUNCH v tools/generate_gobe_page.py.
        // Ko je true, /premium/login spodaj brezplačno podeli naročnino (ni
        // Paddle nakupa), ki traja do konca cele naslednje sezone.
        const FREE_LAUNCH = String(env?.PREMIUM_FREE_LAUNCH || "").toLowerCase() === "true";
        const FREE_LAUNCH_GRANT_DAYS = 396; // ~13 mesecev — čez celo naslednjo gobarsko sezono

        function _json(obj, status) {
          return new Response(JSON.stringify(obj), {
            status: status || 200,
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" },
          });
        }
        function _sendMail(to, subject, html) {
          if (!env?.RESEND_API_KEY) return Promise.resolve();
          const from = env.PREMIUM_FROM || env.NOTIFY_FROM || "Meteorec <onboarding@resend.dev>";
          return fetch("https://api.resend.com/emails", {
            method: "POST",
            headers: { "Authorization": `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
            body: JSON.stringify({ from, to, subject, html }),
          }).catch(() => {});
        }
        async function _hmacHex(secret, msg) {
          const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret),
            { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
          const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(msg));
          return [...new Uint8Array(sig)].map(b => b.toString(16).padStart(2, "0")).join("");
        }
        function _tsEqual(a, b) {
          // constant-time string comparison
          if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
          let r = 0;
          for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
          return r === 0;
        }
        function _bearer() {
          const h = request.headers.get("Authorization") || "";
          if (h.startsWith("Bearer ")) return h.slice(7).trim();
          return (url.searchParams.get("token") || "").trim();
        }
        async function _subFor(email) {
          try { return JSON.parse(await kv.get(`premium:sub:${email}`)); } catch (_) { return null; }
        }
        async function _newToken(email) {
          const tok = (crypto.randomUUID() + crypto.randomUUID()).replace(/-/g, "");
          await kv.put(`premium:tok:${tok}`, JSON.stringify({ email, ts: new Date().toISOString() }),
            { expirationTtl: TOKEN_TTL_S });
          return tok;
        }
        async function _authedSub() {
          // token → subscriber record, or null when token/subscription invalid
          const tok = _bearer();
          if (!tok) return null;
          let rec; try { rec = JSON.parse(await kv.get(`premium:tok:${tok}`)); } catch (_) { return null; }
          if (!rec?.email) return null;
          const sub = await _subFor(rec.email);
          if (!sub?.expires || new Date(sub.expires) < new Date()) return null;
          return sub;
        }
        // Današnji dan brez razlag in komponent (premium_today() v
        // gobe_model.py) — vhod za alarme in za preverjanje pravil. Cele
        // napovedi (`premium:data`, ~12 MiB odvito) se tu NE sme razčleniti:
        // JSON.parse te velikosti preseže pomnilnik Workerja. Staro vrednost
        // brez izvlečka poberemo le, če je nestisnjena in torej iz časa pred
        // to spremembo — takrat je bila dovolj majhna, da je parse še šel.
        async function _premiumToday() {
          const digest = await kv.get("premium:today", { type: "json" });
          if (digest) return digest;
          const { value, metadata } = await kv.getWithMetadata("premium:data", { type: "text" });
          if (!value || metadata?.gzip) return null;
          try { return JSON.parse(value); } catch (_) { return null; }
        }
        function _magicLinkMail(link) {
          return `<p>Pozdravljen, gobar!</p>` +
            `<p>Tvoj dostop do <strong>gobarske napovedi Premium</strong> (7-dnevna napoved po vrstah in lokacijah):</p>` +
            `<p><a href="${link}" style="display:inline-block;background:#4d9ff8;color:#04070e;padding:.6rem 1.2rem;border-radius:8px;text-decoration:none;font-weight:600">Odpri gobarsko napoved 🍄</a></p>` +
            `<p style="color:#888;font-size:.85rem">Povezava velja 90 dni in deluje na vseh tvojih napravah. ` +
            `Nov dostop lahko kadarkoli zahtevaš na ${PAGE_URL} z istim e-naslovom.</p>` +
            `<p style="color:#888;font-size:.85rem">Napoved je indeks ugodnosti pogojev, ne obljuba najdbe — gozd ima vedno zadnjo besedo.</p>`;
        }

        if (!kv) return _json({ error: "Shramba ni dosegljiva" }, 503);

        // ── POST /premium/data — GitHub Action pushes the daily premium JSON
        // Payload pride GZIPAN (glej gobe-forecast.yml) in tak tudi ostane v
        // KV; /premium/forecast ga odvije šele ob branju, v toku.
        //
        // Zakaj: meja je bila najprej 1 MiB, nato 8 MiB, in payload je obakrat
        // zrasel čeznjo (18. 7. 2026 na ~2 MiB, konec avgusta 2026 na ~27 MB
        // z razširitvijo na 97 lokacij × 108 vrst × 7 dni). Vsak push je od
        // tam tiho odpovedal s 413 — curl -sf v delovnem toku je napako
        // požrl — KV pa je tedne stregla staro napoved, tako da je stran
        // septembra kazala avgustovsko "Napoved po gozdovih". Stisnjen je
        // isti payload ~0,5 MiB, kar meje ne bo doseglo niti ob nadaljnji
        // rasti baze; korak v delovnem toku zdaj tudi pade, če push ne uspe.
        //
        // Preverjanje je namenoma poceni: payload se odvije v toku (nikoli ni
        // cel v pomnilniku), preveri se le velikost in prvi odsek, kjer mora
        // biti `locations_count` (premium_wire() v gobe_model.py ga zato piše
        // med prva polja). JSON.parse celote bi pri 12 MiB pojedel pomnilnik
        // Workerja — iz istega razloga notify/alerts spodaj berejo izvleček
        // `premium:today`, ne te vrednosti.
        if (path === "/premium/data" && request.method === "POST") {
          const syncKey = env?.PREMIUM_SYNC_KEY;
          const auth = request.headers.get("Authorization") || "";
          if (!syncKey || !_tsEqual(auth, `Bearer ${syncKey}`)) return _json({ error: "Nedovoljeno" }, 401);
          const MAX_UPLOAD = 8 * 1024 * 1024;    // stisnjeno (ali surovo, ob starem odjemalcu)
          const MAX_RAW = 64 * 1024 * 1024;      // odvito — KV vrednost sme do 25 MiB, gzip ostane pod tem
          const kind = url.searchParams.get("kind") === "today" ? "premium:today" : "premium:data";
          const gzipped = request.headers.get("X-Premium-Gzip") === "1";
          const buf = await request.arrayBuffer();
          if (buf.byteLength > MAX_UPLOAD) return _json({ error: "Preveliko" }, 413);

          let head = "", total = 0;
          if (gzipped) {
            const reader = new Response(buf).body
              .pipeThrough(new DecompressionStream("gzip")).getReader();
            const dec = new TextDecoder();
            try {
              for (;;) {
                const { done, value } = await reader.read();
                if (done) break;
                total += value.byteLength;
                if (total > MAX_RAW) { await reader.cancel(); return _json({ error: "Preveliko (odvito)" }, 413); }
                if (head.length < 4096) head += dec.decode(value, { stream: true });
              }
            } catch (_) { return _json({ error: "Neveljaven gzip" }, 400); }
          } else {
            head = new TextDecoder().decode(buf.slice(0, 4096));
            total = buf.byteLength;
          }
          // Izvleček (kind=today) je majhen in ga je pošteno preveriti v celoti;
          // pri celotni napovedi zadošča glava, ker JSON.parse ni izvedljiv.
          if (kind === "premium:today") {
            let parsed;
            try { parsed = JSON.parse(gzipped ? await new Response(new Response(buf).body
              .pipeThrough(new DecompressionStream("gzip"))).text() : new TextDecoder().decode(buf)); }
            catch (_) { return _json({ error: "Neveljaven JSON" }, 400); }
            if (!Array.isArray(parsed?.locations) || !parsed.locations.length)
              return _json({ error: "Manjkajo lokacije" }, 422);
          } else if (!/"locations_count":\s*[1-9]/.test(head)) {
            return _json({ error: "Manjkajo lokacije" }, 422);
          }
          const generated = (head.match(/"generated":"([^"]{1,40})"/) || [])[1] || null;
          await kv.put(kind, buf, { metadata: { gzip: gzipped, raw_bytes: total, generated } });
          return _json({ ok: true, key: kind, bytes: buf.byteLength, raw_bytes: total, generated });
        }

        // ── POST /premium/webhook — Paddle Billing notifications
        if (path === "/premium/webhook" && request.method === "POST") {
          const secret = env?.PADDLE_WEBHOOK_SECRET;
          if (!secret) return _json({ error: "Webhook ni konfiguriran" }, 503);
          const raw = await request.text();
          // Paddle-Signature: ts=<unix>;h1=<hmac-sha256 of "<ts>:<raw body>">
          const sig = Object.fromEntries((request.headers.get("Paddle-Signature") || "")
            .split(";").map(p => p.split("=")));
          if (!sig.ts || !sig.h1) return _json({ error: "Manjka podpis" }, 401);
          const expected = await _hmacHex(secret, `${sig.ts}:${raw}`);
          if (!_tsEqual(expected, sig.h1)) return _json({ error: "Neveljaven podpis" }, 401);

          let evt; try { evt = JSON.parse(raw); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          // transaction.completed covers both the first purchase and every
          // subscription renewal; expiry-based access makes cancel events moot.
          if (evt.event_type !== "transaction.completed")
            return _json({ ok: true, ignored: evt.event_type || "?" });

          const data = evt.data || {};
          let email = (data.custom_data?.email || "").toLowerCase().trim();
          if (!EMAIL_RE.test(email)) {
            // Fall back to the Paddle customer record
            email = "";
            if (env?.PADDLE_API_KEY && data.customer_id) {
              try {
                const base = env.PADDLE_API_BASE || "https://api.paddle.com";
                const r = await fetch(`${base}/customers/${data.customer_id}`,
                  { headers: { "Authorization": `Bearer ${env.PADDLE_API_KEY}` } });
                if (r.ok) email = ((await r.json())?.data?.email || "").toLowerCase().trim();
              } catch (_) {}
            }
          }
          if (!EMAIL_RE.test(email)) return _json({ error: "E-naslova ni bilo mogoče ugotoviti" }, 422);

          const isSeason = (data.items || []).some(it => it?.price?.id && it.price.id === env.PADDLE_PRICE_SEASON);
          const plan = isSeason ? "sezona" : "mesecna";
          const now = new Date();
          let expires;
          if (isSeason) {
            const [mm, dd] = (env.PREMIUM_SEASON_END || "11-30").split("-").map(Number);
            expires = new Date(Date.UTC(now.getUTCFullYear(), mm - 1, dd, 23, 59, 59));
            if (expires < now) expires = new Date(Date.UTC(now.getUTCFullYear() + 1, mm - 1, dd, 23, 59, 59));
          } else {
            expires = new Date(now.getTime() + 33 * 864e5); // 30 days + grace for renewal lag
          }
          const prev = await _subFor(email);
          if (prev?.expires && new Date(prev.expires) > expires) expires = new Date(prev.expires);
          await kv.put(`premium:sub:${email}`, JSON.stringify({
            email, plan, expires: expires.toISOString(),
            customer_id: data.customer_id || null, updated: now.toISOString(),
          }));
          // Send the access link right away — no separate login step after payment
          const tok = await _newToken(email);
          ctx.waitUntil(_sendMail(email, "Tvoj dostop do gobarske napovedi Premium 🍄",
            _magicLinkMail(`${PAGE_URL}?token=${tok}`)));
          return _json({ ok: true, plan });
        }

        // ── POST /premium/login { email } — (re)send magic link
        if (path === "/premium/login" && request.method === "POST") {
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          if (!body || typeof body !== "object") return _json({ error: "Napačni podatki" }, 400);
          if (body.website) return _json({ ok: true }); // honeypot
          const email = (body.email || "").trim().toLowerCase();
          if (!EMAIL_RE.test(email) || email.length > 120) return _json({ error: "Neveljaven e-naslov" }, 400);
          // Rate-limit per email so a script can't hammer the mail-send path.
          // Same neutral response as success either way — a different reply
          // here would itself leak "this email is being rate-limited", which
          // is as much of an oracle as leaking subscription status.
          if (kv) {
            const rlKey = "premium_login_rl:" + email;
            const count = parseInt((await kv.get(rlKey)) || "0") || 0;
            if (count >= LOGIN_RL_MAX) {
              return _json({ ok: true, msg: "Če je e-naslov naročen, smo nanj poslali povezavo za dostop." });
            }
            await kv.put(rlKey, String(count + 1), { expirationTtl: LOGIN_RL_TTL_S });
          }
          let sub = await _subFor(email);
          const hasAccess = sub?.expires && new Date(sub.expires) > new Date();
          if (!hasAccess && FREE_LAUNCH) {
            // Brezplačen zagon: ni treba plačati, da dobiš dostop — vsak
            // e-naslov, ki (še) nima naročnine, jo tu dobi brezplačno. To
            // odklene identify/diary/alerts enako kot pravo naročnino, ker vsi
            // gredo skozi isti _authedSub().
            const now = new Date();
            const expires = new Date(now.getTime() + FREE_LAUNCH_GRANT_DAYS * 864e5);
            sub = { email, plan: "brezplacno", expires: expires.toISOString(), customer_id: null, updated: now.toISOString() };
            await kv.put(`premium:sub:${email}`, JSON.stringify(sub));
          }
          const granted = sub?.expires && new Date(sub.expires) > new Date();
          if (granted) {
            const tok = await _newToken(email);
            ctx.waitUntil(_sendMail(email, "Povezava do gobarske napovedi 🍄",
              _magicLinkMail(`${PAGE_URL}?token=${tok}`)));
          }
          // FREE_LAUNCH always grants on a valid address, so the response can
          // say so outright; outside it, same neutral answer either way so a
          // caller can't use this to learn who is subscribed.
          return _json({ ok: true, msg: (granted && FREE_LAUNCH)
            ? "Povezavo za dostop smo poslali na tvoj e-naslov — preveri tudi vsiljeno pošto."
            : "Če je e-naslov naročen, smo nanj poslali povezavo za dostop." });
        }

        // ── GET /premium/subscribers — admin: list all e-naslovi z dostopom
        // Enako admin geslo kot galerija (Bearer env.DELETE_SECRET prek
        // _galleryAdminAuthed, definiran zgoraj — isti lockout, en admin,
        // en secret). premium:sub:<email> zapisi so shranjeni brez metadata,
        // zato list() prebere samo ključe in nato vsak zapis posebej (get) —
        // pri velikosti te naročniške baze (deseti/stoti zapisi med sezonskim
        // zagonom) je to poceni; ob resnični rasti bi kazalo dodati metadata
        // ob kv.put() v /premium/login in /premium/webhook namesto N+1 branja.
        if (path === "/premium/subscribers" && request.method === "GET") {
          const auth = await _galleryAdminAuthed(request, env);
          if (!auth.ok) return _json({ error: auth.error }, auth.status);
          const cursor = url.searchParams.get("cursor") || undefined;
          const listed = await kv.list({ prefix: "premium:sub:", limit: 1000, cursor });
          const subs = [];
          for (const k of listed.keys) {
            let rec; try { rec = JSON.parse(await kv.get(k.name)); } catch (_) { continue; }
            if (rec?.email) subs.push(rec);
          }
          subs.sort((a, b) => new Date(b.updated || 0) - new Date(a.updated || 0));
          const now = new Date();
          const active = subs.filter(s => s.expires && new Date(s.expires) > now).length;
          return _json({
            subscribers: subs, count: subs.length, active,
            truncated: !listed.list_complete, cursor: listed.list_complete ? null : listed.cursor,
          });
        }

        // ── GET /premium/verify — is this token still good?
        if (path === "/premium/verify" && request.method === "GET") {
          const sub = await _authedSub();
          if (!sub) return _json({ ok: false }, 401);
          return _json({ ok: true, plan: sub.plan, expires: sub.expires });
        }

        // ── GET /premium/forecast — the paid payload
        // Sezonski zagon: FREE_LAUNCH (env.PREMIUM_FREE_LAUNCH v wrangler.toml,
        // glej PREMIUM_FREE_LAUNCH v tools/generate_gobe_page.py) naredi dostop
        // brezplačen, ne pa odprt — žeton je še vedno obvezen, dobi pa se ga
        // brezplačno prek /premium/login (glej FREE_LAUNCH zgoraj). Tako mora
        // vsak obiskovalec pustiti e-naslov, preden vidi napoved, tudi med
        // brezplačnim zagonom.
        if (path === "/premium/forecast" && request.method === "GET") {
          const sub = await _authedSub();
          if (!sub) return _json({ error: "Neveljaven ali potekel dostop", code: 401 }, 401);
          // Vrednost je stisnjena (glej /premium/data zgoraj) in se odvije v
          // toku — odjemalec dobi popolnoma enak JSON kot prej, Worker pa ga
          // nikoli nima celega v pomnilniku.
          const { value, metadata } = await kv.getWithMetadata("premium:data", { type: "stream" });
          if (!value) return _json({ error: "Napoved še ni pripravljena" }, 503);
          const body = metadata?.gzip ? value.pipeThrough(new DecompressionStream("gzip")) : value;
          return new Response(body, {
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" },
          });
        }

        // ── POST /premium/identify — AI prepoznava gobe iz fotografije
        // Teče na Cloudflare Workers AI (@cf/moondream/moondream3.1-9B-A2B), ne
        // na plačljivem Anthropic API kot prej — Workers AI ima 10.000
        // brezplačnih "Neuronov" na dan (resetira se ob 00:00 UTC, isti
        // Cloudflare račun kot ta Worker, brez ločenega ključa/plačila), kar je
        // za en klic identify (slika + poziv z bazo vrst) okvirno ducat deset
        // klicev na dan zastonj. Glej docs/premium-setup.md. IDENTIFY_DAILY_CAP
        // spodaj je dodatna varovalka pod tem pragom, da tudi ob nenadnem
        // zanimanju dan ne preseže brezplačne kvote.
        if (path === "/premium/identify" && request.method === "POST") {
          const sub = await _authedSub();
          if (!sub) return _json({ error: "Neveljaven ali potekel dostop", code: 401 }, 401);
          if (!env.AI) return _json({ error: "AI prepoznava trenutno ni na voljo" }, 503);

          const dailyCap = parseInt(env.IDENTIFY_DAILY_CAP || "50", 10);
          const dayKey = "identify_daily:" + new Date().toISOString().slice(0, 10);
          const dayCount = parseInt((await kv.get(dayKey)) || "0", 10) || 0;
          if (dayCount >= dailyCap) {
            return _json({ error: "AI prepoznava je za danes razporejena (brezplačna dnevna kvota) — poskusi jutri." }, 429);
          }

          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          const raw = String(body.image || "");
          const m = raw.match(/^data:(image\/(?:jpeg|png|webp));base64,(.+)$/s);
          if (!m) return _json({ error: "Manjka slika (jpeg/png/webp)" }, 400);
          const imgB64 = m[2];
          if (imgB64.length > 6_000_000) return _json({ error: "Slika je prevelika" }, 413);

          // Samo ime + užitnost, brez besedila o dvojnicah — poln dbLines (z
          // dvojnica opisi vsake vrste) je vprašanje napihnil na ~9900 znakov,
          // kar je ta majhen model (moondream, primarno query/caption, ne
          // sklepanje po 50-vrstičnem referenčnem seznamu) pahnilo v
          // ponavljanje istega stavka, dokler ni zmanjkalo max_tokens
          // (finish_reason:"length") — brez veljavnega JSON-a na koncu.
          // Nevarne dvojnice ostanejo pokrite prek splošnega navodila spodaj
          // (točki 3–4), ne prek poimenskega seznama.
          const dbLines = GOBE_SPECIES_DB.map(s => `- ${s.sl} (${s.lat}) — ${s.ed}`).join("\n");
          const question = `Si mikološki pomočnik za gobarje v Zgornji Savinjski dolini, Slovenija. Uporabnik je poslal fotografijo gobe, najdene na terenu.

Referenčna baza vrst te doline (uporabi ta slovenska imena, kadar gre za isto vrsto):
${dbLines}

Naloga:
1. Predlagaj 1–3 najverjetnejše vrste (najprej najbolj verjetna), po možnosti iz zgornje baze.
2. Za vsak predlog: slovensko in latinsko ime, zanesljivost (nizka/srednja/visoka), kratko utemeljitev (barva, oblika, rast, habitat) in užitnost.
3. Če obstaja nevarna dvojnica, jo IZRECNO navedi z opozorilom.
4. Če fotografija ni dovolj jasna, ali gre morda za mušnico (Amanita) ali drug nevaren rod, bodi še posebej previden in to jasno povej.

Odgovori IZKLJUČNO z enim samim JSON objektom, brez uvoda, brez razlage izven njega in brez markdown ograjic, natanko v tej obliki:
{"candidates":[{"name_sl":"...","name_lat":"...","confidence":"nizka|srednja|visoka","reasoning":"...","edibility":"...","warning":"..."}],"unclear":false,"note":"..."}
Polje "warning" izpusti (ali pusti prazno), če ni nevarne dvojnice. "candidates" naj bo prazen seznam in "unclear":true, če fotografija ne zadošča za noben predlog.

POMEMBNO: Nikoli ne trdi 100% gotovosti. Vedno spomni uporabnika (v "note"), naj se ob najmanjšem dvomu obrne na mikologa ali gobarsko društvo, preden gobo zaužije.`;

          let aiData;
          try {
            // stream:false je obvezen — privzeto je true, kar vrne ReadableStream
            // namesto {answer:...} in bi spodnji aiData?.answer vedno bral prazno,
            // ne glede na kakovost fotografije.
            aiData = await env.AI.run("@cf/moondream/moondream3.1-9B-A2B", {
              image: raw, task: "query", question, reasoning: false, max_tokens: 1500, stream: false,
            });
          } catch (e) { return _json({ error: "AI storitev ni dosegljiva", upstream_detail: String(e) }, 502); }

          // env.AI.run() vrne {result:{answer,...}, usage:{...}} za ta model —
          // raw aiData.answer je vedno undefined.
          const answer = String(aiData?.result?.answer || aiData?.answer || aiData?.response || "").trim();
          const jsonMatch = answer.match(/\{[\s\S]*\}/);
          let parsed = null;
          if (jsonMatch) { try { parsed = JSON.parse(jsonMatch[0]); } catch (_) { parsed = null; } }

          await kv.put(dayKey, String(dayCount + 1), { expirationTtl: 2 * 86400 });

          if (!parsed || !Array.isArray(parsed.candidates)) {
            // Model didn't return clean JSON — still hand back something
            // useful (the raw answer as a note) instead of a hard failure.
            return _json({ ok: true, candidates: [], unclear: true,
              note: answer || "AI ni vrnil razpoznavnega odgovora. Poskusi z bolj ostro fotografijo." });
          }
          return _json({ ok: true, candidates: parsed.candidates, unclear: !!parsed.unclear, note: parsed.note || "" });
        }

        // ── Gobarjev dnevnik: sinhronizacija med napravami (premium) ──────────
        // Fotografije gredo v R2 (ločeno od metapodatkov, da KV zapis ostane majhen).
        async function _diaryPhotoHash(email) {
          const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(email));
          return [...new Uint8Array(digest)].slice(0, 8).map(b => b.toString(16).padStart(2, "0")).join("");
        }

        // ── POST /premium/diary/photo { image: dataURL } → { ok, url }
        if (path === "/premium/diary/photo" && request.method === "POST") {
          const sub = await _authedSub();
          if (!sub) return _json({ error: "Neveljaven ali potekel dostop", code: 401 }, 401);
          if (!env.PHOTOS_R2) return _json({ error: "Shramba slik ni na voljo" }, 503);
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          const raw = String(body.image || "");
          const m = raw.match(/^data:(image\/(?:jpeg|png|webp));base64,(.+)$/s);
          if (!m) return _json({ error: "Manjka slika (jpeg/png/webp)" }, 400);
          const [, mediaType, imgB64] = m;
          if (imgB64.length > 4_000_000) return _json({ error: "Slika je prevelika" }, 413);
          const ext = mediaType === "image/png" ? "png" : mediaType === "image/webp" ? "webp" : "jpg";
          const owner = await _diaryPhotoHash(sub.email);
          const uuid = crypto.randomUUID().split("-")[0];
          const key = `diary/${owner}/${Date.now()}-${uuid}.${ext}`;
          const bytes = Uint8Array.from(atob(imgB64), c => c.charCodeAt(0));
          await env.PHOTOS_R2.put(key, bytes, { httpMetadata: { contentType: mediaType } });
          return _json({ ok: true, url: `/premium/diary/img/${key}` });
        }

        // ── GET /premium/diary/img/<key> — serve a diary photo (own photos only)
        if (path.startsWith("/premium/diary/img/")) {
          const sub = await _authedSub();
          if (!sub) return _json({ error: "Neveljaven ali potekel dostop", code: 401 }, 401);
          if (!env.PHOTOS_R2) return _json({ error: "Shramba slik ni na voljo" }, 503);
          const key = path.slice("/premium/diary/img/".length);
          const owner = await _diaryPhotoHash(sub.email);
          if (!key.startsWith(`diary/${owner}/`)) return _json({ error: "Ni dovoljeno" }, 403);
          const obj = await env.PHOTOS_R2.get(key);
          if (!obj) return new Response("Not found", { status: 404, headers: CORS_ALLOWED });
          return new Response(obj.body, {
            headers: { ...CORS_ALLOWED, "Content-Type": obj.httpMetadata?.contentType || "image/jpeg",
              "Cache-Control": "private, max-age=86400" },
          });
        }

        // ── GET /premium/diary — vrni celoten dnevnik za napravo/e
        if (path === "/premium/diary" && request.method === "GET") {
          const sub = await _authedSub();
          if (!sub) return _json({ error: "Neveljaven ali potekel dostop", code: 401 }, 401);
          let entries = [];
          try { entries = JSON.parse(await kv.get(`premium:diary:${sub.email}`)) || []; } catch (_) {}
          return _json({ ok: true, entries });
        }

        // ── POST /premium/diary { entries:[...] } — zamenjaj celoten dnevnik
        if (path === "/premium/diary" && request.method === "POST") {
          const sub = await _authedSub();
          if (!sub) return _json({ error: "Neveljaven ali potekel dostop", code: 401 }, 401);
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          if (!Array.isArray(body.entries)) return _json({ error: "Manjka seznam najdb" }, 422);
          if (body.entries.length > 2000) return _json({ error: "Predolg dnevnik" }, 413);
          const raw = JSON.stringify(body.entries);
          if (raw.length > 1024 * 1024) return _json({ error: "Dnevnik je prevelik" }, 413);
          await kv.put(`premium:diary:${sub.email}`, raw);
          return _json({ ok: true, count: body.entries.length });
        }

        // ── GET /premium/alerts — vrni lastna pravila za "moje alarme"
        if (path === "/premium/alerts" && request.method === "GET") {
          const sub = await _authedSub();
          if (!sub) return _json({ error: "Neveljaven ali potekel dostop", code: 401 }, 401);
          let rules = [];
          try { rules = JSON.parse(await kv.get(`premium:alertrules:${sub.email}`)) || []; } catch (_) {}
          return _json({ ok: true, rules });
        }

        // ── POST /premium/alerts { rules:[{species_id,location,min_elev_m,threshold}] }
        // Vsako pravilo se preveri ob dnevnem /premium/notify: species_id/location
        // null = katerakoli vrsta/območje (isto kot stari privzeti globalni alarm).
        if (path === "/premium/alerts" && request.method === "POST") {
          const sub = await _authedSub();
          if (!sub) return _json({ error: "Neveljaven ali potekel dostop", code: 401 }, 401);
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          if (!Array.isArray(body.rules)) return _json({ error: "Manjka seznam pravil" }, 422);
          const MAX_RULES = 5;
          if (body.rules.length > MAX_RULES) return _json({ error: `Največ ${MAX_RULES} alarmov` }, 413);

          let knownSpecies = null, knownLocations = null;
          try {
            const data = await _premiumToday();
            if (data) {
              knownSpecies = new Set(Object.keys(data.species_meta || {}));
              knownLocations = new Set((data.locations || []).map(l => l.name));
            }
          } catch (_) {}

          const clean = [];
          for (const r of body.rules) {
            if (!r || typeof r !== "object") continue;
            const species_id = r.species_id ? String(r.species_id).slice(0, 80) : null;
            if (species_id && knownSpecies && !knownSpecies.has(species_id))
              return _json({ error: "Neznana vrsta v pravilu" }, 422);
            const location = r.location ? String(r.location).slice(0, 80) : null;
            if (location && knownLocations && !knownLocations.has(location))
              return _json({ error: "Neznano območje v pravilu" }, 422);
            const min_elev_m = (r.min_elev_m === null || r.min_elev_m === undefined || r.min_elev_m === "")
              ? null : Math.max(0, Math.min(3000, parseInt(r.min_elev_m, 10) || 0));
            const threshold = Math.max(1, Math.min(100, parseInt(r.threshold, 10) || 70));
            clean.push({ species_id, location, min_elev_m, threshold });
          }
          await kv.put(`premium:alertrules:${sub.email}`, JSON.stringify(clean));
          return _json({ ok: true, count: clean.length });
        }

        // ── POST /premium/notify — daily per-user "my conditions match" alert (from CI)
        // Each subscriber has up to 5 rules (premium:alertrules:<email>); a
        // subscriber with none saved yet falls back to the original single
        // "any species, any forest, ≥ PREMIUM_ALERT_THRESHOLD" behaviour, so
        // existing subscribers keep getting alerts without any action.
        if (path === "/premium/notify" && request.method === "POST") {
          const secret = env.PREMIUM_SYNC_KEY;
          const auth = request.headers.get("Authorization") || "";
          if (!secret || !_tsEqual(auth, `Bearer ${secret}`)) return _json({ error: "Nedovoljeno" }, 401);

          let data; try { data = await _premiumToday(); } catch (_) { data = null; }
          if (!data) return _json({ error: "Ni podatkov" }, 503);
          const meta = data.species_meta || {};
          const defaultThreshold = parseInt(env.PREMIUM_ALERT_THRESHOLD || "70", 10);
          const cooldownD = parseInt(env.PREMIUM_ALERT_COOLDOWN_DAYS || "5", 10);
          const today = new Date().toISOString().slice(0, 10);

          // Best (forest, species) match for one rule among today's data, or
          // null if nothing in scope reaches the rule's own threshold.
          function evalRule(rule) {
            let best = null;
            for (const loc of data.locations || []) {
              if (rule.location && loc.name !== rule.location) continue;
              if (rule.min_elev_m != null && (loc.elev_m == null || loc.elev_m < rule.min_elev_m)) continue;
              const d0 = (loc.days || [])[0];
              if (!d0) continue;
              let index, species;
              if (rule.species_id) {
                const s = (d0.species || []).find(x => x.id === rule.species_id);
                if (!s) continue;
                index = s.index; species = meta[rule.species_id]?.name_sl || rule.species_id;
              } else {
                index = d0.overall;
                const top = (d0.species || [])[0];
                species = top ? (meta[top.id]?.name_sl || null) : null;
              }
              if (!best || index > best.index) best = { index, level: d0.level, forest: loc.name, species };
            }
            return (best && best.index >= (rule.threshold || defaultThreshold)) ? best : null;
          }

          const toNotify = []; // { email, hits }
          let checked = 0;
          let cursor;
          do {
            const page = await kv.list({ prefix: "premium:sub:", cursor });
            for (const k of page.keys) {
              let s; try { s = JSON.parse(await kv.get(k.name)); } catch (_) { continue; }
              if (!s?.email || s.alerts === false) continue;
              if (!s.expires || new Date(s.expires) < new Date()) continue;
              checked++;

              let rules;
              try { rules = JSON.parse(await kv.get(`premium:alertrules:${s.email}`)); } catch (_) { rules = null; }
              if (!Array.isArray(rules) || !rules.length)
                rules = [{ species_id: null, location: null, min_elev_m: null, threshold: defaultThreshold }];

              const hits = rules.map(evalRule).filter(Boolean);
              if (!hits.length) continue;

              const stateKey = `premium:alertstate:${s.email}`;
              let state; try { state = JSON.parse(await kv.get(stateKey)); } catch (_) { state = null; }
              if (state?.date) {
                const days = (Date.parse(today) - Date.parse(state.date)) / 864e5;
                if (days < cooldownD) continue;
              }
              hits.sort((a, b) => b.index - a.index);
              toNotify.push({ email: s.email, hits });
              await kv.put(stateKey, JSON.stringify({ date: today }));
            }
            cursor = page.list_complete ? null : page.cursor;
          } while (cursor);

          ctx.waitUntil((async () => {
            for (const { email, hits } of toNotify) {
              const best = hits[0];
              const rows = hits.map(h => `<li><strong>${h.forest}</strong>` +
                (h.species ? ` — ${h.species}` : "") + `: <strong>${h.index}% (${h.level})</strong></li>`).join("");
              const tok = await _newToken(email);
              const off = `${url.origin}/premium/alerts/off?token=${tok}`;
              await _sendMail(email, `🍄 Gobarski pogoji ustrezajo tvojemu alarmu — ${best.forest} ${best.index}%`,
                `<p>Pozdravljen, gobar!</p>` +
                `<p>Tvoji pogoji za alarm so danes izpolnjeni:</p><ul>${rows}</ul>` +
                `<p><a href="${PAGE_URL}?token=${tok}" style="display:inline-block;background:#4d9ff8;color:#04070e;padding:.6rem 1.2rem;border-radius:8px;text-decoration:none;font-weight:600">Odpri 7-dnevno napoved po vrstah 🍄</a></p>` +
                `<p style="color:#888;font-size:.85rem">Indeks je ocena ugodnosti pogojev, ne obljuba najdbe — gozd ima zadnjo besedo.</p>` +
                `<hr style="border:none;border-top:1px solid #eee;margin:1.2rem 0"><p style="color:#999;font-size:.8rem"><a href="${off}" style="color:#999">Ne želim več obvestil o pogojih</a></p>`);
            }
          })());
          return _json({ ok: true, checked, notified: toNotify.length });
        }

        // ── GET /premium/alerts/off?token=… — opt out of the optimal-conditions email
        if (path === "/premium/alerts/off" && request.method === "GET") {
          const tok = _bearer();
          let rec; try { rec = JSON.parse(await kv.get(`premium:tok:${tok}`)); } catch (_) { rec = null; }
          if (rec?.email) {
            const sub = await _subFor(rec.email);
            if (sub) { sub.alerts = false; await kv.put(`premium:sub:${rec.email}`, JSON.stringify(sub)); }
          }
          return new Response(
            "<!doctype html><meta charset=utf-8><body style='font-family:system-ui;background:#04070e;color:#e8edf8;text-align:center;padding:3rem'>" +
            "<h1>Odjavljen 👋</h1><p>Ne bomo ti več pošiljali obvestil o optimalnih pogojih. Dostop do napovedi ostane aktiven.</p>" +
            "<p><a href='" + PAGE_URL + "' style='color:#4d9ff8'>← Na gobarsko napoved</a></p></body>",
            { headers: { ...CORS_ALLOWED, "Content-Type": "text/html; charset=utf-8" } });
        }

        return _json({ error: "Nedovoljena metoda ali pot" }, 405);
      }

      // ── /daily-post (jutranji predlogi članka + izbira po e-pošti) ─────
      //   POST /daily-post/proposals { secret, date, proposals:[{id,title,teaser}] }
      //        → shrani v KV in Filipu pošlje e-mail s povezavami za izbiro
      //   GET  /daily-post/pick?date=…&id=…&sig=…
      //        → preveri HMAC podpis in sproži GitHub workflow za objavo izbranega
      if (path === "/daily-post/proposals" || path === "/daily-post/pick") {
        const GH_REPO = "ibanezar/weather-station";
        const secret = env.SUBSCRIBE_SECRET || env.DELETE_SECRET;
        const _esc = s => String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
        const _json = (obj, status) => new Response(JSON.stringify(obj), {
          status: status || 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const _page = (title, body, status) => new Response(
          `<!doctype html><html lang="sl"><head><meta charset="utf-8">` +
          `<meta name="viewport" content="width=device-width,initial-scale=1">` +
          `<title>${_esc(title)} · Meteorec</title>` +
          `<style>body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;` +
          `background:#04070e;color:#e8edf8;font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;padding:1.5rem}` +
          `.card{max-width:440px;background:rgba(10,15,28,.94);border:1px solid rgba(255,255,255,.11);` +
          `border-radius:16px;padding:2rem;text-align:center;box-shadow:0 4px 28px rgba(0,0,0,.3)}` +
          `h1{font-size:1.3rem;margin:0 0 .6rem}p{color:#adc0d8;line-height:1.6;margin:.4rem 0}` +
          `a{color:#4d9ff8;text-decoration:none}</style></head>` +
          `<body><div class="card">${body}<p style="margin-top:1.2rem"><a href="https://meteorec.si/blog/">← Na blog</a></p></div></body></html>`,
          { status: status || 200, headers: { "Content-Type": "text/html; charset=utf-8" } });
        const _hmacHex = async (msg) => {
          const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret),
            { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
          const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(msg));
          return [...new Uint8Array(sig)].map(b => b.toString(16).padStart(2, "0")).join("");
        };
        const _kvKey = d => "dailypost:" + d;

        if (path === "/daily-post/proposals" && request.method === "POST") {
          let body;
          try { body = await request.json(); } catch (_) { return _json({ error: "Napačni podatki" }, 400); }
          if (!secret || !_safeEq(body.secret, secret)) return _json({ error: "Nedovoljeno" }, 401);
          const date = String(body.date || "");
          if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return _json({ error: "Neveljaven datum" }, 400);
          const proposals = (Array.isArray(body.proposals) ? body.proposals : [])
            .slice(0, 5)
            .map(p => ({
              id: String(p.id || "").slice(0, 60),
              title: String(p.title || "").slice(0, 200),
              teaser: String(p.teaser || "").slice(0, 600),
            }))
            .filter(p => p.id && p.title);
          if (!proposals.length) return _json({ error: "Ni predlogov" }, 400);
          await env.COUNTER_KV.put(_kvKey(date), JSON.stringify({ proposals, picked: null }),
            { expirationTtl: 3 * 86400 });

          const items = [];
          for (let i = 0; i < proposals.length; i++) {
            const p = proposals[i];
            const sig = await _hmacHex(date + "|" + p.id);
            const link = `${url.origin}/daily-post/pick?date=${encodeURIComponent(date)}&id=${encodeURIComponent(p.id)}&sig=${sig}`;
            items.push(
              `<div style="margin:0 0 1.6rem">` +
              `<p style="margin:0 0 .3rem;font-size:.8rem;color:#999">Predlog ${i + 1}</p>` +
              `<h3 style="margin:0 0 .4rem">${_esc(p.title)}</h3>` +
              (p.teaser ? `<p style="margin:0 0 .6rem;color:#444">${_esc(p.teaser)}</p>` : "") +
              `<a href="${link}" style="display:inline-block;background:#4d9ff8;color:#04070e;padding:.5rem 1.1rem;border-radius:8px;text-decoration:none;font-weight:600">Objavi ta članek →</a>` +
              `</div>`);
          }
          const html =
            `<h2 style="margin:0 0 1rem">Predlogi za današnji članek (${_esc(date)})</h2>` + items.join("") +
            `<hr style="border:none;border-top:1px solid #eee;margin:1.5rem 0">` +
            `<p style="color:#999;font-size:.8rem">Klik na gumb sproži pisanje in objavo izbranega članka ` +
            `(na blogu je čez ~5 minut). Izbereš lahko samo enega. Če ne izbereš nobenega, danes ne bo objave.</p>`;
          if (env.RESEND_API_KEY) {
            const from = env.NOTIFY_FROM || "Meteorec <onboarding@resend.dev>";
            const to = env.DAILY_POST_EMAIL || "filip.eremita@gmail.com";
            ctx.waitUntil(fetch("https://api.resend.com/emails", {
              method: "POST",
              headers: { "Authorization": `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
              body: JSON.stringify({ from, to, subject: `Meteorec: 3 predlogi za dnevni članek (${date})`, html }),
            }).catch(() => {}));
          }
          return _json({ ok: true, proposals: proposals.length, emailed: Boolean(env.RESEND_API_KEY) });
        }

        if (path === "/daily-post/pick" && request.method === "GET") {
          if (!secret) return _page("Napaka", "<h1>Strežnik ni pravilno nastavljen</h1><p>Manjka skrivnost za preverjanje povezave.</p>", 503);
          const date = url.searchParams.get("date") || "";
          const id = url.searchParams.get("id") || "";
          const sig = url.searchParams.get("sig") || "";
          if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || !id || (await _hmacHex(date + "|" + id)) !== sig) {
            return _page("Neveljavna povezava", "<h1>Povezava ni veljavna</h1><p>Podpis se ne ujema ali pa je povezava okrnjena.</p>", 403);
          }
          let rec = null;
          try { rec = JSON.parse(await env.COUNTER_KV.get(_kvKey(date))); } catch (_) {}
          if (!rec) return _page("Poteklo", "<h1>Predlogi niso več na voljo</h1><p>Za ta dan ni shranjenih predlogov (povezave veljajo 3 dni).</p>", 404);
          const chosen = (rec.proposals || []).find(p => p.id === id);
          if (!chosen) return _page("Napaka", "<h1>Predlog ne obstaja</h1><p>Ta predlog ni med shranjenimi za izbrani dan.</p>", 404);
          if (rec.picked) {
            const prev = (rec.proposals || []).find(p => p.id === rec.picked);
            return _page("Že izbrano", `<h1>Izbira je že opravljena ✅</h1><p>Za ta dan je izbran: <strong>${_esc(prev ? prev.title : rec.picked)}</strong>.</p>`);
          }
          if (!env.GH_WORKFLOW_TOKEN) {
            return _page("Ročni korak", `<h1>Worker nima GH_WORKFLOW_TOKEN</h1>` +
              `<p>Objave ne morem sprožiti samodejno. Odpri <a href="https://github.com/${GH_REPO}/actions/workflows/daily-post.yml">workflow »Dnevni članek«</a>, ` +
              `klikni »Run workflow« in v polje choice vpiši: <strong>${_esc(id)}</strong>.</p>`, 503);
          }
          // Označi izbiro PRED sprožitvijo (zaščita pred dvojnim klikom); ob
          // neuspehu sprožitve izbiro povrni, da je ponovni poskus mogoč.
          rec.picked = id;
          await env.COUNTER_KV.put(_kvKey(date), JSON.stringify(rec), { expirationTtl: 3 * 86400 });
          const ghRes = await fetch(`https://api.github.com/repos/${GH_REPO}/actions/workflows/daily-post.yml/dispatches`, {
            method: "POST",
            headers: {
              "Authorization": `Bearer ${env.GH_WORKFLOW_TOKEN}`,
              "Accept": "application/vnd.github+json",
              "Content-Type": "application/json",
              "User-Agent": "Meteorec-Worker/1.0 (+https://meteorec.si)",
            },
            body: JSON.stringify({ ref: "main", inputs: { choice: id } }),
          });
          if (ghRes.status !== 204) {
            rec.picked = null;
            await env.COUNTER_KV.put(_kvKey(date), JSON.stringify(rec), { expirationTtl: 3 * 86400 });
            const detail = (await ghRes.text()).slice(0, 200);
            return _page("Napaka", `<h1>Objave ni bilo mogoče sprožiti</h1><p>GitHub je vrnil ${ghRes.status}.</p>` +
              `<p style="font-size:.8rem;color:#8a97ad">${_esc(detail)}</p>` +
              `<p>Poskusi znova čez minuto ali sproži workflow ročno (choice: <strong>${_esc(id)}</strong>).</p>`, 502);
          }
          return _page("Izbrano", `<h1>Članek je v izdelavi ✅</h1><p><strong>${_esc(chosen.title)}</strong></p>` +
            `<p>Pisanje, lektura in objava trajajo približno 5 minut, nato bo članek na blogu.</p>`);
        }

        return _json({ error: "Nedovoljena metoda" }, 405);
      }

      // ── /push (web push obvestila) ──────────────────────────
      //   GET  /push/vapid                       → { publicKey }
      //   POST /push/subscribe   { subscription } → shrani naročnino
      //   POST /push/unsubscribe { endpoint }     → odstrani
      //   POST /push/send        { secret, title, body, url? } → pošlji vsem
      // Naročnine v R2: push/subs.json. Z { site:"crnivec" } vsi trije klici
      // delajo s seznamom crnivec.si (push/crnivec-subs.json).
      // ── /nowcast — stanje po vaseh + seznam vasi za izbirnik ──
      //   GET /nowcast/vasi   → seznam vasi (za spustni seznam na strani)
      //   GET /nowcast        → zadnji izračun za vse vasi
      //   GET /nowcast?vas=id → samo ena vas
      if (path === "/nowcast/vasi" && request.method === "GET") {
        return new Response(JSON.stringify({ vasi: NOWCAST_VASI.map(v => ({ id: v.id, ime: v.name })) }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=86400" }
        });
      }
      if (path === "/nowcast" && request.method === "GET") {
        let data = null;
        try { const o = await env?.PHOTOS_R2?.get("nowcast/latest.json"); data = o ? JSON.parse(await o.text()) : null; } catch (_) {}
        // Predpomnjeni izračun je star največ en cron (5 min); če ga (še) ni,
        // ga izračunamo sproti, da stran ni prazna ob prvem obisku.
        const starost = data ? (Date.now() - new Date(data.ts).getTime()) / 60000 : Infinity;
        if (!data || starost > 12) data = (await _radNowcastAll(env).catch(() => null)) || data;
        if (!data) return new Response(JSON.stringify({ error: "Radarska slika ni dosegljiva" }), {
          status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" }
        });
        const vas = url.searchParams.get("vas");
        const body = vas ? { ...data, vasi: data.vasi.filter(v => v.id === vas) } : data;
        return new Response(JSON.stringify(body), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=120" }
        });
      }

      if (path === "/push/vapid" && request.method === "GET") {
        return new Response(JSON.stringify({ publicKey: VAPID_PUBLIC }), {
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "max-age=86400" }
        });
      }
      if (path === "/push/subscribe" || path === "/push/unsubscribe" || path === "/push/send") {
        const r2 = env?.PHOTOS_R2;
        const KEY = "push/subs.json";
        const pj = (o, s) => new Response(JSON.stringify(o), { status: s || 200, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } });
        async function pRead() { if (!r2) return []; try { const o = await r2.get(KEY); return o ? JSON.parse(await o.text()) : []; } catch (_) { return []; } }
        async function pWrite(a) { if (r2) await r2.put(KEY, JSON.stringify(a), { httpMetadata: { contentType: "application/json" } }); }

        if (request.method !== "POST") return pj({ error: "Nedovoljena metoda" }, 405);
        let body; try { body = await request.json(); } catch (_) { return pj({ error: "Napačni podatki" }, 400); }
        if (!body || typeof body !== "object") return pj({ error: "Napačni podatki" }, 400);
        if (path === "/push/subscribe" && await _ipLimited(env, request, "push_sub_rl", 30, 3600)) {
          return pj({ error: "Preveč prijav v kratkem času — poskusi kasneje" }, 429);
        }

        // crnivec.si ima svoj seznam (glej CRN_PUSH_KEY): brez vasi in
        // povzetka, samo opozorila s prelaza.
        if (body.site === "crnivec" && path !== "/push/send") {
          const CKEY = CRN_PUSH_KEY;
          let subs = []; if (r2) { try { const o = await r2.get(CKEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {} }
          const cWrite = a => r2.put(CKEY, JSON.stringify(a), { httpMetadata: { contentType: "application/json" } });
          if (path === "/push/subscribe") {
            if (!r2) return pj({ error: "Shramba ni dosegljiva" }, 503);
            const s = body.subscription || body;
            if (!_pushSubOk(s)) return pj({ error: "Neveljavna naročnina" }, 400);
            if (!subs.some(x => x.endpoint === s.endpoint)) {
              subs.push({ endpoint: s.endpoint, keys: { p256dh: s.keys.p256dh, auth: s.keys.auth }, ts: new Date().toISOString() });
              await cWrite(subs.slice(0, 5000));
            }
            return pj({ ok: true, count: subs.length });
          }
          const ep = body.endpoint || (body.subscription && body.subscription.endpoint);
          const next = subs.filter(x => x.endpoint !== ep);
          if (r2 && next.length !== subs.length) await cWrite(next);
          return pj({ ok: true });
        }

        // Opozorila po ocenah: lasten seznam (OCENE_PUSH_KEY), pravila so veljavna samo za strani iz vsakdan-ocene.json.
        // Prazen seznam pravil = odjava; brskalnika NE odjavimo (lahko je naročen tudi na druga opozorila).
        if (body.site === "ocene" && path !== "/push/send") {
          let subs = []; if (r2) { try { const o = await r2.get(OCENE_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {} }
          const oWrite = a => r2.put(OCENE_PUSH_KEY, JSON.stringify(a), { httpMetadata: { contentType: "application/json" } });
          if (path === "/push/subscribe") {
            if (!r2) return pj({ error: "Shramba ni dosegljiva" }, 503);
            const s = body.subscription || {};
            if (!s.endpoint || !s.keys || !s.keys.p256dh || !s.keys.auth) return pj({ error: "Neveljavna naročnina" }, 400);
            const data = await _oceneData();
            if (!data) return pj({ error: "Seznam strani trenutno ni dosegljiv" }, 503);
            const rules = _oceneClean(data, body.rules);
            if (rules === null) return pj({ error: "Neznana stran, raven ali dan" }, 422);
            const old = subs.find(x => x.endpoint === s.endpoint);
            const rest = subs.filter(x => x.endpoint !== s.endpoint);
            if (rules.length) rest.push({ endpoint: s.endpoint, keys: { p256dh: s.keys.p256dh, auth: s.keys.auth }, rules, st: old ? old.st || {} : {}, ts: old ? old.ts : new Date().toISOString() });
            await oWrite(rest.slice(0, 5000));
            return pj({ ok: true, rules: rules.length });
          }
          const ep = body.endpoint || (body.subscription && body.subscription.endpoint);
          const next = subs.filter(x => x.endpoint !== ep);
          if (r2 && next.length !== subs.length) await oWrite(next);
          return pj({ ok: true });
        }

        // Snegofili alarm: lasten seznam (SG_PUSH_KEY), pravila {id, cm} samo za točke iz data/snegofili.json in prage 5/15/30.
        // Prazen seznam pravil = odjava s tega seznama; brskalnika NE odjavimo (lahko je naročen tudi na druga opozorila).
        if (body.site === "snegofili" && path !== "/push/send") {
          let subs = []; if (r2) { try { const o = await r2.get(SG_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {} }
          const sWrite = a => r2.put(SG_PUSH_KEY, JSON.stringify(a), { httpMetadata: { contentType: "application/json" } });
          if (path === "/push/subscribe") {
            if (!r2) return pj({ error: "Shramba ni dosegljiva" }, 503);
            const s = body.subscription || {};
            if (!_pushSubOk(s)) return pj({ error: "Neveljavna naročnina" }, 400);
            const data = await _sgData();
            if (!data) return pj({ error: "Seznam točk trenutno ni dosegljiv" }, 503);
            const rules = _sgClean(data, body.rules);
            if (rules === null) return pj({ error: "Neznana točka ali prag" }, 422);
            const slo = body.slo === true;   // »sneži kjerkoli v Sloveniji«: lahko brez pravil
            const old = subs.find(x => x.endpoint === s.endpoint), rest = subs.filter(x => x.endpoint !== s.endpoint);
            if (rules.length || slo) rest.push({ endpoint: s.endpoint, keys: { p256dh: s.keys.p256dh, auth: s.keys.auth }, rules, slo, st: old ? old.st || {} : {}, ts: old ? old.ts : new Date().toISOString() });
            await sWrite(rest.slice(0, 5000));
            return pj({ ok: true, rules: rules.length, slo });
          }
          const ep = body.endpoint || (body.subscription && body.subscription.endpoint);
          const next = subs.filter(x => x.endpoint !== ep);
          if (r2 && next.length !== subs.length) await sWrite(next);
          return pj({ ok: true });
        }

        // Nebo alarm: lasten seznam (NEBO_PUSH_KEY), naročnina nosi samo dve kljukici (roji, sij) in stanje po večerih.
        // Brez obeh kljukic = odjava s tega seznama; brskalnika NE odjavimo (lahko je naročen tudi na druga opozorila).
        if (body.site === "nebo" && path !== "/push/send") {
          let subs = []; if (r2) { try { const o = await r2.get(NEBO_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {} }
          const nWrite = a => r2.put(NEBO_PUSH_KEY, JSON.stringify(a), { httpMetadata: { contentType: "application/json" } });
          if (path === "/push/subscribe") {
            if (!r2) return pj({ error: "Shramba ni dosegljiva" }, 503);
            const s = body.subscription || {};
            if (!_pushSubOk(s)) return pj({ error: "Neveljavna naročnina" }, 400);
            const sij = body.sij === true, roji = body.roji === true, old = subs.find(x => x.endpoint === s.endpoint);
            const rest = subs.filter(x => x.endpoint !== s.endpoint);
            if (sij || roji) rest.push({ endpoint: s.endpoint, keys: { p256dh: s.keys.p256dh, auth: s.keys.auth }, sij, roji, st: old ? old.st || {} : {}, ts: old ? old.ts : new Date().toISOString() });
            await nWrite(rest.slice(0, 5000));
            return pj({ ok: true, sij, roji });
          }
          const ep = body.endpoint || (body.subscription && body.subscription.endpoint);
          const next = subs.filter(x => x.endpoint !== ep);
          if (r2 && next.length !== subs.length) await nWrite(next);
          return pj({ ok: true });
        }

        // Elektrika: lasten seznam (EL_PUSH_KEY), naročnina nosi dolžino okna, »tudi ponoči« in dve vrsti obvestila.
        // Brez obeh vrst = odjava s tega seznama; brskalnika NE odjavimo (lahko je naročen tudi na druga opozorila).
        if (body.site === "elektrika" && path !== "/push/send") {
          if (!r2) return pj({ error: "Shramba ni dosegljiva" }, 503);
          const subs = await _elBeri(env, EL_PUSH_KEY, []);
          if (path === "/push/subscribe") {
            const s = body.subscription || {};
            if (!_pushSubOk(s)) return pj({ error: "Neveljavna naročnina" }, 400);
            if (!EL_UR.includes(body.ur)) return pj({ error: "Neveljavna dolžina okna" }, 422);
            const jutri = body.jutri === true, zacetek = body.zacetek === true, old = subs.find(x => x.endpoint === s.endpoint);
            const rest = subs.filter(x => x.endpoint !== s.endpoint);
            if (jutri || zacetek) rest.push({ endpoint: s.endpoint, keys: { p256dh: s.keys.p256dh, auth: s.keys.auth }, ur: body.ur, noc: body.noc === true, jutri, zacetek, st: old ? old.st || {} : {}, ts: old ? old.ts : new Date().toISOString() });
            await _elPisi(env, EL_PUSH_KEY, rest.slice(0, 5000));
            return pj({ ok: true });
          }
          const ep = body.endpoint || (body.subscription && body.subscription.endpoint), next = subs.filter(x => x.endpoint !== ep);
          if (next.length !== subs.length) await _elPisi(env, EL_PUSH_KEY, next);
          return pj({ ok: true });
        }

        // Migrenski alarm: lasten seznam (MIG_PUSH_KEY), naročnina nosi samo prag padca tlaka.
        // Odjava tu NE odjavi brskalnika: ta je lahko hkrati naročen na druga opozorila.
        if (body.site === "migrena" && path !== "/push/send") {
          let subs = []; if (r2) { try { const o = await r2.get(MIG_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {} }
          const mWrite = a => r2.put(MIG_PUSH_KEY, JSON.stringify(a), { httpMetadata: { contentType: "application/json" } });
          if (path === "/push/subscribe") {
            if (!r2) return pj({ error: "Shramba ni dosegljiva" }, 503);
            const s = body.subscription || {};
            if (!_pushSubOk(s)) return pj({ error: "Neveljavna naročnina" }, 400);
            const thr = _migThr(body.thr), old = subs.find(x => x.endpoint === s.endpoint);
            const rest = subs.filter(x => x.endpoint !== s.endpoint);
            rest.push({ endpoint: s.endpoint, keys: { p256dh: s.keys.p256dh, auth: s.keys.auth }, thr, st: old ? old.st || { over: false, last: 0 } : { over: false, last: 0 }, ts: old ? old.ts : new Date().toISOString() });
            await mWrite(rest.slice(0, 5000));
            return pj({ ok: true, thr });
          }
          const ep = body.endpoint || (body.subscription && body.subscription.endpoint);
          const next = subs.filter(x => x.endpoint !== ep);
          if (r2 && next.length !== subs.length) await mWrite(next);
          return pj({ ok: true });
        }

        // Gobji alarm: lasten seznam (GOBE_PUSH_KEY), pravila samo iz izbirnika.
        // Odjava tu NE odjavi brskalnika -- ta je lahko hkrati naročen na vremenska opozorila.
        if (body.site === "gobe" && path !== "/push/send") {
          let subs = []; if (r2) { try { const o = await r2.get(GOBE_PUSH_KEY); subs = o ? JSON.parse(await o.text()) : []; } catch (_) {} }
          const gWrite = a => r2.put(GOBE_PUSH_KEY, JSON.stringify(a), { httpMetadata: { contentType: "application/json" } });
          if (path === "/push/subscribe") {
            if (!r2) return pj({ error: "Shramba ni dosegljiva" }, 503);
            const s = body.subscription || {};
            if (!_pushSubOk(s)) return pj({ error: "Neveljavna naročnina" }, 400);
            const picker = await _gobePicker();
            if (!picker) return pj({ error: "Seznam vrst trenutno ni dosegljiv" }, 503);
            const rules = _gobeAlarmClean(picker, body.rules);
            if (rules === null) return pj({ error: "Neznana vrsta ali območje" }, 422);
            const rest = subs.filter(x => x.endpoint !== s.endpoint);
            if (rules.length) {
              const old = subs.find(x => x.endpoint === s.endpoint);
              rest.push({ endpoint: s.endpoint, keys: { p256dh: s.keys.p256dh, auth: s.keys.auth }, rules, st: old ? old.st || {} : {}, ts: old ? old.ts : new Date().toISOString() });
            }
            await gWrite(rest.slice(0, 5000));
            return pj({ ok: true, rules: rules.length });
          }
          const ep = body.endpoint || (body.subscription && body.subscription.endpoint);
          const next = subs.filter(x => x.endpoint !== ep);
          if (r2 && next.length !== subs.length) await gWrite(next);
          return pj({ ok: true });
        }

        if (path === "/push/subscribe") {
          if (!r2) return pj({ error: "Shramba ni dosegljiva" }, 503);
          const s = body.subscription || body;
          if (!_pushSubOk(s)) return pj({ error: "Neveljavna naročnina" }, 400);
          // Vas je edini podatek o lokaciji, ki ga hranimo — izbrana s seznama,
          // ne iz GPS. Neznan id zavržemo, da v shrambo ne pride poljuben niz.
          const vas = NOWCAST_VASI.some(v => v.id === body.vas) ? body.vas : null;
          // "digest" (jutranji povzetek) je LOČEN opt-in od splošnih vremenskih
          // opozoril — kdor vklopi 🔔 Obvestila, je pristal na huda vremena in
          // nowcast, ne na dnevni potisk. Zato ga posodobimo samo, če ga klic
          // izrecno pošlje (boolean), sicer obstoječa vrednost ostane
          // nedotaknjena — klic, ki posodablja samo vas, drugače ne bi smel
          // tiho izklopiti že vklopljenega povzetka.
          const hasDigest = typeof body.digest === "boolean";
          // `fc` (osebni pragovi po napovedi) je prav tako ločen opt-in in se
          // posodobi samo, če ga klic pošlje — `null` ga izklopi.
          const hasFc = body.fc !== undefined;
          const fc = hasFc ? _fcThrSanitize(body.fc) : null;
          const subs = await pRead();
          const obstoječa = subs.find(x => x.endpoint === s.endpoint);
          if (obstoječa) {
            let changed = false;
            if (vas && obstoječa.vas !== vas) { obstoječa.vas = vas; changed = true; }
            if (hasDigest && obstoječa.digest !== body.digest) { obstoječa.digest = body.digest; changed = true; }
            if (hasFc && JSON.stringify(obstoječa.fc || null) !== JSON.stringify(fc)) { obstoječa.fc = fc; changed = true; }
            if (changed) await pWrite(subs);
          } else {
            subs.push({ endpoint: s.endpoint, keys: { p256dh: s.keys.p256dh, auth: s.keys.auth }, vas, digest: hasDigest ? body.digest : false, fc, ts: new Date().toISOString() });
            await pWrite(subs.slice(0, 5000));
          }
          return pj({ ok: true, count: subs.length, vas });
        }
        if (path === "/push/unsubscribe") {
          if (!r2) return pj({ ok: true });
          const ep = body.endpoint || (body.subscription && body.subscription.endpoint);
          const subs = await pRead();
          const next = subs.filter(x => x.endpoint !== ep);
          if (next.length !== subs.length) await pWrite(next);
          return pj({ ok: true });
        }
        if (path === "/push/send") {
          const secret = env.SUBSCRIBE_SECRET || env.DELETE_SECRET;
          if (!secret || !_safeEq(body.secret, secret)) return pj({ error: "Nedovoljeno" }, 401);
          if (!env.VAPID_PRIVATE) return pj({ error: "VAPID_PRIVATE ni nastavljen" }, 503);
          const payload = { title: (body.title || "Meteorec").slice(0, 100), body: (body.body || "").slice(0, 300), url: body.url || "/", tag: body.tag || "meteorec" };
          // audience:"digest" cilja samo naročnike, ki so vklopili jutranji
          // povzetek (glej /push/subscribe zgoraj) — brez tega parametra je
          // vedenje nespremenjeno (pošlje vsem), kot doslej za huda vremena.
          const filter = body.audience === "digest" ? (s => s.digest === true) : null;
          // site:"crnivec" gre naročnikom crnivec.si (ročni preizkus opozoril).
          if (body.site === "crnivec") {
            const res = await _pushAll(env, { ...payload, url: body.url || CRN_PUSH_URL, icon: "/icon-192.png" }, null, CRN_PUSH_KEY);
            return pj({ ok: true, ...res });
          }
          const res = await _pushAll(env, payload, filter);
          return pj({ ok: true, ...res });
        }
      }

      // ── /hourly: WU, ob napaki/zastarelosti Ecowitt ───────
      if (path === "/hourly") {
        let wuRes = null, wuText = "", good = false;
        try {
          wuRes = await fetch(wuHourlyUrl(env),{ headers: { "Accept": "application/json" } });
          wuText = await wuRes.text();
          if (wuRes.ok) {
            const p = JSON.parse(wuText);
            const last = p?.observations?.[p.observations.length - 1];
            const ageMin = last?.obsTimeUtc ? (Date.now() - new Date(last.obsTimeUtc).getTime()) / 60000 : Infinity;
            good = ageMin <= 180;   // WU upload ugasnjen/zastal → zadnji urni zapis je star
          }
        } catch (_) { /* WU nedosegljiv ali neveljaven JSON → rezerva */ }
        if (!good) {
          const fb = await fetchEcowittHourlyAsWuObs(env);
          if (fb && fb.length) {
            return new Response(JSON.stringify({ observations: fb }), {
              status: 200,
              headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" }
            });
          }
        }
        if (wuRes) {
          return new Response(wuText, {
            status: wuRes.status,
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" }
          });
        }
        throw new Error("hourly: WU nedosegljiv, Ecowitt rezerva prazna");
      }

      // ── /current ──────────────────────────────────────────
      // WU je od 2. 11. 2026 stalno 401: Ecowitt (predpomnjen v izolatu) je glavni vir, WU samo rezerva,
      // da obiskovalec ne čaka na klic, ki vedno odpove.
      let ewTried = false;
      if (path !== "/hourly") {
        ewTried = true;
        const ew = await fetchEcowittAsWuObs(env);
        if (ew) {
          return new Response(JSON.stringify({ observations: [ew] }), {
            status: 200,
            headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" }
          });
        }
      }
      const apiUrl = wuCurrentUrl(env);
      let res = null, bodyText = "";
      try {
        res = await fetch(apiUrl, { headers: { "Accept": "application/json" } });
        bodyText = await res.text();
      } catch (_) { /* WU nedosegljiv: obravnavano spodaj kot »ni podatka« */ }

      // Weather Underground se polni prek Ecowitt-konzolinega WU-uploada; ta
      // lahko odpove (npr. ugasnjen upload), medtem ko postaja sama še naprej
      // normalno poroča v Ecowitt oblak. V takem primeru je WU odgovor prazen
      // ali zastarel (obsTimeUtc star >30 min) — za "/current" zato preverimo
      // svežino in po potrebi preklopimo na Ecowitt real_time kot rezervo, da
      // se osrednji prikaz na strani ne "zamrzne".
      let parsed = null;
      try { parsed = bodyText ? JSON.parse(bodyText) : null; } catch (_) { /* ignore */ }
      const obs = parsed?.observations?.[0] || null;
      const ageMin = obs?.obsTimeUtc
        ? (Date.now() - new Date(obs.obsTimeUtc).getTime()) / 60000
        : Infinity;
      // WU upload je lahko "svež" po času, a s praznimi (null) meritvami —
      // ne samo zastarel. Rezervo zato sprožimo tudi, če manjka temperatura.
      if (obs && ageMin <= 30 && obs.metric && obs.metric.temp != null) {
        // Glej RAIN_TEST_OFFSET zgoraj — enkraten popravek testa dežemera.
        obs.metric.precipTotal = _stripRainTestOffset(obs.metric.precipTotal);
        return new Response(JSON.stringify(parsed), {
          status: 200,
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" }
        });
      }
      const fallback = ewTried ? null : await fetchEcowittAsWuObs(env);
      if (fallback) {
        return new Response(JSON.stringify({ observations: [fallback] }), {
          status: 200,
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" }
        });
      }

      // Postaja trenutno ne pošilja (konzola offline, izpad omrežja ali napajanja): Ecowitt real_time vrne
      // data:[], WU pa 204 ali star zapis. 5. 12. 2026 je worker takšen prazen 204 posredoval naprej, stran pa je
      // pokazala »Unexpected end of JSON input«. Raje zadnja znana urna meritev Ecowitt z NJENIM pravim časom
      // (stran jo označi kot staro, kot pri vsaki zastareli meritvi) kot prazen ali izmišljen odgovor.
      const lastKnown = await _ecowittLastKnownObs(env);
      const wuStale = obs && obs.metric && obs.metric.temp != null ? obs : null;
      const best = (lastKnown && wuStale)
        ? (new Date(lastKnown.obsTimeUtc) >= new Date(wuStale.obsTimeUtc) ? lastKnown : wuStale)
        : (lastKnown || wuStale);
      if (best) {
        return new Response(JSON.stringify({ observations: [best] }), {
          status: 200,
          headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-cache" }
        });
      }
      return new Response(
        JSON.stringify({ error: "no_data", detail: "Postaja trenutno ne pošilja meritev (Ecowitt in WU brez podatkov)." }),
        { status: 503, headers: { ...CORS_ALLOWED, "Content-Type": "application/json", "Cache-Control": "no-store" } }
      );

    } catch (e) {
      console.error("fetch:", e && e.stack || e);
      return new Response(
        JSON.stringify({ error: "interna napaka" }),
        { status: 500, headers: { ...CORS_ALLOWED, "Content-Type": "application/json" } }
      );
    }
  }
};
