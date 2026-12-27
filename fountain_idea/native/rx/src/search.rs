//! Finding new signals anywhere in the band, told nothing (find.py's first look, made to run on a stream).
//! Every frequency step and every time step: how well does the known run of five symbols fit here, judged against the power here? Those fits, each divided by what
//! is usual at that frequency lately, are added over the places where a frame starting here would have its runs, for the first .5, 1, 2, 4 and 8 s.
use crate::band::{Band, CH_RATE};
use crate::C32;
use num_complex::Complex;
use crate::lanes::{flat, zero, Fft, Lanes, Pair, C, L, V};
use crate::lanes as v;
use std::sync::mpsc::{channel, Receiver, Sender};
use std::sync::Arc;
use std::thread::JoinHandle;
use tx::cpm::M;

pub const WINDOWS: [f64; 5] = [0.5, 1.0, 2.0, 4.0, 8.0]; // seconds of signal looked at
pub const ODDS: f64 = 1e-6; // chance of a false first find, per place and window, on plain noise
static NONE: [u8; MOST * 96 * L] = [0; MOST * 96 * L];
const FRAME: usize = 72; // channel samples in a known run and its edges: 6 symbols
const SCALE: f32 = 3.0; // a fit is kept as a byte: this many steps per unit
const OVER: f32 = 8.0; // a spot this many times above its channel's usual level is cut down to that
const USUAL: f32 = 800.0; // search steps over which "usual" is averaged (1.5 s at the fine step)
const ENERGY: usize = 45; // energy bins within 1 kHz of the middle, where the channel is flat
const MOST: usize = 32; // steps handed out at a time

/// The signal at any moment (in symbols from its start) for symbols v, as wave() makes it but at any rate: phase in turns of 2 pi / M, before the steady turn is taken off.
fn phase(v: &[u8], u: f64) -> f64 {
    // symbol k's glide runs from k to k + 2; q(x) = (sin(pi (x - 1) / 2) + 1) / 2 of its step is done x symbols after it starts
    let mut ph = 0.0; let mut last = 0i64;
    for (k, &s) in v.iter().enumerate() {
        let x = u - k as f64; if x <= 0.0 { break; }
        let a = (2 * (s as i64 - last).rem_euclid(M as i64) - (M as i64 - 1)) as f64; last = s as i64;
        ph += a * if x >= 2.0 { 1.0 } else { ((std::f64::consts::PI * (x - 1.0) / 2.0).sin() + 1.0) / 2.0 };
    }
    ph
}

/// The known run as it arrives, averaged over the unknown symbols either side, `per` samples a symbol, `len` samples from the run's first glide; unit energy.
/// steady: with the steady turn that puts tone 0 at 0 Hz left in (every run then looks the same wherever it sits); otherwise centred on the middle of the tones.
pub fn pattern(per: f64, len: usize, steady: bool) -> Vec<C32> {
    let alike = [0u8, 3, 1, 1, 1]; let pi = std::f64::consts::PI; let mut t = vec![Complex::new(0f64, 0f64); len];
    for a in 0..M { for b in 0..M { for c in 0..M {
        let mut v = vec![0u8; 13]; v[4] = a as u8; v[5] = b as u8; v[6..11].copy_from_slice(&alike); v[11] = c as u8;
        for (j, o) in t.iter_mut().enumerate() {
            let u = 6.0 + j as f64 / per; let ph = pi / M as f64 * (phase(&v, u) + (M as f64 - 1.0) * u); *o += Complex::new(ph.cos(), ph.sin());
        }
    } } }
    if !steady { for (j, o) in t.iter_mut().enumerate() { let u = 6.0 + j as f64 / per; let ph = -pi * (M as f64 - 1.0) / M as f64 * u; *o *= Complex::new(ph.cos(), ph.sin()); } }
    let e: f64 = t.iter().map(|v| v.norm_sqr()).sum::<f64>().sqrt();
    t.iter().map(|v| Complex::new((v.re / e) as f32, (v.im / e) as f32)).collect()
}

