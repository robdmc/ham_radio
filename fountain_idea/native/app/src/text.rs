//! Text in, signal out, and back: the compressor, the block, the mask and the modem joined up as explore/talk.py does it.
//!
//! A text is compressed by a model that has read the example contacts (qso.txt) and then every message of this contact so far, sent or received,
//! in order. The code is padded with zeros to the next size in SIZES (the code never ends in a zero byte, and missing bytes are read as zeros, so
//! nothing needs to mark where it ends) and masked. A page is no different from a contact's first message.
use crate::wav::Wav;
use num_complex::Complex;
use squeeze::{Model, Tables};
use std::io::Write;
use std::path::{Path, PathBuf};
use tx::sizes::{mask, model, SIZES};
type C32 = Complex<f32>;

// ---------------------------------------------------------------- text and blocks

/// A text ready to send.
#[derive(Debug)]
pub struct Packed {
    pub text: String,   // as the other end will see it
    pub bytes: usize,   // compressed
    pub block: Vec<u8>, // padded and masked: what Cpm::send takes
}

#[derive(Debug, PartialEq)]
pub enum Trouble {
    /// This many bytes compressed: more than the largest block holds.
    TooLong(usize),
    /// Not a block of a size in use, or one no text gives (all zeros).
    NotText,
}

impl std::fmt::Display for Trouble {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        match self {
            Trouble::TooLong(n) => write!(f, "{n} bytes after compression, and the largest block holds {}", SIZES[SIZES.len() - 1]),
            Trouble::NotText => write!(f, "not a text of ours"),
        }
    }
}

/// Text to block. `m` remembers the text, as the other end will on receiving it: keep a copy from before to go back to if it never arrives. On an error `m` is as it was.
pub fn pack(m: &mut Model, text: &str) -> Result<Packed, Trouble> {
    let mut after = m.clone(); let mut block = after.send(text); let bytes = block.len();
    let size = *SIZES.iter().find(|&&s| s >= bytes).ok_or(Trouble::TooLong(bytes))?;
    *m = after; block.resize(size, 0);
    Ok(Packed { text: squeeze::tidy(text), bytes, block: mask(&block) })
}

/// Block to text. Only for blocks whose checksum passed, as all those from rx are; `m` remembers the text.
/// If the sender's model had read something else than `m`, the text is nonsense and nothing here can tell: the checksum covers the block, not what the models have read.
pub fn unpack(m: &mut Model, block: &[u8]) -> Result<String, Trouble> {
    if !SIZES.contains(&block.len()) { return Err(Trouble::NotText); }
    let code = mask(block); if code.iter().all(|&b| b == 0) { return Err(Trouble::NotText); }
    Ok(m.take(&code))
}

/// The compressor as at the start of every contact. dir: where model.bin and qso.txt are; both ends need the same two files. plain: without the example contacts.
pub fn fresh(dir: &Path, plain: bool) -> std::io::Result<Model> {
    let named = |f: &str| { let p = dir.join(f); move |e: std::io::Error| std::io::Error::new(e.kind(), format!("{}: {e}", p.display())) };
    let mut m = Model::new(Tables::load(&dir.join("model.bin")).map_err(named("model.bin"))?);
    if !plain { for l in std::fs::read_to_string(dir.join("qso.txt")).map_err(named("qso.txt"))?.split('\n') { if !l.trim().is_empty() && !l.starts_with('#') { m.read(l); } } }
    Ok(m)
}

// ---------------------------------------------------------------- from one sample rate to another

/// Changes the sample rate of a stream by any ratio of whole numbers: each new sample is a weighted sum of the REACH nearest old ones.
pub struct Stretch { up: usize, down: usize, taps: Vec<f32>, buf: Vec<C32>, at: usize, phase: usize }
const REACH: usize = 128;

