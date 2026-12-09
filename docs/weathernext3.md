# WeatherNext 3 v Meteorecu: stanje po fazah

Načrt integracije (Filipova navodila »WeatherNext 3 integracija«, faze 0–5) proti temu, kar je narejeno. Licenca in
pisna podlaga: `docs/wn3-pogoji.md`. Analize: `docs/analiza-wn3.md`, `docs/analiza-wn3-mtr.md`.

## Odločitve (8. 12. 2026, Filip)

- **Vir je Cloud Storage Zarr, ne BigQuery.** Statistična zbirka `gs://weathernext3_statistics_spatial/…` ima povprečje in
  percentile, bucket ni Requester Pays, zato branje nas ne stane nič. BigQuery in Earth Engine se ne uporabljata.
- **Napoved naprej na `/weathernext/` ostane.** Zastavica `WN3_PUBLIC_FORECAST` je privzeto vklopljena; izklop brez
  spremembe kode: repozitorijska spremenljivka `WN3_PUBLIC_FORECAST=false` (Settings → Secrets and variables → Actions →
  Variables), nato poženi `wn3-log.yml` z `mode=page`. Spoštujejo jo `fetch_wn3_page.py`, `generate_weathernext_page.py`
  (`forward_ok`) in `generate_weathernext_cards.py`. **Pasica »NOVO« na naslovnici je statična** in je zastavica ne skrije
  (ob izklopu jo odstrani ročno, glej CLAUDE.md). Dnevnik in semafor sta vedno samo pretekla.
- **Overjanje ostane servisni račun z JSON ključem** (secret `GCP_SA_KEY`). Workload Identity Federation ni narejena:
  potrebuje pool in providerja v GCP projektu (to nastavi Filip) in `GCP_PROJECT_ID`; potem se prilagodi samo korak
  poverilnic v `wn3-log.yml`. Ključ nikoli v repozitorij (zapiše se v `$RUNNER_TEMP`, umask 077).
- Koda je v `tools/` (konvencija repozitorija), ne v `scripts/weathernext/`.

## Faze

| Faza | Stanje | Kje |
|---|---|---|
| 0 odkrivanje | narejeno | celica 46,30 / 14,90 (413 m, ~3,3 km od IREICA1; najbližje vozlišče je na pobočju), spremenljivke v `fetch_wn3_page.py` |
| 1 zajem | narejeno | `log_wn3.py`, `wn3-log.yml` (2× na dan), `data/wn3-forward-log.csv` (D+1..D+3, od 1. 1. 2026, z zamikom); idempotentno po (model, lead, valid, init) |
| 2 točnost | narejeno (D+1) | `/tocnost-napovedi/` (šesti vir, `verify_forecasts.fill_wn3`), `/test-napovedi/` (tabela AI modelov) |
| 3 MOS | čaka | predpreizkus brez značilnega dobička (92 dni); ponovi pri ≥ 180 dneh tekov po izidu (~marec 2027) |
| 4 inverzija iz tlačnih nivojev | ni začeto | surov ansambel `gs://weathernext3_spatial/` je Requester Pays (`us-east1`): potrebuje GCP projekt z obračunavanjem; najprej izmeri bajte na tek |
| 5 Worker, FWI, gobe | ni začeto | napoved naprej je realni podatek; FWI ostane `gasilec_model.py` (ne nova implementacija) |

## Semafor (faza 2)

`verify_forecasts.py` ob vsakem teku (`forecast-verify.yml`) pokliče `fill_wn3()`: iz `data/wn3-forward-log.csv` vzame
`lead_days == 1`, tek ob 00 UTC dan prej, samo teke od izida (3. 9. 2026; prej so naknadno izračunani), in jih doda že
razrešenim dnevom, ki WN3 še nimajo. Obstoječega zapisa ne prepiše (zamrznjena napoved). Ker dnevnik zaostaja nekaj dni,
zadnji dnevi semaforja WN3 dobijo pozneje; vrstni red `wn3-log.yml` in `forecast-verify.yml` ni pomemben.

- Dnevna vrednost je največ/najmanj ansamblskega povprečja urnih vrednosti (ne povprečje dnevnih ekstremov članov).
- Barva `#d95926` je preverjena z `validate_palette.js` (dark, podlaga `#0a0f1c`, zadnja v vrstnem redu; sosednji par
  MTR↔WN3 CVD ΔE 9,4).
- Na strani: navedba © Google LLC, CC BY 4.0, opis sprememb in »eksperimentalni podatki, niso validirani za rabo v praksi«.
- Test: `tools/test_wn3_semafor.py` (v `parity.yml`), 4 mutacije `wn3 semafor: …`; zastavica: `test_wn3_log.py`, 2 mutaciji.

## Zagon in strošek

- Lokalno (potrebuje poverilnice servisnega računa na Googlovem seznamu): `GOOGLE_APPLICATION_CREDENTIALS=… python3 tools/log_wn3.py --probe`
  (nič ne zapiše), `--days 3` (zajem), `--backfill-from YYYY-MM-DD`. Semafor brez omrežja: `python3 tools/verify_forecasts.py`
  bere dnevnik iz repozitorija.
- Strošek: statistična zbirka brez Requester Pays, torej 0 €. BigQuery se ne uporablja (ni poizvedb, ni `maximum_bytes_billed`).
  Faza 4 bo prva s stroškom (prenos iz `us-east1`); pred njo meritev.

## Urni dnevnik in ocena po vodilnih urah (9. 12. 2026, brez obračunavanja)

`log_wn3.py --hourly` → `data/wn3-hourly-log.csv`: temperatura v celici Rečice (0,05°, ensemblsko povprečje + p10/p90) za 48 vodilnih
ur (1–24 vsako uro, do 72 vsake 3 h, do 120 vsakih 6 h) iz tekov 00/06/12/18 UTC (vsi štirje imajo 360 h; en sam tek bi dal kratke
vodilne čase vedno ob isti uri dneva). **Samo z zamikom:** tek se zapiše šele 6 dni po izdaji, ko je zadnja ura (120 h) že mimo
(`hourly_window()`), kot dnevni dnevnik. Statistična zbirka je brez Requester Pays (0 €); en tek je ~3 min branja. Ocena:
`python3 tools/ai/eval_wn3_hourly.py [--md …]` (MAE, pristranskost, RMSE, pokritost p10–p90 po razredih 1–6 … 73–120 h proti persistenci in
dnevnemu hodu; pod 20 dni na razred brez sklepa). **Primerjava z Open-Meteo/MTR po urah ni mogoča** (njihovih urnih napovedi za nazaj nimamo).
`wn3-log.yml` dnevni tek doda urni del sam (napaka ga ne podre); za nazaj: `mode=hourly`, `from=2026-07-13` (urne meritve so od 13. 7. 2026).
**Po prvem uspešnem teku dodaj vrstico v `REGISTER` (`tools/check_freshness.py`, `csvcol` `issued_at`, prag ~10 dni)**: test svežine zahteva,
da se vrstica razreši, datoteke pa pred prvim tekom ni. Test: `tools/test_wn3_hourly.py`, 5 mutacij `wn3 urno: …`.

## Naslednji koraki

1. Zaženi `wn3-log.yml` z `mode=hourly`, `from=2026-07-13` (več ponovnih zagonov, če pade časovna meja), nato `eval_wn3_hourly.py` in
   rezultat v `docs/` (ocena po vodilnih časih).
2. Faza 4: GCP projekt z obračunavanjem, meritev bajtov enega branja točke na 1000/925/850 hPa.
3. Faza 3 v marcu 2027 (walk-forward po mesecih v `train_recica_mos.py`).
