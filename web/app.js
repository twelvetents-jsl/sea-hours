import { level } from './tide.js';
import { look, windows, best, clock, nice, plus, dayOf, startOf, ics, FLAT } from './window.js';

const $ = (id) => document.getElementById(id), D = JSON.parse($('d').textContent), NS = 'http://www.w3.org/2000/svg';
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`), H = 3600e3;
const store = (k, v) => { try { if (v === undefined) return JSON.parse(localStorage.getItem('bada.' + k)); v === null ? localStorage.removeItem('bada.' + k) : localStorage.setItem('bada.' + k, JSON.stringify(v)); } catch { return null; } };
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const batchim = (w) => { const c = w.charCodeAt(w.length - 1); return c >= 0xac00 && c <= 0xd7a3 && (c - 0xac00) % 28 > 0; };
const josa = (w, a, b) => w + (batchim(w) ? a : b);
const tall = (cm) => (cm < 100 ? `${Math.round(cm)}cm` : `${(cm / 100).toFixed(1)}m`);

/* 고른 것은 주소에 남긴다. 보낸 사람과 받은 사람이 같은 화면을 본다. */
const today = dayOf(Date.now()), end = plus(today, 60), url = new URLSearchParams(location.search);
const okDay = (v) => /^\d{4}-\d\d-\d\d$/.test(v || '') && v >= today && v <= end;
const st = { id: D.beaches.some((b) => b.id === url.get('b')) ? url.get('b') : D.cur, day: okDay(url.get('d')) ? url.get('d') : plus(today, 1), mode: url.get('m') === 'out' ? 'out' : 'in', t: 720 };
const go = store('go') || { h: 2, m: 0 };
let d, w;
const me = () => D.beaches.find((b) => b.id === st.id);
const link = () => { const u = new URL(D.empty ? './' : D.home ? `sea/${st.id}/` : `${D.up}sea/${st.id}/`, location.href.split('?')[0]); if (D.empty) u.searchParams.set('b', st.id); u.searchParams.set('d', st.day); if (st.mode === 'out') u.searchParams.set('m', 'out'); return u.href; };

/* 장면: 세로는 모든 해변이 같은 자(1cm 의 길이)라서 큰 바다와 잔잔한 바다가 그대로 견줘진다. 모래의 기울기는 그림이다. */
const svg = $('svg'); let g = {};
const el = (n, a, p = svg) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); p.append(e); return e; };
const mix = (a, b, k) => '#' + [1, 3, 5].map((i) => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - k) + parseInt(b.slice(i, i + 2), 16) * k).toString(16).padStart(2, '0')).join('');
function sky(t) {
  const r = (d.sun.rise - d.from) / 6e4, s = (d.sun.set - d.from) / 6e4, near = Math.min(Math.abs(t - r), Math.abs(t - s)), day = t > r && t < s;
  if (day) return near < 50 ? mix('#F3B58A', '#BFDFE3', near / 50) : '#BFDFE3';
  return near < 70 ? mix('#D98C74', '#1B3947', near / 70) : '#1B3947';
}
function frame() {
  const W = $('scene').clientWidth, HH = $('scene').clientHeight, px = (HH - 74) / 1130, base = HH - 46;
  svg.setAttribute('viewBox', `0 0 ${W} ${HH}`); svg.replaceChildren();
  const y = (cm) => base - (cm - d.lo) * px, x = (t) => t / 1440 * W;
  g = { W, HH, px, base, y, x };
  g.sky = el('rect', { width: W, height: HH }); g.sun = el('circle', { r: Math.max(11, W * 0.022), fill: '#F2642B' });
  const top = y(d.hi) - 50 * px, sandX = W * 0.34;                      // 모래는 왼쪽 아래에서 오른쪽 위로
  const edge = (yy) => sandX + (HH - yy) / (HH - top + 0.001) * (W * 0.92 - sandX);
  g.edge = edge;
  g.sea = el('path', { fill: '#5FA9AE' });
  el('path', { d: `M${sandX} ${HH}L${edge(top)} ${top}H${W}V${HH}z`, fill: '#DDBB7C' });
  el('path', { d: `M0 ${y(d.lo)}H${edge(y(d.lo))}L${sandX} ${HH}H0z`, fill: '#0E6672' });
  // 오늘 가장 높이 올라오는 자리
  el('path', { d: `M${edge(y(d.hi))} ${y(d.hi)}h${W}`, stroke: '#9A7434', 'stroke-dasharray': '2 6', 'stroke-width': 2, 'stroke-linecap': 'round' });
  // 어른 키 170cm. 물이 닿지 않는 곳에 서 있다.
  const mx = Math.min(W - 22, edge(top) - 2), k = 170 * px, f = el('g', { transform: `translate(${mx} ${top + 1}) scale(${k / 170})`, fill: '#2B2A26' });
  el('circle', { cx: 0, cy: -157, r: 13 }, f); el('path', { d: 'M-17-140h34l5 62h-11l-3 78h-16l-3-78h-11z' }, f);
  // 물금: 낮은 물과 높은 물 사이
  const sx = W * 0.13; if (d.range >= FLAT) { el('path', { d: `M${sx} ${y(d.lo)}V${y(d.hi)}M${sx - 7} ${y(d.lo)}h14M${sx - 7} ${y(d.hi)}h14`, stroke: '#08323C', 'stroke-width': 2, fill: 'none' }); }
  g.lab = el('text', { x: sx + 13, y: Math.max(20, Math.min(y(d.hi) - 9, HH - 74)), fill: '#08323C', 'font-size': 15, 'font-weight': 700 }); g.lab.textContent = `하루 차이 ${tall(d.range)}`;
  // 아래 시간 띠: 해 떠 있는 때와 고른 바다의 때
  const by = HH - 30; el('rect', { x: 0, y: by, width: W, height: 30, fill: '#08323C' });
  el('rect', { x: x((d.sun.rise - d.from) / 6e4), y: by, width: x((d.sun.set - d.sun.rise) / 6e4), height: 30, fill: '#1F6672' });
  for (const q of windows(d, st.mode)) el('rect', { x: x((q.a - d.from) / 6e4), y: by, width: x((q.b - q.a) / 6e4), height: 30, fill: '#F2642B' });
  g.hh = [6, 12, 18].map((hh) => { const e = el('text', { x: x(hh * 60), y: by + 20, 'text-anchor': 'middle', fill: '#fff', 'font-size': 13, 'font-weight': 700 }); e.textContent = `${hh}시`; return [hh * 60, e]; });
  g.hand = el('g', {}); el('path', { d: `M0 ${by - 9}V${HH}`, stroke: '#fff', 'stroke-width': 3 }, g.hand); g.tag = el('g', {}, g.hand); g.tr = el('rect', { y: by - 34, height: 25, rx: 2, fill: '#fff' }, g.tag); g.tt = el('text', { y: by - 16.5, 'text-anchor': 'middle', 'font-size': 14, 'font-weight': 700, fill: '#08323C' }, g.tag);
  move();
}
function move() {
  const b = me(), z = level(b.tide, d.from + st.t * 6e4), yy = g.y(z), x = g.x(st.t);
  g.sea.setAttribute('d', `M0 ${yy}H${g.edge(yy)}L${g.edge(g.HH)} ${g.HH}H0z`);
  g.sky.setAttribute('fill', sky(st.t)); g.lab.setAttribute('fill', st.t * 6e4 + d.from > d.sun.rise && st.t * 6e4 + d.from < d.sun.set ? '#08323C' : '#fff');
  const k = (d.from + st.t * 6e4 - d.sun.rise) / (d.sun.set - d.sun.rise);
  g.sun.setAttribute('cx', g.W * (0.08 + 0.72 * k)); g.sun.setAttribute('cy', g.HH * 0.34 - Math.sin(Math.max(-0.4, Math.min(1.4, k)) * Math.PI) * g.HH * 0.24); g.sun.setAttribute('opacity', k > -0.02 && k < 1.02 ? 1 : 0);
  g.hand.setAttribute('transform', `translate(${x} 0)`); const lab = clock(d.from + st.t * 6e4), tw = lab.length * 11 + 14;
  g.tt.textContent = lab; g.tr.setAttribute('width', tw); g.tr.setAttribute('x', -tw / 2); g.tag.setAttribute('transform', `translate(${Math.max(tw / 2 + 3, Math.min(g.W - tw / 2 - 3, x)) - x} 0)`);
  for (const [m, e] of g.hh) e.setAttribute('opacity', Math.abs(g.x(m) - x) < 24 ? 0 : 1);
  $('t').value = st.t; $('t').setAttribute('aria-valuetext', `${lab}, 물 높이 ${Math.round(z - d.lo)}cm`);
}
let anim = 0;
function glide(to) {
  cancelAnimationFrame(anim); if (calm) { st.t = to; move(); return; }
  const a = st.t, t0 = performance.now();
  const f = (n) => { const k = Math.min(1, (n - t0) / 1300), e = 1 - (1 - k) ** 3; st.t = Math.round(a + (to - a) * e); move(); if (k < 1) anim = requestAnimationFrame(f); };
  anim = requestAnimationFrame(f);
}

function draw(first) {
  const b = me(); d = look(b, st.day); w = best(d, st.mode);
  const what = st.mode === 'in' ? '물이 들어와 있습니다' : '모래밭이 드러납니다', other = st.mode === 'in' ? '물 빠진 모래밭' : '물 들어온 바다';
  if (!w) {
    let n = 1; while (n < 9 && !best(look(b, plus(st.day, n)), st.mode)) n++;
    $('when').innerHTML = st.mode === 'in' ? '이날은 어두울 때만 물이 찹니다' : '이날은 어두울 때만 물이 빠집니다';
    $('why').innerHTML = `${n < 9 ? `<button type="button" class="t" data-day="${plus(st.day, n)}">${nice(plus(st.day, n))}로 바꾸기</button>` : ''}<button type="button" class="t" data-mode>${josa(other, '으로', '로')} 보기</button>`;
  } else if (w.flat) {
    $('when').innerHTML = '해 떠 있는 동안 <b>아무 때나</b> 갑니다'; $('why').textContent = `이날 ${josa(b.name, '은', '는')} 물 높이가 ${Math.round(d.range)}cm만 달라집니다. 물때보다 날씨를 보세요.`;
  } else {
    $('when').innerHTML = `<b>${clock(w.a)}</b>부터 <b>${clock(w.b)}</b>까지 ${what}`;
    $('why').textContent = `${st.mode === 'in' ? '가장 높은 때' : '가장 낮은 때'}는 ${clock(Math.round(w.peak / 6e5) * 6e5)}. 물은 하루 ${tall(d.range)} 오르내립니다${d.range > 170 ? `, 어른 키의 ${(d.range / 170).toFixed(1)}배` : ''}.`;
  }
  const long = !w || w.flat ? null : days().map((x) => [x, best(look(b, x), st.mode)]).filter(([, q]) => q).sort((p, q) => (q[1].b - q[1].a) - (p[1].b - p[1].a))[0];
  if (long && long[1].b - long[1].a >= w.b - w.a + H / 2) $('why').insertAdjacentHTML('beforeend', ` <button type="button" class="t" data-day="${long[0]}">${nice(long[0]).replace(/^\d+월 /, '')}에는 ${span(long[1].b - long[1].a)} 동안</button>`);
  $('h1').innerHTML = `${D.home ? 'AI가 권한 바다' : D.empty ? '바다' : esc(b.name)}에 <br>${st.mode === 'in' ? '물이 들어와 있는 시간' : '모래밭이 드러나는 시간'}`;
  $('go').hidden = !w; leave(); week(); frame();
  $('wh').textContent = `${b.name} 일주일 물때`;
  if (D.told) { $('wt').textContent = b.name; $('told').innerHTML = D.told[b.id]; $('wp').innerHTML = `사리에는 물 높이가 ${tall(2 * (b.tide.M2[0] + b.tide.S2[0]))}까지 달라집니다. 가장 가까운 기준항은 ${esc(b.tide.name)}, ${b.km}km 떨어져 있습니다. <a href="${D.up}sea/${b.id}/">이 해변 주소</a>`; }
  if (!first) history.replaceState(null, '', `?${new URLSearchParams({ ...(D.home || D.empty ? { b: st.id } : {}), d: st.day, ...(st.mode === 'out' ? { m: 'out' } : {}) })}`);
  const aim = w ? ((w.flat ? (w.a + w.b) / 2 : (w.a + w.b) / 2) - d.from) / 6e4 : 720;
  if (first) st.t = Math.max(0, aim - 300); glide(Math.round(aim / 10) * 10);
}
const span = (ms) => `${Math.floor(ms / H) ? `${Math.floor(ms / H)}시간` : ''}${ms % H ? ` ${Math.round(ms % H / 6e4)}분` : ''}`.trim();
const days = () => Array.from({ length: 7 }, (_, i) => plus(st.day < plus(today, 7) ? today : plus(st.day, -3), i)).filter((x) => x <= end);
const be = () => (w.flat ? Math.max(w.a, d.from + 10 * H) : w.a);   // 아무 때나 갈 수 있으면 오전 10시에 닿는 것으로 셈한다
const goAt = () => be() - (go.h * 60 + go.m) * 6e4;
function leave() {
  if (!w) return; const at = goAt();
  $('leave').innerHTML = `${dayOf(at) < st.day ? `<b>전날 ${clock(at)}</b>` : `<b>${clock(at)}</b>`}에 나서면 ${w.flat ? `${clock(be())}에` : st.mode === 'in' ? '물이 차 있을 때' : '모래밭이 드러날 때'} 닿습니다.`;
}
function week() {
  $('week').innerHTML = days().map((x) => {
    const k = look(me(), x), ws = windows(k, st.mode), p = (ms) => ((ms - k.from) / 864e5 * 100).toFixed(1), m = ws.slice().sort((a, b) => (b.b - b.a) - (a.b - a.a))[0];
    return `<li><button type="button" data-day="${x}"${x === st.day ? ' aria-current="date"' : ''}><span class="dn">${nice(x).replace('요일', '').replace(/^\d+월 /, '')}</span><span class="band"><i class="sun" style="left:${p(k.sun.rise)}%;width:${p(k.from + k.sun.set - k.sun.rise)}%"></i>${ws.map((q) => `<i class="on" style="left:${p(q.a)}%;width:${p(k.from + q.b - q.a)}%"></i>`).join('')}</span><span class="tm">${m ? (m.flat ? '아무 때나' : `${clock(m.a)}~${clock(m.b, clock(m.a).split(' ')[0] === clock(m.b).split(' ')[0])}`) : '밤에만'}</span></button></li>`;
  }).join('');
}

/* 정해 둔 날: 다시 왔을 때 첫 줄 */
function kept() {
  let k = store('keep'); if (k && k.day < today) { store('keep', null); k = null; } $('kept')?.remove(); if (!k) return;
  const n = Math.round((startOf(k.day) - startOf(today)) / 864e5), p = document.createElement('p'); p.id = 'kept'; p.className = 'kept';
  p.innerHTML = `<b>${n ? `${n}일 뒤` : '오늘'}</b> ${esc(k.name)}. ${clock(k.go)}에 나섭니다. <button type="button" class="t">지우기</button>`;
  p.querySelector('button').onclick = () => { store('keep', null); kept(); }; document.querySelector('.bar').after(p);
}

const beach = $('beach'), day = $('day');
beach.value = st.id; day.min = today; day.max = end; day.value = st.day; $('gh').value = go.h; $('gm').value = go.m;
document.querySelector(`[name=mode][value=${st.mode}]`).checked = true;
beach.onchange = () => { if (!D.home && !D.empty) { location.href = `${D.up}sea/${beach.value}/?d=${st.day}${st.mode === 'out' ? '&m=out' : ''}`; return; } st.id = beach.value; draw(); };
const setDay = (v) => { if (okDay(v)) { st.day = v; day.value = v; draw(); } else { $('why').textContent = `오늘부터 ${nice(end)}까지 고를 수 있습니다.`; day.value = st.day; } };
day.onchange = () => setDay(day.value);
const setMode = (m) => { st.mode = m; document.querySelector(`[name=mode][value=${m}]`).checked = true; draw(); };
for (const r of document.querySelectorAll('[name=mode]')) r.onchange = () => setMode(r.value);
document.addEventListener('click', (e) => { const t = e.target.closest('[data-day],[data-mode]'); if (!t) return; if (t.dataset.day) { setDay(t.dataset.day); if (t.closest('#week') && innerWidth < 860) $('tool').scrollIntoView({ behavior: calm ? 'auto' : 'smooth' }); } else setMode(st.mode === 'in' ? 'out' : 'in'); });
for (const [id, k, mx] of [['gh', 'h', 12], ['gm', 'm', 55]]) $(id).oninput = () => { go[k] = Math.max(0, Math.min(mx, Math.round(+$(id).value) || 0)); store('go', go); leave(); $('say').textContent = ''; };
$('t').oninput = () => { cancelAnimationFrame(anim); st.t = +$('t').value; move(); };
const scene = $('scene'), at = (e) => { cancelAnimationFrame(anim); st.t = Math.round(Math.max(0, Math.min(1, (e.clientX - scene.getBoundingClientRect().left) / g.W)) * 144) * 10; move(); };
scene.addEventListener('pointerdown', (e) => { scene.setPointerCapture(e.pointerId); at(e); }); scene.addEventListener('pointermove', (e) => { if (scene.hasPointerCapture(e.pointerId)) at(e); });
$('keep').onclick = () => { store('keep', { id: st.id, name: me().name, day: st.day, go: goAt() }); kept(); $('say').textContent = store('keep') ? '정했습니다. 다시 열면 맨 위에 나설 시각이 뜹니다.' : '이 브라우저는 저장이 막혀 있습니다. 달력에 넣어 주세요.'; };
$('ics').onclick = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([ics({ name: me().name, mode: st.mode, day: st.day, w, go: goAt(), url: link() }, new Date().toISOString().replace(/[-:]|\.\d+/g, ''))], { type: 'text/calendar' })); a.download = `${me().name} ${st.day}.ics`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); $('say').textContent = '달력 파일을 받았습니다. 나서기 30분 전에 알림이 울립니다.'; };
$('copy').onclick = async () => { const t = `${nice(st.day)} ${me().name}. ${w.flat ? '물때 상관없이 갈 수 있대' : `${clock(w.a)}부터 ${clock(w.b)}까지 ${st.mode === 'in' ? '물 들어와 있대' : '물 빠져 있대'}`}. ${clock(goAt())}에 나서자. ${link()}`; try { await navigator.clipboard.writeText(t); $('say').textContent = '복사했습니다. 붙여 넣으면 됩니다.'; } catch { $('say').textContent = t; } };
let rs; addEventListener('resize', () => { clearTimeout(rs); rs = setTimeout(frame, 120); });
if (!url.get('d')) {           // 날짜를 안 고르고 왔으면, 내일부터 이레 가운데 두 시간 넘게 머물 수 있는 첫날을 보여 준다
  const n = [1, 2, 3, 4, 5, 6, 7].find((k) => { const q = best(look(me(), plus(today, k)), st.mode); return q && q.b - q.a >= 2 * H; });
  if (n) { st.day = plus(today, n); day.value = st.day; }
}
kept(); draw(true);
