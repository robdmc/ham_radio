//! Fitting the path: the strength of each delayed copy of the signal, drifting smoothly in time (gmsk.py: fit_path, drift, _gather).
use crate::C32;

pub const KNOT: f64 = 0.15; // seconds between the points that describe a path's changing strength

fn alike(d: f64) -> f64 {
    let p = std::f64::consts::PI;
    0.75 * (-2.0 * (p * 0.25 * d).powi(2)).exp() + 0.25 * (-2.0 * (p * 0.8 * d).powi(2)).exp()
}

/// What the fit expects of k points h seconds apart: inverse covariance, its main and next two diagonals.
fn drift(k: usize, h: f64) -> [Vec<f64>; 3] {
    let (r1, r2) = (alike(h), alike(2.0 * h));
    let det = 1.0 - r1 * r1;
    let a = (r1 - r1 * r2) / det; let b = (r2 - r1 * r1) / det;
    let v = 1.0 - a * r1 - b * r2;
    let mut q = [vec![0.0; k], vec![0.0; k], vec![0.0; k]];
    if k >= 2 { q[0][0] = 1.0 / det; q[0][1] = 1.0 / det; q[1][0] = -r1 / det; } else { q[0][0] = 1.0; }
    let c = [-b, -a, 1.0];
    for i in 2..k {
        for x in 0..3 { for y in x..3 { q[y - x][i - 2 + x] += c[x] * c[y] / v; } }
    }
    q
}

const L: usize = 8; // samples handled side by side
const PAIRS: [(usize, usize); 10] = [(0, 0), (1, 0), (1, 1), (2, 0), (2, 1), (2, 2), (3, 0), (3, 1), (3, 2), (3, 3)]; // of spline weights
type Lane = [f32; L];

/// One copy (or the received signal) over one knot interval, folded about the interval's middle: lane by lane, the sample
/// i places after the middle and the one i places before it.
#[derive(Clone, Copy, Default)]
struct Fold { re: Lane, im: Lane, re_back: Lane, im_back: Lane }

/// Fits the path; keeps its work space between calls.
#[derive(Default)]
pub struct PathFit {
    ab: Vec<f64>, v: Vec<f64>, // the equations: see solve_banded
    s: Vec<Fold>, sw: Vec<Fold>, y: Vec<Fold>, pw: Vec<[Lane; 7]>, pad: Vec<C32>, // one interval's samples: the copies, the same weighted, y, powers of time
    c: Vec<[Lane; 4]>, // one interval's strengths as cubics, four copies side by side, real and imaginary in turn
}

/// The four B-spline weights around x (0..1 within the interval) as cubics in the distance from x.
fn basis(x: f64) -> [[f64; 4]; 4] {
    let y = 1.0 - x;
    [[y * y * y / 6.0, -y * y / 2.0, y / 2.0, -1.0 / 6.0],
     [2.0 / 3.0 - x * x + x * x * x / 2.0, -2.0 * x + 1.5 * x * x, -1.0 + 1.5 * x, 0.5],
     [2.0 / 3.0 - y * y + y * y * y / 2.0, 2.0 * y - 1.5 * y * y, -1.0 + 1.5 * y, -0.5],
     [x * x * x / 6.0, x * x / 2.0, x / 2.0, 1.0 / 6.0]]
}

/// a * b + c, in one instruction where the processor is sure to have it (elsewhere mul_add would be a slow library call).
#[inline(always)]
fn fma(a: f32, b: f32, c: f32) -> f32 { if cfg!(any(target_arch = "aarch64", target_feature = "fma")) { a.mul_add(b, c) } else { a * b + c } }
#[inline(always)]
fn fma64(a: f64, b: f64, c: f64) -> f64 { if cfg!(any(target_arch = "aarch64", target_feature = "fma")) { a.mul_add(b, c) } else { a * b + c } }

