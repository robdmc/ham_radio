//! `fountain stop`: is a reply that says "done, I have this message" in a recording?
use rx::stop::{Ear, BAR, OFF, SECS, SLOTS};

const USAGE: &str = "usage: fountain stop FILE.wav --call CALL --body HEX [--first S --last S]
  FILE.wav: 8 kHz I/Q, tuned to the sender; CALL: the station whose reply is awaited; HEX: the message block as sent; S: between which seconds a reply may start (all of the file if not given)";

fn run(a: &[String]) -> Result<(), String> {
    let (mut file, mut call, mut body, mut first, mut last) = (None, None, None, 0.0, None); let mut it = a.iter();
    while let Some(k) = it.next() {
        let mut next = || it.next().cloned().ok_or(format!("{k} needs a value")); let secs = |s: String| s.parse::<f64>().ok().filter(|v| v.is_finite()).ok_or(format!("not a number of seconds: {s}"));
        match k.as_str() {
            "--call" => call = Some(next()?),
            "--body" => { let s = next()?; if s.len() % 2 != 0 || !s.bytes().all(|c| c.is_ascii_hexdigit()) { return Err(format!("not hex: {s}")); } body = Some(crate::hex(&s)); }
            "--first" => first = secs(next()?)?,
            "--last" => last = Some(secs(next()?)?),
            s if !s.starts_with("--") && file.is_none() => file = Some(k.clone()),
            _ => return Err(format!("not understood: {k}\n{USAGE}")),
        }
    }
    let (Some(file), Some(call), Some(body)) = (file, call, body) else { return Err(USAGE.into()); };
    let bad = |e: std::io::Error| format!("{file}: {e}"); let mut w = crate::wav::Wav::open(&file).map_err(bad)?;
    if w.rate != rx::stop::FS { return Err(format!("{file}: {} samples a second, and this needs 8000", w.rate)); }
    let mut y = vec![]; w.read(&mut y, usize::MAX).map_err(bad)?;
    let (odds, hint, start, slot) = Ear::new(&call, &body, SECS, &SLOTS, OFF).hear(&y, first, last.unwrap_or(y.len() as f64 / rx::stop::FS), true);
    println!("odds {odds:.3e} hint {hint} start {start:.4} slot {slot} {}", if odds < BAR { "heard" } else { "not heard" });
    Ok(())
}

pub fn main(a: &[String]) {
    if let Err(e) = run(a) { eprintln!("{e}"); std::process::exit(2); }
}