/// x such that the sum of k unit exponential variables exceeds x with chance p (scipy.stats.gamma.isf(p, k)).
pub fn gamma_isf(p: f64, k: usize) -> f64 {
    let sf = |x: f64| { let (mut s, mut t) = (0.0, 1.0); for i in 0..k { if i > 0 { t *= x / i as f64; } s += t; } (-x).exp() * s };
    let (mut lo, mut hi) = (0.0, k as f64 + 40.0 + 12.0 * (k as f64).sqrt());
    for _ in 0..100 { let mid = 0.5 * (lo + hi); if sf(mid) > p { lo = mid } else { hi = mid } }
    0.5 * (lo + hi)
}

/// ln(x) for x in (0, 1], to about 1e-4: quick and plain enough for the compiler to do several at once.
#[inline(always)]
fn ln_fast(x: f32) -> f32 {
    let b = x.to_bits(); let e = ((b >> 23) as i32 - 127) as f32; let m = f32::from_bits((b & 0x007f_ffff) | 0x3f80_0000); // m in [1, 2)
    let y = (m - 1.0) / (m + 1.0); let y2 = y * y;
    e * std::f32::consts::LN_2 + 2.0 * y * (1.0 + y2 * (1.0 / 3.0 + y2 * (0.2 + y2 * (1.0 / 7.0))))
}

#[derive(Clone, Copy, Debug)]
pub struct Hit { pub step: usize, pub bin: usize, pub over: f32, pub window: usize }

/// What every channel's search needs and none changes.
struct Plan {
    ts: usize, nb: usize, alpha: f32,
    spec: Fft, part: Fft,       // a frame's spectrum; a third of the fine spectrum
    tmpl: [Vec<C32>; 3],        // the pattern, turned so that each third of the fine spectrum starts at 0 Hz
    order: Vec<(usize, usize)>, // comparisons that find the median
    edge: Vec<(usize, f32)>,    // where the 12 energy bins around each bin begin: whole bins and the part of one after that
    nrows: usize, start: Vec<usize>, upto: [usize; 5], need: [f32; 5],
}

/// What is remembered of L channels, which are worked on side by side: one number of each, then the next number of each. Groups do not touch each other, so any thread can work on any of them.
struct Group {
    chans: Vec<usize>,
    usual: Vec<Lanes>, // per bin: running mean of the fit
    rows: Vec<u8>,     // fits of the last nrows steps, a byte each, one step after another; the first MOST of them again at the end, so that any MOST steps are in one piece
    sums: Vec<u8>,     // for the last nrows places a frame may have started: its runs so far, added up as far as the last window that has passed, stopping at 255
}

/// Room to work in, one per thread.
struct Room { x: Vec<Pair>, held: Vec<Pair>, a: Vec<Pair>, b: Vec<Pair>, pw: Vec<Lanes>, e: Vec<Lanes>, cc: Vec<Lanes> }

/// Some steps for a thread to do on its channels, and the hits it hands back.
struct Job { step: usize, n: usize, x: Vec<Pair>, hits: Vec<Hit>, secs: f64 } // secs: how long the thread worked on it

struct Worker { jobs: Option<Sender<Job>>, done: Receiver<Job>, chans: Vec<Vec<usize>>, spare: Option<Job>, thread: Option<JoinHandle<()>> }

pub struct Search {
    pub ts: usize,         // channel samples per search step: 6 (twice a symbol) or 12
    pub nf: usize,         // FFT size: 192 (16.7 Hz steps) or 96
    pub nb: usize,         // bins used per channel: the middle half
    pub bins: usize,       // in all
    pub step: usize,       // steps done
    pub others: f64,       // seconds the other threads have worked
    plan: Arc<Plan>, mine: Vec<Group>, room: Room, workers: Vec<Worker>, // the calling thread does its share too
}

impl Search {
    /// lean: half the time and frequency steps, for small computers.
    pub fn new(band: &Band, lean: bool) -> Search { Search::spread(band, lean, 1) }

