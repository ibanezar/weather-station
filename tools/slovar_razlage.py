#!/usr/bin/env python3
"""Daljše razlage za slovarske strani /slovar/<pojem>/, ki jih v generate_pojmi_pages.py ni.

Zakaj: Search Console (18. 6.–19. 12. 2026): ciklon (2.213 prikazov), kondenzacija (837), konvekcija (498),
anticiklon (403) in megla (385) imajo skupaj 19 klikov; strani so imele 70–150 besed. Razdelki sledijo
poizvedbam (»kaj je ciklon«, »središče ciklona«, »kaj je kondenzacija«, »konvekcijske padavine«).

Druga skupina (22. 12. 2026): intenziteta padavin (674 prikazov), zračni tlak (438), Beaufortova lestvica (431),
sunek vetra (376), burja (330) in žled (265). Dejstva so preverjena po virih:
  Beaufort, meje in učinki: en.wikipedia.org/wiki/Beaufort_scale; slovenskih imen stopenj ni, ker vira nismo našli.
  Sunek 3 s, povprečje 10 min, višina 10 m: WMO, CIMO Guide, 1. del, 5. poglavje.
  Jakost dežja (2,5 in 7,6 mm/h): glossary.ametsoc.org, »Rain«. Naliv in sunek: ARSO, »Slovenski vremenski rekordi«.
  Sondaža: gov.si/novice/2025-11-28-vremenski-baloni…, noaa.gov/jetstream/upperair/radiosondes.
  Burja 2012: ARSO, »burja-mraz_feb12.pdf«. Žled: URSZR, »Ocena ogroženosti zaradi žleda«.

Ista oblika kot pages() v generate_pojmi_pages.py; slovar_extras() oboje združi. Ločen modul zato, ker
pages() za vsak vnos zapiše tudi preusmeritev /pojmi/<slug>/, ti pojmi pa tam nikoli niso bili.
Številke so iz history.json (dnevi brez ERA5); postaja oblakov, megle in ciklonov ne meri, zato so
kazalniki, ne dokazi. Pod MIN_DAYS dnevi se stavek izpusti.
"""
import math

MIN_DAYS = 30
LOW_HPA, HIGH_HPA = 1005, 1025
HUMID_PCT = 95
WET_MM, HEAVY_MM = 1.0, 20.0
# Podvojitev ARSO_SOUNDING_IMG iz generate_zima_page.py (ta uvaža generate_seo_pages); preverja test_pojmi.py.
SOUNDING_IMG = "https://meteo.arso.gov.si/uploads/probase/www/aviation/observ/upper/graphic/sigps_ljubljana-bezigrad.png"
AUTUMN, SPRING = ("10", "11", "12"), ("04", "05", "06")


def dew_point(t, rh):
    """Rosišče (°C) po Magnusovi enačbi."""
    g = math.log(rh / 100) + 17.62 * t / (243.12 + t)
    return 243.12 * g / (17.62 - g)


def _share(rows, pred):
    return sum(1 for r in rows if pred(r)) / len(rows)


def fact_pressure(days):
    """Delež dni z vsaj 1 mm padavin ob nizkem in visokem tlaku ter med vsemi dnevi."""
    d = [v for v in days.values() if v.get("pressureAvg") is not None and v.get("precipTotal") is not None]
    low = [v for v in d if v["pressureAvg"] < LOW_HPA]
    high = [v for v in d if v["pressureAvg"] > HIGH_HPA]
    if min(len(low), len(high)) < MIN_DAYS:
        return None

    def wet(v):
        return v["precipTotal"] >= WET_MM
    return {"n": len(d), "all": _share(d, wet), "n_low": len(low), "low": _share(low, wet),
            "n_high": len(high), "high": _share(high, wet),
            "min": min((v["pressureLow"], k) for k, v in days.items() if v.get("pressureLow")),
            "max": max((v["pressureHigh"], k) for k, v in days.items() if v.get("pressureHigh"))}


def fact_humid(days):
    """Delež dni s povprečno vlažnostjo ≥ 95 %: oktober–december proti april–junij."""
    def rows(months):
        return [v for k, v in days.items() if k[5:7] in months and v.get("humidityAvg") is not None]
    a, s = rows(AUTUMN), rows(SPRING)
    if min(len(a), len(s)) < MIN_DAYS:
        return None

    def humid(v):
        return v["humidityAvg"] >= HUMID_PCT
    return {"n_a": len(a), "a": _share(a, humid), "n_s": len(s), "s": _share(s, humid)}


def fact_calm_humid(days):
    """Dnevi, ugodni za meglo (vlažno, brez dežja, skoraj brez vetra), po mesecih: (mesec, delež) največji."""
    by = {}
    for k, v in days.items():
        if None in (v.get("humidityAvg"), v.get("windspeedAvg"), v.get("precipTotal")):
            continue
        ok = v["humidityAvg"] >= 90 and v["windspeedAvg"] < 1 and v["precipTotal"] < 0.5
        by.setdefault(int(k[5:7]), []).append(ok)
    if len(by) < 12 or min(len(x) for x in by.values()) < MIN_DAYS:
        return None
    share = {m: sum(x) / len(x) for m, x in by.items()}
    return {"n": sum(len(x) for x in by.values()), "share": share}


def fact_heavy(days):
    """Dnevi z ≥ 20 mm: koliko jih je junija–avgusta."""
    h = [k for k, v in days.items() if (v.get("precipTotal") or 0) >= HEAVY_MM]
    if len(h) < MIN_DAYS:
        return None
    return {"n": len(h), "summer": sum(1 for k in h if k[5:7] in ("06", "07", "08"))}


def fact_gust(days):
    """Dnevi z najmočnejšim sunkom na spodnji meji 6. in 8. stopnje po Beaufortu ter rekord."""
    d = [(v["windgustHigh"], k) for k, v in days.items() if v.get("windgustHigh") is not None]
    if len(d) < MIN_DAYS:
        return None
    return {"n": len(d), "g6": sum(1 for g, _ in d if g >= 39), "g8": sum(1 for g, _ in d if g >= 62), "max": max(d)}


def fact_rain_rate(days):
    """Najbolj moker dan in njegova povprečna jakost (mm/h, dnevna vsota / 24)."""
    d = [(v["precipTotal"], k) for k, v in days.items() if v.get("precipTotal") is not None]
    if len(d) < MIN_DAYS:
        return None
    top = max(d)
    return {"n": len(d), "max": top, "rate": top[0] / 24}


def station_pressure(sea_hpa, h_m):
    """Tlak na višini h (hPa) iz tlaka na morski gladini, standardna atmosfera."""
    return sea_hpa * (1 - 0.0065 * h_m / 288.15) ** 5.255


