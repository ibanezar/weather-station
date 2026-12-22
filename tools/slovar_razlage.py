#!/usr/bin/env python3
"""Daljše razlage za slovarske strani /slovar/<pojem>/, ki jih v generate_pojmi_pages.py ni.

Zakaj: Search Console (18. 6.–19. 12. 2026): ciklon (2.213 prikazov), kondenzacija (837), konvekcija (498),
anticiklon (403) in megla (385) imajo skupaj 19 klikov; strani so imele 70–150 besed. Razdelki sledijo
poizvedbam (»kaj je ciklon«, »središče ciklona«, »kaj je kondenzacija«, »konvekcijske padavine«).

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


def terms(days, num, fmt_date, months):
    """[{slug, title, h1, desc, answer, body_html, faq, links}] za slovar_extras()."""
    def pct(x):
        return f"{num(x * 100, 0)} %"

    p, hu, fo, he = fact_pressure(days), fact_humid(days), fact_calm_humid(days), fact_heavy(days)
    out = []

    fact = ""
    if p:
        fact = (f'<p>Ob dnevih s povprečnim tlakom pod {LOW_HPA} hPa ({p["n_low"]} dni) je v Rečici ob Savinji vsaj '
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
               ("/padavine/", "Padavine v Rečici ob Savinji")],
    ))

    fact = ""
    if p:
        fact = (f'<p>Ob dnevih s povprečnim tlakom nad {HIGH_HPA} hPa ({p["n_high"]} dni) je v Rečici ob Savinji vsaj 1 mm '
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
                f'dnevna vlažnost v Rečici ob Savinji vsaj {HUMID_PCT} % v {pct(hu["a"])} dni ({hu["n_a"]} dni meritev), od '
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
    return out
