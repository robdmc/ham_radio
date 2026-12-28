//! Receiving live: raw I/Q comes in on standard input (from any radio's own program, through a pipe), and every message of ours anywhere in it is
//! printed as soon as it is read.
use crate::text::{fresh, unpack, Stretch};
use num_complex::Complex;
use std::io::{Read, Write};
use std::path::PathBuf;
use std::time::Instant;
type C32 = Complex<f32>;

pub const USAGE: &str = "usage: RADIO-PROGRAM | fountain live --rate HZ [--format s16|f32|u8|s8] [--centre HZ] [--lo HZ] [--hi HZ] [--lean] [--threads N] [--files DIR] [--plain] [--quiet]
  reads I and Q in turn from standard input: s16 (the default) and f32 little-endian, u8 as rtl_sdr gives it, s8 as hackrf_transfer gives it.
  --rate: samples a second. --centre: the radio's tuning, so that frequencies are printed as they are on the dial.
  --lo, --hi: the part of the input to watch, Hz from its middle (default: the middle 90%).
  --lean: the cheaper search, for small computers. --quiet: no line about the load every ten seconds.
  example: airspyhf_rx -f 14.1 -a 192000 -r - | fountain live --rate 192000 --centre 14100000 --lean";

struct Args { rate: usize, format: String, centre: f64, lo: Option<f64>, hi: Option<f64>, lean: bool, threads: usize, files: PathBuf, plain: bool, quiet: bool, pad: rx::pad::Pad }

