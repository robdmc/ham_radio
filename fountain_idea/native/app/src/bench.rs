//! A speed test that needs nothing but this program: it makes a band with our signals in it, receives it, and says whether this machine is fast enough.
//! The band is made a twentieth of a second at a time and never held whole; the time spent making it is not counted.
use crate::C32;
use num_complex::Complex;
use std::f64::consts::PI;
use std::time::{Duration, Instant};
use tx::npr::Rng;
use tx::sizes::{model, SIZES};

const USAGE: &str = "usage: fountain bench [--rate HZ] [--secs N] [--signals N] [--snr DB[,DB...]] [--lean] [--threads N] [--seed N] [--live] [--each]
  --rate     samples per second, which is the width of band received: 48000, 96000, 192000 (the default) or 384000
  --secs     seconds of band to make and receive (120)
  --signals  how many signals to put in it (24)
  --snr      their strengths in dB against the noise in 3 kHz, used in turn (-9,-6,0)
  --lean     the coarser search, for small computers
  --threads  threads that read the signals found (one less than the machine has cores)
  --seed     another number makes another band; the same number always the same one (1)
  --live     feed the band no faster than the clock, as a radio would, and report how far behind the receiver falls
  --each     also list every signal";

const PER: usize = 8;       // taps of the interpolating filter per input sample
const PATH: usize = 8;      // the second path's delay in samples at 8 kHz: 1 ms
const SPREAD: f64 = 1.0;    // Doppler spread in Hz (twice the standard deviation of the paths' shifts)
const ENOUGH: f64 = 0.8;    // share of a core, or of all cores, that may be in use
const NEAR_T: f64 = 0.05; const NEAR_F: f64 = 40.0; // how far a signal found may be from where it was put in

fn uniform(r: &mut Rng) -> f64 { (r.next_u64() >> 11) as f64 / (1u64 << 53) as f64 }

/// Two independent normal draws, as one complex number of mean power 2.
fn normal(r: &mut Rng) -> Complex<f64> { let a = (-2.0 * (1.0 - uniform(r)).ln()).sqrt(); Complex::from_polar(a, 2.0 * PI * uniform(r)) }

/// A signal as put in: when it starts (sample of the band), where (Hz from the middle), how strong.
#[derive(Clone)]
struct Put { at: usize, f: f64, snr: f64, size: usize, body: Vec<u8>, seed: u64 }

/// Choose times, frequencies, sizes and contents: 800 Hz apart or not on the air together, within the middle 85% of the band.
fn place(fs: f64, secs: f64, count: usize, snrs: &[f64], rng: &mut Rng) -> Option<Vec<Put>> {
    let sizes: Vec<usize> = SIZES.iter().copied().filter(|s| (12..=128).contains(s)).collect(); let mut put: Vec<Put> = vec![]; let mut tries = 0;
    while put.len() < count {
        tries += 1; if tries > 10_000 + 1000 * count { return None; }
        let size = sizes[rng.integers(0, sizes.len() as i64) as usize]; let long = model(size).seconds; let last = secs - long - 1.5; if last <= 1.0 { return None; }
        let t = 1.0 + (last - 1.0) * uniform(rng); let f = (uniform(rng) - 0.5) * 0.85 * fs;
        if put.iter().any(|p| { let q = p.at as f64 / fs; (p.f - f).abs() < 800.0 && t < q + model(p.size).seconds + 1.0 && q < t + long + 1.0 }) { continue; }
        put.push(Put { at: (t * fs) as usize, f, snr: snrs[put.len() % snrs.len()], size, body: rng.bytes(size), seed: rng.next_u64() });
    }
    put.sort_by_key(|p| p.at); Some(put)
}

/// The signal at 8 kHz after two fading paths of equal mean power, the second 1 ms later. Its mean power is then set to 1, so that its strength is what was asked for.
fn faded(p: &Put) -> Vec<C32> {
    let w = model(p.size).send(&p.body); let mut rng = Rng::new(p.seed as u128); let mut y = vec![Complex::new(0f64, 0f64); w.len() + PATH];
    for late in [0, PATH] {
        // a path's gain: eight turning vectors, each with its own random strength, phase and speed
        for _ in 0..8 {
            let mut g = normal(&mut rng); let turn = Complex::from_polar(1.0, 2.0 * PI * SPREAD / 2.0 * normal(&mut rng).re / 8000.0);
            for (o, x) in y[late..].iter_mut().zip(&w) { *o += g * Complex::new(x.re as f64, x.im as f64); g *= turn; }
        }
    }
    let k = (w.len() as f64 / y.iter().map(|v| v.norm_sqr()).sum::<f64>()).sqrt(); y.iter().map(|v| Complex::new((v.re * k) as f32, (v.im * k) as f32)).collect()
}

