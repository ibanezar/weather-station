# FB/IG objave: Ursidi, noč 22. → 23. 12. 2026 (animacija)

Gradivo (vse nastane iz istega izračuna, `python3 tools/ursidi_animacija.py --video`):

| Datoteka | Format | Vsebina |
|---|---|---|
| `img/ursidi-1222/razlaga.mp4` | feed 1080×1350 (4:5), 44 s, brez zvoka | pogled proti severu, radiant, luna, primerjava 23.00 in 5.00, povzetek |
| `img/ursidi-1222/razlaga-zgodba.mp4` | zgodba 1080×1920 (9:16), 44 s, brez zvoka | isto |

Članka ni: objave vodijo na obstoječo stran `/nebo-nocoj/` (napoved oblačnosti za Rečico, opozorilo na telefon). Če želite članek z vdelano animacijo, jo vdela `ursidi_animacija.inline_html()` (kot pri `/blog/sonce-v-dolini-najkrajsi-dan-1221.html`).
Pisano po `docs/slog-pisanja.md` (razdelek 7): uvod s številko, kratki stavki, vprašanje na koncu, UTM povezava, vikanje.

**Objavite 22. 12. dopoldne ali popoldne** (vrh je zvečer). Pred objavo preverite napoved oblačnosti za večer na `/nebo-nocoj/`: če bo nebo pretežno oblačno, to dodajte v prvi odstavek. Objava ne gre samodejno.

---

## Objava 1: besedilo za FB (link objava ali video)

🌠 Nocoj imajo Ursidi vrh: po IMO ob 23.00 po našem času, do 10 utrinkov na uro ob idealnem nebu. Letos jih zasenči luna, ki je 98 % osvetljena in je nad ravnim obzorjem do 7.20.

Radiant je v Malem vozu, blizu zvezde Kochab, in se čez noč dvigne s 34° na 60°. Ob 23.00 je luna 70° visoko, ob 5.00 le še 19°. Ob 5.00 je zato po izračunu ugodneje: radiant je višje (54°), luna pa nizko.

Gledajte proti severu. Astronomska zora je ob 5.52.

Ali boste izkoristili jutro?

👉 https://meteorec.si/nebo-nocoj/?utm_source=facebook&utm_medium=social&utm_campaign=ursidi-1222

(Izračun in ponazoritev, ne meritev. Podatki o roju: IMO, koledar 2026; ura vrha je negotova (viri se razlikujejo za približno eno uro). Luna po skrajšani Meeusovi teoriji, osvetljenost je približna: IMO navaja 96 %. Utrinki v animaciji so naključni, število vidnih ni napoved.)

## Objava 2: podpis za video v zgodbi ali na IG

🌠 Ursidi, noč 22. → 23. 12.: vrh ob 23.00, do 10 utrinkov na uro. Luna 98 %.

Radiant 34° → 60°, luna ob 5.00 že nizko. Oblačnost za nocoj: meteorec.si/nebo-nocoj/

## Objava 3: povezava na članek (po objavi članka)

Članek »Ursidi 22. 12.: vrh ob 23.00, luna pa skoraj do zore« (`blog/ursidi-luna-radiant-1222.html`) ni v blog.json, dokler ga ne objaviš z `python3 tools/generate_ursidi_post.py --wire --force` (22. 12. zjutraj). Potem lahko namesto povezave na /nebo-nocoj/ objaviš link na članek (`utm_campaign=ursidi-1222`); besedilo objave 1 se prilega, samo povezavo zamenjaj. Lektura: `docs/lektura-ursidi.txt`.

## Opombe

- Moč roja in ura vrha sta po IMO: ZHR 10, vrh 22. 12. ob 22 h UT (= 23.00); drugi viri navajajo drugačno uro (EarthSky 20.59 UT), zato pišemo, da je ura vrha negotova.
- Osvetljenost lune 98 % je naš izračun; IMO v PDF koledarju piše 96 %, v spletnem koledarju za noč 21.–22. 89 %. Razlogov za razliko ne poznam; v objavi je navedeno, da je osvetljenost približna.
- »Idealna frekvenca« v animaciji je ZHR × sin(višina radianta): poenostavitev brez lune, svetlobe in mejne magnitude. Ni napoved števila utrinkov.
- Položaje zvezd (Severnica, Kochab, Mali voz, Veliki voz, Kasiopeja) sem vnesel po spominu (okoli 0,1°); primerjajte z zvezdno karto, če boste sliko uporabili za več kot ponazoritev.
- Notranjih meritev postaje animacija ne uporablja.
