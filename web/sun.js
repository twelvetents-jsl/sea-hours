// 해 뜨는 때와 지는 때. 해의 중심이 지평선 아래 0.833도에 있을 때로 셈한다.
const R = Math.PI / 180, DAY = 86400000;
export function sun(lat, lon, noonMs) {
  const J = noonMs / DAY + 2440587.5, n = Math.round(J - 2451545 - 0.0009 + lon / 360);
  const base = 2451545 + 0.0009 - lon / 360 + n, M = (357.5291 + 0.98560028 * (base - 2451545)) % 360;
  const C = 1.9148 * Math.sin(M * R) + 0.02 * Math.sin(2 * M * R) + 0.0003 * Math.sin(3 * M * R), L = (M + C + 282.9372) % 360;
  const noon = base + 0.0053 * Math.sin(M * R) - 0.0069 * Math.sin(2 * L * R), sd = Math.sin(L * R) * Math.sin(23.4397 * R);
  const cw = (Math.sin(-0.833 * R) - Math.sin(lat * R) * sd) / (Math.cos(lat * R) * Math.cos(Math.asin(sd))), w = Math.acos(cw) / R / 360;
  const ms = (j) => (j - 2440587.5) * DAY;
  return { rise: ms(noon - w), set: ms(noon + w) };
}
