/** Ideje za risanje (4. sklon, VELIKE TISKANE ČRKE), razvrščene po zavihkih izbirnika.
 *  `art` je sličica kot navdih in hkrati predloga za risanje po črtah; `trace` je druga predloga (portret je fotografija in nima obrisa). */
export interface Idea { text: string; art?: string; trace?: string; group: IdeaGroup }
export type IdeaGroup = 'lahko' | 'zivali' | 'narava' | 'stvari' | 'posasti' | 'bitja' | 'ideje';
export const IDEA_GROUPS: { id: IdeaGroup; label: string; art: string }[] = [
  { id: 'lahko', label: 'LAHKO', art: 't:zvezda' }, { id: 'zivali', label: 'ŽIVALI', art: 'macka' }, { id: 'narava', label: 'NARAVA', art: 't:drevo' },
  { id: 'stvari', label: 'STVARI', art: 't:avto' }, { id: 'posasti', label: 'POŠASTI', art: 'm:zelena' }, { id: 'bitja', label: 'BITJA', art: 't:bi-ognjic' }, { id: 'ideje', label: 'JUNAKI', art: 't:ju-zvezda' },
];
const g = (group: IdeaGroup, list: [string, string?, string?][]): Idea[] => list.map(([text, art, trace]) => ({ text, art, trace, group }));

