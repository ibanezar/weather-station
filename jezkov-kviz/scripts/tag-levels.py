"""Označi vsa vprašanja s težavnostjo `lvl` (1 LAHKO, 2 SREDNJE, 3 TEŽKO) in doda nova vprašanja (id `v###`) za majhne kategorije.
Ponovni zagon je varen: stara `v###` vprašanja se najprej odstranijo, `lvl` se vedno izračuna znova.
Vprašanja BRANJE in ANGLEŠČINA dobijo stopnjo po vrsti vprašanja (obsegi id-jev iz generatorja)."""
import json, os, random, re
rnd = random.Random(1216)
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data', 'vprasanja.json')
d = [q for q in json.load(open(P, encoding='utf-8')) if not q['id'].startswith('v')]

def rng(prefix, a, b): return {f'{prefix}{i:03d}' for i in range(a, b + 1)}
LV = {}
def setl(l, ids):
    for i in ids: LV[i] = l

# ---- BRANJE ----
setl(1, rng('r', 55, 108)); setl(3, rng('r', 109, 149))       # slika -> beseda: lahko (različne začetnice), težko (iste)
setl(2, rng('r', 1, 54)); setl(1, rng('r', 150, 203))          # slika -> črka; črka -> beseda s sličicami
setl(2, rng('r', 204, 257)); setl(3, rng('r', 258, 277))       # manjkajoča črka; abeceda
setl(1, {'r278', 'r280', 'r282', 'r284'}); setl(2, {'r279', 'r281', 'r283', 'r285'})
setl(2, rng('r', 286, 304))
for q in d:
    if q['kat'] == 'branje' and re.search(r'MANJKA: _', q['q']): LV[q['id']] = 3
# ---- ANGLEŠČINA ----
setl(1, rng('e', 1, 41)); setl(2, rng('e', 42, 107)); setl(3, rng('e', 108, 135))
setl(1, rng('e', 136, 145)); setl(2, rng('e', 146, 165)); setl(3, rng('e', 166, 175))
setl(2, rng('e', 176, 182)); setl(3, rng('e', 183, 189)); setl(2, rng('e', 190, 193)); setl(3, rng('e', 194, 196))
# ---- ŽIVALI ----
setl(1, {'d01','d02','d03','d61','d62','d63','d64'}); setl(2, rng('d', 4, 12) | {'d15', 'd67'}); setl(3, {'d13', 'd14', 'd65', 'd66'})
setl(1, {'g16','g17','g18','g23','g24','g26','g70','g73','g75'}); setl(3, {'g29', 'g30', 'g31', 'g74'})
setl(1, {'d32','d33','d35','d39','d40','d44','d77','d78'}); setl(3, {'d36', 'd42', 'd45', 'd82'})
setl(1, {'m47','m50','m52','m56','m57','m84','m85','m88','m89'}); setl(3, {'m48', 'm53', 'm54', 'm55', 'm59'})
setl(2, {'z90','z92','z93','z95','z100','z101','z102','z104','z107','z108','z111'}); setl(3, {'z91','z94','z96','z97','z98','z99','z103','z105','z106','z109','z110','z112'})
# ---- ostale kategorije ----
setl(1, {'n61','n62','n63','n64','n65','n68','f9'}); setl(2, {'n66', 'n67', 'f8'})
setl(1, {'s69','s70','s71','s74','f1'}); setl(2, {'s72','s73','s75','s76','f2','f3'})
setl(1, {'b77','b78','b79','b80','b83'}); setl(2, {'b81', 'b82'}); setl(3, {'b84'})
setl(1, {'t85','t86','t87','t88','t89','t90','t92','f4','f5','f10','f11','f12','f13','f14','f15','f18'}); setl(2, {'t91','f16','f17'})
setl(1, {'p95','p96','p98','p100','f6','f7'}); setl(2, {'p93','p94','p97','p99'})
setl(1, {'j101','j105','j106','j113','j114','j117','j118','j121','j125','j126','j135'})
setl(3, {'j104','j108','j111','j116','j123','j128','j131','j133'})

