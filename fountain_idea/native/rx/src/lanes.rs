//! The same sums on several channels at once: L numbers side by side, one from each, in plain loops of fixed length that the compiler turns into vector instructions.
pub const L: usize = 4;
pub type Lanes = [f32; L];
/// Complex numbers, one from each channel: the real parts, then the imaginary parts.
#[derive(Clone, Copy)]
#[repr(C, align(16))]
pub struct Pair(pub Lanes, pub Lanes);

#[inline(always)]
pub fn zero() -> Pair { Pair([0.0; L], [0.0; L]) }
pub fn flat(v: &[Lanes]) -> &[f32] { v.as_flattened() }

/// L numbers in a register. On 64-bit ARM and x86 (where every processor has these instructions) said outright, as the compiler does not find them reliably by itself; elsewhere plain loops.
#[derive(Clone, Copy)]
pub struct V(Reg);

#[cfg(target_arch = "aarch64")]
use std::arch::aarch64::{float32x4_t as Reg, vaddq_f32, vfmaq_f32, vfmsq_f32, vmaxnmq_f32, vminnmq_f32, vmulq_f32, vsubq_f32};
#[cfg(target_arch = "x86_64")]
use std::arch::x86_64::{__m128 as Reg, _mm_add_ps, _mm_max_ps, _mm_min_ps, _mm_mul_ps, _mm_sub_ps};
#[cfg(not(any(target_arch = "aarch64", target_arch = "x86_64")))]
type Reg = Lanes;