export const IDEAS: Idea[] = [
  ...g('lahko', [
    ['KROG', 't:krog'], ['KVADRAT', 't:kvadrat'], ['TRIKOTNIK', 't:trikotnik'], ['SRCE', 't:pomoc'], ['ZVEZDO', 't:zvezda'], ['SONCE', 't:sonce'],
    ['LUNO', 't:luna'], ['KAPLJICO', 't:voda'], ['STRELO', 't:strela'], ['HIŠO', 't:hisica'], ['BANANO', 't:banana'], ['KRONO', 't:krona'],
    ['LIST', 't:list'], ['ROŽICO', 't:cvet'], ['SNEŽAKA', 't:sneg'],
  ]),
  ...g('zivali', [
    ['PSA', 'pes'], ['MAČKO', 'macka'], ['KRAVO', 'krava'], ['KONJA', 'konj'], ['OVCO', 'ovca'], ['PRAŠIČA', 'prasic'], ['LISICO', 'lisica'], ['MEDVEDA', 'medved'],
    ['LEVA', 'lev'], ['TIGRA', 'tiger'], ['ŽIRAFO', 'ziraf'], ['SLONA', 'slon'], ['ZEBRO', 'zebra'], ['OPICO', 'opica'], ['KENGURUJA', 'kenguru'], ['PINGVINA', 'pingvin'],
    ['DELFINA', 'delfin'], ['KITA', 'kit'], ['ŽELVO', 'zelva'], ['KROKODILA', 'krokodil'], ['ŽABO', 'zaba'], ['KAČO', 'kaca'], ['SOVO', 'sova'], ['ČEBELO', 'cebela'],
    ['METULJA', 'metulj'], ['PAJKA', 'pajek'], ['RIBO', 'riba'], ['JEŽA', 'jez'], ['ZAJCA', 'zajec'], ['VEVERICO', 'veverica'], ['PANDO', 'panda'], ['KAMELO', 'kamela'],
    ['HOBOTNICO', 'hobotnica'], ['NOSOROGA', 'nosorog'], ['PETELINA', 'petelin'], ['ORLA', 'orel'],
    ['MORSKEGA PSA', 'morskipes'], ['MORSKEGA KONJIČKA', 'morskikonjicek'], ['MEDUZO', 'meduza'], ['RAKOVICO', 'rakovica'], ['POLŽA', 'polz'], ['MIŠ', 'mis'],
    ['KOKOŠ', 'kokos'], ['RACO', 'raca'], ['PIŠČANČKA', 'piscancek'], ['NETOPIRJA', 'netopir'], ['RAKUNA', 'rakun'], ['GOSENICO', 'gosenica'], ['MRAVLJO', 'mravlja'],
    ['JELENA', 'jelen'], ['TJULNJA', 'tjulenj'], ['MROŽA', 'mroz'], ['NOJA', 'noj'], ['KOZO', 'koza'], ['KRTA', 'krt'], ['ŠKOLJKO', 'skoljka'],
    ['TIRANOZAVRA', 't:di-rex'], ['DINOZAVRA', 't:di-dolgi'], ['TRIROGEGA DINOZAVRA', 't:di-trirogi'], ['SAMOROGA', 't:di-samorog'], ['ZMAJA', 't:di-zmaj'],
  ]),
  ...g('narava', [
    ['DREVO', 't:drevo'], ['ROŽO', 't:roza'], ['GOZD', 't:gozd'], ['GORE', 't:razgled'], ['OBLAK', 't:oblak'], ['SNEŽINKO', 't:snezinka'], ['OGENJ', 't:ogenj'],
    ['KAKTUS', 't:puscava'], ['MORJE', 't:morje'], ['LEŠNIKE', 't:lesnik'], ['BAMBUS', 't:bambus'], ['GNEZDO Z JAJCI', 't:jajca'], ['PLANET', 't:planet'], ['PAJKOVO MREŽO', 't:mreza'],
  ]),
  ...g('stvari', [
    ['AVTO', 't:avto'], ['AVTOBUS', 't:vlak'], ['LETALO', 't:letalo'], ['LADJO', 't:ladja'], ['JADRNICO', 't:colnic'], ['KOLO', 't:kolo'], ['SEMAFOR', 't:semafor-rdec'],
    ['ROBOTA', 't:robot'], ['FOTOAPARAT', 't:fotograf'], ['STOL', 't:stol'], ['KAPO', 't:kapa'], ['ŠKORENJ', 't:skornji'], ['ČEVELJ', 't:cevelj'], ['LONEC', 't:lonec'],
    ['KLADIVO', 't:kladivo'], ['ŠČIT', 't:scit-prazen'], ['MASKO', 't:maska'], ['ZOB', 't:zob'], ['KOCKO', 't:oglato'], ['NOTE', 't:glasba'],
    ['RAKETO', 't:ve-raketa'], ['TRAKTOR', 't:ve-traktor'], ['GASILSKI AVTO', 't:ve-gasilski'], ['BAGER', 't:ve-bager'], ['HELIKOPTER', 't:ve-helikopter'], ['GRAD', 't:ve-grad'],
    ['TORTO', 't:ve-torta'], ['SLADOLED', 't:ve-sladoled'], ['LETEČI BALON', 't:ve-balon'],
  ]),
  ...g('posasti', [
    ['ZELENO POŠAST', 'm:zelena'], ['VIJOLIČNO POŠAST', 'm:vijola'], ['KOSMATO POŠAST', 'm:dlaka'], ['KOCKASTO POŠAST', 'm:kocka'], ['ROGATO POŠAST', 'm:rogata'],
    ['DUHCA', 'm:duh'], ['POŠAST Z LOVKAMI', 'm:roza'], ['ZMAJČKA', 'm:dino'],
    ['TRIOKO POŠAST', 't:po-trioka'], ['SNEŽNO POŠAST', 't:po-snezna'], ['MUMIJO', 't:po-mumija'], ['VAMPIRJA', 't:po-vampir'], ['POŠAST Z DOLGIMI ROKAMI', 't:po-rokec'],
    ['KRILATO POŠAST', 't:po-krilata'], ['JEZERSKO POŠAST', 't:po-vodna'], ['SLADOLEDNO POŠAST', 't:po-sladoled'], ['SVOJO POŠAST'],
  ]),
  // izvirna bitja z lastnimi imeni in podobo (ne rišemo likov iz iger in risank)
  ...g('bitja', [
    ['OGNJIČA', 't:bi-ognjic'], ['KAPLJUNA', 't:bi-kapljun'], ['LISTKA', 't:bi-listko'], ['BLISKCA', 't:bi-bliskec'], ['KAMNIČA', 't:bi-kamnic'], ['LEDKA', 't:bi-ledko'],
    ['VETRNIKA', 't:bi-vetrnik'], ['ZVEZDNIKA', 't:bi-zvezdozaver'], ['GOBKOTA', 't:bi-gobkot'], ['MEHURKA', 't:bi-mehurko'], ['SENČKA', 't:bi-sencek'], ['KRISTALKA', 't:bi-kristalko'],
    ['SVOJE BITJE'],
  ]),
  ...g('ideje', [
    ['OGNJENEGA JUNAKA', 't:ju-ogenj'], ['LEDENO JUNAKINJO', 't:ju-led'], ['GOZDNO JUNAKINJO', 't:ju-gozd'], ['ZVEZDNEGA JUNAKA', 't:ju-zvezda'], ['MORSKEGA JUNAKA', 't:ju-morje'],
    ['SUPER PSA', 't:ju-pes'], ['SUPER MAČKO', 't:ju-macka'], ['SUPER JEŽA', 't:ju-jez'], ['SVOJEGA JUNAKA', 't:ju-prazen'], ['JUNAŠKO ČELADO', 't:celada'],
    ['MAMO', 'p:mojca', 't:lasje'], ['OČETA', 'p:filip', 't:glava'], ['SESTRO EMO', 'p:ema', 't:lasje'], ['SEBE', 'p:izak', 't:glava'],
    ['GASILCA', 't:gasilec'], ['PEKA', 't:pek'], ['ZDRAVNIKA', 't:zdravnik'], ['MIZARJA', 't:mizar'],
    ['SVOJO DRUŽINO'], ['SVOJO NAJLJUBŠO ŽIVAL'], ['ŽIVALSKI VRT'], ['IZMIŠLJENO ŽIVAL'],
  ]),
];
/** Koda sličice, iz katere nastane predloga (brez nje predloge ni: otrok riše po svoje). */
export const traceArt = (i: Idea): string | undefined => i.trace ?? i.art;