# ---- nova vprašanja ----
new = []
def add(kat, lvl, q, a, qp, ap):
    assert len(a) == 3 and len(set(a)) == 3 and len(ap) == 3, (q, a)
    assert q == q.upper() and all(x == x.upper() for x in a), (q, a)
    new.append(dict(id=f'v{len(new)+1:03d}', kat=kat, q=q, a=a, qp=qp, ap=ap, lvl=lvl))
def wr(lo, n):
    """Dve različni napačni števili blizu n (od lo do 10)."""
    c = [x for x in (n - 2, n - 1, n + 1, n + 2, n + 3) if lo <= x <= 10 and x != n]
    return rnd.sample(c, 2)

# štetje pik
for k in (1, 2, 3, 4, 5, 6, 7, 8):
    w = wr(1, k)
    a = [str(k)] + [str(x) for x in w]
    add('stevila', 1 if k <= 5 else 2, 'KOLIKO JE PIK?', a, f'n:{k}', [f'n:{x}' for x in [k] + w])
# račun s pikami
SUMS = [(1,1,1),(1,2,1),(2,2,1),(3,1,1),(3,2,2),(4,1,2),(3,3,2),(5,2,2),(4,3,2),(6,2,3),(5,4,3),(6,4,3),(7,3,3),(5,5,3)]
for a_, b_, l in SUMS:
    r = a_ + b_; w = wr(1, r)
    add('stevila', l, f'KOLIKO JE {a_} + {b_}?', [str(r)] + [str(x) for x in w], f'e:{a_}+{b_}', [f'n:{x}' for x in [r] + w])
SUBS_ = [(3,1,1),(4,2,1),(5,1,1),(6,2,2),(7,3,2),(8,5,2),(9,4,3),(8,3,3),(10-1,6,3)]
for a_, b_, l in SUBS_:
    r = a_ - b_; w = wr(0, r)
    add('stevila', l, f'KOLIKO JE {a_} − {b_}?', [str(r)] + [str(x) for x in w], f'e:{a_}-{b_}', [f'n:{x}' for x in [r] + w])
# kaj pride za
for k, l in ((1,1),(2,1),(3,1),(4,1),(5,2),(7,2),(8,2),(9,3)):
    w = [x for x in (k - 1, k + 2, k + 3) if x >= 0 and x != k + 1][:2]
    add('stevila', l, f'KATERO ŠTEVILO PRIDE ZA {k}?', [str(k + 1)] + [str(x) for x in w], f'e:{k}>', [f'n:{x}' for x in [k + 1] + w])
# največje / najmanjše
for trip, big, l in (((2,5,3),1,1),((4,9,6),1,1),((7,10,8),1,2),((4,2,5),0,1),((8,6,9),0,2),((7,5,10),0,2)):
    r = max(trip) if big else min(trip); o = [x for x in trip if x != r]
    add('stevila', l, 'KATERO ŠTEVILO JE NAJVEČJE?' if big else 'KATERO ŠTEVILO JE NAJMANJŠE?', [str(r)] + [str(x) for x in o], 't:vecji' if big else 't:majhno', [f'n:{x}' for x in [r] + o])
# živali in telo s števili
for q_, ans, o, art, l in (('KOLIKO OČI IMAŠ?',2,(1,3),'t:oci',1), ('KOLIKO UŠES IMAŠ?',2,(1,3),'t:uho',1), ('KOLIKO NOG IMA KRAVA?',4,(2,6),'krava',1),
    ('KOLIKO NOG IMA PTICA?',2,(4,6),'golob',2), ('KOLIKO NOG IMA MUHA?',6,(4,8),'muha',3), ('KOLIKO PRSTOV IMATA DVE ROKI?',10,(5,8),'t:roka',2), ('KOLIKO DNI IMA TEDEN?',7,(5,6),'t:dan',3), ('KOLIKO KOTOV IMA KVADRAT?',4,(3,5),'t:kvadrat',2)):
    add('stevila', l, q_, [str(ans)] + [str(x) for x in o], art, [f'n:{x}' for x in (ans,) + o])

