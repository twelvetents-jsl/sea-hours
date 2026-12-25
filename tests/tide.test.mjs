import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { extremes, level } from '../web/tide.js';
import { sun } from '../web/sun.js';
import { look, windows, best, clock, plus, dayOf, startOf, ics, nice } from '../web/window.js';
const j = (f) => JSON.parse(readFileSync(new URL(`../data/${f}`, import.meta.url)));
const P = j('stations.json'), at = (id) => { const b = j('beaches.json').find((x) => x.id === id); return { ...b, tide: P.find((p) => p.name === b.port) }; };
const min = (s) => Date.parse(s + '+09:00');
test('해 뜨고 지는 때: 서울 동지와 하지, 4분 안', () => {
  const near = (a, b) => assert.ok(Math.abs(a - min(b)) < 4 * 6e4, `${new Date(a + 324e5).toISOString()} ${b}`);
  const w = sun(37.5665, 126.978, min('2026-12-22T12:00')), s = sun(37.5665, 126.978, min('2026-06-21T12:00'));
  near(w.rise, '2026-12-22T07:43'); near(w.set, '2026-12-22T17:17'); near(s.rise, '2026-06-21T05:11'); near(s.set, '2026-06-21T19:57');
});
test('만조와 간조는 번갈아 오고 사이가 4시간 반에서 8시간 (서해 87개 항 가운데 큰 바다)', () => {
  for (const p of P.filter((x) => x.M2[0] > 100)) { const e = extremes(p, min('2027-01-01T00:00'), min('2027-01-15T00:00')); e.slice(1).forEach((x, i) => { assert.notEqual(x.high, e[i].high, p.name); const g = (x.at - e[i].at) / 36e5; assert.ok(g > 4.5 && g < 8, `${p.name} ${g}`); }); }
});
test('꼭짓점은 앞뒤보다 높거나 낮다', () => { const p = P.find((x) => x.name === '인천'); for (const e of extremes(p, min('2027-01-01T00:00'), min('2027-01-03T00:00'))) for (const k of [-15, 15]) assert.equal(level(p, e.at) > level(p, e.at + k * 6e4), e.high); });
test('고른 시간은 해가 떠 있을 때 안이고 물 높이가 맞다', () => {
  for (const id of ['eurwangni', 'daecheon', 'hyeopjae', 'byeonsan']) for (let n = 0; n < 40; n++) { const b = at(id), d = look(b, plus('2026-12-26', n)), mid = (d.lo + d.hi) / 2;
    for (const m of ['in', 'out']) for (const w of windows(d, m)) { assert.ok(w.a >= d.sun.rise - 3e5 && w.b <= d.sun.set + 3e5); if (w.flat) continue; const z = level(b.tide, w.peak); assert.ok(m === 'in' ? z > mid : z < mid, `${id} ${d.day} ${m}`); } }
});
test('동해는 아무 때나', () => { const w = best(look(at('hwajin'), '2026-12-26'), 'in'); assert.equal(w.flat, true); });
test('글과 날짜', () => { assert.equal(clock(min('2026-12-26T12:40')), '낮 12시 40분'); assert.equal(clock(min('2026-12-26T00:10')), '새벽 12시 10분'); assert.equal(plus('2026-12-31', 1), '2027-01-01'); assert.equal(nice('2026-12-26'), '12월 26일 토요일'); assert.equal(dayOf(startOf('2027-01-01')), '2027-01-01'); });
test('달력 파일', () => { const d = look(at('eurwangni'), '2026-12-30'), w = best(d, 'in'), t = ics({ name: '을왕리해수욕장', mode: 'in', day: d.day, w, go: w.a - 72e5, url: 'https://example.org/sea/eurwangni/?d=2026-12-30' }, '20261225T000000Z'); assert.ok(t.split('\r\n').every((l) => Buffer.byteLength(l) <= 75)); assert.match(t, /DTSTART:20261229T225000Z/); assert.match(t, /TRIGGER;VALUE=DATE-TIME:20261229T202000Z/); });
