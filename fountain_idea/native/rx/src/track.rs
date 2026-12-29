//! One signal that has been found: its own narrow stream cut from the band, and the tries to read it as it gets longer (talk.hear).
//! Told neither the size of the block nor its strength: each try takes a first look, asks which size the bits fit, and makes a full try when one is likely to succeed.
use crate::band::{Band, CH_RATE};
use crate::confirm::Found;
use crate::dsp::firwin;
use crate::recv::{worth, Receiver, Stream};
use crate::C32;
use num_complex::Complex;
use tx::cpm::M;
use tx::sizes::{model, SIZES};

const RATE: f64 = 1600.0; // the stream's samples per second: two per receiver sample
const ABSENT: f32 = 24.0; // a fit of the known runs over four seconds below this means nothing of ours is there (noise gives about 8, at most 16 or so)
const STILL: f32 = 1.2; // how far over its bar the second look must still be after 8 s
const LEAD: usize = 400; // stream samples before the signal starts

/// The band filter with the mixing to df Hz folded into its taps.
pub fn mixed(fir: &[f32], df: f64) -> Vec<C32> {
    let w = -2.0 * std::f64::consts::PI * df / CH_RATE; fir.iter().enumerate().map(|(j, &h)| { let ph = w * j as f64; Complex::new((ph.cos() * h as f64) as f32, (ph.sin() * h as f64) as f32) }).collect()
}

/// A narrow stream cut from one channel of the band, as far as the band now reaches: mixed to the signal's middle, filtered, every other sample, tone 0 at 0 Hz.
/// Stream sample LEAD sits on channel sample `start`, where the signal begins. taps: mixed(band_filter(), df). More is added to u, whose first sample is stream sample `from`.
pub fn feed(band: &Band, chan: usize, df: f64, start: i64, taps: &[C32], from: usize, u: &mut Vec<C32>) {
    let pi = std::f64::consts::PI; let half = (taps.len() / 2) as i64; let w = -2.0 * pi * df / CH_RATE; let ring = &band.ring[chan]; let keep = band.keep; let mut x = [Complex::new(0f32, 0f32); 128]; let nt = taps.len();
    loop {
        let p = (from + u.len()) as i64; let kc = start - 2 * LEAD as i64 + 2 * p; // channel sample this stream sample sits on
        if kc + half >= band.count as i64 { break; }
        let mut acc = Complex::new(0f32, 0f32);
        if kc - half >= 0 && (kc - half) as usize + keep > band.count {
            let a = (kc - half) as usize % keep;
            if a + nt <= keep { x[..nt].copy_from_slice(&ring[a..a + nt]); } else { let k = keep - a; x[..k].copy_from_slice(&ring[a..]); x[k..nt].copy_from_slice(&ring[..nt - k]); }
            let (mut re, mut im) = ([0f32; 4], [0f32; 4]);
            for (xc, tc) in x[..nt].chunks(4).zip(taps.chunks(4)) { for i in 0..xc.len() { re[i] += xc[i].re * tc[i].re - xc[i].im * tc[i].im; im[i] += xc[i].re * tc[i].im + xc[i].im * tc[i].re; } }
            acc = Complex::new((re[0] + re[1]) + (re[2] + re[3]), (im[0] + im[1]) + (im[2] + im[3]));
            let since = (kc - start) as f64; // channel samples since the signal began
            let ph = w * (since - half as f64) + pi * (M as f64 - 1.0) / M as f64 * since / 12.0; acc *= Complex::new(ph.cos() as f32, ph.sin() as f32);
        }
        u.push(acc);
    }
}

pub fn band_filter() -> Vec<f32> { firwin(97, 285.0, CH_RATE) }
pub const STREAM_RATE: f64 = RATE; pub const STREAM_LEAD: usize = LEAD;

pub struct Track {
    pub chan: usize, pub df: f64, pub start: usize, // channel, Hz from its middle, channel sample where the signal starts
    pub over: f32, pub seen: f64, pub noticed: f64, // noticed: seconds of signal that had arrived when the second look said yes
    st: Stream, pub rx: Receiver, pub cpu_full: f64,
    pub patient: bool, // make every try in turn even when more signal is already there (for repeatable tests); otherwise a try that comes late uses all there is, so a slow computer makes fewer tries