# barve
COL = {'RDEČA':'#E0463F','MODRA':'#3E8EDB','ZELENA':'#3FAE5A','RUMENA':'#FFD166','ČRNA':'#2F3338','BELA':'#FFFFFF','ORANŽNA':'#F29E4C','ROŽNATA':'#F28AAE','VIJOLIČNA':'#9B7EDE','RJAVA':'#8A5A32','SIVA':'#9AA5AD'}
BASIC = ['RDEČA','MODRA','ZELENA','RUMENA','ČRNA','BELA']
for name, hexa in COL.items():
    o = rnd.sample([c for c in COL if c != name], 2)
    add('barve', 1 if name in BASIC else 2, 'KATERA BARVA JE TO?', [name] + o, f'sw:{hexa}', [f'l:{x[0]}' for x in [name] + o])
for name in ('RDEČA','MODRA','ZELENA','RUMENA','ČRNA','BELA','ORANŽNA','ROŽNATA','RJAVA','SIVA'):
    o = rnd.sample([c for c in COL if c != name], 2)
    add('barve', 2 if name in BASIC else 3, 'KATERA BARVA JE TO?', [name] + o, f'b:{name}', [f'sw:{COL[x]}' for x in [name] + o])
for q_, r, o, l in (('KAJ DOBIMO, ČE ZMEŠAMO RDEČO IN RUMENO?','ORANŽNA',('ZELENA','ČRNA'),3), ('KAJ DOBIMO, ČE ZMEŠAMO RDEČO IN MODRO?','VIJOLIČNA',('ZELENA','RUMENA'),3),
    ('KAJ DOBIMO, ČE ZMEŠAMO RDEČO IN BELO?','ROŽNATA',('MODRA','ČRNA'),3), ('KAJ DOBIMO, ČE ZMEŠAMO ČRNO IN BELO?','SIVA',('RUMENA','RDEČA'),3)):
    add('barve', l, q_, [r] + list(o), 't:mesanje', [f'sw:{COL[x]}' for x in (r,) + o])
SH = {'KROG': 't:krog', 'KVADRAT': 't:kvadrat', 'TRIKOTNIK': 't:trikotnik'}
for q_, r, qp, l in (('KATERA OBLIKA JE PODOBNA KOLESU?','KROG','t:kolo',1), ('KATERA OBLIKA IMA 3 KOTE?','TRIKOTNIK','t:kot',1), ('KATERA OBLIKA IMA 4 KOTE?','KVADRAT','t:kot',2), ('KATERA OBLIKA JE PODOBNA ŽOGI?','KROG','t:zoga',1)):
    o = [x for x in SH if x != r]
    add('barve', l, q_, [r] + o, qp, [SH[x] for x in [r] + o])
add('barve', 2, 'KOLIKO STRANIC IMA KVADRAT?', ['4','3','5'], 't:kvadrat', ['n:4','n:3','n:5'])

# narava
for q_, r, o, qp, ar, l in (
    ('KAJ JE VROČE?','SONCE',('SNEG','LED'),'t:termometer',('t:sonce','t:sneg','t:led'),1),
    ('KAJ JE HLADNO?','LED',('SONCE','OGENJ'),'t:zima',('t:led','t:sonce','t:ogenj'),1),
    ('KDAJ JE TEMNO?','PONOČI',('OPOLDNE','ZJUTRAJ'),'t:luna',('t:noc','t:opoldne','t:jutro'),1),
    ('KAJ VIDIMO NA NEBU PONOČI?','ZVEZDE',('AVTO','LADJO'),'t:noc',('t:zvezda','t:avto','t:ladja'),1),
    ('KAJ SVETI PONOČI?','LUNA',('SONCE','OBLAK'),'t:noc',('t:luna','t:sonce','t:oblak'),2),
    ('KAJ NASTANE, KO VODA ZMRZNE?','LED',('OGENJ','OBLAK'),'t:voda',('t:led','t:ogenj','t:oblak'),2),
    ('KAJ NASTANE, KO SE SNEG STALI?','VODA',('KAMEN','LED'),'t:sneg',('t:voda','t:kamen','t:led'),3),
    ('KAJ POTREBUJE ROŽA, DA RASTE?','VODO',('KAMEN','LED'),'t:roza',('t:voda','t:kamen','t:led'),2),
    ('KJE RASTE DREVO?','V GOZDU',('V MORJU','NA LEDU'),'t:drevo',('t:gozd','t:morje','t:led'),2),
    ('KAJ PADA IZ OBLAKOV POZIMI?','SNEG',('LIST','KAMEN'),'t:zima',('t:sneg','t:list','t:kamen'),2),
    ('KAJ JE ZGORAJ NA NEBU DNEVI?','SONCE',('LED','KAMEN'),'t:dan',('t:sonce','t:led','t:kamen'),1)):
    add('narava', l, q_.replace(' DNEVI',' DNEVI'), [r] + list(o), qp, list(ar))
