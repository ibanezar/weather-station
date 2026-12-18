"""BRANJE 2: nove vrste vprašanj (rime, zlogi, končna črka, stavki, dolžina besede, kaj ne sodi) in podkategorije (`pod`) za BRANJE.
Zagon po `gen-branje.py` in `tag-levels.py`:  python3 scripts/gen-branje2.py
Ponovni zagon je varen: najprej odstrani vsa vprašanja z id `x###`, vsem starim `r###` pa znova zapiše `pod`.
Nova vprašanja imajo stopnjo (`lvl`) zapisano sama (tag-levels.py jih ne prepiše).
Vse besede so zapisane z velikimi tiskanimi črkami; razdelitev na zloge in rime je preverjena ročno (glej opombe)."""
import json, os, random
rnd = random.Random(1218)
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data', 'vprasanja.json')
d = [q for q in json.load(open(P, encoding='utf-8')) if not q['id'].startswith('x')]

# ---- pod za stara vprašanja ----
def pod_of(q):
    t = q['q']
    if t.startswith(('S KATERO ČRKO SE ZAČNE', 'KATERA ČRKA MANJKA', 'KATERA ČRKA PRIDE')): return 'b-crke'
    return 'b-besede'
for q in d:
    if q['kat'] == 'branje' and q['id'].startswith('r'): q['pod'] = pod_of(q)

out = []
def add(pod, lvl, q, a, qp, ap):
    assert len(a) == 3 and len(set(a)) == 3 and len(ap) == 3, (q, a)
    assert q == q.upper() and all(x == x.upper() for x in a), (q, a)
    out.append(dict(id=f'x{len(out)+1:03d}', kat='branje', pod=pod, q=q, a=a, qp=qp, ap=ap, lvl=lvl))
def tile(w): return 'l:' + w[0]

ABC = list('ABCČDEFGHIJKLMNOPRSŠTUVZŽ')
# (beseda, koda sličice, število zlogov)
W = [('PES','pes',1),('MIŠ','mis',1),('LEV','lev',1),('SLON','slon',1),('RAK','rak',1),('JEŽ','jez',1),('POLŽ','polz',1),('KONJ','konj',1),
 ('ZOB','t:zob',1),('NOS','t:nos',1),('SNEG','t:sneg',1),('LIST','t:list',1),('VLAK','t:vlak',1),('STOL','t:stol',1),('CVET','t:cvet',1),
 ('RIBA','riba',2),('KRAVA','krava',2),('OVCA','ovca',2),('RACA','raca',2),('SOVA','sova',2),('ŽABA','zaba',2),('KAČA','kaca',2),('KOZA','koza',2),
 ('PANDA','panda',2),('MAČKA','macka',2),('ZAJEC','zajec',2),('PAJEK','pajek',2),('ŽELVA','zelva',2),('KOKOŠ','kokos',2),('MUHA','muha',2),
 ('MEDVED','medved',2),('PINGVIN','pingvin',2),('DELFIN','delfin',2),('METULJ','metulj',2),
 ('ŽOGA','t:zoga',2),('HIŠA','t:hisica',2),('LUNA','t:luna',2),('KAPA','t:kapa',2),('VODA','t:voda',2),('ROKA','t:roka',2),('SONCE','t:sonce',2),
 ('DREVO','t:drevo',2),('AVTO','t:avto',2),('KOLO','t:kolo',2),('LADJA','t:ladja',2),('MLEKO','t:mleko',2),('JAJCA','t:jajca',2),('UHO','t:uho',2),
 ('OČI','t:oci',2),('ZVEZDA','t:zvezda',2),('OBLAK','t:oblak',2),('ČEVELJ','t:cevelj',2),
 ('LISICA','lisica',3),('ČEBELA','cebela',3),('OPICA','opica',3),('BANANA','t:banana',3),('LETALO','t:letalo',3),('KROKODIL','krokodil',3),
 ('ŽIRAFA','ziraf',3),('KENGURU','kenguru',3),
 ('HOBOTNICA','hobotnica',4),('VEVERICA','veverica',4)]
ART = {w: a for w, a, _ in W}
NOGA = ('NOGA', 't:noga')

# ---- ČRKE: s katero črko se konča (brez dvočrkovnih LJ, NJ na koncu) ----
for w, art, _ in W:
    if w.endswith(('LJ', 'NJ')): continue
    wrong = rnd.sample([c for c in ABC if c != w[-1]], 2)
    a = [w[-1]] + wrong
    add('b-crke', 2, f'S KATERO ČRKO SE KONČA {w}?', a, art, ['l:' + c for c in a])

