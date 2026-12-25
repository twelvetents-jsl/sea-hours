import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { extremes, level } from '../web/tide.js';
import { sun } from '../web/sun.js';
import { look, windows, best, clock, plus, dayOf, startOf, ics, nice, words, firstGood, brief, row, saturday, josa, tall } from '../web/window.js';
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
test('답 두 줄: 화면과 첫 HTML 이 같은 글을 쓴다', () => {
  const b = at('eurwangni'), d = look(b, '2026-12-30'), [when, why] = words(b, d, best(d, 'in'));
  assert.match(when, /^<b>.+<\/b>부터 <b>.+<\/b>까지 물이 들어와 있습니다$/); assert.match(why, /^가장 높은 때는 .+\. 물은 하루 \d\.\dm 오르내립니다, 어른 키의 \d\.\d배\.$/);
  assert.match(words(b, d, best(d, 'out'), 'out')[0], /모래밭이 드러납니다$/); assert.deepEqual(words(b, d, null), ['이날은 어두울 때만 물이 찹니다', '']);
  const e = at('hwajin'), f = look(e, '2026-12-26'); assert.deepEqual(words(e, f, best(f, 'in')), ['해 떠 있는 동안 <b>아무 때나</b> 갑니다', `이날 화진해수욕장은 물 높이가 ${Math.round(f.range)}cm만 달라집니다. 물때보다 날씨를 보세요.`]);
  assert.equal(josa('을왕리', '은', '는'), '을왕리는'); assert.equal(josa('함덕', '은', '는'), '함덕은'); assert.equal(tall(99.6), '100cm'); assert.equal(tall(760), '7.6m');
});
test('처음 보여 줄 날은 내일부터 이레 안이고, 두 시간 넘게 머물 수 있는 첫날이다', () => {
  for (const id of ['eurwangni', 'daecheon', 'hyeopjae', 'hwajin']) for (const t of ['2026-12-25', '2027-01-03', '2027-01-09']) {
    const b = at(id), day = firstGood(b, t), n = Math.round((startOf(day) - startOf(t)) / 864e5); assert.ok(n >= 1 && n <= 7, `${id} ${t} ${day}`);
    const long = (x) => { const q = best(look(b, x), 'in'); return q && q.b - q.a >= 72e5; };
    if (long(day)) for (let k = 1; k < n; k++) assert.ok(!long(plus(t, k)), `${id} ${t} 더 이른 날 ${plus(t, k)}`); else assert.equal(n, 1);
  }
});
test('토요일과 일주일 줄', () => {
  assert.equal(saturday('2026-12-25'), '2026-12-26'); assert.equal(saturday('2026-12-26'), '2026-12-26'); assert.equal(saturday('2026-12-27'), '2027-01-02');
  assert.equal(brief(windows(look(at('hwajin'), '2026-12-26'), 'in')), '아무 때나'); assert.equal(brief([]), '밤에만'); assert.match(brief(windows(look(at('eurwangni'), '2026-12-30'), 'in')), /^(새벽|오전|낮|오후|저녁) \d+시( \d+분)?~/);
  const r = row(at('eurwangni'), '2026-12-30', 'in', '2026-12-30'); assert.match(r, /^<li><button type="button" data-day="2026-12-30" aria-current="date"><span class="dn">30일 수<\/span>/); assert.ok(!row(at('eurwangni'), '2026-12-30', 'in', '2026-12-31').includes('aria-current'));
  for (const m of r.matchAll(/(left|width):([\d.]+)%/g)) assert.ok(+m[2] >= 0 && +m[2] <= 100, m[0]);
});