/// Sums over an interval of the real part (or IM: the imaginary part) of conj(a) * b times each power (0..N) of the distance
/// from its middle. Even powers need only the sum of the two halves, odd powers only the difference.
#[inline(never)]
fn moments<const N: usize, const IM: bool>(a: &[Fold], b: &[Fold], pw: &[[Lane; 7]]) -> [Lane; N] {
    let mut acc = [[0f32; L]; N];
    for ((a, b), p) in a.iter().zip(b).zip(pw) {
        let (br, bi, cr, ci) = if IM { (&b.im, &b.re, &b.im_back, &b.re_back) } else { (&b.re, &b.im, &b.re_back, &b.im_back) };
        let (mut f, mut g) = ([0f32; L], [0f32; L]);
        for l in 0..L { let x = a.im[l] * bi[l]; f[l] = fma(a.re[l], br[l], if IM { -x } else { x }); }
        for l in 0..L { let x = a.im_back[l] * ci[l]; g[l] = fma(a.re_back[l], cr[l], if IM { -x } else { x }); }
        let (mut even, mut odd) = ([0f32; L], [0f32; L]);
        for l in 0..L { even[l] = f[l] + g[l]; }
        for l in 0..L { odd[l] = f[l] - g[l]; }
        for l in 0..L { acc[0][l] += even[l]; }
        for j in 1..N { let e = if j % 2 == 0 { &even } else { &odd }; for l in 0..L { acc[j][l] = fma(e[l], p[j][l], acc[j][l]); } }
    }
    acc
}

#[inline(never)]
fn total<const N: usize>(m: [Lane; N]) -> [f64; N] {
    m.map(|x| { let y = [x[0] + x[4], x[1] + x[5], x[2] + x[6], x[3] + x[7]]; ((y[0] + y[2]) + (y[1] + y[3])) as f64 })
}

/// From sums times powers of time to sums times each product of two spline weights.
#[inline(never)]
fn mix(m: &[f64; 7], pp: &[[f64; 10]; 7]) -> [f64; 10] {
    let mut out = [0f64; 10];
    for p in 0..7 { for o in 0..10 { out[o] = fma64(m[p], pp[p][o], out[o]); } }
    out
}

/// Add the sums for copies t and u (t >= u) into the band; ab starts at the interval's first column.
#[inline(never)]
fn add_block(ab: &mut [f64], re: &[f64; 10], im: &[f64; 10], d: usize, t: usize, u: usize) {
    let len = 4 * d + 4; let col = 2 * len;
    for (o, (i, j)) in PAIRS.into_iter().enumerate() {
        // row (i, t), column (j, u); and, below the diagonal blocks, its mirror image
        let c = &mut ab[(j * d + u) * col..][..col]; let band = (i - j) * d + t - u;
        c[band] += re[o]; c[len + band] += im[o];
        if i > j && t != u {
            let c = &mut ab[(j * d + t) * col..][..col]; let band = (i - j) * d + u - t;
            c[band] += re[o]; c[len + band] -= im[o];
        }
    }
}

impl PathFit {
    /// y: samples; s: samples x d, what each copy would bring (row-major); w: weight per sample; power: expected per copy; rate: samples/s.
    /// h (out): samples x d, the fitted strength of each copy at each sample.
    pub fn fit(&mut self, y: &[C32], s: &[C32], d: usize, w: &[f32], power: &[f32], rate: f64, h: &mut Vec<C32>) {
        // the usual number of copies gets its own compiled version, with every small loop's length known
        if d == 5 { self.run(y, s, 5, w, power, rate, h) } else { self.run(y, s, d, w, power, rate, h) }
    }