# ---- RIME ----
# (beseda, sličica, beseda, ki se rima)   Vse rime so natančne (enak konec od zadnjega naglašenega samoglasnika).
RIM = [('ŽOGA','t:zoga','NOGA'),('KOZA','koza','ROZA'),('PES','pes','LES'),('SNEG','t:sneg','BREG'),('MLEKO','t:mleko','DALEKO'),
 ('UHO','t:uho','SUHO'),('OČI','t:oci','NOČI'),('ZAJEC','zajec','KONEC'),('VLAK','t:vlak','RAK'),('CVET','t:cvet','SVET'),
 ('MUHA','muha','JUHA'),('SOVA','sova','NOVA'),('NOS','t:nos','KOS'),('LEV','lev','KREV'),('ZOB','t:zob','GROB'),
 ('SONCE','t:sonce','ZVONCE'),('KAPA','t:kapa','LAPA'),('ŽABA','zaba','BABA')]
rhymes = {x for a, _, b in RIM for x in (a, b)}
for w, art, r in RIM:
    pool = [x for x, _, _ in W if x not in rhymes and x[-2:] != w[-2:] and x != w and x != r]
    rnd.shuffle(pool)
    easy = [x for x in pool if x[0] != r[0]][:2]
    a = [r] + easy
    add('b-rime', 2, f'KATERA BESEDA SE RIMA Z {w}?', a, art, [tile(x) for x in a])
    # težja: prva črka napačnih je enaka (bere se cela beseda)
    same = [x for x in pool if x[0] == r[0]]
    if len(same) >= 2:
        a = [r] + same[:2]
        add('b-rime', 3, f'KATERA BESEDA SE RIMA Z {w}?', a, art, [tile(x) for x in a])
# rime v obratni smeri, kjer imata obe besedi sličico
for w, art, r, rart in (('NOGA','t:noga','ŽOGA','t:zoga'),('ROZA','t:roza','KOZA','koza'),('RAK','rak','VLAK','t:vlak')):
    pool = [x for x, _, _ in W if x not in rhymes and x != r][:]
    rnd.shuffle(pool)
    a = [r] + [x for x in pool if x[0] != r[0]][:2]
    add('b-rime', 2, f'KATERA BESEDA SE RIMA Z {w}?', a, art, [tile(x) for x in a])
# katera se ne rima (dve se rimata, ena ne)
for w, art, r in RIM[:12]:
    other = rnd.choice([x for x, _, _ in W if x not in rhymes and x[-2:] != w[-2:]])
    a = [other, w, r]
    add('b-rime', 3, 'KATERA BESEDA SE NE RIMA Z OSTALIMA?', a, 't:glasba', [tile(x) for x in a])

# ---- ZLOGI ----
for w, art, k in W:
    wrong = rnd.sample([n for n in (1, 2, 3, 4) if n != k], 2)
    a = [str(k)] + [str(n) for n in wrong]
    lvl = 1 if k == 1 else (2 if k == 2 else 3)
    add('b-zlogi', lvl, f'KOLIKO ZLOGOV IMA BESEDA {w}?', a, art, [f'n:{n}' for n in [k] + wrong])

# ---- STAVKI: preberi in poišči sličico ----
# (stavek, žival, število besed, varni napačni odgovori)
ST = [('PES LAJA.','PES','pes',['macka','krava','riba','sova']),
 ('MAČKA MIJAVKA.','MAČKA','macka',['pes','krava','riba','slon']),
 ('KRAVA MUKA.','KRAVA','krava',['pes','macka','riba','zajec']),
 ('OVCA BLEJA.','OVCA','ovca',['pes','macka','riba','slon']),
 ('KONJ REZGETA.','KONJ','konj',['pes','macka','riba','lev']),
 ('ŽABA REGLJA.','ŽABA','zaba',['pes','macka','konj','slon']),
 ('SOVA HUKA.','SOVA','sova',['pes','macka','krava','riba']),
 ('ČEBELA BRNI.','ČEBELA','cebela',['pes','macka','krava','riba']),
 ('RIBA PLAVA.','RIBA','riba',['pes','macka','krava','zajec']),
 ('ZAJEC SKAČE.','ZAJEC','zajec',['pes','krava','riba','sova']),
 ('JEŽ IMA BODICE.','JEŽ','jez',['pes','macka','krava','riba']),
 ('KAČA SIKA.','KAČA','kaca',['pes','macka','krava','sova']),
 ('SLON JE VELIK.','SLON','slon',['mis','muha','zaba','pajek']),
 ('MIŠ JE MAJHEN.','MIŠ','mis',['slon','krava','konj','lev']),
 ('POLŽ JE POČASEN.','POLŽ','polz',['zajec','pes','macka','lev']),
 ('LEV RJOVE.','LEV','lev',['pes','macka','krava','riba']),
 ('RACA KVAKA.','RACA','raca',['pes','macka','krava','lev']),
 ('KOKOŠ KOKODAKA.','KOKOŠ','kokos',['pes','macka','krava','lev']),
 ('PETELIN KIKIRIKA.','PETELIN','petelin',['pes','macka','krava','lev']),
 ('VEVERICA PLEZA.','VEVERICA','veverica',['pes','krava','riba','slon'])]
