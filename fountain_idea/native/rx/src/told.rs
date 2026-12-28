//! The receiver given the place and the size, on 8 kHz of band: the yardstick, as modems.py and talk.told run it.
use crate::dsp::firwin;
use crate::recv::{Receiver, Stream};
use crate::C32;
use num_complex::Complex;
use tx::cpm::{Cpm, M, SPS};

/// 8 kHz band, the signal f Hz from the middle and starting at sample `start` -> the stream the receiver takes (4 kHz, filtered, tone 0 at 0 Hz).
/// The stream begins a quarter of a second before the signal.
pub fn front(y: &[C32], start: f64, f: f64) -> Stream { front_at(y, start, f, 2) }

/// step 2: every other sample (4 kHz); step 1: all (8 kHz), exactly as the Python receiver has it; step 5: 1,600 samples/s, as the whole-band receiver has it.
pub fn front_at(y: &[C32], start: f64, f: f64, step: usize) -> Stream {
    let fir = firwin(241, 285.0, 8000.0); let i0 = (start - 2000.0).round() as i64; let n = y.len() as i64 - i0; let pi = std::f64::consts::PI;
    let step = step as i64; let mut u = Vec::with_capacity((n / step) as usize);
    // mixing first: sample k of the mixed signal is y[i0 + k] * exp(-2 pi i f k / 8000)
    let rot: Vec<C32> = (0..241).map(|j| { let ph = -2.0 * pi * f * j as f64 / 8000.0; Complex::new(ph.cos() as f32, ph.sin() as f32) * fir[j] }).collect();
    for p in 0..(n / step) as usize {
        let k = step * p as i64 + if step == 5 { 0 } else { step - 1 }; let mut acc = Complex::new(0f32, 0f32);
        // sum over j of fir[j] * mixed[k - 120 + j]; the mixer's turn at k - 120 is taken out in front
        let base = i0 + k - 120;
        for j in 0..241 { let at = base + j as i64; if at >= 0 && at < y.len() as i64 { acc += y[at as usize] * rot[j]; } }
        let ph = -2.0 * pi * f * (k - 120) as f64 / 8000.0 + pi * (M as f64 - 1.0) / M as f64 * (k - 2000) as f64 / SPS as f64;
        u.push(acc * Complex::new(ph.cos() as f32, ph.sin() as f32));
    }
    if step == 5 { return Stream { u, rate: 1600.0, per_r: 2, origin: 401, lag_step: 1 }; } // as track.rs has it
    if step == 2 { Stream { u, rate: 4000.0, per_r: 5, origin: 1002, lag_step: 2 } } else { Stream { u, rate: 8000.0, per_r: 10, origin: 2005, lag_step: 4 } }
}

/// Cpm.tries
/// first: tries start no sooner than this, and keep to the same steps if that is before m.first. step: from one try to the next.
pub fn tries(m: &Cpm, first: f64, step: f64) -> Vec<f64> {
    let mut out = vec![]; let mut t = m.first; while t / step >= first { t /= step; }
    while t < m.seconds { out.push((t * m.rate).round() / m.rate); t *= step; }
    out.push(m.seconds); out
}

/// Cpm.receive on a stream cut off after `longest` seconds of signal: (body, seconds of signal needed).
pub fn receive(rx: &mut Receiver, m: &Cpm, st: &Stream, longest: f64, grow: bool) -> Option<(Vec<u8>, f64)> {
    let per = (8000.0 / st.rate) as usize; let have = (((longest + 0.264) * 8000.0).round() as usize / per).min(st.u.len());
    for t in tries(m, rx.first(m), rx.step) {
        let end = ((0.25 + t + 0.014) * 8000.0) as usize - 120;
        if (end + 120) / per > have { return None; }
        let begun = rx.begin(m, st, end / per, (t * m.rate).round() as usize, grow);
        if let Some(b) = rx.attempt(m, &begun, 10) { return Some((b, t)); }
    }
    None
}
