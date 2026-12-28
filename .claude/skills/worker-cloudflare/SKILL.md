---
name: worker-cloudflare
description: Cloudflare worker in meje: Workers Paid meje, javni vnosi in omejitve po IP. Uporabi pri worker.js, wrangler*.toml, novih endpointih, novih zahtevah iz app.js.
---

# worker-cloudflare

Pravila in stanje za to področje, prepisano iz CLAUDE.md (prej en dokument). Splošna pravila (zasebnost, lektura, wire_all, git add) ostanejo v CLAUDE.md.

## Meje Cloudflare — od 10. 9. 2026 plačljiv plan (Workers Paid)

Worker je na **Workers Paid** (5 $/mesec). Meje niso več dnevne in trde, ampak
mesečne z doplačilom — kar pomeni, da prekoračitev zdaj **stane denar, namesto
da bi stran padla**. Prejšnja pravila so bila pisana za brezplačni plan; kar od
njih velja naprej in kar ne, je spodaj.

Kaj se je s prehodom spremenilo (in kaj to odklene):

- **CPU: 10 ms → 30 s na invokacijo.** To je bila najbolj boleča meja. Zaradi
  nje sta bila `COMP_BACKFILL_MAX = 2` in ločen cron urnik za ICON/celice (glej
  opombo pri `_cronRenderIconAndCells`). Meja je zdaj 26 (celo okno animacije)
  s časovnim proračunom `COMP_BACKFILL_MS`.
- **Podzahteve: 50 → 1000 na invokacijo.** Kompozit radarja lahko v enem tiku
  prenese ploščice za več okvirjev.
- **KV zapisi/delete/list: 1000 na dan → ~1 M na mesec vključenih.** Prej je
  bila to najtesnejša meja v celem projektu.
- **Durable Objecti: 400.000 GB-s/mesec vključenih.** `LightningLogger` je prej
  sam pojedel ~83 % brezplačne dnevne kvote; zdaj je udoben.
- **Zahteve: 100.000/dan → 10 M/mesec vključenih**, potem doplačilo. Napake
  `HTTP 429, error code: 1027` za ves preostanek dneva ni več.

Kaj velja naprej:

- **Pravilo »noben klic iz `app.js` pogosteje kot na 5 minut« ostane**, a ni več
  varovalka pred izpadom, ampak pred računom. Pri 25-sekundnem utripu en sam
  odprt zavihek naredi 3456 zahtev na dan. Preden ga kje zrahljaš, si v
  nadzorni plošči Cloudflare postavi mejo porabe.
- **Endpoint, ki ga brskalnik kliče v zanki, naj še vedno ne dela KV zapisa ali
  `list` ob vsakem klicu.** KV je za to napačno orodje ne glede na plan.
- Widget »koliko je trenutno online« (odstranjen 9. 9. 2026, ker je delal ~70 %
  vseh zahtev na worker: utrip na 25 s + `kv.put` + `kv.list` ob vsakem klicu,
  stran je popoldne padla z 1027) se **v tej obliki še vedno ne vrača**.
  Vrnitev je zdaj mogoča, a prek Durable Objecta s hibernacijo WebSocketa ali
  Analytics Engine, ne prek KV. Endpoint `/online` je do takrat prazna
  vljudnostna lupina za stare predpomnjene odjemalce.
- Workers AI ostaja pri 10.000 brezplačnih Neuronih/dan, nad tem se obračuna —
  zato `IDENTIFY_DAILY_CAP` ni več trda nujnost, ampak izbira stroška.

## Javni vnosi: omejitve po IP in zgornje meje (29. 10. 2026)

Pregled `worker.js` je našel javne POST-e brez zaščite; popravljeno, preizkus `tools/test_worker_abuse.mjs` (v `parity.yml`, 23 mutacij v `mutation_check.py`).

- **`/push/subscribe`** (vse štiri veje: meteorec, crnivec, migrena, gobe) sprejme samo **https naslov znanih push strežnikov** (`PUSH_HOST_OK`: FCM,
  Mozilla, Windows, Apple; brez vrat). Prej je bil sprejet poljuben URL, worker pa je nanj pošiljal POST z VAPID podpisom (odboj) in lažne naročnine so
  lahko zapolnile seznam (5000) in izrinile prave. **Nov push ponudnik = nov vzorec v `PUSH_HOST_OK`**, sicer njegovi naročniki dobijo 400. Prijave: 30/uro/IP.
- **`_ipLimited(env, request, ime, max, ttl)`** je skupni blag ščit (KV ni atomaren, vzporedni klici mejo malo presežejo): `/napovej/vnos` 10/dan (brez
  tega bi mreža napovedi zasedla vrh lestvice), `/igra/rezultat` in `/crnivec/igra/rezultat` 60/uro, `/blog-comments` 15/uro (vsak komentar pošlje
  e-pošto in šteje v oceno), `/observations` 10/uro. Lestvice iger: slovar igralcev največ 1000 (`_capPlayers`), sicer ga napolnijo naključni id-ji.
- Telo, ki ni objekt, in polja, ki niso nizi, dajo 400/ne 500; globalni `catch` ne vrača več `e.message`.
- **Ni narejeno:** časovno neodvisna primerjava skrivnosti (`===` pri Bearer), preverjanje `ts` pri Paddle webhooku (ponovitev ujetega zahtevka;
  Paddle ob ponovnih poskusih morda podpiše znova, zato brez dokaza ne spreminjam), nov atomaren števec (Durable Object).

## `/napoved-om`: shranjena kopija in kvota Open-Meteo (28. 12. 2026)

- **Ugotovljeno:** zahteve prek ameriških vozlišč (DFW, CMH) so dobivale 502, ker worker od Open-Meteo ni dobil napovedi (koda napake prej ni bila vidna; domneva: 429, porabljena kvota); v isti uri sta cron (ICON) in snežna karta podatke dobila. Izpad je torej odvisen od vozlišča: **preizkus iz peskovnika ali GitHub Actions ni dokaz, da napoved ne deluje obiskovalcu v Sloveniji** (in obratno).
- **Popravek:** `_cronNapovedOm()` na ~15 min shrani odgovor v R2 (`cache/napoved-om.json`), `/napoved-om` ga vrne (do 25 min brez živega klica, ob izpadu vira do 3 h). Glavi `X-Napoved-Vir` (`kopija`, `zivo`, `stara-kopija`) in `X-Napoved-Starost-Min`; ob 502 je razlog v `detail`, `/health` ima `napoved_om` (napaka šele, ko je kopija starejša od ene ure). Test: `tools/test_napoved_om.mjs`.
- **Kvota brezplačnega Open-Meteo** (docs/api-rate-limiting.md v njihovem repozitoriju): 600 na minuto, 5000 na uro, 10.000 na dan; za Cloudflare Workers se praviloma šteje po workerju, ne po IP. **Teža zahteve = vsota po točkah `max(1, spremenljivke × modeli / 10)`**, zato ena izdelava `/sneg-karta.json` ali `/modeli-karta.json` stane 560, `/modeli-karta2.json` pa 1008. Pri stalnem obisku (TTL 30, 30 in 60 min) je to do ~78.000 na dan: karte lahko same porabijo dnevno kvoto. Nov klic po mreži točk najprej preračunaj po tej formuli.
