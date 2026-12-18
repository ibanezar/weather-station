/* Logika dnevne omejitve igranja. Zagon: node --experimental-strip-types --no-warnings scripts/check-timer.mjs */
import { tick, rollover, remainingSec, grantBonus, zoneOf, fmt, BONUS_DAY_MIN, LIMITS, DEFAULT_LIMIT } from '../src/logic/timer.ts';
let fails = 0; const eq = (a, b, m) => { if (a !== b) { fails++; console.log('NAPAKA', m, '→', a, 'namesto', b); } };
const c0 = { day: '2026-12-15', used: 0, bonus: 0 };
eq(remainingSec(c0, 30), 1800, 'začetek: 30 minut');
eq(remainingSec({ ...c0, used: 1799 }, 30), 1, '1 s pred koncem');
eq(remainingSec({ ...c0, used: 5000 }, 30), 0, 'nikoli negativno');
eq(tick(c0, 1, true).used, 1, 'aktiven: šteje');
eq(tick(c0, 1, false), c0, 'neaktiven: ne šteje (isti objekt)');
eq(tick(c0, 600, true).used, 2, 'velik skok ure se omeji na 2 s');
eq(tick(c0, -5, true).used, 0, 'negativen korak se ne šteje');
eq(rollover({ ...c0, used: 900, bonus: 15 }, '2026-12-16').used, 0, 'nov dan: porabljeno nazaj na 0');
eq(rollover({ ...c0, used: 900, bonus: 15 }, '2026-12-16').bonus, 0, 'nov dan: bonus izgine');
const same = { ...c0, used: 5 }; eq(rollover(same, '2026-12-15'), same, 'isti dan: nespremenjeno');
eq(remainingSec(grantBonus({ ...c0, used: 1800 }, 15), 30), 900, 'bonus 15 minut');
eq(remainingSec(grantBonus({ ...c0, used: 1800 }, BONUS_DAY_MIN), 30) > 3600 * 20, true, 'DO JUTRI je ves dan');
eq(zoneOf(1800), 'ok', 'cona ok'); eq(zoneOf(300), 'warn', 'cona warn pri 5:00'); eq(zoneOf(61), 'warn', 'cona warn pri 1:01'); eq(zoneOf(60), 'last', 'cona last pri 1:00'); eq(zoneOf(0), 'up', 'cona up');
eq(fmt(1800), '30:00', 'fmt 30:00'); eq(fmt(65), '1:05', 'fmt 1:05'); eq(fmt(0), '0:00', 'fmt 0:00');
eq(LIMITS.includes(DEFAULT_LIMIT) && Math.max(...LIMITS) === 60, true, 'omejitev je največ 60 minut');
// simulacija: 30 minut zaporednega igranja iztrosi čas natanko
let c = { ...c0 }, n = 0; while (remainingSec(c, 30) > 0) { c = tick(c, 1, true); n++; if (n > 5000) break; }
eq(n, 1800, '1800 korakov po 1 s do izteka');
console.log(fails ? `NAPAK: ${fails}` : 'KONEC: vse v redu');
process.exit(fails ? 1 : 0);
