// 바다에 가 있을 시간. 물 들어온 바다는 만조 앞뒤 2시간, 물 빠진 바다는 간조 2시간 전부터 1시간 뒤까지.
// 간조 뒤를 짧게 잡은 것은 물이 다시 들어오기 전에 걸어 나오기 위해서다.
import { extremes, level } from './tide.js';
import { sun } from './sun.js';
const H = 3600e3, KST = 9 * H;
export const FLAT = 50;          // 하루 물 높이 차가 이보다 작으면 물때를 따지지 않는다(cm)
export const startOf = (day) => Date.parse(day + 'T00:00:00+09:00');
export const dayOf = (ms) => new Date(ms + KST).toISOString().slice(0, 10);
export const round10 = (ms) => Math.round(ms / 600e3) * 600e3;
export function look(b, day) {
  const from = startOf(day), to = from + 24 * H, s = sun(b.lat, b.lon, from + 12 * H);
  const ex = extremes(b.tide, from - 6 * H, to + 6 * H), mine = ex.filter((e) => e.at >= from && e.at < to);
  let lo = Infinity, hi = -Infinity; for (let t = from; t <= to; t += 600e3) { const z = level(b.tide, t); lo = Math.min(lo, z); hi = Math.max(hi, z); }
  return { day, from, sun: s, ex: mine, near: ex, lo, hi, range: hi - lo };
}
export function windows(d, mode) {
  if (d.range < FLAT) return [{ a: round10(d.sun.rise), b: round10(d.sun.set), flat: true }];
  const mid = (d.lo + d.hi) / 2;   // 제주는 하루 두 번의 간조 높이가 크게 다르다. 반만 빠진 간조는 빠졌다고 하지 않는다.
  return d.near.filter((e) => e.high === (mode === 'in') && (e.high ? e.cm > mid : e.cm < mid)).map((e) => ({ peak: e.at, cm: e.cm, a: Math.max(e.at - 2 * H, d.sun.rise), b: Math.min(e.at + (mode === 'in' ? 2 : 1) * H, d.sun.set) }))
    .filter((w) => w.b - w.a >= 0.75 * H).map((w) => ({ ...w, a: round10(w.a), b: round10(w.b) }));
}
export const best = (d, mode) => windows(d, mode).sort((x, y) => (y.b - y.a) - (x.b - x.a) || x.a - y.a)[0] || null;
export function clock(ms, short) {
  const m = Math.floor((ms + KST) / 60e3) % 1440, h = Math.floor(m / 60), n = m % 60;
  const w = h < 5 ? '새벽' : h < 12 ? '오전' : h === 12 ? '낮' : h < 18 ? '오후' : h < 21 ? '저녁' : '밤';
  return `${short ? '' : w + ' '}${h % 12 || 12}시${n ? ` ${n}분` : ''}`;
}
const batchim = (w) => { const c = w.charCodeAt(w.length - 1); return c >= 0xac00 && c <= 0xd7a3 && (c - 0xac00) % 28 > 0; };
export const josa = (w, a, b) => w + (batchim(w) ? a : b);
export const tall = (cm) => (cm < 100 ? `${Math.round(cm)}cm` : `${(cm / 100).toFixed(1)}m`);
// 그날의 답 두 줄(큰 글, 작은 글). 화면(app.js)과 빌드(pre.mjs)가 같은 글을 쓴다. w 는 best() 가 고른 때
export function words(b, d, w, mode = 'in') {
  if (!w) return [mode === 'in' ? '이날은 어두울 때만 물이 찹니다' : '이날은 어두울 때만 물이 빠집니다', ''];
  if (w.flat) return ['해 떠 있는 동안 <b>아무 때나</b> 갑니다', `이날 ${josa(b.name, '은', '는')} 물 높이가 ${Math.round(d.range)}cm만 달라집니다. 물때보다 날씨를 보세요.`];
  return [`<b>${clock(w.a)}</b>부터 <b>${clock(w.b)}</b>까지 ${mode === 'in' ? '물이 들어와 있습니다' : '모래밭이 드러납니다'}`,
    `${mode === 'in' ? '가장 높은 때' : '가장 낮은 때'}는 ${clock(Math.round(w.peak / 6e5) * 6e5)}. 물은 하루 ${tall(d.range)} 오르내립니다${d.range > 170 ? `, 어른 키의 ${(d.range / 170).toFixed(1)}배` : ''}.`];
}
// 다가오는 토요일. 오늘이 토요일이면 오늘
export const saturday = (today) => plus(today, (6 - new Date(today + 'T00:00Z').getUTCDay() + 7) % 7);
// 날짜를 고르지 않고 왔을 때 보여 줄 날: 내일부터 이레 가운데 두 시간 넘게 머물 수 있는 첫날, 없으면 내일
export const firstGood = (b, today, mode = 'in') => plus(today, [1, 2, 3, 4, 5, 6, 7].find((k) => { const q = best(look(b, plus(today, k)), mode); return q && q.b - q.a >= 2 * H; }) || 1);
// 하루에 가장 오래 머물 수 있는 때를 짧게: 「오후 3시 20분~5시 30분」「아무 때나」「밤에만」
export const brief = (ws) => { const m = ws.slice().sort((a, b) => (b.b - b.a) - (a.b - a.a))[0]; return m ? (m.flat ? '아무 때나' : `${clock(m.a)}~${clock(m.b, clock(m.a).split(' ')[0] === clock(m.b).split(' ')[0])}`) : '밤에만'; };
// 일주일 물때의 한 줄. 화면(app.js)과 빌드(pre.mjs)가 같은 줄을 만든다.
export function row(b, x, mode, cur) {
  const k = look(b, x), ws = windows(k, mode), p = (ms) => ((ms - k.from) / 864e5 * 100).toFixed(1);
  return `<li><button type="button" data-day="${x}"${x === cur ? ' aria-current="date"' : ''}><span class="dn">${nice(x).replace('요일', '').replace(/^\d+월 /, '')}</span><span class="band"><i class="sun" style="left:${p(k.sun.rise)}%;width:${p(k.from + k.sun.set - k.sun.rise)}%"></i>${ws.map((q) => `<i class="on" style="left:${p(q.a)}%;width:${p(k.from + q.b - q.a)}%"></i>`).join('')}</span><span class="tm">${brief(ws)}</span></button></li>`;
}
export const nice = (day) => { const d = new Date(day + 'T00:00Z'); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일 ${'일월화수목금토'[d.getUTCDay()]}요일`; };
export const plus = (day, n) => dayOf(startOf(day) + n * 24 * H + H);
export function ics({ name, mode, day, w, go, url }, stamp) {
  const z = (ms) => new Date(ms).toISOString().replace(/[-:]|\.\d+/g, ''), e = (s) => s.replace(/[\\;,]/g, '\\$&').replace(/\n/g, '\\n');
  const t = mode === 'in' ? '물 들어온' : '물 빠진';
  const rows = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//bada//KO', 'BEGIN:VEVENT', `UID:${day}-${mode}-${w.a}@bada`, `DTSTAMP:${stamp}`, `DTSTART:${z(w.a)}`, `DTEND:${z(w.b)}`, `SUMMARY:${e(`${name}, ${t} 바다`)}`, `DESCRIPTION:${e(`${clock(go)}에 나서기. 떠나기 전 국립해양조사원 조석 예보 확인.\n${url}`)}`, `LOCATION:${e(name)}`, 'BEGIN:VALARM', 'ACTION:DISPLAY', `DESCRIPTION:${e(name + ' 나설 시간')}`, `TRIGGER;VALUE=DATE-TIME:${z(go - 0.5 * H)}`, 'END:VALARM', 'END:VEVENT', 'END:VCALENDAR'];
  return rows.map((l) => { let o = '', n = 0; for (const c of l) { const k = new TextEncoder().encode(c).length; if (n + k > 73) { o += '\r\n '; n = 1; } o += c; n += k; } return o; }).join('\r\n') + '\r\n';
}