impl Stretch {
    pub fn new(from: usize, to: usize) -> Stretch {
        let (mut a, mut b) = (from, to); while b > 0 { (a, b) = (b, a % b); }
        let (up, down) = (to / a, from / a); let pi = std::f64::consts::PI; let fc = 0.485 * (to as f64 / from as f64).min(1.0); let mut taps = Vec::with_capacity(up * REACH);
        for p in 0..up {
            let h: Vec<f64> = (0..REACH).map(|j| {
                let x = j as f64 - (REACH / 2 - 1) as f64 - p as f64 / up as f64; let w = (pi * x / REACH as f64).cos().powi(2); // Hann
                w * if x == 0.0 { 2.0 * fc } else { (2.0 * pi * fc * x).sin() / (pi * x) }
            }).collect();
            let sum: f64 = h.iter().sum(); taps.extend(h.iter().map(|v| (v / sum) as f32));
        }
        // zeros in front, so that the first new sample sits on the first old one
        Stretch { up, down, taps, buf: vec![Complex::new(0.0, 0.0); REACH / 2 - 1], at: 0, phase: 0 }
    }

    pub fn push(&mut self, x: &[C32], out: &mut Vec<C32>) {
        self.buf.extend_from_slice(x);
        while self.at + REACH <= self.buf.len() {
            let h = &self.taps[self.phase * REACH..][..REACH]; out.push(self.buf[self.at..self.at + REACH].iter().zip(h).map(|(v, &h)| v * h).sum());
            self.phase += self.down; self.at += self.phase / self.up; self.phase %= self.up;
        }
        let used = self.at.min(self.buf.len()); self.buf.drain(..used); self.at -= used;
    }
}

// ---------------------------------------------------------------- say

/// The whole signal for a block, `rate` samples a second, `freq` Hz from the middle, `before` and `after` seconds of silence around it. Strength 1.
pub fn signal(block: &[u8], rate: usize, freq: f64, before: f64, after: f64) -> Vec<C32> {
    let zero = Complex::new(0f32, 0f32); let mut w = model(block.len()).send(block); let mut out = vec![zero; (before * rate as f64).round() as usize];
    if rate == 8000 { out.append(&mut w); } else { let n = out.len() + w.len() * rate / 8000; w.extend([zero; REACH]); Stretch::new(8000, rate).push(&w, &mut out); out.truncate(n); }
    let start = (before * rate as f64).round() as usize;
    if freq != 0.0 { for (i, v) in out[start..].iter_mut().enumerate() { let (s, c) = (2.0 * std::f64::consts::PI * (freq * i as f64 / rate as f64).fract()).sin_cos(); *v *= Complex::new(c as f32, s as f32); } }
    out.resize(out.len() + (after * rate as f64).round() as usize, zero); out
}

/// 16-bit I/Q; strength 1 becomes half of full scale.
pub fn write_wav(path: &str, rate: usize, x: &[C32]) -> std::io::Result<()> {
    let mut f = std::io::BufWriter::new(std::fs::File::create(path)?); let n = 4 * x.len() as u32;
    f.write_all(b"RIFF")?; f.write_all(&(36 + n).to_le_bytes())?; f.write_all(b"WAVEfmt ")?; f.write_all(&16u32.to_le_bytes())?;
    for v in [1u16, 2] { f.write_all(&v.to_le_bytes())?; }
    for v in [rate as u32, 4 * rate as u32] { f.write_all(&v.to_le_bytes())?; }
    for v in [4u16, 16] { f.write_all(&v.to_le_bytes())?; }
    f.write_all(b"data")?; f.write_all(&n.to_le_bytes())?;
    for v in x { for p in [v.re, v.im] { f.write_all(&((p * 16384.0).round() as i16).to_le_bytes())?; } }
    f.flush()
}

// ---------------------------------------------------------------- hear

pub struct Message { pub t: f64, pub f: f64, pub size: usize, pub air: f64, pub text: Result<String, Trouble> }