    /// The same, the channels shared out among this many threads, the caller's among them. The hits, and their order, do not depend on how many.
    pub fn spread(band: &Band, lean: bool, threads: usize) -> Search {
        let (ts, nf) = if lean { (12, 96) } else { (6, 192) }; let nb = nf / 2; let count = band.chans.len();
        let big = tx::sizes::model(*tx::sizes::SIZES.last().unwrap()); let per_sym = 12 / ts; // steps per symbol
        let start: Vec<usize> = big.starts.iter().map(|&s| s as usize * per_sym).filter(|&s| (s * ts + FRAME) as f64 <= WINDOWS[4] * CH_RATE).collect();
        let mut upto = [0; 5]; let mut need = [0f32; 5];
        for w in 0..5 { upto[w] = start.iter().filter(|&&s| (s * ts + FRAME) as f64 <= WINDOWS[w] * CH_RATE).count(); need[w] = gamma_isf(ODDS, upto[w]) as f32; }
        let nrows = start[start.len() - 1] + MOST;
        let per = nf as f64 / FRAME as f64; let edge = (0..nb).map(|b| { let p = (b as f64 - (nb / 2) as f64 + 0.5 * per) / per + (FRAME / 2) as f64 - 6.0 + 1e-9; (p as usize, p.fract() as f32) }).collect();
        let pat = pattern(12.0, FRAME, false); let tmpl = [0, 1, 2].map(|r| pat.iter().enumerate().map(|(j, v)| { let ph = -2.0 * std::f64::consts::PI * (r * j) as f64 / nf as f64; v.conj() * Complex::new(ph.cos() as f32, ph.sin() as f32) }).collect());
        let plan = Arc::new(Plan { ts, nb, spec: Fft::new(&[3, 3, 2, 4]), part: Fft::new(if lean { &[2, 4, 4] } else { &[4, 4, 4] }), tmpl, order: middle(ENERGY, ENERGY / 2), edge, alpha: 1.0 / (USUAL * 6.0 / ts as f32), nrows, start, upto, need });
        // every so-many-th group of channels to each thread, so that a busy stretch of the band is shared
        let all: Vec<Vec<usize>> = (0..count).collect::<Vec<_>>().chunks(L).map(|c| c.to_vec()).collect(); let threads = threads.clamp(1, all.len().max(1));
        let share = |t: usize| all.iter().skip(t).step_by(threads).map(|c| plan.group(c.clone())).collect::<Vec<Group>>();
        let workers = (1..threads).map(|t| {
            let mut groups = share(t); let plan = plan.clone(); let (jobs, inbox) = channel::<Job>(); let (outbox, done) = channel(); let chans = groups.iter().map(|g| g.chans.clone()).collect();
            let thread = std::thread::Builder::new().name("search".into()).spawn(move || {
                let mut room = plan.room();
                while let Ok(mut job) = inbox.recv() {
                    let len = job.x.len() / groups.len(); let t = std::time::Instant::now();
                    for (g, x) in groups.iter_mut().zip(job.x.chunks(len)) { plan.work(g, &mut room, x, job.step, job.n, &mut job.hits); }
                    job.secs = t.elapsed().as_secs_f64();
                    if outbox.send(job).is_err() { break; }
                }
            }).expect("no thread for the search");
            Worker { jobs: Some(jobs), done, chans, spare: Some(Job { step: 0, n: 0, x: vec![], hits: vec![], secs: 0.0 }), thread: Some(thread) }
        }).collect();
        Search { ts, nf, nb, bins: nb * count, step: 0, others: 0.0, mine: share(0), room: plan.room(), workers, plan }
    }

    pub fn hz(&self) -> f64 { CH_RATE / self.nf as f64 }
    /// Frequency of a bin, Hz from the middle of the input.
    pub fn freq(&self, band: &Band, bin: usize) -> f64 { band.freq[bin / self.nb] + (bin % self.nb) as f64 * self.hz() - CH_RATE / 4.0 }
    /// Channel sample at which a signal found at this step starts.
    pub fn sample(&self, step: usize) -> usize { step * self.ts }