# promet
for q_, r, o, qp, ar, l in (
    ('KAJ PLAVA PO MORJU?','LADJA',('AVTO','VLAK'),'t:morje',('t:ladja','t:avto','t:vlak'),1),
    ('KAJ VOZI PO CESTI?','AVTO',('LADJA','LETALO'),'t:cesta',('t:avto','t:ladja','t:letalo'),1),
    ('KAJ IMA DVA KOLESA?','KOLO',('AVTO','VLAK'),'t:kolo',('t:kolo','t:avto','t:vlak'),1),
    ('KAJ LETI VISOKO V ZRAKU?','LETALO',('LADJA','AVTO'),'t:nebo',('t:letalo','t:ladja','t:avto'),1),
    ('KAJ SI NADENEŠ NA GLAVO, KO VOZIŠ KOLO?','ČELADO',('ČEVELJ','ŠAL'),'t:kolo',('t:celada','t:cevelj','t:sal'),2),
    ('KDO GASI OGENJ?','GASILEC',('PEK','MIZAR'),'t:ogenj',('t:gasilec','t:pek','t:mizar'),1),
    ('KDO PEČE KRUH?','PEK',('GASILEC','MIZAR'),'t:pek',('t:pek','t:gasilec','t:mizar'),2),
    ('KDO DELA STOLE IZ LESA?','MIZAR',('PEK','ZDRAVNIK'),'t:stol',('t:mizar','t:pek','t:zdravnik'),3)):
    add('promet', l, q_, [r] + list(o), qp, list(ar))
# telo
for q_, r, o, qp, ar, l in (
    ('S ČIM HODIŠ?','Z NOGAMI',('Z ROKAMI','Z UŠESI'),'t:tek',('t:noga','t:roka','t:uho'),1),
    ('KAJ NOSIŠ NA NOGAH?','ČEVLJE',('KAPO','ŠAL'),'t:noga',('t:cevelj','t:kapa','t:sal'),1),
    ('KAJ NOSIŠ NA GLAVI?','KAPO',('ČEVLJE','ŠAL'),'t:glava',('t:kapa','t:cevelj','t:sal'),1),
    ('KAJ NOSIŠ OKOLI VRATU, KO JE MRZLO?','ŠAL',('ČEVLJE','KAPO'),'t:zima',('t:sal','t:cevelj','t:kapa'),2),
    ('KAJ IMAŠ NA GLAVI?','LASE',('ČEVLJE','ŠAL'),'t:glava',('t:lasje','t:cevelj','t:sal'),1),
    ('S ČIM SI UMIJEŠ ROKE?','Z VODO',('S KAMNOM','S PESKOM'),'t:umivanje',('t:voda','t:kamen','t:pesek'),1),
    ('KJE IMAŠ KOLENO?','NA NOGI',('NA ROKI','NA GLAVI'),'t:koleno',('t:noga','t:roka','t:glava'),2),
    ('KAJ NAREDIŠ V POSTELJI ZVEČER?','SPIM',('TEČEM','SKAČEM'),'t:noc',('t:postelja','t:tek','t:skok'),1)):
    add('telo', l, q_, [r] + list(o), qp, list(ar))

for q in d:
    if not q['id'].startswith('x'): q['lvl'] = LV.get(q['id'], 2)   # x### (BRANJE 2) imajo stopnjo že zapisano
assert all('lvl' in q for q in d)
d += new
json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
import collections
c = collections.Counter((q['kat'], q.get('pod', ''), q['lvl']) for q in d)
print(len(d), 'vprašanj;', len(new), 'novih')
for k, v in sorted(c.items()): print(k, v)
