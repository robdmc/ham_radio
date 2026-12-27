//! The turbo decoder: two 8-state soft decoders that pass each other what they have learnt (gmsk.py: siso, Code.soft).
use tx::code::Code;

/// ln(1 + exp(-d)) for d >= 0, within 0.002: a polynomial that reaches 0, flat, at d = 6.3. No branches or tables, so it runs on several at once.
#[inline(always)]
fn bump(d: f32) -> f32 {
    let t = (6.3 - d).max(0.0);
    let q = t * t;
    q * ((C0 + C1 * t) + C2 * q)
}
const C0: f32 = (0.36388798 / (6.3 * 6.3)) as f32;
const C1: f32 = (-1.13606012 / (6.3 * 6.3 * 6.3)) as f32;
const C2: f32 = (1.46550283 / (6.3 * 6.3 * 6.3 * 6.3)) as f32;

/// log(exp(a) + exp(b)), within 0.002.
#[inline(always)]
pub fn lse(a: f32, b: f32) -> f32 { a.max(b) + bump((a - b).abs()) }

/// Four numbers handled together. All the work is in these few loops, which the compiler turns into single instructions.
type Four = [f32; 4];
#[inline(always)]
fn each(a: Four, b: Four, f: impl Fn(f32, f32) -> f32) -> Four {
    let mut o = [0f32; 4];
    for i in 0..4 { o[i] = f(a[i], b[i]); }
    o
}
#[inline(always)]
fn add(a: Four, b: Four) -> Four { each(a, b, |x, y| x + y) }
#[inline(always)]
fn sub(a: Four, b: Four) -> Four { each(a, b, |x, y| x - y) }
#[inline(always)]
fn lse4(a: Four, b: Four) -> Four { each(a, b, lse) }

/// Takes the largest off all eight.
#[inline(always)]
fn level(a: Four, b: Four) -> (Four, Four) {
    let m = each(a, b, f32::max);
    let m = [m[0].max(m[1]).max(m[2].max(m[3])); 4];
    (sub(a, m), sub(b, m))
}
/// Only differences between states matter, so level() is needed only now and then, to keep the numbers small.
const LEVEL: usize = 8;

/// The trellis (tx::code), as used below. State s = 4 r0 + 2 r1 + r2, j = s >> 1; f is the bit shifted in: s goes to 4 f + j.
/// The message bit is f^r1^r2, the parities f^r0^r2 and f^r0^r1^r2. So flipping f flips all three, and so does flipping r2:
/// a branch's metric is h[j] if f == r2 and -h[j] if not, and there are only four different ones.
#[inline(always)]
fn metrics(lu: f32, p0: f32, p1: f32) -> Four {
    add(add([0.5 * lu, -0.5 * lu, 0.5 * lu, -0.5 * lu], [0.5 * p0, 0.5 * p0, -0.5 * p0, -0.5 * p0]), [0.5 * p1, -0.5 * p1, -0.5 * p1, 0.5 * p1])
}

/// Working space: for each bit, what is known of the state before it from the bits before (a), and of the state after it from
/// the bits after (b), up to a constant; even states and odd ones.
pub struct Siso { a_even: Vec<Four>, a_odd: Vec<Four>, b_even: Vec<Four>, b_odd: Vec<Four> }

impl Siso {
    pub fn new() -> Siso { Siso { a_even: vec![], a_odd: vec![], b_even: vec![], b_odd: vec![] } }

    /// Soft values (log odds of 0) of message bits lu and parities p0, p1 -> improved ones for all three, everything included.
    /// `out_p` None: only the message bits are filled in.
    pub fn run(&mut self, lu: &[f32], p0: &[f32], p1: &[f32], out_u: &mut [f32], out_p: Option<(&mut [f32], &mut [f32])>) {
        let n = lu.len();
        for v in [&mut self.a_even, &mut self.a_odd, &mut self.b_even, &mut self.b_odd] { v.resize(n, [0.0; 4]); }
        recurse([lu, p0, p1], [&mut self.a_even, &mut self.a_odd], [&mut self.b_even, &mut self.b_odd]);
        let (l, a, b) = ([lu, p0, p1], [&self.a_even[..], &self.a_odd[..]], [&self.b_even[..], &self.b_odd[..]]);
        match out_p {
            Some((q0, q1)) => outputs::<true>(l, a, b, &mut out_u[..n], q0, q1),
            None => outputs::<false>(l, a, b, &mut out_u[..n], &mut [], &mut []),
        }
    }
}