    /// Work through every step the band now has samples for. Hits: places where a frame seems to start, with the window that showed it.
    pub fn run(&mut self, band: &Band, hits: &mut Vec<Hit>) {
        loop {
            let have = if band.count < FRAME { 0 } else { (band.count - FRAME) / self.ts + 1 };
            if have <= self.step { return; }
            let n = (have - self.step).min(MOST); let (k0, len) = (self.step * self.ts, (n - 1) * self.ts + FRAME); let first = hits.len();
            for w in self.workers.iter_mut() {
                let mut job = w.spare.take().unwrap(); job.step = self.step; job.n = n; job.x.resize(w.chans.len() * len, zero()); job.hits.clear();
                for (c, x) in w.chans.iter().zip(job.x.chunks_mut(len)) { samples(band, c, k0, x); }
                w.jobs.as_ref().unwrap().send(job).expect("a search thread is gone");
            }
            let mut x = std::mem::take(&mut self.room.x); x.resize(len, zero());
            for g in self.mine.iter_mut() { samples(band, &g.chans, k0, &mut x); self.plan.work(g, &mut self.room, &x, self.step, n, hits); }
            self.room.x = x;
            for w in self.workers.iter_mut() { let job = w.done.recv().expect("a search thread is gone"); hits.extend_from_slice(&job.hits); self.others += job.secs; w.spare = Some(job); }
            // in the order they could be known: by time, then window, then frequency
            let p = &self.plan; hits[first..].sort_unstable_by_key(|h| (h.step + p.start[p.upto[h.window] - 1], h.window, h.bin));
            self.step += n;
        }
    }
}

impl Drop for Search {
    fn drop(&mut self) { for w in self.workers.iter_mut() { w.jobs = None; if let Some(t) = w.thread.take() { let _ = t.join(); } } }
}

/// Samples of these channels from sample k0 on, side by side, in one piece.
fn samples(band: &Band, chans: &[usize], k0: usize, to: &mut [Pair]) {
    let a = k0 % band.keep; let one = to.len().min(band.keep - a);
    if chans.len() < L { to.fill(zero()); } // places in the group without a channel stay silent
    for (l, &c) in chans.iter().enumerate() {
        let ring = &band.ring[c]; for (o, v) in to.iter_mut().zip(ring[a..a + one].iter().chain(&ring[..])) { o.0[l] = v.re; o.1[l] = v.im; }
    }
}

/// Comparisons (smaller value to the first place, larger to the second) that leave the value of rank `want` among n in its place: Batcher's sorting network, less what that place does not need.
fn middle(n: usize, want: usize) -> Vec<(usize, usize)> {
    let mut all = vec![]; let full = n.next_power_of_two(); let mut p = 1;
    while p < full {
        let mut k = p;
        while k >= 1 {
            let mut j = k % p;
            while j + k < full { for i in 0..k { if (i + j) / (2 * p) == (i + j + k) / (2 * p) && i + j + k < n { all.push((i + j, i + j + k)); } } j += 2 * k; }
            k /= 2;
        }
        p *= 2;
    }
    let mut used = vec![false; n]; used[want] = true;
    let mut kept: Vec<_> = all.into_iter().rev().filter(|&(a, b)| { let u = used[a] || used[b]; if u { used[a] = true; used[b] = true; } u }).collect(); kept.reverse(); kept
}

/// Add rows of bytes to acc, stopping at 255: twice as many at a time as with wider numbers, and exact wherever the sum stays below 255.
#[inline(always)]
fn add(acc: &mut [u8], rows: [&[u8]; 4]) {
    let n = acc.len(); let [a, b, c, d] = rows; let (a, b, c, d) = (&a[..n], &b[..n], &c[..n], &d[..n]);
    for i in 0..n { acc[i] = acc[i].saturating_add(a[i]).saturating_add(b[i]).saturating_add(c[i]).saturating_add(d[i]); }
}

/// How well the pattern fits (cc) against the power there (e), over what is usual, as a byte.
fn bytes(cc: &[f32], e: &[f32], alpha: f32, usual: &mut [f32], out: &mut [u8]) {
    for (((o, u), &cc), &e) in out.iter_mut().zip(usual).zip(cc).zip(e) {
        let r = (FRAME as f32 * cc / (e + 1e-20)).min(0.999); let l = -11.0 * ln_fast(1.0 - r);
        let was = *u; *u = was + alpha * (l - was);
        *o = (l / was.max(1.0) * SCALE + 0.5) as u8;
    }
}

