// 빌드할 때 한 번 돈다. 해변마다 처음 보여 줄 날의 답 두 줄, 오늘부터 이레의 물때 줄, 다가오는 토요일의 시간을 만들어
// 스크립트가 뜨기 전의 첫 HTML 에 넣는다. 셈과 글은 화면이 쓰는 web/window.js 그대로라 화면과 어긋나지 않는다.
//   node bada/pre.mjs < {"today":"2026-12-25","beaches":[…]}  >  {"today","sat","satNice","beaches":{"<id>":{day,nice,when,why,week,sat}}}
import { look, windows, best, nice, plus, firstGood, row, brief, words, saturday } from '../web/window.js';

let text = ''; for await (const c of process.stdin) text += c;
const { today, beaches } = JSON.parse(text), out = {}, sat = saturday(today);
for (const b of beaches) {
  const day = firstGood(b, today), d = look(b, day), [when, why] = words(b, d, best(d, 'in'));
  out[b.id] = { day, nice: nice(day), when, why, week: Array.from({ length: 7 }, (_, i) => row(b, plus(today, i), 'in', day)).join(''), sat: brief(windows(look(b, sat), 'in')) };
}
process.stdout.write(JSON.stringify({ today, sat, satNice: nice(sat), beaches: out }));