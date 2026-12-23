# Kaj današnji dan pove o jutrišnjem? (23. 12. 2026)

Orodje: `python3 tools/ai/study_znaki_jutri.py` (brez omrežja, ~4 s). Podatki: `history.json` (zunanje meritve, 2584 dni od 7. 11. 2019, tlak in rosišče 2099 dni od marca 2021) in `data/forecast-archive.csv` (napovedi za naslednji dan, od maja 2024).

## Sklepi

1. **Preizkušenih 90 parov znak → izid, potrjenih 19.** Najdeni so bili na dnevih do konca 2023 (26 parov po popravku za večkratno preizkušanje) in preverjeni na letih 2024–2026. Sedem jih ni obstalo.
2. **Padec tlaka sam ni napoved dežja.** Na suh dan s padcem ≥ 5 hPa je bil naslednji dan deževen v 27 % primerov, običajno v tem letnem času je 28 %. Bolj pove **rast**: suh dan z rastjo ≥ 5 hPa, dež naslednji dan v 9 %. Če že dežuje in tlak pada, je dež naslednji dan v 74 %.
3. **Rosišče je dober znak za jutranjo zmrzal** (oktober, november, marec, april). Povprečno dnevno rosišče nad 6 °C: zmrzal v 3 % od 316 noči. Od –2 do 0 °C: približno 80 %. Pod –2 °C: 50 od 52 noči.
4. **Postaja modelom pri dežju in ohladitvi ne doda ničesar.** Pri zmrzali je razlika obetavna (Brier 0,109 → 0,099), a **ni dokazana** (interval vključuje 0). Pravila zato ne gredo v MTR.

## Potrjeni znaki (2024–2026, pogostost jutri; v oklepaju običajno za ta letni čas)

| danes | jutri | pogostost |
|---|---|---|
| rosišče padlo ≥ 4 °C (okt–apr) | zmrzal | 92 % (51 %) |
| dan ≥ 3 °C hladnejši (okt–apr) | zmrzal | 71 % (49 %) |
| rosišče zraslo ≥ 4 °C (okt–apr) | zmrzal | 29 % (52 %) |
| dež ≥ 1 mm | dež ≥ 1 mm | 50 % (30 %) |
| tlak padel ≥ 5 hPa (vsi dnevi) | dež ≥ 1 mm | 50 % (28 %) |
| tlak padel ≥ 5 hPa | dež ≥ 10 mm | 24 % (9 %) |
| razpon temperature ≥ 15 °C | dež ≥ 1 mm | 23 % (32 %) |
| sunek ≥ 40 km/h | sunek ≥ 30 km/h | 44 % (15 %) |
| dan ≥ 3 °C toplejši | sunek ≥ 30 km/h | 34 % (15 %) |

Celoten seznam z intervali izpiše orodje. Pravila o razponu ≤ 5 °C ter ohladitvi in otoplitvi so deloma aritmetika (po oblačnem, hladnem dnevu je laže topleje).

## Tlak v history.json ima stopnico (napaka v podatkih)

Primerjava z dnevnim tlakom postaje Celje (NOAA GSOD, do avgusta 2025, preverjeno tudi z Ljubljano):

- **5.–6. 8. 2022 je tlak padel za ~8,9 hPa glede na Celje** (sezonsko uparjene mediane po mesecih 8,3–9,3). Verjetno je bila spremenjena nastavitev relativnega tlaka; vzroka nismo preverili. Pred tem je postaja kazala 4–9 hPa preveč.
- **Po tem ostane sezonski odmik**: poleti ~0, pozimi –3 do –5 hPa. Ujema se s preračunom na morsko gladino s stalnim odmikom, ki ne upošteva temperature.
- Dnevne spremembe so dobre (korelacija s Celjem 0,99), zato analiza uporablja samo spremembe, brez 5. in 6. 8. 2022.

**Popravljeno 23. 12. 2026:** `correct_pressure()` v `tools/update_history.py` tlak pred 5. 8. 2022 zniža za 8,9 hPa, 5. in 6. 8. 2022 ostaneta brez tlaka; `history.json` je popravljen enkratno, popravek pa teče tudi ob vsakem zajemu in v `backfill_extra_vars.py`, ker Ecowitt še vrača surove vrednosti. Številke na strani: najvišji tlak 1043,9 → 1037,4 hPa (17. 1. 2025), povprečni 1018,1 → 1015,7 hPa, dni nad 1025 hPa 410 → 192 (dež v 6 % namesto 13 %). Popravljen je tudi stavek v članku z 6. 12. 2026.

Ostane:

- sezonski odmik po stopnici (pozimi –3 do –5 hPa) **ni popravljen**, zato so zimske ravni tlaka nekoliko prenizke;
- do 30. 6. 2024 ima arhiv en sam tlak na dan (najvišji = najnižji = povprečni), zato najvišji tlak v tem obdobju ni prava dnevna konica.

## Omejitve

- Dnevna povprečja: urni hod tlaka (hiter padec v 3 urah) ni preizkušen, zato sklep 2 ne velja za barometer, ki ga gledamo sproti.
- Razčlenitev po suhih in mokrih dneh (sklep 2) je opisna, narejena po ogledu rezultatov; velja pa v obeh obdobjih (rast na suh dan: 9 % do 2023, 10 % v 2024–2026; padec: 27 % in 27 %).
- Klimatologija 2024–2026 stoji na dveh drugih letih.
- Napovedi v arhivu so stare vsaj 24 ur. Zvečer osvežena napoved bi bila boljša, dobitek postaje pa še manjši.
- Arhiv napovedi nima vetra, zato za sunke primerjave z modelom ni.