/// Samples times pattern, into a; those past its end fold back onto its start.
#[inline(always)]
fn fold(x: &[Pair], t: &[C32], a: &mut [Pair]) {
    let n = a.len(); let put = |x: &Pair, t: &C32| C::of(x).turn((t.re, t.im));
    for ((o, x), t) in a.iter_mut().zip(x).zip(t) { *o = put(x, t).pair(); }
    for (x, t) in x[n..].chunks(n).zip(t[n..].chunks(n)) { for ((o, x), t) in a.iter_mut().zip(x).zip(t) { *o = C::of(o).plus(put(x, t)).pair(); } }
}

impl Plan {
    fn group(&self, chans: Vec<usize>) -> Group { let row = self.nb * L; Group { chans, usual: vec![[1.0; L]; self.nb], rows: vec![0; (self.nrows + MOST) * row], sums: vec![0; self.nrows * row] } }

    fn room(&self) -> Room { Room { x: vec![], held: vec![zero(); FRAME], a: vec![zero(); FRAME], b: vec![zero(); FRAME], pw: vec![[0.0; L]; FRAME], e: vec![[0.0; L]; self.nb], cc: vec![[0.0; L]; self.nb] } }

    /// n steps of a group of channels, from this step on; x: their samples from the first step's first.
    fn work(&self, g: &mut Group, r: &mut Room, x: &[Pair], step: usize, n: usize, hits: &mut Vec<Hit>) {
        let wide = self.nb * L;
        for i in 0..n {
            self.fits(r, &x[i * self.ts..i * self.ts + FRAME]); let row = ((step + i) % self.nrows) * wide;
            bytes(flat(&r.cc), flat(&r.e), self.alpha, g.usual.as_flattened_mut(), &mut g.rows[row..row + wide]);
            if row < MOST * wide { g.rows.copy_within(row..row + wide, self.nrows * wide + row); }
        }
        self.look(g, step, n, hits);
    }

    /// One frame: how much of the pattern is in it at every bin (cc), and the power there (e).
    fn fits(&self, r: &mut Room, x: &[Pair]) {
        let Room { held, a, b, pw, e, cc, .. } = r; let mut x: &[Pair] = &x[..FRAME];
        a.copy_from_slice(x); self.spec.run(a, b, false); // four passes: the result is back in a
        for (p, v) in pw.iter_mut().zip(a.iter()) { *p = C::of(v).power().lanes(); }
        // anything far above what is usual across this channel at this moment is cut down to 8 times that: narrow signals of other kinds, mostly
        let cap = self.median(pw).map(|m| OVER * m / std::f32::consts::LN_2); let top = pw.iter().fold(V::all(0.0), |m, p| v::max(m, V::of(p))).lanes();
        if (0..L).any(|l| top[l] > cap[l]) {
            // the part above the cap, back as samples (real and imaginary parts changing places turns the FFT round), is taken away
            for (v, p) in a.iter_mut().zip(pw.iter_mut()) {
                let mut o = zero(); for l in 0..L { let g = if p[l] > cap[l] { (1.0 - (cap[l] / p[l]).sqrt()) / FRAME as f32 } else { 0.0 }; o.0[l] = v.1[l] * g; o.1[l] = v.0[l] * g; p[l] = p[l].min(cap[l]); } *v = o;
            }
            self.spec.run(a, b, false);
            for ((h, x), v) in held.iter_mut().zip(x).zip(a.iter()) { for l in 0..L { h.0[l] = x.0[l] - v.1[l]; h.1[l] = x.1[l] - v.0[l]; } }
            x = held;
        }
        // the fine spectrum of frame times pattern, every third bin at a time
        let n = self.part.n; let half = n / 4; // bins wanted either side of 0 Hz, in each third
        for (r, t) in self.tmpl.iter().enumerate() {
            fold(x, t, &mut a[..n]);
            self.part.run(&mut a[..n], &mut b[..n], true); // three passes: the result is in b
            for k in 0..2 * half { cc[3 * k + r] = C::of(&b[(k + n - half) % n]).power().lanes(); }
        }
        self.near(pw, e);
    }