    #[inline(always)]
    fn run(&mut self, y: &[C32], s: &[C32], d: usize, w: &[f32], power: &[f32], rate: f64, h: &mut Vec<C32>) {
        let n = y.len();
        let k = ((n as f64 / rate / KNOT).ceil() as usize).max(1) + 3;
        let step = n as f64 / (k - 3) as f64;
        let wd = 4 * d; let nu = k * d; let len = wd + 4; let col = 2 * len;
        self.ab.clear(); self.ab.resize(col * (nu + wd), 0.0);
        self.v.clear(); self.v.resize(2 * (nu + wd), 0.0);
        let start = |q: usize| if q == k - 3 { n } else { ((q as f64 * step).ceil() as usize).min(n) }; // first sample of interval q
        // where the middle of the interval's samples lies, 0..1 within the interval
        let middle = |q: usize| { let (a, b) = (start(q), start(q + 1)); (a, b, (a + b).saturating_sub(1) as f64 / 2.0 / step - q as f64) };
        for q in 0..k - 3 {
            let (a, b, mid) = middle(q);
            if a >= b { continue; }
            self.load(&y[a..b], &s[a * d..b * d], d, &w[a..b], step);
            let bas = basis(mid); let nl = (b - a).div_ceil(2).div_ceil(L);
            // products of two spline weights, as polynomials of degree 6: PAIRS across, powers down
            let mut pp = [[0f64; 10]; 7];
            for (o, (i, j)) in PAIRS.into_iter().enumerate() { for x in 0..4 { for z in 0..4 { pp[x + z][o] += bas[i][x] * bas[j][z]; } } }
            for t in 0..d {
                let sw = &self.sw[t * nl..(t + 1) * nl];
                let (re, im) = (total(moments::<4, false>(sw, &self.y[..nl], &self.pw)), total(moments::<4, true>(sw, &self.y, &self.pw)));
                for i in 0..4 {
                    let at = 2 * ((q + i) * d + t);
                    for p in 0..4 { self.v[at] += re[p] * bas[i][p]; self.v[at + 1] += im[p] * bas[i][p]; }
                }
                for u in 0..=t {
                    let su = &self.s[u * nl..(u + 1) * nl];
                    let re = mix(&total(moments::<7, false>(sw, su, &self.pw)), &pp);
                    let im = if t == u { [0.0; 10] } else { mix(&total(moments::<7, true>(sw, su, &self.pw)), &pp) };
                    add_block(&mut self.ab[q * d * col..(q + 4) * d * col], &re, &im, d, t, u);
                }
            }
        }
        let q = drift(k, (step / rate * 1e6).round() / 1e6);
        for j in 0..3 { for i in 0..k - j { for t in 0..d { self.ab[(i * d + t) * col + j * d] += q[j][i] / power[t] as f64; } } }
        solve_banded(&mut self.ab, &mut self.v, nu, wd, len);
        h.resize(n * d, C32::new(0.0, 0.0)); // every value is written below
        self.c.clear(); self.c.resize(d.div_ceil(L / 2), [[0.0; L]; 4]);
        for q in 0..k - 3 {
            let (a, b, mid) = middle(q); let bas = basis(mid);
            for t in 0..2 * d { for p in 0..4 { self.c[t / L][p][t % L] = (0..4).map(|i| self.v[2 * (q + i) * d + t] * bas[i][p]).sum::<f64>() as f32; } }
            evaluate(&mut h[a * d..b * d], &self.c, d, step);
        }
    }

    /// Lay out one interval's samples for `moments`.
    #[inline(never)]
    fn load(&mut self, y: &[C32], s: &[C32], d: usize, w: &[f32], step: f64) {
        let n = y.len(); let pairs = n.div_ceil(2); let nl = pairs.div_ceil(L); let per = 1.0 / step as f32;
        self.s.resize(d * nl, Fold::default()); self.sw.resize(d * nl, Fold::default());
        self.y.resize(nl, Fold::default()); self.pw.resize(nl, [[0.0; L]; 7]);
        let first = if n % 2 == 1 { 0.0 } else { 0.5 };
        for g in 0..nl {
            // the L samples from f on, and the L up to b
            let (f, b) = (n / 2 + g * L, pairs - (g * L).min(pairs));
            if f + L <= n && b >= L {
                self.group(g, nl, d, &y[f..f + L], &y[b - L..b], &s[f * d..(f + L) * d], &s[(b - L) * d..b * d], &w[f..f + L], &w[b - L..b]);
            } else { // the last few: fill up with zeros
                let z = C32::new(0.0, 0.0); let (cf, cb) = (n - f, b);
                self.pad.clear(); self.pad.resize(2 * L * (d + 1), z); let mut pad = std::mem::take(&mut self.pad); let mut wp = [[0f32; L]; 2];
                let (yp, sp) = pad.split_at_mut(2 * L);
                yp[..cf].copy_from_slice(&y[f..n]); yp[2 * L - cb..].copy_from_slice(&y[..b]);
                sp[..cf * d].copy_from_slice(&s[f * d..n * d]); sp[(2 * L - cb) * d..].copy_from_slice(&s[..b * d]);
                wp[0][..cf].copy_from_slice(&w[f..n]); wp[1][L - cb..].copy_from_slice(&w[..b]);
                self.group(g, nl, d, &yp[..L], &yp[L..], &sp[..L * d], &sp[L * d..], &wp[0], &wp[1]);
                self.pad = pad;
            }
            let p = &mut self.pw[g];
            p[0] = [1.0; L];
            for l in 0..L { p[1][l] = ((g * L + l) as f32 + first) * per; }
            for j in 2..7 { for l in 0..L { p[j][l] = p[j - 1][l] * p[1][l]; } }
        }
        if n % 2 == 1 { // the middle sample is in both halves: count it once
            for t in 0..d { let o = &mut self.sw[t * nl]; o.re_back[0] = 0.0; o.im_back[0] = 0.0; }
        }
    }