/// White noise, cheap enough for a small computer: each value picked at random from a table of normal ones.
struct Noise { table: Vec<f32>, state: u64 }

impl Noise {
    /// power: mean of |x|^2
    fn new(power: f64, rng: &mut Rng) -> Noise {
        let half: Vec<f64> = (0..1024).flat_map(|_| { let v = normal(rng); [v.re, v.im] }).collect(); // the other half is these with the sign turned
        let k = (power / 2.0 / (half.iter().map(|v| v * v).sum::<f64>() / half.len() as f64)).sqrt();
        Noise { table: half.iter().map(|v| (v * k) as f32).chain(half.iter().map(|v| (-v * k) as f32)).collect(), state: rng.next_u64() }
    }

    fn fill(&mut self, x: &mut [C32]) {
        for two in x.chunks_mut(2) {
            self.state = self.state.wrapping_add(0x9e3779b97f4a7c15); let mut z = self.state; // splitmix64
            z = (z ^ z >> 30).wrapping_mul(0xbf58476d1ce4e5b9); z = (z ^ z >> 27).wrapping_mul(0x94d049bb133111eb); z ^= z >> 31;
            for v in two { *v = Complex::new(self.table[z as usize & 4095], self.table[(z >> 12) as usize & 4095]); z >>= 24; }
        }
    }
}

/// The band, made piece by piece. A signal's waveform exists only while it is on the air.
struct Maker { fs: f64, up: usize, taps: Vec<[f32; PER]>, put: Vec<Put>, next: usize, on: Vec<(Put, Vec<C32>, f64)>, noise: Noise, done: usize, total: usize }

impl Maker {
    fn new(fs: f64, secs: f64, put: Vec<Put>, rng: &mut Rng) -> Maker {
        // from 8 kHz to the band's rate: an odd number of taps, so that the delay is a whole number of samples and can be taken out
        let up = (fs / 8000.0).round() as usize; let h = rx::band::lowpass(PER * up - 1, 1000.0, 7000.0, fs);
        let taps = (0..up).map(|p| std::array::from_fn(|q| h.get(p + up * (PER - 1 - q)).map_or(0.0, |v| v * up as f32))).collect();
        Maker { fs, up, taps, put, next: 0, on: vec![], noise: Noise::new(fs / 3000.0, rng), done: 0, total: (secs * fs) as usize } // noise in 3 kHz has power 1
    }

    /// The next n samples (fewer at the end, none after it).
    fn piece(&mut self, n: usize) -> Vec<C32> {
        let n = n.min(self.total - self.done); let mut x = vec![Complex::new(0f32, 0f32); n]; self.noise.fill(&mut x); let (a, b) = (self.done, self.done + n); let early = PER / 2 * self.up - 1;
        while self.next < self.put.len() && self.put[self.next].at - early < b {
            let p = self.put[self.next].clone(); let mut w = vec![Complex::new(0f32, 0f32); PER - 1]; w.extend(faded(&p)); w.extend([Complex::new(0f32, 0f32); PER - 1]);
            let level = 10f64.powf(p.snr / 20.0); self.on.push((p, w, level)); self.next += 1;
        }
        for (p, w, level) in &self.on {
            let from = p.at - early; let first = a.max(from); let last = b.min(from + (w.len() - (PER - 1)) * self.up); if first >= last { continue; }
            // the turning vector is set afresh for each piece, from the time since the signal began
            let mut turn = Complex::from_polar(*level, 2.0 * PI * (p.f * (first as f64 - p.at as f64) / self.fs).fract()); let step = Complex::from_polar(1.0, 2.0 * PI * p.f / self.fs);
            for (m, o) in (first - from..).zip(&mut x[first - a..last - a]) {
                let (mut re, mut im) = (0f32, 0f32); for (v, h) in w[m / self.up..][..PER].iter().zip(&self.taps[m % self.up]) { re += v.re * h; im += v.im * h; }
                *o += Complex::new(re, im) * Complex::new(turn.re as f32, turn.im as f32); turn *= step;
            }
        }
        let up = self.up; self.on.retain(|(p, w, _)| p.at - early + (w.len() - (PER - 1)) * up > b); self.done = b; x
    }
}