    /// The median, in each channel, of the energy bins in the middle.
    fn median(&self, pw: &[Lanes]) -> Lanes {
        let mut mid = [[0f32; L]; ENERGY]; let (lo, hi) = mid.split_at_mut(ENERGY / 2); lo.copy_from_slice(&pw[FRAME - ENERGY / 2..]); hi.copy_from_slice(&pw[..ENERGY - ENERGY / 2]);
        for &(a, b) in &self.order { let (x, y) = (V::of(&mid[a]), V::of(&mid[b])); mid[a] = v::min(x, y).lanes(); mid[b] = v::max(x, y).lanes(); }
        mid[ENERGY / 2]
    }

    /// Power within 267 Hz of each bin: 12 energy bins centred on it.
    fn near(&self, pw: &[Lanes], e: &mut [Lanes]) {
        let mut p = [[0f32; L]; FRAME]; let (lo, hi) = p.split_at_mut(FRAME / 2); lo.copy_from_slice(&pw[FRAME / 2..]); hi.copy_from_slice(&pw[..FRAME / 2]);
        let four: [Lanes; FRAME] = std::array::from_fn(|i| if i + 3 < FRAME { v::add(v::add(V::of(&p[i]), V::of(&p[i + 1])), v::add(V::of(&p[i + 2]), V::of(&p[i + 3]))).lanes() } else { [0.0; L] });
        let twelve: [Lanes; FRAME] = std::array::from_fn(|i| if i + 11 < FRAME { v::add(v::add(V::of(&four[i]), V::of(&four[i + 4])), V::of(&four[i + 8])).lanes() } else { [0.0; L] });
        for (e, &(i, f)) in e.iter_mut().zip(&self.edge) { let (a, b) = (V::of(&twelve[i]), V::of(&twelve[i + 1])); *e = v::more(a, v::sub(b, a), V::all(f)).lanes(); }
    }

    /// Add the fits where a frame starting some time ago would have its runs, for n steps of now; report the places over the bar.
    /// Each window begins with the one before it, so only the runs it has more of are added, to the sum kept since that one passed.
    fn look(&self, g: &mut Group, step: usize, n: usize, hits: &mut Vec<Hit>) {
        let wide = self.nb * L; let end = step + n; let mut had = 0;
        for w in 0..5 {
            let more = &self.start[had..self.upto[w]]; let last = more[more.len() - 1]; if end <= last { return; }
            let bar = (self.need[w] * SCALE) as u16; let low = bar.min(254) as u8; let mut t0 = step.saturating_sub(last);
            while t0 < end - last {
                let from = t0 % self.nrows; let n = (end - last - t0).min(self.nrows - from); // in two pieces where the ring ends
                let row = |i: usize| match more.get(i) { Some(&s) => { let a = (t0 + s) % self.nrows * wide; &g.rows[a..a + n * wide] } None => &NONE[..n * wide] };
                let acc = &mut g.sums[from * wide..(from + n) * wide]; if w == 0 { acc.fill(0); }
                for i in (0..more.len()).step_by(4) { add(acc, [row(i), row(i + 1), row(i + 2), row(i + 3)]); }
                for (i, _) in acc.chunks(64).enumerate().filter(|a| a.1.iter().fold(0u8, |m, &x| m.max(x)) > low) {
                    // something may be over: add those again without the stop at 255
                    for j in (i * 64..acc.len().min(i * 64 + 64)).filter(|&j| acc[j] > low) {
                        let (t, b) = (t0 + j / wide, j % wide); let v: u16 = self.start[..self.upto[w]].iter().map(|&s| g.rows[(t + s) % self.nrows * wide + b] as u16).sum();
                        if v > bar { hits.push(Hit { step: t, bin: g.chans[b % L] * self.nb + b / L, over: v as f32 / (self.need[w] * SCALE), window: w }); }
                    }
                }
                t0 += n;
            }
            had = self.upto[w];
        }
    }
}