/// Fills in a, first bit to last, and b, last to first. Each step has to wait for the one before it, but the two directions
/// do not wait for each other: done side by side they take hardly longer than one.
#[inline(never)]
fn recurse(l: [&[f32]; 3], a: [&mut [Four]; 2], b: [&mut [Four]; 2]) {
    let n = l[0].len();
    let [lu, p0, p1] = l.map(|x| &x[..n]);
    let ([a_even, a_odd], [b_even, b_odd]) = (a.map(|x| &mut x[..n]), b.map(|x| &mut x[..n]));
    let (mut e, mut o) = ([0.0, -1e9, -1e9, -1e9], [-1e9f32; 4]); // starts in state 0
    let (mut x, mut y) = ([0f32; 4], [0f32; 4]); // ends in any
    for i in 0..n {
        let k = n - 1 - i;
        if i % LEVEL == 0 { (e, o) = level(e, o); (x, y) = level(x, y); }
        (a_even[i], a_odd[i]) = (e, o);
        (b_even[k], b_odd[k]) = (x, y);

        let h = metrics(lu[i], p0[i], p1[i]);
        let low = lse4(add(e, h), sub(o, h)); // states 0..4 next
        let high = lse4(sub(e, h), add(o, h)); // states 4..8
        e = [low[0], low[2], high[0], high[2]];
        o = [low[1], low[3], high[1], high[3]];

        let h = metrics(lu[k], p0[k], p1[k]);
        let (low, high) = ([x[0], y[0], x[1], y[1]], [x[2], y[2], x[3], y[3]]);
        x = lse4(add(low, h), sub(high, h));
        y = lse4(sub(low, h), add(high, h));
    }
}

/// Outputs from what is known of the states before (a) and after (b) each bit, even and odd ones. Every bit by itself, so the compiler does several bits at once.
#[inline(never)]
fn outputs<const PARITY: bool>(l: [&[f32]; 3], a: [&[Four]; 2], b: [&[Four]; 2], out_u: &mut [f32], q0: &mut [f32], q1: &mut [f32]) {
    let n = out_u.len();
    let ([lu, p0, p1], [a_even, a_odd], [b_even, b_odd]) = (l.map(|x| &x[..n]), a.map(|x| &x[..n]), b.map(|x| &x[..n]));
    let (q0, q1) = if PARITY { (&mut q0[..n], &mut q1[..n]) } else { (q0, q1) };
    for i in 0..n {
        let (e, o, x, y) = (&a_even[i], &a_odd[i], &b_even[i], &b_odd[i]);
        let h = metrics(lu[i], p0[i], p1[i]);
        // the 16 branches, two by two: v has f == r2, w f != r2
        let v0 = lse(e[0] + x[0], o[0] + x[2]) + h[0];
        let v1 = lse(e[1] + y[0], o[1] + y[2]) + h[1];
        let v2 = lse(e[2] + x[1], o[2] + x[3]) + h[2];
        let v3 = lse(e[3] + y[1], o[3] + y[3]) + h[3];
        let w0 = lse(e[0] + x[2], o[0] + x[0]) - h[0];
        let w1 = lse(e[1] + y[2], o[1] + y[0]) - h[1];
        let w2 = lse(e[2] + x[3], o[2] + x[1]) - h[2];
        let w3 = lse(e[3] + y[3], o[3] + y[1]) - h[3];
        // each output: the four of these where the bit is 0 against the four where it is 1
        out_u[i] = lse(lse(v0, v2), lse(w1, w3)) - lse(lse(w0, w2), lse(v1, v3));
        if PARITY {
            q0[i] = lse(lse(v0, v1), lse(w2, w3)) - lse(lse(w0, w1), lse(v2, v3));
            q1[i] = lse(lse(v0, v3), lse(w1, w2)) - lse(lse(w0, w3), lse(v1, v2));
        }
    }
}

/// Working space for one decode; reusable.
pub struct Turbo { siso: Siso, a: Vec<f32>, b: Vec<f32>, t: Vec<f32>, e1: Vec<f32>, tmp: Vec<f32>, tp: Vec<f32> }

impl Turbo {
    pub fn new() -> Turbo { Turbo { siso: Siso::new(), a: vec![], b: vec![], t: vec![], e1: vec![], tmp: vec![], tp: vec![] } }