/// Everything of ours in a recording, in order of starting. start: the compressor at the start of a contact.
/// contact: all of it is one contact, each message following on from those before; otherwise each is taken as the first of its own.
pub fn hear(path: &str, start: &Model, contact: bool, lean: bool, threads: usize) -> std::io::Result<Vec<Message>> {
    let mut w = Wav::open(path)?; let from = w.rate as usize;
    if from == 0 { return Err(std::io::Error::new(std::io::ErrorKind::InvalidData, "no sample rate in the file")); }
    // the receiver wants a multiple of 3,200 samples a second
    let to = from.div_ceil(3200) * 3200; let mut stretch = (to != from).then(|| Stretch::new(from, to)); let half = from as f64 / 2.0;
    let mut r = rx::whole::Whole::new(to as f64, -half, half, lean, threads); let (mut x, mut y) = (vec![], vec![]);
    loop {
        w.read(&mut x, (from / 20).max(1))?; if x.is_empty() { break; }
        match &mut stretch { Some(s) => { y.clear(); s.push(&x, &mut y); r.push(&y); } None => r.push(&x) }
    }
    for _ in 0..10 { r.push(&vec![Complex::new(0.0, 0.0); to / 20]); } // the filters lag a little: let the last of the signal through
    r.settle(); r.heard.sort_by(|a, b| a.t.total_cmp(&b.t));
    let mut m = start.clone(); let mut out = vec![];
    for h in &r.heard {
        let Some(block) = &h.block else { continue };
        // a very strong signal is also heard faintly one channel rate (3,200 Hz) to the side: leave out the copy that took longer to read
        if r.heard.iter().any(|g| g.block == h.block && (g.t - h.t).abs() < 0.02 && ((g.f - h.f).abs() - 3200.0).abs() < 5.0 && g.air < h.air) { continue; }
        if !contact { m = start.clone(); }
        out.push(Message { t: h.t, f: h.f, size: h.size, air: h.air, text: unpack(&mut m, block) });
    }
    Ok(out)
}

// ---------------------------------------------------------------- commands