NAME = {'pes':'PES','macka':'MAČKA','krava':'KRAVA','riba':'RIBA','sova':'SOVA','slon':'SLON','zajec':'ZAJEC','konj':'KONJ','ovca':'OVCA',
 'lev':'LEV','zaba':'ŽABA','mis':'MIŠ','muha':'MUHA','pajek':'PAJEK'}
for s, nm, art, bad in ST:
    wrong = rnd.sample(bad, 2)
    a = [nm] + [NAME[x] for x in wrong]
    lvl = 1 if len(s.split()) <= 2 else 2 if len(s.split()) == 3 else 3
    add('b-stavki', lvl, s, a, 'b:BERI!', [art] + wrong)
# koliko besed ima stavek
SB = ['PES LAJA.','SONCE SIJE.','RIBA PLAVA.','DEŽ PADA.','MAČKA PIJE MLEKO.','IZAK IMA ŽOGO.','EMA JE DOMA.','JEŽ IMA BODICE.','SNEG JE BEL.',
 'FILIP VOZI AVTO.','MOJCA BERE KNJIGO.','KRAVA DAJE MLEKO.','MAMA IN OČE SPITA.','ZAJEC JE ZELO HITER.','LUNA JE NA NEBU.','RACA PLAVA PO VODI.']
for s in SB:
    n = len(s.rstrip('.').split())
    wrong = rnd.sample([k for k in (2, 3, 4, 5) if k != n], 2)
    add('b-stavki', 2 if n <= 3 else 3, f'KOLIKO BESED IMA STAVEK: {s}', [str(n)] + [str(k) for k in wrong], 'b:BERI!', [f'n:{k}' for k in [n] + wrong])

# ---- KAJ NE SODI ----
G = {'ŽIVALI': [('PES','pes'),('MAČKA','macka'),('KRAVA','krava'),('KONJ','konj'),('ZAJEC','zajec'),('LEV','lev'),('SLON','slon'),('SOVA','sova')],
 'PREVOZI': [('AVTO','t:avto'),('VLAK','t:vlak'),('LADJA','t:ladja'),('LETALO','t:letalo'),('KOLO','t:kolo')],
 'TELO': [('NOS','t:nos'),('UHO','t:uho'),('OČI','t:oci'),('ROKA','t:roka'),('ZOB','t:zob')],
 'NEBO': [('SONCE','t:sonce'),('LUNA','t:luna'),('ZVEZDA','t:zvezda'),('OBLAK','t:oblak'),('SNEG','t:sneg')]}
keys = list(G)
for k in keys:
    for o in keys:
        if o == k: continue
        for i in range(3):
            pair = rnd.sample(G[k], 2); odd = rnd.choice(G[o])
            a = [odd[0], pair[0][0], pair[1][0]]
            ap = [odd[1], pair[0][1], pair[1][1]]
            # dva enaka začetna črka bi izdala sličico; sprejmemo, če so besede različne
            add('b-nesodi', 1 if o == 'ŽIVALI' or k == 'ŽIVALI' else 2, 'KATERA BESEDA NE SODI K OSTALIM?', a, 'b:KAJ NE?', ap)

# ---- BESEDE: dolžina ----
LONGW = [w for w, _, _ in W]
def ln(w): return len(w)
for kind, q, art in (('long', 'KATERA BESEDA JE NAJDALJŠA?', 't:dolgo'), ('short', 'KATERA BESEDA JE NAJKRAJŠA?', 't:majhno')):
    seen = set()
    tries = 0
    while len([1 for o in out if o['q'] == q]) < 14 and tries < 4000:
        tries += 1
        t = rnd.sample(LONGW, 3)
        L = sorted(ln(x) for x in t)
        if kind == 'long' and not (L[2] - L[1] >= 2): continue
        if kind == 'short' and not (L[1] - L[0] >= 2): continue
        if len(set(L)) < 3 and kind == 'long' and L[1] == L[2]: continue
        key = tuple(sorted(t))
        if key in seen: continue
        seen.add(key)
        right = max(t, key=ln) if kind == 'long' else min(t, key=ln)
        a = [right] + [x for x in t if x != right]
        add('b-besede', 2, q, a, art, [tile(x) for x in a])

d += out
json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
import collections
print(len(out), 'novih;', len(d), 'skupaj')
print(collections.Counter(q['pod'] for q in d if q['kat'] == 'branje'))
print(collections.Counter((q['pod'], q['lvl']) for q in d if q['kat'] == 'branje' and q['id'].startswith('x')))