    /// l: soft values of the 5k coded bits; ext: what the second decoder told the first last time (k values, updated).
    /// full: believed values of all 5k (filled in). Code.soft.
    pub fn soft(&mut self, code: &Code, l: &[f32], ext: &mut [f32], rounds: usize, full: &mut [f32]) {
        let k = code.k; let perm = &code.perm;
        for v in [&mut self.a, &mut self.b, &mut self.t, &mut self.e1, &mut self.tmp, &mut self.tp] { v.clear(); v.resize(k, 0.0); }
        let (sys, rest) = l.split_at(k); let (p1, p2) = rest.split_at(2 * k);
        let (f_t, f_rest) = full.split_at_mut(k); let (f_a, f_b) = f_rest.split_at_mut(2 * k);
        let (fa0, fa1) = f_a.split_at_mut(k); let (fb0, fb1) = f_b.split_at_mut(k);
        for _ in 0..rounds {
            for i in 0..k { self.tmp[i] = sys[i] + ext[i]; }
            self.siso.run(&self.tmp, &p1[..k], &p1[k..], &mut self.a, Some((&mut *fa0, &mut *fa1)));
            for i in 0..k { self.e1[i] = self.a[i] - sys[i] - ext[i]; }
            for i in 0..k { let j = perm[i] as usize; self.tp[i] = sys[j] + self.e1[j]; }
            self.siso.run(&self.tp, &p2[..k], &p2[k..], &mut self.b, Some((&mut *fb0, &mut *fb1)));
            for i in 0..k { self.t[perm[i] as usize] = self.b[i]; }
            for i in 0..k { ext[i] = self.t[i] - sys[i] - self.e1[i]; }
        }
        f_t.copy_from_slice(&self.t);
    }

    /// One pass of each decoder, alone, on the same soft values: (first's view of the message bits minus the input, second's likewise). For talk.fits.
    pub fn halves(&mut self, code: &Code, l: &[f32], a: &mut Vec<f32>, b: &mut Vec<f32>) {
        let k = code.k; let perm = &code.perm;
        a.clear(); a.resize(k, 0.0); b.clear(); b.resize(k, 0.0); self.tp.clear(); self.tp.resize(k, 0.0); self.tmp.clear(); self.tmp.resize(k, 0.0);
        let (sys, rest) = l.split_at(k); let (p1, p2) = rest.split_at(2 * k);
        self.siso.run(sys, &p1[..k], &p1[k..], a, None);
        for i in 0..k { a[i] -= sys[i]; }
        for i in 0..k { self.tp[i] = sys[perm[i] as usize]; }
        self.siso.run(&self.tp, &p2[..k], &p2[k..], &mut self.tmp, None);
        for i in 0..k { b[perm[i] as usize] = self.tmp[i]; }
        for i in 0..k { b[i] -= sys[i]; }
    }
}

/// How many bits' worth of information soft values claim to carry (gmsk.known_bits).
pub fn known_bits(x: &[f32]) -> f64 {
    let mut s = 0f64;
    for &v in x {
        let p = 1.0 / (1.0 + (v.abs().min(40.0) as f64).exp());
        s += 1.0 + if p > 0.0 { p * p.log2() } else { 0.0 } + (1.0 - p) * (1.0 - p).log2();
    }
    s
}

#[cfg(test)]
mod tests {
    use super::*;
    use tx::code::{NXT, OUT};

    struct Rand(u64);
    impl Rand {
        fn uniform(&mut self) -> f64 {
            self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17;
            ((self.0 >> 11) as f64 + 0.5) / (1u64 << 53) as f64
        }
        fn normal(&mut self) -> f64 { (-2.0 * self.uniform().ln()).sqrt() * (std::f64::consts::TAU * self.uniform()).cos() }
    }

    fn lse_exact(a: f64, b: f64) -> f64 { a.max(b) + (-(a - b).abs()).exp().ln_1p() }

