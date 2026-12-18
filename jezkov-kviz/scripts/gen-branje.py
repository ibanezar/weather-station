import json, random
rnd = random.Random(1215)
import os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data', 'vprasanja.json')
d = json.load(open(P, encoding='utf-8'))
d = [q for q in d if not (q['kat'] == 'branje' and q['id'].startswith('r'))]
out = []
def add(q, a, qp, ap):
    assert len(a) == 3 and len(set(a)) == 3 and len(ap) == 3, (q, a)
    assert q == q.upper() and all(x == x.upper() for x in a), (q, a)
    out.append(dict(id=f'r{len(out)+1:03d}', kat='branje', q=q, a=a, qp=qp, ap=ap))
def tile(w): return 'l:' + w[0]

ABC = list('ABCČDEFGHIJKLMNOPRSŠTUVZŽ')   # slovenska abeceda

# (beseda, koda sličice)
WORDS = [('PES','pes'),('MAČKA','macka'),('KRAVA','krava'),('KONJ','konj'),('OVCA','ovca'),('RACA','raca'),('RIBA','riba'),
 ('ŽABA','zaba'),('SOVA','sova'),('LEV','lev'),('SLON','slon'),('ZAJEC','zajec'),('MIŠ','mis'),('POLŽ','polz'),('MEDVED','medved'),
 ('LISICA','lisica'),('JEŽ','jez'),('KOZA','koza'),('ŽELVA','zelva'),('PANDA','panda'),('ČEBELA','cebela'),('PAJEK','pajek'),
 ('OPICA','opica'),('KAČA','kaca'),('KRT','krt'),('MUHA','muha'),('KOKOŠ','kokos'),
 ('AVTO','t:avto'),('HIŠA','t:hisica'),('SONCE','t:sonce'),('LUNA','t:luna'),('DREVO','t:drevo'),('CVET','t:cvet'),('ŽOGA','t:zoga'),
 ('KOLO','t:kolo'),('STOL','t:stol'),('VLAK','t:vlak'),('LADJA','t:ladja'),('LETALO','t:letalo'),('MLEKO','t:mleko'),('JAJCA','t:jajca'),
 ('ROKA','t:roka'),('NOS','t:nos'),('UHO','t:uho'),('OČI','t:oci'),('ZOB','t:zob'),('ZVEZDA','t:zvezda'),('SNEG','t:sneg'),
 ('OBLAK','t:oblak'),('BANANA','t:banana'),('ČEVELJ','t:cevelj'),('KAPA','t:kapa'),('VODA','t:voda'),('LIST','t:list')]
words = [w for w, _ in WORDS]

# A: s katero črko se začne (sličica -> črka)
for w, art in WORDS:
    wrong = rnd.sample([c for c in ABC if c != w[0]], 2)
    a = [w[0]] + wrong
    add('S KATERO ČRKO SE ZAČNE?', a, art, ['l:' + c for c in a])

# C: sličica -> beseda (lahka: različne začetnice; plošček je prva črka)
for w, art in WORDS:
    cand = [x for x in words if x[0] != w[0]]
    rnd.shuffle(cand)
    wrong = []
    for x in cand:
        if all(x[0] != y[0] for y in wrong): wrong.append(x)
        if len(wrong) == 2: break
    a = [w] + wrong
    add('KATERA BESEDA JE TO?', a, art, [tile(x) for x in a])

# C2: težja (iste začetnice, beri vso besedo)
by = {}
for w, art in WORDS: by.setdefault(w[0], []).append(w)
for w, art in WORDS:
    same = [x for x in by[w[0]] if x != w]
    if len(same) >= 2:
        a = [w] + rnd.sample(same, 2)
        add('KATERA BESEDA JE TO?', a, art, [tile(x) for x in a])

# E: katera beseda se začne z črko (črka -> beseda s sličico)
for w, art in WORDS:
    cand = [(x, a2) for x, a2 in WORDS if x[0] != w[0]]
    rnd.shuffle(cand)
    wrong = []
    for x, a2 in cand:
        if all(x[0] != y[0][0] for y in wrong): wrong.append((x, a2))
        if len(wrong) == 2: break
    trio = [(w, art)] + wrong
    add(f'KATERA BESEDA SE ZAČNE Z ČRKO {w[0]}?', [t[0] for t in trio], 'l:' + w[0], [t[1] for t in trio])

# F: manjkajoča črka (sličica + beseda z vrzeljo)
for w, art in WORDS:
    if len(w) < 3 or len(w) > 6: continue
    for pos in (rnd.choice([len(w) - 1, len(w) - 1, 0]),):
        gap = w[:pos] + '_' + w[pos+1:]
        wrong = rnd.sample([c for c in ABC if c != w[pos]], 2)
        a = [w[pos]] + wrong
        add(f'KATERA ČRKA MANJKA: {gap}?', a, art, ['l:' + c for c in a])

# G: abeceda
for i in range(1, len(ABC) - 1, 2):
    c = ABC[i]
    wrong = rnd.sample([x for x in ABC if x not in (ABC[i+1],)], 2)
    wrong = [x for x in wrong if x != ABC[i+1]][:2]
    a = [ABC[i+1]] + wrong
    add(f'KATERA ČRKA PRIDE ZA {c}?', a, 'l:' + c, ['l:' + x for x in a])
for i in range(2, len(ABC) - 1, 3):
    c = ABC[i]
    wrong = rnd.sample([x for x in ABC if x != ABC[i-1]], 2)
    a = [ABC[i-1]] + wrong
    add(f'KATERA ČRKA PRIDE PRED {c}?', a, 'l:' + c, ['l:' + x for x in a])

# H: imena družine
FAM = [('IZAK','izak'),('EMA','ema'),('FILIP','filip'),('MOJCA','mojca')]
names = [n for n, _ in FAM]
for n, w in FAM:
    others = [x for x in names if x != n]
    rnd.shuffle(others)
    a = [n] + others[:2]
    add('KAKO JE IME TEJ OSEBI?', a, f'p:{w}', [tile(x) for x in a])
    wrong = rnd.sample([c for c in ABC if c != n[0]], 2)
    b = [n[0]] + wrong
    add('S KATERO ČRKO SE ZAČNE IME?', b, f'p:{w}', ['l:' + c for c in b])

# I: števila z besedo (beseda -> število)
NUM = ['ENA','DVA','TRI','ŠTIRI','PET','ŠEST','SEDEM','OSEM','DEVET','DESET']
for i, w in enumerate(NUM, 1):
    others = rnd.sample([k for k in range(1, 11) if k != i], 2)
    trio = [i] + others
    add('KATERO ŠTEVILO JE TO?', [str(k) for k in trio], f'b:{w}', [f'n:{k}' for k in trio])

# J: barve z besedo (barva -> beseda)
COL = [('#E0463F','RDEČA'),('#3E8EDB','MODRA'),('#3FAE5A','ZELENA'),('#F6C21E','RUMENA'),('#2F3E46','ČRNA'),('#FFFFFF','BELA'),
 ('#F29E4C','ORANŽNA'),('#F28BB8','ROZA'),('#8B5E3C','RJAVA')]
cw = [c for _, c in COL]
for hx, c in COL:
    wrong = rnd.sample([x for x in cw if x != c], 2)
    a = [c] + wrong
    add('KATERA BESEDA JE TO?', a, f'sw:{hx}', [tile(x) for x in a])

d += out
json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
import collections
print(len(out), len(d))