    /// Lay out L samples after the middle (f) and L before it (b, to be taken last to first).
    #[inline(always)]
    fn group(&mut self, g: usize, nl: usize, d: usize, yf: &[C32], yb: &[C32], sf: &[C32], sb: &[C32], wf: &[f32], wb: &[f32]) {
        let (yf, yb, sf, sb, wf, wb) = (&yf[..L], &yb[..L], &sf[..L * d], &sb[..L * d], &wf[..L], &wb[..L]);
        let o = &mut self.y[g];
        for l in 0..L { o.re[l] = yf[l].re; o.im[l] = yf[l].im; o.re_back[l] = yb[L - 1 - l].re; o.im_back[l] = yb[L - 1 - l].im; }
        for t in 0..d {
            let (mut o, mut x) = (Fold::default(), Fold::default());
            for l in 0..L { let c = sf[l * d + t]; o.re[l] = c.re; o.im[l] = c.im; }
            for l in 0..L { let c = sb[(L - 1 - l) * d + t]; o.re_back[l] = c.re; o.im_back[l] = c.im; }
            for l in 0..L { x.re[l] = o.re[l] * wf[l]; }
            for l in 0..L { x.im[l] = o.im[l] * wf[l]; }
            for l in 0..L { x.re_back[l] = o.re_back[l] * wb[L - 1 - l]; }
            for l in 0..L { x.im_back[l] = o.im_back[l] * wb[L - 1 - l]; }
            self.s[t * nl + g] = o; self.sw[t * nl + g] = x;
        }
    }
}

/// The strengths at each sample of one interval, from their cubics.
#[inline(never)]
fn evaluate(h: &mut [C32], c: &[[Lane; 4]], d: usize, step: f64) {
    let half = (h.len() / d).saturating_sub(1) as f32 / 2.0; let per = 1.0 / step as f32;
    for (m, h) in h.chunks_exact_mut(d).enumerate() {
        let x = (m as f32 - half) * per;
        for (h, c) in h.chunks_mut(L / 2).zip(c) {
            let mut o = c[3];
            for p in [2, 1, 0] { for l in 0..L { o[l] = fma(o[l], x, c[p][l]); } }
            for (t, h) in h.iter_mut().enumerate() { *h = C32::new(o[2 * t], o[2 * t + 1]); }
        }
    }
}

#[inline(always)]
fn four(x: &[f64]) -> [f64; 4] { [x[0], x[1], x[2], x[3]] }

