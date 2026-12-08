# WeatherNext 3: pisna podlaga za uporabo (8. 12. 2026)

Povzetek tega, kar je pisno dokumentirano. Izvor: Googlova sporočila v Filipovem nabiralniku (prebrana 8. 12. 2026)
in Googlovi pogoji `https://storage.googleapis.com/weathernext-public/terms-of-use.pdf` (7 strani, prebrani isti dan).

## Kaj je pisno potrjeno

1. **Dostop je odobren** (Google WeatherNext team, »Your Google WeatherNext data access request has been accepted«,
   7. 12. 2026 za servisni račun, ki ga uporablja `wn3-log.yml`; prej 12. 10. in 18. 10. 2026 za osebni račun).
   Sporočilo ponovi pogoje:
   - »The historic experimental data is licensed under the Creative Commons Attribution International License,
     Version 4.0 (CC BY 4.0).«
   - »The real-time experimental data is made available under the GDM Real-Time Weather Forecasting Experimental
     Data Terms of Use.«
2. **Meja med njima** (obrazec za dostop, 30. 11. 2026): podatki, ki se nanašajo na čas **pred 1 uro ali več**, so
   CC BY 4.0; podatki za čas **pred manj kot 1 uro in za prihodnost** so pod pogoji za realne podatke.
3. V obrazcu je organizacija »N/A« (posameznik), sektor »Other/General/Research/Weather«, namen
   »Weather Prediction & Forecasting«.

**Izrecnega pisnega odgovora, da je dovoljena (delno) komercialna raba, v nabiralniku ni.** Edini odgovor podpore
(30. 11. 2026) govori samo o dostopu za servisni račun. CLAUDE.md je trditev o komercialni rabi zapisal po Filipovi
ustni navedbi; to ostaja nepreverjeno. Za kaj, kar presega spodnje, pišemo na weathernext@google.com.

## Kaj to pomeni za Meteorec

**Pretekle napovedi (CC BY 4.0).** Primerjava napovedi z meritvijo po tem, ko je dan mimo (`/test-napovedi/`,
`data/wn3-forward-log.csv`, `docs/analiza-wn3.md`), je dovoljena tudi javno, z navedbo: avtor (© Google LLC), povezava
na licenco CC BY 4.0 in opis sprememb. Vse to piše pod tabelo AI modelov na `/test-napovedi/`
(`generate_test_napovedi_page.py`).

**Realni podatki (napoved za danes in naprej).** Pogoji (razdelek 2) dovoljujejo:
- vsako **interno** rabo;
- **izdelek z dodano vrednostjo** (Value Added Service), iz katerega podatkov WN3 ni mogoče razbrati brez velikega
  truda (»Non-Retrievable VAS«), se sme objaviti, z navedbo: »© 2024-6 Google LLC, whose machine learning models were
  used to create the experimental data made available under the following licence terms
  https://storage.googleapis.com/weathernext-public/terms-of-use.pdf. This data is intended for experimental modelling
  only and is not intended, validated, or approved for real world use.« Primer: MTR, ki WN3 uporabi kot enega od vhodov.
- **Ne sme se** javno deliti nespremenjenih realnih podatkov; po pogojih je »nespremenjeno« tudi barvanje,
  oblikovanje, izrez območja, izbor ur ali parametrov in odstotni popravek. Javni prikaz surove napovedi WN3 na strani
  (kartica, graf, CSV z jutrišnjim dnem) torej NI dovoljen brez posebnega dogovora z Googlom.

## Kaj je bilo zato spremenjeno (8. 12. 2026)

- Dnevni zajem je bral najnovejši tek in v **javni** repozitorij commital napoved za jutri in pojutrišnjem. To je
  javno deljenje nespremenjenih realnih podatkov. Zdaj `log_wn3.py` bere teke **z zamikom** (samo tiste, katerih dnevi
  so že mimo; Googlov arhiv hrani teke od 1. 1. 2026), `save_rows()` pa nikoli ne zapiše dneva od današnjega naprej
  (`drop_realtime()`, test). Vrstice za 8.–10. 12. so bile odstranjene; v zgodovini gita ostanejo.
- Navedba na `/test-napovedi/` ima © Google LLC, povezavo na CC BY 4.0 in opis sprememb.

## Odločitev 8. 12. 2026: napoved za naprej na `/weathernext/`

Filip je 8. 12. 2026 odločil, da stran `/weathernext/` prikaže tudi **napoved WN3 za danes in naprej** (najnovejši tek,
15 dni po urah, zemljevid Slovenije za jutri) in da se ta del commita v javni repozitorij (`data/wn3-page.json`,
ključ `forward`). Pravi, da ima Googlovo dovoljenje.

Stanje dokazil na ta dan (pregled pošte): Googlovo sporočilo z 7. 12. 2026 (»Your Google WeatherNext data access request
has been accepted«) potrdi **dostop** do podatkov in za realne podatke napoti na zgornje pogoje; obrazec za dostop
(30. 11. 2026) za rabo, ki je pogoji ne dovolijo, napoti na weathernext@google.com. **Pisnega dovoljenja za javni prikaz
realnih podatkov v pošti ni.** Če ga Filip dobi ali ima drugje, naj ga priloži v ta dokument.

Kaj je na strani ostalo: oznaka »eksperimentalno, ni validirano za rabo v praksi« pod herom, navedba © Google LLC in
napotilo na uradne napovedi ARSO. Dnevnik `data/wn3-forward-log.csv` (`log_wn3.py`) je ostal pri zamiku (samo pretekli
dnevi); spremenjena je samo stran. Za vrnitev na samo pretekle podatke: v `fetch_wn3_page.py` ne kliči
`fetch_forward()` (generator brez `forward` sam pokaže samo preverbo).

## Potrditev 8. 12. 2026 (popoldne) in zastavica

Filip je ob načrtu integracije (ki je predvideval `WN3_PUBLIC_FORECAST=false`) potrdil: **napoved naprej ostane**.
Zastavica `WN3_PUBLIC_FORECAST` je zato privzeto vklopljena (`log_wn3.public_forecast()`); izklop je repozitorijska
spremenljivka `WN3_PUBLIC_FORECAST=false` in tek `wn3-log.yml` z `mode=page`. Pisno dovoljenje Googla še vedno ni priloženo.

