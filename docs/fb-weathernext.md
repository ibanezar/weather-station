# FB/IG objave: WeatherNext 3 na Meteorecu (8. 12. 2026)

Štiri kartice 1080 × 1350 in zgodba 1080 × 1920 (`og/weathernext-kartica-N.jpg`, `og/weathernext-zgodba.jpg`, izdela jih
`python3 tools/generate_weathernext_cards.py`). Številke so iz istih funkcij kot stran `/weathernext/` in iz
`data/test-napovedi.json`; nič ni vtipkano. Pisano po `docs/slog-pisanja.md` (razdelek 7): link objava, uvod s številko,
kratki stavki, vprašanje na koncu, UTM povezava, vikanje. Vsaka kartica ima svojo `utm_campaign`.

**Kartici 1 in 2 nosita napoved teka z dne 8. 12. 2026 (00 UTC) in veljata samo danes in jutri.** Generator ju ne izriše,
če je tek starejši od 30 ur. Za objavo na drug dan poženi generator znova (po novem teku `wn3-log.yml`) in v besedilu
popravi številke Danes/Jutri in razpona. Kartici 3 in 4 sta preverba in veljata dlje (do naslednjega osveženja podatkov).

Na vsaki kartici sta oznaka »eksperimentalni podatki, niso validirani za rabo v praksi« in navedba © Google LLC
(`docs/wn3-pogoji.md`). Besedilo objave naj ju ne izpusti: Googlovo opozorilo je v vsaki objavi spodaj.

Predlagani vrstni red:

1. **Danes: kartica 1 + zgodba.** Novost, takoj vidna.
2. **Jutri ali pojutrišnjem: kartica 4.** Najmočnejša številka (primerjava z drugimi modeli), ne zastari.
3. **Čez nekaj dni: kartica 3** (preverba), kartica 2 samo, če jo osvežite isti dan.

---

## Kartica 1 — »Googlova AI napoved, samo za Rečico« (NOVO)

🆕 64 različic vremena za 15 dni naprej, po urah. Samo za Rečico.

Na Meteorecu je nova stran z napovedjo Googlovega modela WeatherNext 3. Model z umetno inteligenco so pri Google DeepMind
objavili septembra. Vsak tek izračuna 64 različic vremena, temperaturo na mreži 5 km. Za Rečico smo izbrali celico na dnu
doline, ne na pobočju.

Za danes je napovedal od −6 do 4 °C, za jutri od −2 do 4 °C. Koliko so si različice enotne, pove pas okoli črte:
ožji je, bolj gotova je napoved.

Pod napovedjo je preverba: kaj je isti model napovedal pred 15 dnevi in kaj je izmerila naša postaja.

Googlovi podatki so eksperimentalni in niso validirani za rabo v praksi. Za opozorila velja ARSO.

Bi vas zanimalo, da ga primerjamo še z ARSO in našim modelom MTR?

👉 https://meteorec.si/weathernext/?utm_source=facebook&utm_medium=social&utm_campaign=weathernext-1

## Kartica 2 — »Kako daleč se napovedi da verjeti?« (4,6 °C proti 11,7 °C)

Jutri se 64 različic Googlove napovedi razhaja za 4,6 °C. Čez 9 dni za 11,7 °C.

To je povprečna širina pasu, v katerem je 80 % različic. Model ne izračuna ene napovedi, ampak 64 različnih poti
vremena. Dokler gredo skupaj, je napoved zanesljiva. Ko se razidejo, je vsaka številka bolj ugibanje kot napoved.

Zato na strani ne kažemo samo črte, ampak tudi pas okoli nje.

Googlovi podatki so eksperimentalni in niso validirani za rabo v praksi.

Do koliko dni naprej vi še verjamete napovedi?

👉 https://meteorec.si/weathernext/?utm_source=facebook&utm_medium=social&utm_campaign=weathernext-2

## Kartica 3 — »Kaj je napovedal pred 15 dnevi« (89 %)

89 % ur je bila izmerjena temperatura znotraj pasu, ki ga je Googlov model napovedal 15 dni prej.