def terms(days, num, fmt_date, months):
    """[{slug, title, h1, desc, answer, body_html, faq, links}] za slovar_extras()."""
    def pct(x):
        return f"{num(x * 100, 0)} %"

    p, hu, fo, he = fact_pressure(days), fact_humid(days), fact_calm_humid(days), fact_heavy(days)
    out = []

    fact = ""
    if p:
        fact = (f'<p>Ob dnevih s povprečnim tlakom pod {LOW_HPA} hPa ({p["n_low"]} dni) je na Rečici ob Savinji vsaj '
                f'1 mm padavin padel v {pct(p["low"])} primerov, med vsemi dnevi z meritvijo tlaka ({p["n"]}) pa v '
                f'{pct(p["all"])}. Najnižji tlak, ki ga je postaja izmerila, je {num(p["min"][0])} hPa '
                f'({fmt_date(p["min"][1])}). Postaja ciklonov ne prepoznava, meri samo tlak in padavine.</p>')
    out.append(dict(
        slug="ciklon", h1="Ciklon",
        title="Ciklon: kaj je, kako nastane in kakšno vreme prinese",
        desc=("Ciklon je območje nizkega zračnega tlaka z oblaki, padavinami in vetrom. Kaj je središče ciklona, "
              "kako se vrti in kako pogosto ob nizkem tlaku dežuje."),
        answer=("Ciklon je obsežno območje nizkega zračnega tlaka. Zrak se pri tleh steka proti njegovemu središču "
                "in se dviga, zato nastajajo oblaki in padavine."),
        body_html=f'''
  <h2>Kaj je središče ciklona</h2>
  <p>Središče ciklona je kraj z najnižjim zračnim tlakom. Na vremenski karti je označeno s črko N (nizek tlak) ali L
  (angleško <span lang="en">low</span>), okoli njega pa so sklenjene izobare, črte enakega tlaka. Čim gostejše so
  izobare, tem močnejši je veter. V samem središču je veter pogosto šibkejši kot na obrobju.</p>
  <h2>Kako nastane</h2>
  <p>Cikloni naših širin nastanejo ob meji med hladnim in toplim zrakom. Na meji se razvije val: na eni strani topel
  zrak prodira proti severu (<a href="/slovar/topla-fronta/">topla fronta</a>), na drugi hladen proti jugu
  (<a href="/slovar/hladna-fronta/">hladna fronta</a>). Če v višinah odteka več zraka, kot ga pri tleh priteka, tlak
  v središču pada in ciklon se poglablja. Ko hladna fronta dohiti toplo, začne slabeti.</p>
  <h2>Kakšno vreme prinese</h2>
  <ul>
    <li><strong>Pred toplo fronto</strong> se pooblači, sledijo dolgotrajnejše padavine.</li>
    <li><strong>Med frontama</strong> je topleje, pri nas pogosto z jugozahodnim vetrom.</li>
    <li><strong>Ob hladni fronti</strong> so možne plohe in nevihte, nato se ohladi.</li>
  </ul>
  <p>Za Slovenijo so posebej pomembni cikloni, ki nastanejo nad Genovskim zalivom in severnim Sredozemljem. Z
  jugozahodnim vetrom prinesejo vlažen zrak, ki se ob Alpah in Dinarskem gorstvu dviga, zato so padavine lahko
  obilne. Pozimi je od njih pogosto odvisno, ali bo v notranjosti <a href="/zima/meja-snezenja/">snežilo do nižin</a>.</p>
  <h2>Kaj kaže postaja</h2>
  {fact}''',
        faq=[
            ("Kaj je središče ciklona?",
             "Kraj z najnižjim zračnim tlakom v ciklonu. Na vremenski karti je označeno s črko N ali L in obdano s sklenjenimi izobarami."),
            ("V katero smer se vrti ciklon?",
             "Na severni polobli v nasprotni smeri urnega kazalca, na južni v smeri urnega kazalca. Vzrok je vrtenje Zemlje."),
            ("Kakšna je razlika med ciklonom in anticiklonom?",
             "Ciklon je območje nizkega tlaka, v katerem se zrak dviga in prinaša oblake. Anticiklon je območje visokega tlaka, "
             "v katerem se zrak spušča, zato je vreme večinoma suho."),
            ("Ali je ciklon isto kot orkan?",
             "Ne. Orkan je močan tropski ciklon, ki dobiva energijo iz toplega morja. Cikloni pri nas nastanejo ob meji med "
             "toplim in hladnim zrakom in so praviloma obsežnejši."),
        ],
        links=[("/slovar/anticiklon/", "Anticiklon"), ("/slovar/barometer/", "Barometer in zračni tlak"),
               ("/padavine/", "Padavine na Rečici ob Savinji")],
    ))

    fact = ""
    if p:
        fact = (f'<p>Ob dnevih s povprečnim tlakom nad {HIGH_HPA} hPa ({p["n_high"]} dni) je na Rečici ob Savinji vsaj 1 mm '
                f'padavin padel le v {pct(p["high"])} primerov, med vsemi dnevi z meritvijo tlaka ({p["n"]}) pa v '
                f'{pct(p["all"])}. Najvišji tlak, ki ga je postaja izmerila, je {num(p["max"][0])} hPa '
                f'({fmt_date(p["max"][1])}).</p>')
    out.append(dict(
        slug="anticiklon", h1="Anticiklon",
        title="Anticiklon: območje visokega zračnega tlaka",
        desc=("Anticiklon je območje visokega zračnega tlaka z umirjenim, večinoma suhim vremenom. Zakaj je poleti "
              "sončno, pozimi pa v dolinah pogosto megleno."),
        answer=("Anticiklon je območje visokega zračnega tlaka, v katerem se zrak počasi spušča. Vreme je večinoma suho "
                "in umirjeno, pozimi pa se v kotlinah pod njim pogosto zadržuje megla."),
        body_html=f'''
  <h2>Zakaj je v anticiklonu lepo vreme</h2>
  <p>Zrak, ki se spušča, se stiska in segreva. Topel zrak lahko sprejme več vodne pare, zato se oblaki razkrajajo.
  Pri tleh se zrak razteka navzven, vetrovi so v notranjosti območja šibki. Na vremenski karti je središče označeno s
  črko V (visok tlak) ali H (angleško <span lang="en">high</span>).</p>
  <h2>Poleti sonce, pozimi megla</h2>
  <ul>
    <li><strong>Poleti</strong> pomeni sončne dneve. Če anticiklon vztraja, se lahko razvije
      <a href="/slovar/toplotni-val/">toplotni val</a>.</li>
    <li><strong>Pozimi</strong> se v dolgih, jasnih nočeh dno doline močno ohladi. Nastane
      <a href="/slovar/temperaturna-inverzija/">temperaturna inverzija</a>: v dolini sta mraz in megla, v hribih je sončno
      in topleje. Kdaj se splača iti višje, ocenjuje stran <a href="/zima/nad-meglo/">Nad meglo</a>.</li>
  </ul>
  <h2>Kaj kaže postaja</h2>
  {fact}''',
        faq=[
            ("Kakšno vreme prinaša anticiklon?",
             "Večinoma suho in umirjeno. Poleti je sončno in vroče, pozimi pa v kotlinah pogosto megleno in hladno, medtem ko je v hribih sončno."),
            ("V katero smer se vrti anticiklon?",
             "Na severni polobli v smeri urnega kazalca, na južni v nasprotni smeri."),
            ("Kolikšen je zračni tlak v anticiklonu?",
             "Točne meje ni, ker šteje razlika do okolice. Pri nas je tlak, preračunan na morsko gladino, takrat običajno nad 1020 hPa."),
        ],
        links=[("/slovar/ciklon/", "Ciklon"), ("/slovar/temperaturna-inverzija/", "Temperaturna inverzija"),
               ("/zima/nad-meglo/", "Nad meglo: ali je v hribih sončno")],
    ))

    fact = ""
    if hu:
        fact = (f'<p>Zrak je kondenzaciji najbližje jeseni in v začetku zime. Od oktobra do decembra je bila povprečna '
                f'dnevna vlažnost na Rečici ob Savinji vsaj {HUMID_PCT} % v {pct(hu["a"])} dni ({hu["n_a"]} dni meritev), od '
                f'aprila do junija pa v {pct(hu["s"])} dni ({hu["n_s"]} dni). Postaja kondenzacije same ne meri.</p>')
    d60, d80 = num(dew_point(20, 60), 0), num(dew_point(20, 80), 0)
    out.append(dict(
        slug="kondenzacija", h1="Kondenzacija",
        title="Kondenzacija: kaj je in kdaj nastane",
        desc=("Kondenzacija je prehod vodne pare v kapljice. Zakaj se rosijo okna, kako iz nje nastanejo "
              "rosa, megla in oblaki ter pri kateri temperaturi se začne."),
        answer=("Kondenzacija je prehod vodne pare v tekočo vodo. Nastane, ko se zrak ohladi do rosišča ali ko pride v stik "
                "s površino, ki je hladnejša od rosišča."),
        body_html=f'''
  <h2>Pri kateri temperaturi se začne</h2>
  <p>Stalne temperature ni, odvisna je od vlažnosti zraka. Meja se imenuje <a href="/slovar/rosisce/">rosišče</a>.
  Zrak s temperaturo 20 °C in 60-odstotno vlažnostjo ima rosišče pri približno {d60} °C, pri 80-odstotni vlažnosti pa že
  pri približno {d80} °C. Čim bolj vlažen je zrak, tem manj se mora ohladiti, da nastanejo kapljice.</p>
  <h2>Primeri kondenzacije</h2>
  <ul>
    <li><strong>Rosa</strong>: kapljice na travi, ki se je ponoči ohladila pod rosišče.</li>
    <li><strong><a href="/slovar/megla/">Megla</a></strong>: kapljice v zraku tik nad tlemi.</li>
    <li><strong>Oblak</strong>: zrak se dviga, ohlaja in doseže rosišče na višini, kjer je spodnji rob oblaka.</li>
    <li><strong>Kondenz na oknih</strong>: topel, vlažen zrak v prostoru se dotakne hladnega stekla. Pomagata zračenje in
      toplejša notranja površina stekla.</li>
  </ul>
  <p>Če je površina hladnejša od 0 °C, lahko para preide neposredno v led. Tako nastane slana, pojav pa se imenuje depozicija.</p>
  <h2>Zakaj je pomembna za vreme</h2>
  <p>Pri kondenzaciji se sprosti toplota, ki se je porabila za izhlapevanje. V oblaku ta toplota greje zrak in krepi
  dviganje, zato je eden glavnih virov energije za <a href="/slovar/kumulonimbus/">nevihtne oblake</a>.</p>
  <h2>Kaj kaže postaja</h2>
  {fact}''',
        faq=[
            ("Pri kateri temperaturi nastane kondenzacija?",
             f"Pri temperaturi rosišča, ki je odvisna od vlažnosti. Zrak z 20 °C in 60-odstotno vlažnostjo ima rosišče pri približno {d60} °C."),
            ("Kakšna je razlika med kondenzacijo in izhlapevanjem?",
             "Pri izhlapevanju voda preide v paro in porabi toploto, pri kondenzaciji para preide v vodo in toploto odda."),
            ("Zakaj se rosijo okna?",
             "Steklo je hladnejše od rosišča zraka v prostoru, zato se para na njem spremeni v kapljice. Pomaga redno zračenje."),
        ],
        links=[("/slovar/rosisce/", "Rosišče"), ("/slovar/relativna-vlaznost/", "Relativna vlažnost"),
               ("/slovar/megla/", "Megla")],
    ))

    fact = ""
    if he:
        fact = (f'<p>Od {he["n"]} dni z vsaj {num(HEAVY_MM, 0)} mm padavin jih je bilo {he["summer"]} junija, julija ali '
                f'avgusta. Del teh padavin je konvekcijski, preostale so prinesle fronte in cikloni. Iz dnevne vsote vzroka ne moremo '
                f'razbrati, postaja pa konvekcije ne meri neposredno.</p>')
    out.append(dict(
        slug="konvekcija", h1="Konvekcija",
        title="Konvekcija: kaj je in kako nastanejo nevihte",
        desc=("Konvekcija je dviganje toplega in spuščanje hladnega zraka. Kako nastane, kaj so konvekcijske padavine "
              "in zakaj so poletne plohe najpogostejše popoldne."),
        answer=("Konvekcija je prenos toplote z gibanjem zraka ali tekočine. V vremenu pomeni dviganje toplega, lažjega zraka, "
                "iz katerega lahko nastanejo kopasti oblaki, plohe in nevihte."),
        body_html=f'''
  <h2>Kako nastane</h2>
  <ol>
    <li>Sonce segreje tla, ta pa segrejejo zrak tik nad njimi.</li>
    <li>Topel zrak je redkejši od okolice, zato se začne dvigati.</li>
    <li>Med dviganjem se ohlaja, približno za 1 °C na 100 m, dokler ne doseže rosišča.</li>
    <li>Vodna para <a href="/slovar/kondenzacija/">kondenzira</a> in nastane oblak. Sproščena toplota dviganje še okrepi.</li>
  </ol>
  <p>Dviganje se nadaljuje, dokler je zrak toplejši od okolice. V nestabilnem ozračju lahko seže več kilometrov visoko in iz
  <a href="/slovar/kumulus/">kumulusa</a> zraste <a href="/slovar/kumulonimbus/">kumulonimbus</a>.</p>
  <h2>Kaj so konvekcijske padavine</h2>
  <p>To so plohe in nevihtni nalivi iz kopastih oblakov. Običajno so kratke, močne in krajevno omejene: v eni vasi lahko
  močno lije, nekaj kilometrov stran pa ostane suho. Padavine ob topli fronti so drugačne, šibkejše in enakomernejše ter
  zajamejo večje območje.</p>
  <h2>Zakaj najpogosteje poleti popoldne</h2>
  <p>Tla so takrat najbolj segreta. V hribih se zrak dviga prej kot nad ravnino, ker se osončena pobočja hitreje segrejejo,
  zato se tudi nevihtni oblaki pogosto najprej pojavijo nad gorami. Jadralni padalci isto dviganje imenujejo
  <a href="/slovar/termika/">termika</a>.</p>
  <h2>Kaj kaže postaja</h2>
  {fact}
  <p>Kje so trenutno nevihte, pokaže stran <a href="/nevihte/">Nevihte</a>. Uradna opozorila izdaja ARSO.</p>''',
        faq=[
            ("Kaj so konvekcijske padavine?",
             "Plohe in nevihtni nalivi iz kopastih oblakov, ki nastanejo z dviganjem toplega, vlažnega zraka. Običajno so kratke, močne in krajevno omejene."),
            ("Kakšna je razlika med konvekcijo in advekcijo?",
             "V meteorologiji je konvekcija navpično gibanje zraka, advekcija pa vodoraven dotok, na primer dotok toplega zraka z jugozahoda."),
            ("Ali konvekcija vedno prinese nevihto?",
             "Ne. Če je zrak suh ali ozračje stabilno, se dviganje kmalu ustavi. Nastanejo le manjši kopasti oblaki ali pa sploh nobeni."),
        ],
        links=[("/nevihte/", "Nevihte: karta in strele"), ("/slovar/kumulonimbus/", "Kumulonimbus"),
               ("/slovar/ploha/", "Ploha")],
    ))

    fact = ""
    if fo:
        top = max(fo["share"], key=fo["share"].get)
        fact = (f'<p>Postaja vidnosti ne meri, zato dni z meglo ne moremo prešteti. Lahko pa preštejemo dneve z ugodnimi '
                f'razmerami: povprečna vlažnost vsaj 90 %, skoraj brez vetra in brez omembe vrednih padavin. Največ jih je '
                f'{months[top]} ({pct(fo["share"][top])} dni), julija pa {pct(fo["share"][7])}. '
                f'Upoštevanih je {fo["n"]} dni.</p>')
    out.append(dict(
        slug="megla", h1="Megla",
        title="Megla: kaj je, kako nastane in kdaj se razkroji",
        desc=("Megla je oblak pri tleh, v katerem je vidnost manjša od 1 km. Kako nastane, katere vrste poznamo, zakaj je "
              "pogosta v dolinah in kdaj se razkroji."),
        answer=("Megla je oblak, ki sega do tal in zmanjša vidnost pod 1 km. Nastane, ko se vlažen zrak ob tleh ohladi do "
                "rosišča in se vodna para spremeni v drobne kapljice."),
        body_html=f'''
  <h2>Vrste megle</h2>
  <ul>
    <li><strong>Radiacijska megla</strong> nastane v jasnih, mirnih nočeh, ko se tla ohladijo. V dolinah in kotlinah je
      najpogostejša.</li>
    <li><strong>Advekcijska megla</strong> nastane, ko vlažen, toplejši zrak priteče nad hladna tla, na primer nad sneg.</li>
    <li><strong>Pobočna megla</strong> nastane, ko se vlažen zrak dviga ob pobočju. Iz doline jo vidimo kot oblak na hribu.</li>
    <li><strong>Megla nad vodo</strong> nastane, ko hladen zrak priteče nad toplejšo reko ali jezero.</li>
  </ul>
  <h2>Megla ali meglica</h2>
  <p>Razlika je v vidnosti. Pod 1 km govorimo o megli, pri večji vidnosti o meglici.</p>
  <h2>Zakaj je pogosta v dolinah in kdaj izgine</h2>
  <p>Hladen zrak je težji in se nabere na dnu doline, toplejši zrak nad njim pa ga zapre kot pokrov
  (<a href="/slovar/temperaturna-inverzija/">temperaturna inverzija</a>). Jeseni sonce meglo pogosto razkroji do poldneva.
  Decembra in januarja je sonce nizko, zato lahko vztraja ves dan. Razžene jo tudi veter.</p>
  <h2>Kaj kaže postaja</h2>
  {fact}
  <p>Ali je nad meglo sončno in kako visoko sega, ocenjuje stran <a href="/zima/nad-meglo/">Nad meglo</a>.</p>''',
        faq=[
            ("Kako nastane megla?",
             "Vlažen zrak ob tleh se ohladi do rosišča, vodna para pa se spremeni v drobne kapljice, ki lebdijo v zraku."),
            ("Kakšna je razlika med meglo in meglico?",
             "V megli je vidnost manjša od 1 km, v meglici je večja."),
            ("Kdaj se megla razkroji?",
             "Ko sonce segreje tla in zrak ali ko se okrepi veter. Jeseni je to pogosto do poldneva, sredi zime pa lahko megla vztraja ves dan."),
        ],
        links=[("/zima/nad-meglo/", "Nad meglo: ali je v hribih sončno"), ("/slovar/rosisce/", "Rosišče"),
               ("/slovar/stratus/", "Stratus")],
    ))

    g, r = fact_gust(days), fact_rain_rate(days)

    fact = ""
    if r:
        fact = (f'<p>Najbolj moker dan na Rečici ob Savinji je bil {fmt_date(r["max"][1])}, ko je padlo {num(r["max"][0], 1)} mm. '
                f'To je v povprečju le {num(r["rate"], 1)} mm/h, če dež enakomerno porazdelimo na 24 ur. Dnevna vsota torej ne '
                f'pove, kako močno je lilo. Trenutno jakost kaže <a href="/">naslovnica</a>.</p>')
    out.append(dict(
        slug="intenziteta-padavin", h1="Intenziteta padavin",
        title="Intenziteta padavin: koliko je mm/h in kaj pomeni",
        desc=("Intenziteta padavin pove, koliko dežja pade v eni uri (mm/h). Kaj pomeni 1 mm, kdaj je dež šibek, zmeren "
              "ali močan in kako se razlikuje od količine padavin."),
        answer=("Intenziteta ali jakost padavin je količina padavin v določenem času, običajno v milimetrih na uro (mm/h). "
                "En milimeter pomeni en liter vode na kvadratni meter."),
        body_html=f'''
  <h2>Šibek, zmeren in močan dež</h2>
  <p>Enotne mednarodne meje ni. Slovar Ameriškega meteorološkega društva uporablja te:</p>
  <table class="day-table" style="width:100%;text-align:left">
    <thead><tr><th scope="col" style="text-align:left">Jakost</th><th scope="col" style="text-align:left">mm/h</th></tr></thead>
    <tbody>
      <tr><td>Šibek dež</td><td>do 2,5</td></tr>
      <tr><td>Zmeren dež</td><td>2,6–7,6</td></tr>
      <tr><td>Močan dež</td><td>nad 7,6</td></tr>
    </tbody>
  </table>
  <h2>Jakost ni isto kot količina</h2>
  <p>Količina pove, koliko je padlo skupaj, jakost pa, kako hitro. Če 10 minut dežuje z jakostjo 30 mm/h, pade 5 mm.
  Enako količino prinese pet ur šibkega dežja z 1 mm/h. Kratek <a href="/slovar/ploha/">naliv</a> zato lahko povzroči
  težave, čeprav je dnevna vsota majhna: tla in odtoki vode ne sprejmejo dovolj hitro.</p>
  <p>Najmočnejši naliv v eni uri v Sloveniji je po podatkih ARSO dosegel 141 mm (Kekec nad Novo Gorico, 21. avgusta 1988).</p>
  <h2>Kako jo merimo</h2>
  <p>Dežemer šteje majhne količine vode, postaja pa iz njih izračuna jakost. Radar jo oceni iz odboja od kapljic, zato je
  manj natančen, pokaže pa vso okolico. Koliko je padlo po Sloveniji, kaže <a href="/padavine-karta/">padavinska karta</a>.</p>
  <h2>Kaj kaže postaja</h2>
  {fact}''',
        faq=[
            ("Koliko je 1 mm dežja?", "En liter vode na kvadratni meter površine. Pri 10 mm pade na streho s 100 m² približno 1000 litrov."),
            ("Kaj pomeni mm/h?",
             "Koliko milimetrov dežja bi padlo v eni uri, če bi ves čas deževalo enako močno. Vrednost se lahko spremeni že v nekaj minutah."),
            ("Kdaj je dež močan?", "Po slovarju Ameriškega meteorološkega društva nad 7,6 mm/h. Druge službe uporabljajo nekoliko drugačne meje."),
        ],
        links=[("/padavine-karta/", "Padavinska karta Slovenije"), ("/padavine/", "Padavine na Rečici ob Savinji"),
               ("/slovar/ploha/", "Ploha")],
    ))

    fact = ""
    if p:
        fact = (f'<p>Tlak, preračunan na morsko gladino, je bil na Rečici ob Savinji med {num(p["min"][0])} hPa '
                f'({fmt_date(p["min"][1])}) in {num(p["max"][0])} hPa ({fmt_date(p["max"][1])}). Ob dnevih s povprečjem pod '
                f'{LOW_HPA} hPa je vsaj 1 mm padavin padel v {pct(p["low"])} primerov, nad {HIGH_HPA} hPa pa v {pct(p["high"])}.</p>')
    here = num(station_pressure(1013.25, 366), 0)
    out.append(dict(
        slug="atmosferski-zracni-tlak", h1="Atmosferski (zračni) tlak",
        title="Zračni tlak: kaj je in koliko je normalni tlak",
        desc=("Zračni tlak je teža zraka nad nami. Koliko je normalni zračni tlak v hPa, kako se spreminja z višino in kaj "
              "za vreme pomeni, če pada ali raste."),
        answer=("Zračni tlak je sila, s katero zrak zaradi svoje teže pritiska na površino. Merimo ga v hektopaskalih (hPa), "
                "standardna vrednost na morski gladini je 1013,25 hPa."),
        body_html=f'''
  <h2>Koliko je normalni zračni tlak</h2>
  <p>Standardni tlak na morski gladini je 1013,25 hPa, kar je enako 1 atmosferi ali 760 mm živega srebra. En hektopaskal
  je isto kot en milibar. Vrednosti nad 1013 hPa še ne pomenijo nujno lepega vremena, ker šteje tudi razlika do okolice.</p>
  <h2>Zakaj se vrednosti po krajih razlikujejo</h2>
  <p>Višje ko smo, manj zraka je nad nami. V nižjih legah tlak pade za približno 1 hPa na vsakih 8 m višine. Ko je na morski gladini
  1013 hPa, ga je na 366 m, kjer stoji postaja na Rečici, le okoli {here} hPa. Da lahko kraje primerjamo, se v vremenskih
  poročilih uporablja tlak, preračunan na morsko gladino.</p>
  <h2>Kaj pomeni sprememba tlaka</h2>
  <ul>
    <li><strong>Tlak pada</strong>: pogosto se bliža <a href="/slovar/ciklon/">ciklon</a> ali fronta. Hitrejši padec običajno
      pomeni izrazitejšo spremembo.</li>
    <li><strong>Tlak raste</strong>: krepi se <a href="/slovar/anticiklon/">anticiklon</a>, vreme se praviloma umirja.</li>
    <li><strong>Tlak miruje</strong>: večje spremembe vremena sam ne napoveduje.</li>
  </ul>
  <p>Kako tlak merimo in kako beremo barometer, je opisano na strani <a href="/slovar/barometer/">Barometer</a>.</p>
  <h2>Kaj kaže postaja</h2>
  {fact}''',
        faq=[
            ("Koliko je normalni zračni tlak?", "Standardna vrednost na morski gladini je 1013,25 hPa. Na 366 m nadmorske višine to ustreza približno " + here + " hPa."),
            ("Ali sta hPa in mbar isto?", "Da. En hektopaskal je enak enemu milibaru."),
            ("Kaj pomeni nizek zračni tlak?",
             "Zrak se v območju nizkega tlaka dviga in ohlaja, zato je oblačno in pogosto deževno. Natančne meje ni, ker šteje razlika do okolice."),
        ],
        links=[("/slovar/barometer/", "Barometer"), ("/slovar/ciklon/", "Ciklon"), ("/slovar/anticiklon/", "Anticiklon")],
    ))

    fact = ""
    if g:
        fact = (f'<p>Najmočnejši sunek je na Rečici ob Savinji dosegel vsaj 39 km/h v {g["g6"]} od {g["n"]} dni, vsaj 62 km/h pa '
                f'v {g["g8"]}. Rekord je {num(g["max"][0], 1)} km/h ({fmt_date(g["max"][1])}). To so sunki, ne povprečni veter, '
                f'zato jih s stopnjami lestvice ne moremo neposredno enačiti.</p>')
    rows = [("0", "pod 1", "Dim se dviga navpično."), ("1", "1–5", "Smer vetra pokaže dim, vetrnica se še ne premakne."),
            ("2", "6–11", "Veter čutimo na obrazu, listje šelesti."), ("3", "12–19", "Listje in vejice se stalno premikajo, lahke zastave plapolajo."),
            ("4", "20–28", "Dviga prah in papir, premika manjše veje."), ("5", "29–38", "Majhna listnata drevesa se zibljejo."),
            ("6", "39–49", "Premikajo se velike veje, dežnik težko držimo."), ("7", "50–61", "Majejo se cela drevesa, hoja proti vetru je težka."),
            ("8", "62–74", "Lomi vejice z dreves."), ("9", "75–88", "Manjša škoda na stavbah, odnaša strešnike."),
            ("10", "89–102", "Ruva drevesa, večja škoda na stavbah."), ("11", "103–117", "Obsežna škoda."), ("12", "nad 117", "Opustošenje (orkan).")]
    table = "\n".join(f'      <tr><td>{a}</td><td style="white-space:nowrap;padding-right:.6rem">{b}</td><td>{c}</td></tr>' for a, b, c in rows)
    out.append(dict(
        slug="beaufortova-lestvica", h1="Beaufortova lestvica",
        title="Beaufortova lestvica: stopnje vetra v km/h",
        desc=("Beaufortova lestvica ima stopnje od 0 do 12. Tabela hitrosti vetra v km/h in kaj pri vsaki stopnji vidimo v "
              "naravi, od mirnega dima do izruvanih dreves."),
        answer=("Beaufortova lestvica razvršča veter v stopnje od 0 (brezvetrje) do 12 (orkan) po učinkih, ki jih vidimo. "
                "Stopnja 6 pomeni 39–49 km/h, stopnja 8 pa 62–74 km/h."),
        body_html=f'''
  <h2>Stopnje, hitrost in učinki</h2>
  <div style="overflow-x:auto">
  <table class="day-table" style="width:100%;text-align:left">
    <thead><tr><th scope="col" style="text-align:left">Stopnja</th><th scope="col" style="text-align:left">km/h</th><th scope="col" style="text-align:left">Kaj vidimo na kopnem</th></tr></thead>
    <tbody>
{table}
    </tbody>
  </table>
  </div>
  <h2>Kako oceniti veter brez merilnika</h2>
  <p>Poglejte drevesa. Če se premikajo le listi in vejice, je veter 3. stopnje. Ko se zibljejo velike veje in dežnik težko
  držite, je 6. stopnje. Če se majejo cela drevesa, je vsaj 7. stopnje in v gozd ali pod drevesa ne hodite.</p>
  <h2>Povprečni veter ali sunek</h2>
  <p>Stopnje veljajo za povprečno hitrost, ne za posamezen <a href="/slovar/sunek-vetra/">sunek</a>. Sunki so močnejši od
  povprečja, zato lahko škoda nastane že pri nižji stopnji.</p>
  <h2>Od kod ime</h2>
  <p>Lestvico je leta 1805 zasnoval Francis Beaufort, častnik britanske mornarice. Prvotno je opisovala, kako veter
  vpliva na jadrnico, hitrosti so ji dodali pozneje.</p>
  <h2>Kaj kaže postaja</h2>
  {fact}''',
        faq=[
            ("Koliko stopenj ima Beaufortova lestvica?", "Trinajst, od 0 do 12. Stopnja 0 je brezvetrje, stopnja 12 orkan s hitrostjo vsaj 118 km/h."),
            ("Koliko km/h je veter 6. stopnje?", "Od 39 do 49 km/h. Premikajo se velike veje, dežnik težko držimo."),
            ("Pri kateri stopnji veter podira drevesa?", "Po opisu lestvice pri 10. stopnji, od 89 km/h. Oslabljena drevesa in posamezne veje lahko padejo že prej."),
        ],
        links=[("/slovar/sunek-vetra/", "Sunek vetra"), ("/slovar/vetrna-roza/", "Vetrna roža"), ("/slovar/burja/", "Burja")],
    ))

    fact = ""
    if g:
        fact = (f'<p>Najmočnejši sunek, ki ga je postaja na Rečici ob Savinji izmerila, je {num(g["max"][0], 1)} km/h '
                f'({fmt_date(g["max"][1])}). Sunek vsaj 62 km/h je bil izmerjen le v {g["g8"]} od {g["n"]} dni. Meritev velja za mesto postaje, '
                f'na odprtem ali na grebenu je lahko veter precej močnejši.</p>')
    out.append(dict(
        slug="sunek-vetra", h1="Sunek vetra",
        title="Sunek vetra: kaj je in kdaj je nevaren",
        desc=("Sunek vetra je kratka okrepitev vetra, ki traja nekaj sekund. Kako se razlikuje od povprečne hitrosti, kako ga "
              "merimo in zakaj povzroči največ škode."),
        answer=("Sunek vetra je kratkotrajna okrepitev vetra nad povprečno hitrost. Svetovna meteorološka organizacija priporoča, "
                "da se kot sunek poroča največja hitrost v približno 3 sekundah."),
        body_html=f'''
  <h2>Sunek in povprečna hitrost</h2>
  <p>V vremenskih poročilih je hitrost vetra običajno povprečje 10 minut, sunek pa največja kratkotrajna vrednost v tem
  času. Napoved »veter 30 km/h, sunki do 60 km/h« torej pomeni, da večino časa piha precej šibkeje kot v sunkih.</p>
  <h2>Kako nastane</h2>
  <ul>
    <li><strong>Ovire</strong>: hribi, drevesa in stavbe zrak vrtinčijo, zato veter niha.</li>
    <li><strong>Mešanje zraka</strong>: hitrejši zrak iz višine občasno seže do tal.</li>
    <li><strong>Nevihta</strong>: ohlajen zrak se iz oblaka spusti in se pri tleh razlije na vse strani. Tak sunek pride
      nenadoma, tudi če je bilo prej mirno.</li>
    <li><strong><a href="/slovar/burja/">Burja</a></strong>: zrak se spušča čez gorsko pregrado v močnih sunkih.</li>
  </ul>
  <h2>Kdaj je nevaren</h2>
  <p>Obremenitev, ki jo povzroči veter, raste s kvadratom hitrosti. Sunek 100 km/h zato pritiska štirikrat močneje kot 50 km/h. Pred nevihto
  pospravite senčnike in lahke predmete ter se umaknite izpod dreves. Uradna opozorila izdaja ARSO.</p>
  <h2>Kako ga merimo</h2>
  <p>Uradne postaje veter merijo 10 m nad odprtim terenom. Domače postaje so pogosto nižje in bližje oviram, zato praviloma
  pokažejo manj.</p>
  <p>Najmočnejši sunek v Sloveniji je po podatkih ARSO 61,42 m/s oziroma 221 km/h (Kredarica, 10. januarja 2015).</p>
  <h2>Kaj kaže postaja</h2>
  {fact}''',
        faq=[
            ("Kakšna je razlika med vetrom in sunkom vetra?",
             "Hitrost vetra je običajno povprečje 10 minut, sunek pa največja hitrost v nekaj sekundah znotraj tega časa."),
            ("Koliko časa traja sunek vetra?", "Nekaj sekund. Pri meritvah se praviloma upošteva največje povprečje približno 3 sekund."),
            ("Kolikšen je bil najmočnejši sunek vetra v Sloveniji?", "Po podatkih ARSO 61,42 m/s oziroma 221 km/h, izmerjen na Kredarici 10. januarja 2015."),
        ],
        links=[("/slovar/beaufortova-lestvica/", "Beaufortova lestvica"), ("/nevihte/", "Nevihte: karta in strele"),
               ("/slovar/burja/", "Burja")],
    ))

    out.append(dict(
        slug="burja", h1="Burja",
        title="Burja: kaj je, kako nastane in kje piha",
        desc=("Burja je hladen, sunkovit severovzhodni veter na Primorskem. Kako nastane, zakaj piha v sunkih, kje je "
              "najmočnejša in ali piha tudi v Savinjski dolini."),
        answer=("Burja je hladen, suh in sunkovit severovzhodni veter, ki se z Dinarskega gorstva spušča proti Jadranu. Pri nas je "
                "najbolj znana v Vipavski dolini, na Krasu in ob obali."),
        body_html='''
  <h2>Kako nastane</h2>
  <ol style="padding-left:1.3rem">
    <li>Nad srednjo ali vzhodno Evropo se zadržuje hladen zrak z visokim tlakom, nad Jadranom pa je tlak nižji.</li>
    <li>Razlika v tlaku hladen zrak potisne proti morju, na poti pa mu stoji gorska pregrada.</li>
    <li>Ko se nabere dovolj visoko, se prelije čez grebene in sedla ter se po pobočju pospeši navzdol.</li>
  </ol>
  <p>Zrak se med spuščanjem sicer nekoliko segreje, vendar je bil na začetku tako hladen, da se ob burji na Primorskem kljub temu ohladi.</p>
  <h2>Zakaj piha v sunkih</h2>
  <p>Za pregrado se zrak močno vrtinči. Kratki, siloviti <a href="/slovar/sunek-vetra/">sunki</a> se zato izmenjujejo s
  skoraj mirnimi obdobji. Prav nenadnost je nevarna za visoka vozila, zato ob močni burji zaprejo dele cest.</p>
  <h2>Kje in kako močno piha</h2>
  <p>Med dolgotrajno burjo od konca januarja do 12. februarja 2012 je ARSO v Dolenjah pri Ajdovščini izmeril sunek 129 km/h, na
  Otlici 127 km/h in v Škocjanu 125 km/h. Na mestih brez merilnika je lahko še močnejša.</p>
  <h2>Ali burja piha v Savinjski dolini</h2>
  <p>Ne. Severovzhodni veter lahko piha tudi tu, vendar ni burja: manjka spust čez gorsko pregrado proti toplejšemu morju.
  Kako močni so sunki na Rečici ob Savinji, piše na strani <a href="/slovar/sunek-vetra/">Sunek vetra</a>.</p>''',
        faq=[
            ("Kako nastane burja?",
             "Hladen zrak s celine se nabere za Dinarskim gorstvom, prelije čez grebene in se pospešeno spusti proti Jadranu, kjer je tlak nižji."),
            ("Kakšna je razlika med burjo in jugom?",
             "Burja je hladen in suh severovzhodni veter, ki piha v sunkih. Jugo je toplejši in vlažen jugovzhodni veter, ki piha enakomerneje in pogosto prinese dež."),
            ("Kdaj burja piha najpogosteje?", "V hladni polovici leta, ko je razlika med hladno celino in toplejšim morjem največja. Piha lahko tudi poleti, običajno krajši čas."),
        ],
        links=[("/slovar/sunek-vetra/", "Sunek vetra"), ("/slovar/fen/", "Fen"), ("/slovar/beaufortova-lestvica/", "Beaufortova lestvica")],
    ))

    out.append(dict(
        slug="zled", h1="Žled",
        title="Žled: kaj je, kako nastane in zakaj lomi drevesa",
        desc=("Žled je led, ki nastane, ko dež zmrzne ob stiku s podhlajeno površino. Kako nastane, v čem se razlikuje "
              "od poledice in kje v Sloveniji je najpogostejši."),
        answer=("Žled je ledena obloga na drevesih, žicah in tleh. Nastane, ko dež pade na površine, hladnejše od 0 °C, in ob "
                "dotiku zmrzne."),
        body_html='''
  <h2>Kako nastane</h2>
  <ol style="padding-left:1.3rem">
    <li>Pri tleh je plitva plast mrzlega zraka, pogosto ujeta v kotlini ali dolini.</li>
    <li>Nad njo priteče toplejši in vlažen zrak.</li>
    <li>Sneg se v topli plasti stali v dež, ta pa v mrzli plasti pri tleh ne zmrzne sproti, ampak šele ob dotiku.</li>
  </ol>
  <p>Če je mrzla plast debelejša, kapljice zmrznejo že v zraku in padajo kot ledena zrna. Če tople plasti ni, sneži.</p>
  <h2>Žled, poledica, ivje in slana</h2>
  <ul>
    <li><strong>Žled</strong>: gladek, prozoren led iz dežja, ki zmrzne ob dotiku.</li>
    <li><strong><a href="/zima/poledica/">Poledica</a></strong>: širši izraz za led na cesti, tudi iz staljenega snega ali vlage.</li>
    <li><strong>Ivje</strong>: bela obloga iz drobnih kapljic megle, ki zmrznejo na vejah.</li>
    <li><strong>Slana</strong>: ledeni kristalčki, ki v jasni noči nastanejo neposredno iz vodne pare.</li>
  </ul>
  <h2>Kje in kdaj je najpogostejši</h2>
  <p>Po oceni Uprave RS za zaščito in reševanje se žled običajno pojavlja od novembra do februarja, najpogosteje na
  jugozahodu Slovenije: na pobočjih visokega Krasa, v Brkinih in v Pivški kotlini. Najizrazitejši je približno med 600 in
  900 m nadmorske višine.</p>
  <h2>Žledolom februarja 2014</h2>
  <p>Žled je prizadel okoli 600.000 ha gozdov, več kot polovico vseh v Sloveniji. Podrtih ali poškodovanih je bilo približno
  9,3 milijona m³ dreves. Led je veje obtežil toliko, da so se lomile, popustili so tudi daljnovodi.</p>
  <h2>Ali bo žled v naslednjih dneh</h2>
  <p>Postaja na Rečici ob Savinji žleda ne meri. Ali model za dolino kaže pogoje zanj, preverite na strani
  <a href="/zima/zled/">Žled v dolini</a>. Uradna opozorila izdaja ARSO.</p>''',
        faq=[
            ("Pri kateri temperaturi nastane žled?", "Ko je temperatura pri tleh ali na površini pod 0 °C, v višini pa je plast zraka nad 0 °C, iz katere dežuje."),
            ("Kakšna je razlika med žledom in poledico?", "Žled nastane iz dežja, ki ob dotiku zmrzne. Poledica je širši izraz za led na tleh, ne glede na to, kako je nastal."),
            ("Kaj je žledolom?", "Lomljenje vej in dreves pod težo ledu. Najhujši v zadnjih desetletjih je Slovenijo prizadel februarja 2014."),
        ],
        links=[("/zima/zled/", "Ali bo žled: modelska ocena za dolino"), ("/zima/poledica/", "Poledica"), ("/slovar/sneg/", "Sneg")],
    ))
    out.append(dict(
        slug="vertikalna-sondaza", h1="Vertikalna sondaža",
        title="Vertikalna sondaža: kaj je in kako jo beremo",
        desc=("Vertikalna sondaža je meritev temperature, vlage in vetra po višini z balonom. Zadnja sondaža za Ljubljano "
              "in kako na njej prepoznamo inverzijo in nevihte."),
        answer=("Vertikalna sondaža (radiosondaža) je meritev temperature, vlage in vetra od tal do višine 25 km in več. "
                "Opravi jo radiosonda, majhen merilnik, ki ga dvigne vremenski balon."),
        body_html=f'''
  <h2>Zadnja vertikalna sondaža za Ljubljano</h2>
  <p><a href="{SOUNDING_IMG}" target="_blank" rel="noopener"><img src="{SOUNDING_IMG}" alt="Diagram zadnje vertikalne sondaže ozračja nad Ljubljano (ARSO)" loading="lazy"
    style="max-width:100%;height:auto;border-radius:8px;background:#fff"></a></p>
  <p class="muted-note">Vir: ARSO, radiosondaža Ljubljana. Čas meritve je izpisan na sliki. Klik odpre večjo sliko.</p>
  <h2>Kako poteka meritev</h2>
  <p>Balon, napolnjen s helijem ali vodikom, se dviga in ob tem širi, dokler ne poči. Radiosonda med letom po radijski zvezi
  sproti pošilja podatke, nato se spusti s padalom. Hitrost in smer vetra se izračunata iz njenega premikanja. V Sloveniji
  sondažo opravlja ARSO v Ljubljani, od novembra 2025 s samodejno postajo.</p>
  <h2>Kako beremo diagram</h2>
  <p>Diagrami se med viri nekoliko razlikujejo, običajno pa velja:</p>
  <ul>
    <li><strong>Navpična os</strong> je zračni tlak v hPa. Višje na sliki pomeni višje v ozračju: 850 hPa je približno 1500 m,
    700 hPa približno 3000 m in 500 hPa približno 5500 m.</li>
    <li><strong>Desna od obeh glavnih krivulj</strong> je temperatura zraka, <strong>leva</strong> pa <a href="/slovar/rosisce/">rosišče</a>.</li>
    <li><strong>Krivulji blizu skupaj</strong> pomenita vlažen zrak in verjetno oblake, daleč narazen pa suh zrak.</li>
    <li><strong>Črte enake temperature so pogosto nagnjene</strong>. Takrat stopinje beremo ob poševnih črtah, ne navpično navzdol.</li>
    <li><strong>Zastavice ob robu</strong> kažejo smer in hitrost vetra na posamezni višini.</li>
  </ul>
  <h2>Kaj na sondaži prepoznamo</h2>
  <ul>
    <li><strong><a href="/slovar/temperaturna-inverzija/">Temperaturna inverzija</a></strong>: temperatura z višino narašča. Pod
    njo se pozimi v kotlinah zadržujeta megla in onesnažen zrak.</li>
    <li><strong>Pogoji za nevihte</strong>: spodaj je topel in vlažen zrak, temperatura pa z višino hitro pada. Energijo, ki je na
    voljo za dviganje, opisuje <a href="/blog/kako-brati-nevihtno-napoved-cape-striz-vetra.html">CAPE</a>.</li>
    <li><strong>Striženje vetra</strong>: veter z višino spreminja smer ali hitrost. Bolj pregledno ga pokaže
    <a href="/slovar/hodograf/">hodograf</a>.</li>
    <li><strong><a href="/slovar/zled/">Žled</a></strong>: pri tleh je pod 0 °C, nad tem pa plast zraka nad 0 °C.</li>
    <li><strong>Višina ledišča</strong>: kjer temperatura pade na 0 °C. <a href="/zima/meja-snezenja/">Meja sneženja</a> je običajno
    nekaj sto metrov nižje.</li>
  </ul>
  <h2>Meritev ali napoved</h2>
  <p>Sondaža pokaže ozračje ob spustu balona in nad krajem, kjer se dviga. Podobne diagrame za prihodnje ure izračunajo tudi
  vremenski modeli, vendar so to napovedi in ne meritve. Sondaža za Ljubljano ne velja povsem za Zgornjo Savinjsko dolino, kjer je
  zrak pri tleh lahko precej hladnejši. Postaja na Rečici ob Savinji meri samo pri tleh.</p>''',
        faq=[
            ("Kaj je radiosonda?", "Majhen merilnik pod vremenskim balonom. Med dviganjem meri temperaturo in vlago, iz njenega premikanja pa se izračuna veter."),
            ("Kako visoko seže vertikalna sondaža?", "Po podatkih ARSO do približno 25 km. Po podatkih ameriške NOAA se baloni lahko dvignejo tudi nad 35 km."),
            ("Kje v Sloveniji merijo vertikalno sondažo?", "V Ljubljani jo opravlja ARSO. Zadnji diagram je na vrhu te strani."),
            ("Zakaj je sondaža pomembna za napoved?", "Pokaže dejansko stanje ozračja po višini, ki ga postaje pri tleh ne vidijo. Podatke uporabljajo vremenski modeli in napovedovalci, na primer pri oceni neviht, inverzije in žleda."),
        ],
        links=[("/slovar/temperaturna-inverzija/", "Temperaturna inverzija"), ("/slovar/hodograf/", "Hodograf"), ("/zima/zled/", "Žled v dolini")],
    ))
    return out