pub const USAGE: &str = "usage: fountain say \"TEXT\" -o FILE.wav [--freq HZ] [--rate HZ] [--after \"EARLIER MESSAGE\"]... [--files DIR] [--plain] [--show]
       fountain hear FILE.wav [--contact] [--after \"EARLIER MESSAGE\"]... [--files DIR] [--plain] [--lean] [--threads N]
  --after: a message already sent or received in this contact; repeat it for each, in order. Both ends must have the same, or the text comes out as nonsense.
  --contact: the messages in the file are one contact, in order. Without it each is read as the first of its own contact.
  --files: where the compressor's model.bin and qso.txt are (or set FOUNTAIN_FILES). --plain: do without qso.txt; the other end must too. --show: print the block, as sent, in hex (-o may then be left out).";

struct Args { words: Vec<String>, after: Vec<String>, out: Option<String>, freq: f64, rate: usize, files: PathBuf, plain: bool, show: bool, contact: bool, lean: bool, threads: usize }

fn args(a: &[String]) -> Result<Args, String> {
    let files = std::env::var("FOUNTAIN_FILES").map(PathBuf::from).unwrap_or_else(|_| {
        let near = PathBuf::from("explore/squeeze"); if near.join("model.bin").exists() { near } else { PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../explore/squeeze") }
    });
    let threads = std::thread::available_parallelism().map_or(1, |n| n.get().saturating_sub(1).max(1));
    let mut o = Args { words: vec![], after: vec![], out: None, freq: 0.0, rate: 8000, files, plain: false, show: false, contact: false, lean: false, threads }; let mut it = a.iter();
    while let Some(w) = it.next() {
        let mut next = || it.next().cloned().ok_or(format!("{w} needs something after it")); let number = |s: String| s.parse::<f64>().ok().filter(|v| v.is_finite()).ok_or(format!("{s} is not a number"));
        match w.as_str() {
            "-o" => o.out = Some(next()?), "--after" => o.after.push(next()?), "--files" => o.files = next()?.into(),
            "--freq" => o.freq = number(next()?)?, "--rate" => o.rate = number(next()?)? as usize, "--threads" => o.threads = number(next()?)? as usize,
            "--plain" => o.plain = true, "--show" => o.show = true, "--contact" => o.contact = true, "--lean" => o.lean = true,
            s if s.starts_with("--") => return Err(format!("{s} is not an option (to send a text that starts so, put a space in front)")),
            _ => o.words.push(w.clone()),
        }
    }
    if o.words.len() != 1 { return Err(USAGE.into()); }
    Ok(o)
}

fn start(o: &Args) -> Result<Model, String> {
    let mut m = fresh(&o.files, o.plain).map_err(|e| e.to_string())?; for t in &o.after { m.read(t); } Ok(m)
}

fn try_say(a: &[String]) -> Result<(), String> {
    let o = args(a)?; if o.out.is_none() && !o.show { return Err(USAGE.into()); }
    if o.rate < 1000 || o.rate > 10_000_000 { return Err("--rate must be from 1000 to 10000000".into()); }
    if o.freq.abs() + 400.0 > o.rate as f64 / 2.0 { return Err(format!("a signal at {} Hz does not fit in a file of {} samples a second", o.freq, o.rate)); }
    let p = pack(&mut start(&o)?, &o.words[0]).map_err(|e| e.to_string())?;
    if let Some(out) = &o.out { write_wav(out, o.rate, &signal(&p.block, o.rate, o.freq, 1.5, 1.5)).map_err(|e| format!("{out}: {e}"))?; }
    if o.show { println!("{}", p.block.iter().map(|b| format!("{b:02x}")).collect::<String>()); }
    if p.text != o.words[0] { println!("some characters cannot be sent; the other end will see: {}", p.text); }
    println!("{} characters, {} bytes compressed, block of {} bytes, at most {:.1} s on the air", p.text.len(), p.bytes, p.block.len(), model(p.block.len()).seconds); Ok(())
}

fn try_hear(a: &[String]) -> Result<(), String> {
    let o = args(a)?; let path = &o.words[0]; let got = hear(path, &start(&o)?, o.contact, o.lean, o.threads).map_err(|e| format!("{path}: {e}"))?;
    if got.is_empty() { println!("nothing of ours read"); }
    for m in got {
        print!("{:.2} s  {:+.1} Hz  block of {} bytes  read after {:.1} s: ", m.t, m.f, m.size, m.air);
        match m.text { Ok(t) => println!("{t}"), Err(e) => println!("[{e}]") }
    }
    Ok(())
}

fn finish(r: Result<(), String>) { if let Err(e) = r { eprintln!("{e}"); std::process::exit(1); } }
pub fn say(a: &[String]) { finish(try_say(a)) }
pub fn listen(a: &[String]) { finish(try_hear(a)) }

#[cfg(test)]
mod tests {
    use super::*;

    fn dir() -> PathBuf { std::env::var("FOUNTAIN_FILES").map(PathBuf::from).unwrap_or_else(|_| PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../explore/squeeze")) }
    fn begin() -> Model { fresh(&dir(), true).unwrap() }

    /// Letters the compressor cannot guess.
    fn noise(n: usize, seed: u64) -> String {
        let mut r = seed; (0..n).map(|_| { r = r.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); (b' ' + ((r >> 33) % 95) as u8) as char }).collect()
    }

    /// A text of exactly this many bytes once compressed.
    fn exactly(m: &Model, bytes: usize) -> String {
        for seed in 1.. {
            let (mut lo, mut hi) = (0, 2 * bytes + 20);
            while lo < hi {
                let mid = (lo + hi) / 2; let t = noise(mid, seed); let n = m.clone().send(&t).len();
                if n == bytes { return t; } else if n < bytes { lo = mid + 1 } else { hi = mid }
            }
        }
        unreachable!()
    }

    #[test]
    fn there_and_back() {
        let (mut a, mut b) = (begin(), begin());
        for t in ["", "a", "\n", "CQ CQ DE QQ0AAA QQ0AAA K", "qq0aaa de qq9zzz. good evening.", "Caf\u{e9} at 20\u{b0}", ""] {
            let p = pack(&mut a, t).unwrap(); assert!(SIZES.contains(&p.block.len())); assert_eq!(p.text, squeeze::tidy(t)); assert_eq!(unpack(&mut b, &p.block), Ok(p.text), "{t:?}");
        }
    }

    #[test]
    fn every_size_full_and_one_over() {
        let m = begin();
        for (i, &size) in SIZES.iter().enumerate() {
            let full = exactly(&m, size); let p = pack(&mut m.clone(), &full).unwrap(); assert_eq!((p.bytes, p.block.len()), (size, size)); assert_eq!(unpack(&mut m.clone(), &p.block), Ok(full));
            let over = exactly(&m, size + 1); let mut after = m.clone(); let p = pack(&mut after, &over);
            match SIZES.get(i + 1) {
                Some(&next) => { let p = p.unwrap(); assert_eq!((p.bytes, p.block.len()), (size + 1, next)); assert_eq!(unpack(&mut m.clone(), &p.block), Ok(over)); }
                None => { assert_eq!(p.unwrap_err(), Trouble::TooLong(size + 1)); assert_eq!(after.send("still as it was"), m.clone().send("still as it was")); }
            }
        }
    }

    #[test]
    fn not_text_teaches_nothing() {
        let mut m = begin(); for size in SIZES { assert_eq!(unpack(&mut m, &mask(&vec![0; size])), Err(Trouble::NotText)); }
        assert_eq!(unpack(&mut m, &[1, 2, 3]), Err(Trouble::NotText)); assert_eq!(m.send("same"), begin().send("same"));
    }

    #[test]
    fn stretch_keeps_a_tone() {
        for (from, to) in [(8000, 9600), (8000, 48000), (44100, 44800), (48000, 8000)] {
            let tone = |rate: usize, n: usize| -> Vec<C32> { (0..n).map(|i| Complex::from_polar(1.0, (2.0 * std::f64::consts::PI * 1234.0 * i as f64 / rate as f64) as f32)).collect() };
            let (x, mut y) = (tone(from, from), vec![]); let mut s = Stretch::new(from, to); for c in x.chunks(777) { s.push(c, &mut y); }
            let want = tone(to, y.len()); let edge = REACH * to / from.min(to) + REACH; assert!(y.len() > to * 9 / 10);
            for i in edge..y.len() - edge { assert!((y[i] - want[i]).norm() < 5e-3, "{from} to {to}, sample {i}: {} for {}", y[i], want[i]); }
        }
    }

    /// Without any noise the receiver also reads a faint copy 3,200 Hz away; it must not be shown.
    #[test]
    fn no_noise_no_copies() {
        let m = begin(); let path = std::env::temp_dir().join(format!("fountain_clean_{}.wav", std::process::id())); let path = path.to_str().unwrap();
        write_wav(path, 48000, &signal(&pack(&mut m.clone(), "CQ de QQ0AAA").unwrap().block, 48000, 3000.0, 1.5, 1.5)).unwrap();
        let got = hear(path, &m, false, false, 2).unwrap(); std::fs::remove_file(path).unwrap(); assert_eq!(got.len(), 1); assert!((got[0].f - 3000.0).abs() < 3.0);
    }

    /// Two messages of one contact through files and the whole receiver, a little noise added.
    #[test]
    fn over_the_air() {
        let a = begin(); let texts = ["CQ de QQ0AAA", "QQ0AAA de QQ9ZZZ, hello"];
        for (rate, freq) in [(8000, 0.0), (48000, 3000.0)] {
            let mut x = vec![]; let mut m = a.clone(); for t in texts { x.extend(signal(&pack(&mut m, t).unwrap().block, rate, freq, 1.5, 1.5)); }
            let mut r = 1u64; let mut u = || { r = r.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); (r >> 33) as f32 / (1u64 << 31) as f32 - 0.5 };
            for v in x.iter_mut() { *v = *v * 0.5 + Complex::new(u(), u()) * 0.5; }
            let path = std::env::temp_dir().join(format!("fountain_text_{}_{rate}.wav", std::process::id())); let path = path.to_str().unwrap();
            write_wav(path, rate, &x).unwrap(); let got = hear(path, &a, true, false, 2).unwrap(); std::fs::remove_file(path).unwrap();
            assert_eq!(got.iter().map(|m| m.text.as_deref().unwrap()).collect::<Vec<_>>(), texts); assert!((got[0].t - 1.5).abs() < 0.01 && (got[0].f - freq).abs() < 3.0, "{} {}", got[0].t, got[0].f);
        }
    }
}
