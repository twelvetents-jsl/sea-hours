// 물때 셈. 국립해양조사원이 공개한 기준항 조화상수(M2·S2·K1·O1)로 바닷물 높이를 구한다.
// 지각은 한국 표준시로 셈한 값이다. 시계 각도뿐 아니라 달과 해의 자리까지 한국 표준시의 숫자를
// 그대로 넣고 구한 값이라, 세계시로 바꿔 넣으면 만조가 20분 안팎 이르게 나온다(docs/검증.md).
// 단위: cm, 도, ms.

const RAD = Math.PI / 180;
const KST = 9 * 3600e3;
const cosd = (d) => Math.cos(d * RAD);
const sind = (d) => Math.sin(d * RAD);

// 달과 해의 평균 황경, 달 근지점, 달 승교점(도). Meeus 식.
export function astro(ms) {
  const T = (ms / 86400000 + 2440587.5 - 2451545) / 36525;
  return {
    s: 218.3164477 + 481267.88123421 * T,
    h: 280.46646 + 36000.76983 * T,
    p: 83.3532465 + 4069.0137287 * T,
    N: 125.04452 - 1934.136261 * T,
  };
}

// 승교점 18.6년 주기에 따른 진폭 비율 f와 위상 보정 u
function nodal(N) {
  return {
    M2: { f: 1 - 0.037 * cosd(N), u: -2.1 * sind(N) },
    S2: { f: 1, u: 0 },
    K1: { f: 1.006 + 0.115 * cosd(N), u: -8.9 * sind(N) },
    O1: { f: 1.009 + 0.187 * cosd(N), u: 10.8 * sind(N) },
    K2: { f: 1.024 + 0.286 * cosd(N), u: -17.7 * sind(N) },
  };
}

// 공개 파일에는 네 분조만 있다. N2·K2·P1·Q1은 평형조석 비율로 끌어낸다.
const wrap = (d) => ((((d + 180) % 360) + 360) % 360) - 180;

export function constituents(st) {
  const [aM, gM] = st.M2, [aS, gS] = st.S2, [aK, gK] = st.K1, [aO, gO] = st.O1;
  const age = wrap(gS - gM);          // M2→S2 사이 위상 차 (24.4시간 조석의 나이와 이어짐)
  const day = wrap(gK - gO);
  return {
    M2: [aM, gM], S2: [aS, gS], K1: [aK, gK], O1: [aO, gO],
    N2: [aM * 0.194, gM - 0.536 * age],
    K2: [aS * 0.272, gS + 0.081 * age],
    P1: [aK * 0.331, gK - 0.075 * day],
    Q1: [aO * 0.194, gO - 0.496 * day],
  };
}

export function level(st, ms, parts = constituents(st)) {
  const { s, h, p, N } = astro(ms + KST);
  const t = 15 * (((ms + KST) % 86400000) / 3600e3);
  const n = nodal(N);
  const V = {
    M2: 2 * t - 2 * s + 2 * h, S2: 2 * t,
    N2: 2 * t - 3 * s + 2 * h + p, K2: 2 * t + 2 * h,
    K1: t + h + 90, O1: t - 2 * s + h - 90,
    P1: t - h - 90, Q1: t - 3 * s + h + p - 90,
  };
  const f = { ...n, N2: n.M2, Q1: n.O1, P1: n.S2 };
  let z = st.msl;
  for (const k in parts) z += f[k].f * parts[k][0] * cosd(V[k] + f[k].u - parts[k][1]);
  return z;
}

// 하루치 만조·간조. from부터 to까지 10분 간격으로 훑고 꼭짓점은 포물선으로 맞춘다.
export function extremes(st, from, to) {
  const step = 600e3, parts = constituents(st), out = [];
  let a = level(st, from - step, parts), b = level(st, from, parts);
  for (let t = from; t <= to; t += step) {
    const c = level(st, t + step, parts);
    if ((b >= a && b > c) || (b <= a && b < c)) {
      const d = a - 2 * b + c, x = d ? (0.5 * (a - c)) / d : 0;
      out.push({ at: t + x * step, cm: b - 0.25 * (a - c) * x, high: b >= a && b > c });
    }
    a = b; b = c;
  }
  return out;
}