    t: f64, sizes: Vec<usize>, sure: u32, top: usize, block: usize, absent: u32, tuning: (f32, i32),
    verdict: Option<f32>, sure8: Option<bool>, // the second look's last word, and whether the size was settled after the first try past 8 s
    pub proof: Option<f32>, // how far over its bar the second look was after its full 8 s: a real signal keeps fitting
    pub body: Option<Vec<u8>>, pub size: usize, pub air: f64, pub dead: bool, pub tries: usize, pub full: usize, pub cpu: f64,
}

impl Track {
    pub fn new(f: &Found, noticed: f64) -> Track {
        let seen = f.secs as f64;
        Track { chan: f.chan, df: f.df, start: f.start.round() as usize, over: f.over, seen, noticed, st: Stream { u: vec![], rate: RATE, per_r: 2, origin: LEAD + 1, lag_step: 1 }, rx: Receiver::new(RATE), cpu_full: 0.0, patient: true,
                t: seen.max(model(SIZES[0]).first), sizes: SIZES.to_vec(), sure: 0, top: 0, block: 2, absent: 0, tuning: (0.0, 0), verdict: None, sure8: None, proof: None, body: None, size: 0, air: 0.0, dead: false, tries: 0, full: 0, cpu: 0.0 }
    }

    /// Has the signal gone? Looked at four seconds at a time, from 8 s on: after twelve seconds in which the known runs no longer fit, the track is given up.
    /// Only as far as the tries have got (t seconds), with the tuning of the last one: so the answer does not depend on how fast the computer is.
    pub fn still_there(&mut self, c: &crate::confirm::Runs, t: f64) {
        while (4 * (self.block + 1)) as f64 <= t {
            let Some(b) = c.present(&self.st.u, self.block, self.tuning.1, self.tuning.0) else { break };
            if crate::recv::debug() { eprintln!("PRESENT {} block {} fit {:.1}", self.start, self.block, b); }
            self.absent = if b < ABSENT { self.absent + 1 } else { 0 }; self.block += 1;
            if self.absent >= 3 { self.dead = true; break; }
        }
    }

    /// Is the block's size settled?
    pub fn sure(&self) -> bool { self.sizes.len() == 1 }

    /// Seconds of signal the stream holds so far.
    pub fn have(&self) -> f64 { self.st.u.len() as f64 / RATE - 0.25 }

    /// More of the stream has arrived.
    pub fn take(&mut self, more: &[C32]) { self.st.u.extend_from_slice(more); }

    /// Do what can now be done. True when the track is finished, one way or the other.
    pub fn run(&mut self, runs: &crate::confirm::Runs) -> bool {
        if let Some(o) = self.proof.take() { self.verdict = Some(o); }
        self.judge(); self.dead || self.advance(Some(runs))
    }

    /// If after its full 8 s the second look is no longer sure, and the size had not shown itself by then either, this was something else.
    /// Both are things of the signal's first 8 s, whenever they come to be known.
    fn judge(&mut self) {
        if let (Some(o), Some(sure)) = (self.verdict, self.sure8) { if o < STILL && !sure { self.dead = true; } self.verdict = None; }
    }