fn args(a: &[String]) -> Result<Args, String> {
    let files = std::env::var("FOUNTAIN_FILES").map(PathBuf::from).unwrap_or_else(|_| {
        let near = PathBuf::from("explore/squeeze"); if near.join("model.bin").exists() { near } else { PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../explore/squeeze") }
    });
    let threads = std::thread::available_parallelism().map_or(1, |n| n.get().saturating_sub(1).max(1));
    let mut o = Args { rate: 0, format: "s16".into(), centre: 0.0, lo: None, hi: None, lean: false, threads, files, plain: false, quiet: false, pad: rx::pad::Pad::default() }; let mut it = a.iter();
    while let Some(w) = it.next() {
        let mut next = || it.next().cloned().ok_or(format!("{w} needs something after it")); let number = |s: String| s.parse::<f64>().ok().filter(|v| v.is_finite()).ok_or(format!("{s} is not a number"));
        match w.as_str() {
            "--rate" => o.rate = number(next()?)? as usize, "--format" => o.format = next()?, "--centre" | "--center" => o.centre = number(next()?)?,
            "--lo" => o.lo = Some(number(next()?)?), "--hi" => o.hi = Some(number(next()?)?), "--threads" => o.threads = (number(next()?)? as usize).max(1), "--files" => o.files = next()?.into(),
            "--lean" => o.lean = true, "--plain" => o.plain = true, "--quiet" => o.quiet = true, "--pad" => o.pad = next()?.parse()?,
            _ => return Err(USAGE.into()),
        }
    }
    if o.rate < 3200 || o.rate > 20_000_000 { return Err(format!("--rate is needed, from 3200 to 20000000\n{USAGE}")); }
    if !["s16", "f32", "u8", "s8"].contains(&o.format.as_str()) { return Err(format!("--format {} is not one of s16, f32, u8, s8", o.format)); }
    Ok(o)
}

/// Raw bytes to samples; the scale does not matter to the receiver.
fn samples(format: &str, b: &[u8], out: &mut Vec<C32>) {
    out.clear();
    match format {
        "s16" => out.extend(b.chunks_exact(4).map(|c| Complex::new(i16::from_le_bytes([c[0], c[1]]) as f32, i16::from_le_bytes([c[2], c[3]]) as f32))),
        "f32" => out.extend(b.chunks_exact(8).map(|c| Complex::new(f32::from_le_bytes(c[0..4].try_into().unwrap()), f32::from_le_bytes(c[4..8].try_into().unwrap())))),
        "u8" => out.extend(b.chunks_exact(2).map(|c| Complex::new(c[0] as f32 - 127.5, c[1] as f32 - 127.5))),
        _ => out.extend(b.chunks_exact(2).map(|c| Complex::new(c[0] as i8 as f32, c[1] as i8 as f32))),
    }
}

/// Print the messages read since last time.
fn show(r: &rx::whole::Whole, shown: &mut usize, model: &squeeze::Model, centre: f64) {
    while *shown < r.heard.len() {
        let h = &r.heard[*shown]; *shown += 1; let Some(block) = &h.block else { continue };
        // a very strong signal is also heard faintly one channel rate (3,200 Hz) to the side: leave the copy out
        if r.heard.iter().any(|g| g.block == h.block && (g.t - h.t).abs() < 0.02 && ((g.f - h.f).abs() - 3200.0).abs() < 5.0 && g.air < h.air) { continue; }
        let text = match unpack(model, block) { Ok(t) => t, Err(e) => format!("[{e}]") };
        let mut out = std::io::stdout().lock(); let _ = writeln!(out, "{:9.1} s  {:.4} MHz  {:4} bytes  read after {:.1} s: {}", h.t, (centre + h.f) / 1e6, h.size, h.air, text); let _ = out.flush();
    }
}

fn run(a: &[String]) -> Result<(), String> {
    let o = args(a)?; let model = fresh(&o.files, o.plain).map_err(|e| e.to_string())?;
    // the receiver wants a multiple of 3,200 samples a second
    let to = o.rate.div_ceil(3200) * 3200; let mut stretch = (to != o.rate).then(|| Stretch::new(o.rate, to)); let half = o.rate as f64 / 2.0;
    let (lo, hi) = (o.lo.unwrap_or(-0.9 * half).max(-half), o.hi.unwrap_or(0.9 * half).min(half)); if hi - lo < 1600.0 { return Err("--lo and --hi leave nothing to watch".into()); }
    let mut r = rx::whole::Whole::new(to as f64, lo, hi, o.lean, o.threads); r.patient = false; r.pad = o.pad;
    let per = match o.format.as_str() { "s16" => 4, "f32" => 8, _ => 2 }; let chunk = (o.rate / 20).max(1);
    let mut b = vec![0u8; chunk * per]; let (mut x, mut y) = (vec![], vec![]); let mut input = std::io::stdin().lock();
    let (mut shown, mut secs, mut busy, mut mark, mut waited) = (0usize, 0f64, 0f64, 0f64, 0f64); let began = Instant::now();
    eprintln!("watching {:.1} kHz around {:.4} MHz, {} search, {} reading threads", (hi - lo) / 1e3, (o.centre + (lo + hi) / 2.0) / 1e6, if o.lean { "lean" } else { "full" }, o.threads);
    loop {
        // a whole chunk, or what is left at the end of the input
        let w = Instant::now(); let mut got = 0;
        while got < b.len() { match input.read(&mut b[got..]) { Ok(0) => break, Ok(n) => got += n, Err(e) if e.kind() == std::io::ErrorKind::Interrupted => {}, Err(e) => return Err(e.to_string()) } }
        waited += w.elapsed().as_secs_f64(); if got < per { break; }
        samples(&o.format, &b[..got - got % per], &mut x); secs += x.len() as f64 / o.rate as f64;
        let c = Instant::now();
        match &mut stretch { Some(s) => { y.clear(); s.push(&x, &mut y); r.push(&y); } None => r.push(&x) }
        busy += c.elapsed().as_secs_f64();
        show(&r, &mut shown, &model, o.centre);
        if !o.quiet && secs - mark >= 10.0 {
            // waiting for input means keeping up; never waiting means the input is piling up somewhere behind us
            let wall = began.elapsed().as_secs_f64();
            eprintln!("{:.0} s in: search and passing on take {:.2} of one core, reading {:.2}; {} signals being read; {}", secs, busy / secs, r.reading() / secs, r.live.len(),
                if waited / wall < 0.03 { "not keeping up: try --lean, a narrower --lo/--hi or a lower --rate" } else { "keeping up" });
            mark = secs;
        }
    }
    r.settle(); show(&r, &mut shown, &model, o.centre); Ok(())
}

pub fn live(a: &[String]) { if let Err(e) = run(a) { eprintln!("{e}"); std::process::exit(1); } }