/// What Linux says about this process and machine; nothing elsewhere.
fn peak_mb() -> Option<f64> { let s = std::fs::read_to_string("/proc/self/status").ok()?; s.lines().find(|l| l.starts_with("VmHWM:"))?.split_whitespace().nth(1)?.parse::<f64>().ok().map(|k| k / 1024.0) }
fn machine() -> Option<String> { std::fs::read_to_string("/proc/device-tree/model").ok().map(|s| s.trim_end_matches('\0').trim().to_string()).filter(|s| !s.is_empty()) }

struct Asked { rate: f64, secs: f64, signals: usize, snrs: Vec<f64>, lean: bool, threads: usize, seed: u64, live: bool, each: bool, pad: rx::pad::Pad }

fn asked(args: &[String], cores: usize) -> Result<Asked, String> {
    fn num<T: std::str::FromStr>(name: &str, v: Option<&String>) -> Result<T, String> { let v = v.ok_or(format!("{name} needs a value"))?; v.trim().parse().map_err(|_| format!("{name}: cannot read \"{v}\"")) }
    let mut a = Asked { rate: 192_000.0, secs: 120.0, signals: 24, snrs: vec![-9.0, -6.0, 0.0], lean: false, threads: cores.saturating_sub(1).max(1), seed: 1, live: false, each: false, pad: rx::pad::Pad::default() }; let mut i = 0;
    while i < args.len() {
        let (name, v) = (args[i].as_str(), args.get(i + 1)); i += 2;
        match name {
            "--rate" => a.rate = num(name, v)?, "--secs" => a.secs = num(name, v)?, "--signals" => a.signals = num(name, v)?, "--threads" => a.threads = num(name, v)?, "--seed" => a.seed = num(name, v)?, "--pad" => a.pad = num(name, v)?,
            "--snr" => a.snrs = v.ok_or("--snr needs a value")?.split(',').map(|s| num(name, Some(&s.to_string()))).collect::<Result<_, _>>()?,
            "--lean" => { a.lean = true; i -= 1; } "--live" => { a.live = true; i -= 1; } "--each" => { a.each = true; i -= 1; }
            _ => return Err(format!("{name}: not known")),
        }
    }
    if ![48_000.0, 96_000.0, 192_000.0, 384_000.0].contains(&a.rate) { return Err("--rate must be 48000, 96000, 192000 or 384000".into()); }
    if !(20.0..=86_400.0).contains(&a.secs) { return Err("--secs must be at least 20: a signal lasts 16 s".into()); }
    if a.snrs.iter().any(|s| !s.is_finite()) { return Err("--snr: not a number".into()); }
    if a.threads == 0 { return Err("--threads must be at least 1".into()); }
    Ok(a)
}