    /// Make the tries the stream is now long enough for. True when the track is finished, one way or the other.
    pub fn advance(&mut self, runs: Option<&crate::confirm::Runs>) -> bool {
        let big = model(*SIZES.last().unwrap());
        if self.tries == 0 && self.rx.loose > 0 && self.t <= model(SIZES[0]).first {
            // earlier tries, on the same steps
            let first = SIZES.iter().map(|&s| self.rx.first(&model(s))).fold(f64::MAX, f64::min); let st = self.rx.step;
            loop { let t = f64::min(self.t / st, self.t - st + 1.0); if t < first || t < self.seen { break; } self.t = t; }
        }
        while self.body.is_none() && !self.dead {
            let mut t = self.t; if t > big.seconds { self.dead = true; break; }
            if ((0.264 + t) * RATE) as usize > self.st.u.len() { break; }
            if !self.patient { let there = ((self.st.u.len() as f64 / RATE - 0.264) * big.rate).floor() / big.rate; if there > t { t = there.min(big.seconds); } }
            let c = std::time::Instant::now(); self.tries += 1;
            let n = (t * big.rate).round() as usize; let len = (((0.264 + t) * 8000.0) as usize - 120) / 5;
            let begun = self.rx.begin(&big, &self.st, len, n, true); let l = Receiver::first_bits(&big, &begun);
            let mut g: Vec<(f32, f64, usize)> = vec![]; let mut extra: Vec<(usize, [f64; 6])> = vec![]; let mut need: Vec<(usize, f64)> = vec![];
            for &s in &self.sizes { let m = model(s); if self.rx.first(&m) <= t && t <= m.seconds { let (a, b) = self.rx.fits(&m, &l); g.push((a, b, s)); need.push((s, self.rx.need(&m))); if crate::recv::debug() { extra.push((s, self.rx.last)); } } }
            g.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
            for &(fit, info, s) in g.iter().take(std::env::var("TOP").ok().and_then(|v| v.parse().ok()).unwrap_or(3)) {
                if worth(fit, info / need.iter().find(|n| n.0 == s).unwrap().1, s, self.rx.shared) { self.full += 1; let c = std::time::Instant::now(); let got = self.rx.attempt(&model(s), &begun, 10); self.cpu_full += c.elapsed().as_secs_f64(); if let Some(b) = got { self.body = Some(b); self.size = s; self.air = t; break; } }
            }
            self.tuning = begun.tuning; let was = self.sure();
            self.cpu += c.elapsed().as_secs_f64();
            if crate::recv::debug() { let st = &begun.state; eprintln!("TRY {} {:.1} t {:.2} g {:.1} {:.1} info {:.0} size {} strength {:.4} noise {:.4} read {}", self.start, self.df, t, g.get(0).map_or(0.0, |v| v.0), g.get(1).map_or(0.0, |v| v.0), g.get(0).map_or(0.0, |v| v.1), g.get(0).map_or(0, |v| v.2), st.mean_strength(), st.mean_noise(), self.body.is_some() as u8); eprintln!("FITS {} {:.3} {:.4} {:.4} {}", self.start, t, st.mean_strength(), st.mean_noise(), g.iter().map(|v| { let e = extra.iter().find(|e| e.0 == v.2).unwrap().1; format!("{}:{:.2}:{:.0}:{:.2}:{:.2}:{:.2}:{:.2}:{:.2}:{:.2}", v.2, v.0, v.1, e[0], e[1], e[2], e[3], e[4], e[5]) }).collect::<Vec<_>>().join(" ")); }
            if self.body.is_some() { break; }
            let mut wait = self.rx.step;
            if !g.is_empty() && g[0].0 > 10.0 && (g.len() < 2 || g[1].0 < 5.0) {
                // no doubt about the size, twice running: stop trying others, and don't look again until there could be enough
                self.sure = if self.sure > 0 && self.top == g[0].2 { self.sure + 1 } else { 1 }; self.top = g[0].2;
                if self.sure > 1 { self.sizes = vec![self.top]; wait = f64::max(wait, 0.8 * 0.7 * (8 * self.top + 24) as f64 / g[0].1); }
            }
            if self.sizes.len() == 1 && !g.is_empty() && g[0].1 > 2.0 * (8 * self.top + 24) as f64 { self.sizes = SIZES.to_vec(); self.sure = 0; wait = self.rx.step; } // it should have come by now: perhaps another size after all
            self.t = f64::max(t * wait, t + self.rx.step - 1.0);
            if t >= 8.0 && self.sure8.is_none() { self.sure8 = Some(self.sure() || was); self.judge(); }
            if let Some(r) = runs { if !self.dead { self.still_there(r, t); } }
        }
        self.body.is_some() || self.dead
    }
}