Vzeli smo tek z dne 23. novembra in ga primerjali z meritvami naše postaje na Rečici od 24. novembra do 7. decembra,
331 ur. Pas obsega 80 % različic modela, zato bi pričakovali okoli 80 % zadetkov. Bilo jih je več: pas je bil
širok dovolj, da je zajel tudi mrzla jutra.

Najmrzlejše jutro, 2. decembra z izmerjenimi −8,5 °C, je povprečje različic zgrešilo za več kot 4 °C navzgor. V pasu pa
je bilo.

Googlovi podatki so eksperimentalni in niso validirani za rabo v praksi.

Kaj vam pri napovedi pove več: ena številka ali razpon?

👉 https://meteorec.si/weathernext/?utm_source=facebook&utm_medium=social&utm_campaign=weathernext-3

## Kartica 4 — »AI modeli proti meritvi na Rečici« (±1,5 °C)

±1,5 °C. Za toliko se je Googlov WeatherNext 3 v povprečju zmotil pri najvišji temperaturi za naslednji dan.

Primerjali smo ga s šestimi drugimi modeli na istih 97 dneh, proti meritvam naše postaje. Pri najvišji temperaturi je
izenačen z najboljšim (Open-Meteo Best Match). Modeli ECMWF in Googlov starejši WeatherNext 2 so se zmotili bolj.

Pri najnižji temperaturi je ±1,6 °C in so bili trije modeli boljši. Najvišjo je v povprečju napovedal za 1 °C
prenizko, najnižjo za 1,2 °C previsoko. Dna doline ne ujame nihče čisto.

Googlovi podatki so eksperimentalni in niso validirani za rabo v praksi.

Kateri napovedi vi najbolj zaupate?

👉 https://meteorec.si/test-napovedi/?utm_source=facebook&utm_medium=social&utm_campaign=weathernext-4

---

## Instagram (feed, kartica 1 ali 4)

Instagram povezav v podpisu ne naredi klikabilnih: povezava je v bio, v prvi komentar gre `meteorec.si/weathernext`
(kratke kode `i/<koda>` so samo za članke iz `blog.json`).

**Kartica 1:**

Googlova AI napoved, samo za Rečico 🆕

64 različic vremena za 15 dni naprej, po urah, na mreži 5 km. Pas okoli črte pove, kako gotova je napoved. Pod njo je
preverba: kaj je model napovedal pred 15 dnevi in kaj je izmerila naša postaja.

Googlovi podatki so eksperimentalni in niso validirani za rabo v praksi. Za opozorila velja ARSO.

Povezava v bio: meteorec.si/weathernext

#vreme #rečicaobsavinji #zgornjasavinjskadolina #weathernext #umetnainteligenca

**Kartica 4:**

±1,5 °C pri najvišji temperaturi za naslednji dan, 97 dni proti naši postaji. Googlov WeatherNext 3 je izenačen z
najboljšim od sedmih modelov, pri najnižji temperaturi so bili trije boljši.

Googlovi podatki so eksperimentalni in niso validirani za rabo v praksi.

Povezava v bio: meteorec.si/test-napovedi

#vreme #rečicaobsavinji #napoved #weathernext

## Zgodba (FB in IG, `og/weathernext-zgodba.jpg`)

Zgodbe nimajo podpisa: vse je na sliki. Naslov »meteorec.si/weathernext« je na kartici. Robovi zgoraj (190 px) in spodaj (250 px) so prazni, ker jih prekrije
vmesnik. Objavite isti dan kot kartico 1 (nosi napoved za danes in jutri).

## Odgovori na verjetna vprašanja (do 3 stavke)

- **»Je to bolje kot ARSO?«** Na istih dneh tega še nismo primerjali: ARSO objavlja napoved za Ljubno in ne v isti obliki.
  Primerjava WeatherNext 3 z ostalimi modeli je na meteorec.si/test-napovedi. Za opozorila vedno velja ARSO.
- **»Kaj pomeni 64 različic?«** Model izračuna 64 možnih poti vremena iz malo različnih začetnih stanj. Kjer se ujemajo,
  je napoved gotova; kjer se razhajajo, ni.
- **»Zakaj je ponoči napovedano topleje, kot je bilo?«** Mreža 5 km ne vidi celotnega mraza na dnu doline ob jasnih
  nočeh. Zato je najnižja v povprečju napovedana za 1,2 °C previsoko.