pub fn run(args: &[String]) {
    let cores = std::thread::available_parallelism().map_or(1, |n| n.get());
    if args.iter().any(|a| a == "--help" || a == "-h") { println!("{USAGE}"); return; }
    let a = asked(args, cores).unwrap_or_else(|e| { eprintln!("{e}\n{USAGE}"); std::process::exit(2) }); let fs = a.rate; let mut rng = Rng::new(a.seed as u128);
    let Some(put) = place(fs, a.secs, a.signals, &a.snrs, &mut rng) else { eprintln!("no room for {} signals in {} s of {} kHz: ask for fewer, or for more seconds", a.signals, a.secs, fs / 1e3); std::process::exit(2) };
    println!("Making and receiving {} s of a {} kHz wide band with {} signals in it (seed {}), {} search, {} reading thread{}{}.", a.secs, fs / 1e3, put.len(), a.seed, if a.lean { "lean" } else { "full" }, a.threads, if a.threads == 1 { "" } else { "s" }, if a.live { ", at the speed of the clock" } else { "" });
    let mut maker = Maker::new(fs, a.secs, put.clone(), &mut rng); let n = (fs / 20.0) as usize; let mut r = rx::whole::Whole::new(fs, -0.45 * fs, 0.45 * fs, a.lean, a.threads); r.pad = a.pad;

    // live: the band is made ahead of time on a thread of its own, so that only the receiver can cause a delay. Otherwise in turn with the receiver, so as not to take a core from it.
    let mut ahead = None; let mut inline = None;
    if a.live { let (tx, rx) = std::sync::mpsc::sync_channel(20); std::thread::spawn(move || loop { let x = maker.piece(n); let end = x.is_empty(); if tx.send(x).is_err() || end { break; } }); std::thread::sleep(Duration::from_millis(500)); ahead = Some(rx); } else { inline = Some(maker); }
    let (mut secs, mut single, mut lag, mut late) = (0f64, 0f64, 0f64, 0f64); let mut seen = 0; let begin = Instant::now(); let mut told = 0;
    loop {
        let x = match (&ahead, &mut inline) { (Some(q), _) => q.recv().unwrap_or_default(), (_, Some(m)) => m.piece(n), _ => vec![] }; if x.is_empty() { break; }
        secs += x.len() as f64 / fs;
        if a.live { let early = secs - begin.elapsed().as_secs_f64(); if early > 0.0 { std::thread::sleep(Duration::from_secs_f64(early)); } }
        let c = Instant::now(); r.push(&x); single += c.elapsed().as_secs_f64();
        if a.live {
            let now = begin.elapsed().as_secs_f64(); lag = lag.max(now - secs);
            for h in &r.heard[seen..] { if h.block.is_some() { late = late.max(now - h.t - h.air); } } seen = r.heard.len();
        }
        if secs as usize / 10 > told { told = secs as usize / 10; if std::io::IsTerminal::is_terminal(&std::io::stderr()) { eprint!("\r{secs:.0} s done, {:.0} s taken ", begin.elapsed().as_secs_f64()); } }
    }
    let c = Instant::now(); r.settle(); let tail = c.elapsed().as_secs_f64(); let wall = begin.elapsed().as_secs_f64(); let reading = r.reading();
    if told > 0 && std::io::IsTerminal::is_terminal(&std::io::stderr()) { eprint!("\r{:40}\r", ""); }

    // set what was received against what was put in: the same signal if it starts at the same time and place
    let near = |t: f64, f: f64, p: &Put| (t - p.at as f64 / fs).abs() < NEAR_T && (f - p.f).abs() < NEAR_F;
    let mut used = vec![false; r.heard.len()]; let mut used_live = vec![false; r.live.len()]; let (mut found, mut read, mut wrong) = (0, 0, 0); let (mut dt, mut df) = (0f64, 0f64); let mut by: Vec<(f64, [usize; 3])> = vec![];
    for p in &put {
        let k = (0..r.heard.len()).filter(|&k| !used[k] && near(r.heard[k].t, r.heard[k].f, p)).max_by_key(|&k| r.heard[k].block.is_some()); let mut row = [1, 0, 0]; let mut say = "not found".to_string();
        if let Some(k) = k {
            used[k] = true; let h = &r.heard[k]; row[1] = 1; let (t, f) = (h.t - p.at as f64 / fs, h.f - p.f); dt = dt.max(t.abs()); df = df.max(f.abs()); say = format!("found {:+.4} s {:+.1} Hz off, ", t, f);
            match &h.block { Some(b) if *b == p.body => { row[2] = 1; say += &format!("read after {:.1} s of it", h.air); } Some(_) => { wrong += 1; say += "read wrongly"; } None => say += "not read" }
        } else if let Some(k) = (0..r.live.len()).find(|&k| { let l = &r.live[k]; !used_live[k] && near(r.band.time(l.start as f64), r.band.freq[l.chan] + l.df, p) }) { used_live[k] = true; row[1] = 1; say = "found, not read by the end".into(); }
        found += row[1]; read += row[2]; match by.iter_mut().find(|b| b.0 == p.snr) { Some(b) => for i in 0..3 { b.1[i] += row[i]; }, None => by.push((p.snr, row)) }
        if a.each { println!("  {:8.3} s {:+10.1} Hz {:5} dB {:3} bytes: {say}", p.at as f64 / fs, p.f, p.snr, p.size); }
    }
    wrong += r.heard.iter().zip(&used).filter(|(h, u)| !**u && h.block.is_some()).count(); let extra = used.iter().chain(&used_live).filter(|u| !**u).count();

    println!("\nSignals\n  put in           {}\n  found            {found}\n  read correctly   {read}\n  read wrongly     {wrong}{}\n  extra tracks     {extra} (followed for a while, but not one of the signals put in)", put.len(), if wrong > 0 { "  (this should be 0: something is broken)" } else { "" });
    by.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap()); for (s, v) in &by { println!("  at {s} dB: {} put in, {} found, {} read", v[0], v[1], v[2]); }
    if found > 0 { println!("  starts right to within {dt:.3} s, frequencies to within {df:.1} Hz"); }

    let other = (single - r.clock[0] - r.clock[1] - r.clock[2]).max(0.0); let helpers = r.search.others; let all = single + reading + helpers;
    println!("\nComputing for {secs:.0} s of band ({wall:.1} s by the clock{})", if a.live { "" } else { ", making the band included" });
    for (name, s) in [("splitting into channels", r.clock[0]), ("search", r.clock[1]), ("second looks", r.clock[2]), ("passing signals on", other), ("these, on one core", single), ("search, its helper threads", helpers), ("reading, on any core", reading), ("everything", all)] { println!("  {name:24} {s:7.2} s   {:.3} of one core", s / secs); }
    println!("\nMachine\n  {}{cores} core{}", machine().map_or(String::new(), |m| format!("{m}, ")), if cores == 1 { "" } else { "s" });
    if let Some(m) = peak_mb() { println!("  most memory used: {m:.0} MB"); }
    if std::path::Path::new("/.dockerenv").exists() { println!("  running in a container: these speeds are those of the computer it runs on"); }
    if a.live { println!("\nLive\n  furthest behind the clock: {lag:.2} s\n  longest wait for a signal to be read, once enough of it had come in: {late:.2} s (about 0.1 is usual)\n  left to do when the band ended: {tail:.2} s"); }

    let (one, whole) = (single / secs, all / secs); let room = ENOUGH * cores as f64; let behind = a.live && (lag > 1.0 || late > 3.0);
    println!("\n{}: this machine {} {} kHz in real time with the {} search. The one-core part takes {one:.2} of a core (limit {ENOUGH}), everything {whole:.2} of {cores} (limit {room:.1}){}.{}",
        if one < ENOUGH && whole < room && !behind { "YES" } else { "NO" }, if one < ENOUGH && whole < room && !behind { "can keep up with" } else { "cannot safely keep up with" }, fs / 1e3, if a.lean { "lean" } else { "full" },
        if behind { ", and it fell behind the clock" } else { "" }, if one < ENOUGH && whole < room && !behind { "" } else { match (a.lean, fs > 48_000.0) { (false, true) => " Try --lean, or a smaller --rate.", (false, false) => " Try --lean.", (true, true) => " Try a smaller --rate.", _ => "" } });
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The band comes out the same however it is cut into pieces, with the noise and the signal as strong as asked for.
    #[test]
    fn band_made() {
        let (fs, secs) = (48_000.0, 20.0); let mut rng = Rng::new(3); let put = place(fs, secs, 1, &[6.0], &mut rng).unwrap(); let (at, long) = (put[0].at, model(put[0].size).seconds);
        let make = |put: Vec<Put>, n: usize| { let mut m = Maker::new(fs, secs, put, &mut Rng::new(4)); let mut all = vec![]; loop { let x = m.piece(n); if x.is_empty() { return all; } all.extend(x); } };
        let power = |x: &[C32]| x.iter().map(|v| v.norm_sqr() as f64).sum::<f64>() / x.len() as f64;
        let (a, b, none) = (make(put.clone(), 2400), make(put, 3334), make(vec![], 2400)); assert_eq!(a.len(), (fs * secs) as usize);
        assert!(a.iter().zip(&b).all(|(a, b)| (a - b).norm() < 1e-3));
        assert!((power(&none) / (fs / 3000.0) - 1.0).abs() < 0.01);
        let only: Vec<C32> = a.iter().zip(&none).map(|(a, b)| a - b).collect(); let end = at + (long * fs) as usize;
        assert!((power(&only[at..end]) / 10f64.powf(0.6) - 1.0).abs() < 0.02, "{}", power(&only[at..end])); assert!(power(&only[..at - 48]) < 1e-6 && power(&only[end + 96..]) < 1e-6);
    }
}