    /// gmsk.py's siso, line by line, exact: [message, parity 0, parity 1].
    fn siso_reference(l: [&[f32]; 3]) -> [Vec<f64>; 3] {
        let n = l[0].len();
        let g = |i: usize, s: usize, u: usize| {
            let bits = [u, OUT[s][u][0] as usize, OUT[s][u][1] as usize];
            (0..3).map(|j| (0.5 - bits[j] as f64) * l[j][i] as f64).sum::<f64>()
        };
        let mut a = vec![[-1e9f64; 8]; n + 1];
        a[0][0] = 0.0;
        for i in 0..n {
            for s in 0..8 {
                if a[i][s] < -1e8 { continue; }
                for u in 0..2 { let t = NXT[s][u] as usize; a[i + 1][t] = lse_exact(a[i + 1][t], a[i][s] + g(i, s, u)); }
            }
            let m = a[i + 1].iter().cloned().fold(f64::MIN, f64::max);
            a[i + 1].iter_mut().for_each(|v| *v -= m);
        }
        let mut b = [0f64; 8];
        let mut out = [vec![0.0; n], vec![0.0; n], vec![0.0; n]];
        for i in (0..n).rev() {
            let (mut c, mut m) = ([-1e9f64; 8], [[-1e9f64; 2]; 3]);
            for s in 0..8 {
                for u in 0..2 {
                    let v = b[NXT[s][u] as usize] + g(i, s, u);
                    c[s] = lse_exact(c[s], v);
                    for (j, x) in [u, OUT[s][u][0] as usize, OUT[s][u][1] as usize].into_iter().enumerate() { m[j][x] = lse_exact(m[j][x], v + a[i][s]); }
                }
            }
            let top = c.iter().cloned().fold(f64::MIN, f64::max);
            for s in 0..8 { b[s] = c[s] - top; }
            for j in 0..3 { out[j][i] = m[j][0] - m[j][1]; }
        }
        out
    }

    /// Random message through the real trellis, as noisy soft values (clipped to +-clip); a share of the parities unknown (0).
    fn noisy(r: &mut Rand, k: usize, sigma: f64, unknown: f64, clip: f64) -> [Vec<f32>; 3] {
        let mut l = [vec![0f32; k], vec![0f32; k], vec![0f32; k]];
        let mut s = 0;
        for i in 0..k {
            let u = (r.uniform() < 0.5) as usize;
            for (j, x) in [u as u8, OUT[s][u][0], OUT[s][u][1]].into_iter().enumerate() {
                let y = 1.0 - 2.0 * x as f64 + sigma * r.normal();
                let hide = j > 0 && r.uniform() < unknown;
                l[j][i] = if hide { 0.0 } else { (2.0 * y / (sigma * sigma)).clamp(-clip, clip) as f32 };
            }
            s = NXT[s][u] as usize;
        }
        l
    }

    #[test]
    fn lse_close_to_exact() {
        let mut worst = 0f64;
        for i in 0..200_000 {
            let d = i as f32 * 1e-4;
            for (a, b) in [(d, 0.0), (0.0, d)] { worst = worst.max((lse(a, b) as f64 - lse_exact(a as f64, b as f64)).abs()); }
        }
        println!("lse: worst error {worst:.5}");
        assert!(worst < 0.002);
        assert_eq!(lse(-1e9, 3.0), 3.0);
    }

    #[test]
    fn siso_close_to_exact() {
        let mut r = Rand(0x9E37_79B9_7F4A_7C15);
        let mut siso = Siso::new();
        println!("noise unknown  clip | bits wrong |   worst    mean | sign flips");
        for clip in [40.0, 400.0] {
            for sigma in [0.2, 0.5, 0.8, 1.2, 2.0, 4.0] {
                for unknown in [0.0, 0.5, 0.9, 1.0] {
                    let (mut worst, mut sum, mut count, mut flips, mut wrong) = (0f64, 0f64, 0usize, 0usize, 0f64);
                    // the working space is kept between sizes, as in the receiver
                    for k in [1, 5, 88, 2000, 280, 8216] {
                        let l = noisy(&mut r, k, sigma, unknown, clip);
                        let want = siso_reference([&l[0], &l[1], &l[2]]);
                        let mut got = [vec![0f32; k], vec![0f32; k], vec![0f32; k]];
                        let [u, p, q] = &mut got;
                        siso.run(&l[0], &l[1], &l[2], u, Some((p, q)));
                        let mut alone = vec![0f32; k];
                        siso.run(&l[0], &l[1], &l[2], &mut alone, None);
                        for i in 0..k {
                            for (g, w) in (0..3).map(|j| (got[j][i], want[j][i])).chain([(alone[i], want[0][i])]) {
                                let e = (g as f64 - w).abs();
                                worst = worst.max(e); sum += e; count += 1;
                                flips += (w.abs() > 1.0 && g as f64 * w <= 0.0) as usize;
                            }
                            wrong += 1.0 / (1.0 + want[0][i].abs().exp());
                        }
                    }
                    println!("{sigma:5} {unknown:7} {clip:5} | {:9.2}% | {worst:.5} {:.5} | {flips}", 100.0 * wrong / 10590.0, sum / count as f64);
                    assert!(worst < 0.05 && flips == 0);
                }
            }
        }
    }
}