/// Solve A x = v for Hermitian positive definite A; v becomes x. Column j of A's lower band is ab[2 * len * j..]: wd real parts
/// (the diagonal first) and zeros up to len, then the same for the imaginary parts; len is at least wd + 3, so that the loops
/// can take four numbers at a time. v: real and imaginary parts in turn. Both have wd zero columns to spare at the end.
#[inline(never)]
fn solve_banded(ab: &mut [f64], v: &mut [f64], n: usize, wd: usize, len: usize) {
    let col = 2 * len;
    for j in 0..n { // Cholesky, A = L L^H, in place, column by column
        let (this, next) = ab[j * col..(j + wd) * col].split_at_mut(col);
        let (re, im) = this.split_at_mut(len);
        let dj = re[0].max(1e-300).sqrt(); let inv = 1.0 / dj;
        for i in 0..wd { re[i] *= inv; im[i] *= inv; }
        re[0] = dj; im[0] = 0.0;
        for (c, to) in (1..wd).zip(next.chunks_exact_mut(col)) {
            // column j + c gets less L[j + c.., j] * conj(L[j + c, j])
            let (fr, fi) = (re[c], im[c]); let m = (wd - c).next_multiple_of(4);
            let (tr, ti) = to.split_at_mut(len);
            for (((tr, ti), lr), li) in tr[..m].chunks_exact_mut(4).zip(ti[..m].chunks_exact_mut(4)).zip(re[c..c + m].chunks_exact(4)).zip(im[c..c + m].chunks_exact(4)) {
                let (lr, li) = (four(lr), four(li)); let (mut x, mut y) = (four(tr), four(ti));
                for i in 0..4 { x[i] = fma64(-li[i], fi, fma64(-lr[i], fr, x[i])); }
                for i in 0..4 { y[i] = fma64(lr[i], fi, fma64(-li[i], fr, y[i])); }
                tr.copy_from_slice(&x); ti.copy_from_slice(&y);
            }
        }
        let (z, rest) = v[2 * j..2 * (j + wd)].split_at_mut(2); // and L z = v along the way
        z[0] *= inv; z[1] *= inv;
        for (i, r) in (1..wd).zip(rest.chunks_exact_mut(2)) { r[0] -= re[i] * z[0] - im[i] * z[1]; r[1] -= re[i] * z[1] + im[i] * z[0]; }
    }
    for j in (0..n).rev() { // L^H x = z
        let (re, im) = ab[j * col..(j + 1) * col].split_at(len);
        let (z, x) = v[2 * j..2 * (j + wd)].split_at_mut(2);
        for (i, x) in (1..wd).zip(x.chunks_exact(2)) { z[0] -= re[i] * x[0] + im[i] * x[1]; z[1] -= re[i] * x[1] - im[i] * x[0]; }
        z[0] /= re[0]; z[1] /= re[0];
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use num_complex::Complex;

    /// The plain version `fit` must agree with: sums over whole rows, sample by sample.
    #[derive(Default)]
    struct Reference { ab: Vec<Complex<f64>>, v: Vec<Complex<f64>>, bas: Vec<[f32; 4]>, at: Vec<u32> }

    impl Reference {
        fn fit_reference(&mut self, y: &[C32], s: &[C32], d: usize, w: &[f32], power: &[f32], rate: f64, h: &mut Vec<C32>) {
            let n = y.len();
            let k = ((n as f64 / rate / KNOT).ceil() as usize).max(1) + 3;
            let step = n as f64 / (k - 3) as f64;
            let wd = 4 * d; let nu = k * d;
            self.ab.clear(); self.ab.resize(wd * nu, Complex::new(0.0, 0.0)); // ab[band * nu + col], band = row - col
            self.v.clear(); self.v.resize(nu, Complex::new(0.0, 0.0));
            self.bas.clear(); self.bas.resize(n, [0.0; 4]); self.at.clear(); self.at.resize(n, 0);
            let mut row = vec![Complex::new(0f32, 0f32); wd];
            // sums are gathered per knot interval in single precision blocks, then added in double
            let mut blk = vec![Complex::new(0f32, 0f32); wd * wd]; let mut bv = vec![Complex::new(0f32, 0f32); wd]; let mut cur = usize::MAX;
            let flush = |q: usize, blk: &mut [Complex<f32>], bv: &mut [Complex<f32>], ab: &mut [Complex<f64>], v: &mut [Complex<f64>]| {
                for i in 0..wd {
                    v[q * d + i] += Complex::new(bv[i].re as f64, bv[i].im as f64); bv[i] = Complex::new(0.0, 0.0);
                    for j in 0..=i { let c = blk[i * wd + j]; ab[(i - j) * nu + q * d + j] += Complex::new(c.re as f64, c.im as f64); blk[i * wd + j] = Complex::new(0.0, 0.0); }
                }
            };
            for m in 0..n {
                let x0 = m as f64 / step; let q = (x0 as usize).min(k - 4); let x = (x0 - q as f64) as f32;
                if q != cur { if cur != usize::MAX { flush(cur, &mut blk, &mut bv, &mut self.ab, &mut self.v); } cur = q; }
                let x1 = 1.0 - x;
                let b = [x1 * x1 * x1 / 6.0, 2.0 / 3.0 - x * x + x * x * x / 2.0, 2.0 / 3.0 - x1 * x1 + x1 * x1 * x1 / 2.0, x * x * x / 6.0];
                self.bas[m] = b; self.at[m] = q as u32;
                let sm = &s[m * d..(m + 1) * d];
                for i in 0..4 { for t in 0..d { row[i * d + t] = sm[t] * b[i]; } }
                let wm = w[m]; let ym = y[m];
                for i in 0..wd {
                    let c = row[i].conj() * wm; bv[i] += c * ym;
                    let r = &mut blk[i * wd..i * wd + i + 1];
                    for j in 0..=i { r[j] += c * row[j]; }
                }
            }
            if cur != usize::MAX { flush(cur, &mut blk, &mut bv, &mut self.ab, &mut self.v); }
            let q = drift(k, (step / rate * 1e6).round() / 1e6);
            for j in 0..3 { for i in 0..k { if i + j < k { for t in 0..d { self.ab[(j * d) * nu + i * d + t] += q[j][i] / power[t] as f64; } } } }
            solve_banded(&mut self.ab, &mut self.v, nu, wd);
            h.clear(); h.resize(n * d, Complex::new(0.0, 0.0));
            for m in 0..n {
                let q = self.at[m] as usize; let b = self.bas[m];
                for t in 0..d {
                    let mut acc = Complex::new(0f64, 0f64);
                    for i in 0..4 { acc += self.v[(q + i) * d + t] * b[i] as f64; }
                    h[m * d + t] = Complex::new(acc.re as f32, acc.im as f32);
                }
            }
        }
    }

    /// Solve A x = v for Hermitian positive definite A given by its lower band (ab[band * n + col]); v becomes x.
    fn solve_banded(ab: &mut [Complex<f64>], v: &mut [Complex<f64>], n: usize, wd: usize) {
        // Cholesky, A = L L^H, in place, column by column
        for j in 0..n {
            let dj = ab[j].re.max(1e-300).sqrt(); ab[j] = Complex::new(dj, 0.0);
            let top = (wd - 1).min(n - 1 - j);
            for i in 1..=top { ab[i * n + j] = ab[i * n + j] / dj; }
            for c in 1..=top {
                // column j + c gets less L[j + c.., j] * conj(L[j + c, j])
                let f = ab[c * n + j].conj();
                for i in c..=top { let t = ab[i * n + j] * f; ab[(i - c) * n + j + c] -= t; }
            }
        }
        for j in 0..n { // L z = v
            let z = v[j] / ab[j].re; v[j] = z;
            let top = (wd - 1).min(n - 1 - j);
            for i in 1..=top { let t = ab[i * n + j] * z; v[j + i] -= t; }
        }
        for j in (0..n).rev() { // L^H x = z
            let top = (wd - 1).min(n - 1 - j); let mut z = v[j];
            for i in 1..=top { z -= ab[i * n + j].conj() * v[j + i]; }
            v[j] = z / ab[j].re;
        }
    }

    #[test]
    fn same_as_reference() {
        let mut z = 88172645463325252u64;
        let mut u = move || { z ^= z << 13; z ^= z >> 7; z ^= z << 17; (z >> 40) as f32 / (1u64 << 24) as f32 * 2.0 - 1.0 };
        let mut fit = PathFit::default(); let mut worst = 0f64;
        for (n, d) in [(1, 5), (7, 5), (119, 5), (300, 5), (301, 3), (60000, 5), (1234, 5), (1234, 1), (12800, 5), (48001, 5)] {
            let power = &[0.003f32, 0.6, 1.6, 1.1, 0.01][..d];
            let mut s: Vec<C32> = (0..n * d).map(|_| C32::new(u(), u()) * 1.2).collect();
            for m in 0..n { if m / 90 % 7 == 3 || m / 1000 % 9 == 4 { s[m * d..(m + 1) * d].fill(C32::new(0.0, 0.0)); } }
            let w: Vec<f32> = (0..n).map(|_| 10f32.powf(1.5 * u())).collect();
            // half made of the copies with strengths that drift, half noise
            let y: Vec<C32> = (0..n).map(|m| (0..d).map(|t| s[m * d + t] * C32::from_polar(power[t].sqrt(), m as f32 * 0.003 * (t as f32 - 1.5))).sum::<C32>() + C32::new(u(), u())).collect();
            let (mut a, mut b) = (vec![], vec![]);
            Reference::default().fit_reference(&y, &s, d, &w, power, 800.0, &mut a);
            fit.fit(&y, &s, d, &w, power, 800.0, &mut b);
            assert_eq!(a.len(), b.len());
            let rms = (a.iter().map(|x| x.norm_sqr() as f64).sum::<f64>() / a.len() as f64).sqrt();
            let err = a.iter().zip(&b).map(|(x, y)| (x - y).norm() as f64).fold(0.0, f64::max) / rms;
            println!("n = {n}, d = {d}: worst error {err:.2e} of rms");
            assert!(b.iter().all(|x| x.re.is_finite() && x.im.is_finite()) && err < 1e-4, "n = {n}, d = {d}: {err:e}");
            worst = worst.max(err);
        }
        println!("worst {worst:.2e}");
    }
}