/// One operation three ways: 64-bit ARM, x86, anything else (on x and y, or x, y and z, one number at a time).
macro_rules! op {
    ($(#[$doc:meta])* $name:ident($($v:ident),+): $arm:expr, $x86:expr, $plain:expr) => {
        $(#[$doc])*
        #[inline(always)]
        #[allow(unused_unsafe)]
        pub fn $name($($v: V),+) -> V {
            // safe: these instructions are part of the base set of both kinds of processor, and touch no memory
            #[cfg(target_arch = "aarch64")]
            { $(let $v = $v.0;)+ V(unsafe { $arm }) }
            #[cfg(target_arch = "x86_64")]
            { $(let $v = $v.0;)+ V(unsafe { $x86 }) }
            #[cfg(not(any(target_arch = "aarch64", target_arch = "x86_64")))]
            { let mut o = [0f32; L]; for l in 0..L { $(let $v = $v.0[l];)+ o[l] = $plain; } V(o) }
        }
    };
}
op!(add(x, y): vaddq_f32(x, y), _mm_add_ps(x, y), x + y);
op!(sub(x, y): vsubq_f32(x, y), _mm_sub_ps(x, y), x - y);
op!(mul(x, y): vmulq_f32(x, y), _mm_mul_ps(x, y), x * y);
op!(min(x, y): vminnmq_f32(x, y), _mm_min_ps(x, y), if x < y { x } else { y });
op!(max(x, y): vmaxnmq_f32(x, y), _mm_max_ps(x, y), if x > y { x } else { y });
op!(/// x + y z
    more(x, y, z): vfmaq_f32(x, y, z), _mm_add_ps(x, _mm_mul_ps(y, z)), x + y * z);
op!(/// x - y z
    less(x, y, z): vfmsq_f32(x, y, z), _mm_sub_ps(x, _mm_mul_ps(y, z)), x - y * z);

impl V {
    // safe: a register is L numbers of 32 bits, and any bits make a number
    #[inline(always)]
    pub fn of(v: &Lanes) -> V { V(unsafe { std::mem::transmute::<Lanes, Reg>(*v) }) }
    #[inline(always)]
    pub fn all(v: f32) -> V { V::of(&[v; L]) }
    #[inline(always)]
    pub fn lanes(self) -> Lanes { unsafe { std::mem::transmute::<Reg, Lanes>(self.0) } }
}

/// L complex numbers in registers.
#[derive(Clone, Copy)]
pub struct C(pub V, pub V);
impl C {
    #[inline(always)]
    pub fn of(p: &Pair) -> C { C(V::of(&p.0), V::of(&p.1)) }
    #[inline(always)]
    pub fn pair(self) -> Pair { Pair(self.0.lanes(), self.1.lanes()) }
    #[inline(always)]
    pub fn plus(self, b: C) -> C { C(add(self.0, b.0), add(self.1, b.1)) }
    #[inline(always)]
    pub fn minus(self, b: C) -> C { C(sub(self.0, b.0), sub(self.1, b.1)) }
    /// Times w, the same in every channel.
    #[inline(always)]
    pub fn turn(self, w: (f32, f32)) -> C { let (r, i) = (V::all(w.0), V::all(w.1)); C(less(mul(self.0, r), self.1, i), more(mul(self.0, i), self.1, r)) }
    #[inline(always)]
    pub fn power(self) -> V { more(mul(self.0, self.0), self.1, self.1) }
    /// self - i b and self + i b
    #[inline(always)]
    fn sides(self, b: C) -> (C, C) { (C(add(self.0, b.1), sub(self.1, b.0)), C(sub(self.0, b.1), add(self.1, b.0))) }
}

/// A small forward FFT whose size is a product of 2s, 3s and 4s, one pass for each.
pub struct Fft { pub n: usize, passes: Vec<(usize, usize, Vec<(f32, f32)>)> } // factor, transforms already interleaved, turns

impl Fft {
    pub fn new(factors: &[usize]) -> Fft {
        let n: usize = factors.iter().product(); let mut left = n; let mut s = 1; let mut passes = vec![];
        for &r in factors {
            let m = left / r; let turns = (0..m).flat_map(|p| (1..r).map(move |j| (p * j, left))).map(|(k, n)| { let ph = -2.0 * std::f64::consts::PI * k as f64 / n as f64; (ph.cos() as f32, ph.sin() as f32) }).collect();
            passes.push((r, s, turns)); left = m; s *= r;
        }
        Fft { n, passes }
    }

    /// a and b take turns holding the result: with an even number of passes it ends in a, otherwise in b; the other is overwritten.
    /// half: only the lowest quarter and the highest quarter of the result are wanted (the last factor must be 4).
    #[inline(always)]
    pub fn run(&self, a: &mut [Pair], b: &mut [Pair], half: bool) {
        let n = self.n; let (mut from, mut to) = (&mut a[..n], &mut b[..n]);
        for (i, (r, s, turns)) in self.passes.iter().enumerate() {
            let last = i + 1 == self.passes.len();
            match (r, last) {
                (2, _) => two(from, to, *s, turns), (3, _) => three(from, to, *s, turns), (_, false) => four::<true>(from, to, *s, turns),
                _ => if half { ends(from, to, *s) } else { four::<false>(from, to, *s, turns) } // the last pass has nothing to turn
            }
            std::mem::swap(&mut from, &mut to);
        }
    }
}

fn two(x: &[Pair], y: &mut [Pair], s: usize, w: &[(f32, f32)]) {
    let (a, b) = x.split_at(x.len() / 2);
    for (((a, b), y), &w) in a.chunks_exact(s).zip(b.chunks_exact(s)).zip(y.chunks_exact_mut(2 * s)).zip(w) {
        let (y0, y1) = y.split_at_mut(s);
        for q in 0..s { let (a, b) = (C::of(&a[q]), C::of(&b[q])); y0[q] = a.plus(b).pair(); y1[q] = a.minus(b).turn(w).pair(); }
    }
}

fn three(x: &[Pair], y: &mut [Pair], s: usize, w: &[(f32, f32)]) {
    let m = x.len() / 3; let (a, x) = x.split_at(m); let (b, c) = x.split_at(m); const H: f32 = 0.866_025_4;
    for ((((a, b), c), y), w) in a.chunks_exact(s).zip(b.chunks_exact(s)).zip(c.chunks_exact(s)).zip(y.chunks_exact_mut(3 * s)).zip(w.chunks_exact(2)) {
        let (y0, y) = y.split_at_mut(s); let (y1, y2) = y.split_at_mut(s);
        for q in 0..s {
            let (a, b, c) = (C::of(&a[q]), C::of(&b[q]), C::of(&c[q])); let (t, d) = (b.plus(c), b.minus(c)); let (half, h) = (V::all(0.5), V::all(H));
            let (u, v) = C(less(a.0, t.0, half), less(a.1, t.1, half)).sides(C(mul(d.0, h), mul(d.1, h)));
            y0[q] = a.plus(t).pair(); y1[q] = u.turn(w[0]).pair(); y2[q] = v.turn(w[1]).pair();
        }
    }
}

fn four<const TURN: bool>(x: &[Pair], y: &mut [Pair], s: usize, w: &[(f32, f32)]) {
    let m = x.len() / 4; let (a, x) = x.split_at(m); let (b, x) = x.split_at(m); let (c, d) = x.split_at(m);
    for (((((a, b), c), d), y), w) in a.chunks_exact(s).zip(b.chunks_exact(s)).zip(c.chunks_exact(s)).zip(d.chunks_exact(s)).zip(y.chunks_exact_mut(4 * s)).zip(w.chunks_exact(3)) {
        let (y0, y) = y.split_at_mut(s); let (y1, y) = y.split_at_mut(s); let (y2, y3) = y.split_at_mut(s);
        for q in 0..s {
            let (a, b, c, d) = (C::of(&a[q]), C::of(&b[q]), C::of(&c[q]), C::of(&d[q])); let (e, f, g) = (a.plus(c), a.minus(c), b.plus(d)); let (u, v) = f.sides(b.minus(d));
            let t = |c: C, w| if TURN { c.turn(w) } else { c };
            y0[q] = e.plus(g).pair(); y1[q] = t(u, w[0]).pair(); y2[q] = t(e.minus(g), w[1]).pair(); y3[q] = t(v, w[2]).pair();
        }
    }
}

/// The last pass of four, without the two middle quarters of the result.
fn ends(x: &[Pair], y: &mut [Pair], s: usize) {
    let (a, x) = x.split_at(s); let (b, x) = x.split_at(s); let (c, d) = x.split_at(s); let d = &d[..s]; let (y0, y) = y.split_at_mut(s); let y3 = &mut y[2 * s..3 * s];
    for q in 0..s { let (a, b, c, d) = (C::of(&a[q]), C::of(&b[q]), C::of(&c[q]), C::of(&d[q])); y0[q] = a.plus(c).plus(b.plus(d)).pair(); y3[q] = a.minus(c).sides(b.minus(d)).1.pair(); }
}
