// The heavy loop of align_verses.py: best path of the frames through the states of the text (band around a guess).
//   node viterbi.mjs <folder>   reads E.f32 (T x P), ph.u8, skip.u8, center.f32, half.txt; writes path.i32, total.txt
import {readFileSync, writeFileSync} from 'node:fs';
const d = process.argv[2] + '/', rd = (f, A) => { const b = readFileSync(d + f); return new A(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };

function step(s, n, B, o, sh, W, pj, bon, E, e) {  // s, n: scores with two cells of padding; pj: phone of each cell; bon: 0 or -1e30 for the skip
  for (let i = 0; i < W; i++) {
    const k = i + sh + 2, x0 = s[k], x1 = s[k - 1], x2 = s[k - 2] + bon[i];
    const m = x1 > x0 ? x1 : x0, q = x2 > m ? x2 : m;
    B[o + i] = +(x1 > x0) + (+(x2 > m)) * 4;
    n[i + 2] = q + E[e + pj[i]];
  }
}
function run() {
  const E = rd('E.f32', Float32Array), ph = rd('ph.u8', Uint8Array), skip = rd('skip.u8', Uint8Array), center = rd('center.f32', Float32Array);
  const half = +readFileSync(d + 'half.txt', 'utf8'), T = center.length, N = ph.length, P = E.length / T, W = Math.min(2 * half + 1, N);
  const lo = new Int32Array(T), B = new Uint8Array(T * W), INF = -1e30, bonus = new Float64Array(N).fill(INF);
  for (let j = 2; j < N; j++) if (skip[j - 1]) bonus[j] = 0;
  for (let t = 0, m = 0; t < T; t++) { m = Math.max(m, Math.min(N - W, Math.max(0, Math.floor(center[t] - half)))); lo[t] = m; }
  let s = new Float64Array(2 * W + 4).fill(INF), n = new Float64Array(2 * W + 4).fill(INF);
  s[2] = E[ph[0]];
  for (let t = 1; t < T; t++) {
    const l = lo[t], sh = Math.min(l - lo[t - 1], W);
    step(s, n, B, t * W, sh, W, ph.subarray(l, l + W), bonus.subarray(l, l + W), E, t * P);
    const x = s; s = n; n = x;
  }
  const path = new Int32Array(T); let j = N - 1;
  writeFileSync(d + 'total.txt', String(s[j - lo[T - 1] + 2]));
  for (let t = T - 1; t >= 0; t--) { path[t] = j; if (t) { const b = B[t * W + j - lo[t]]; j -= b >= 4 ? 2 : b; } }
  writeFileSync(d + 'path.i32', new Uint8Array(path.buffer));
}
run();
