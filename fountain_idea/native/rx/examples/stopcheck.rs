//! The stop-signal listener against explore/stop.py: stopcheck DIR [--each], where DIR holds the stretches and cases.json.
use num_complex::Complex;
use rx::stop::*;
use rx::C32;
use serde_json::Value;

fn hex(s: &str) -> Vec<u8> { (0..s.len() / 2).map(|i| u8::from_str_radix(&s[2 * i..2 * i + 2], 16).unwrap()).collect() }

/// Largest difference, over the root mean square of what is wanted.
fn far(a: &[C32], b: &[C32]) -> f64 {
    assert_eq!(a.len(), b.len()); let rms = (b.iter().map(|v| v.norm_sqr() as f64).sum::<f64>() / b.len() as f64).sqrt();
    a.iter().zip(b).map(|(a, b)| (a - b).norm() as f64).fold(0.0, f64::max) / rms
}

fn main() {
    let a: Vec<String> = std::env::args().collect(); let dir = &a[1]; let each = a.iter().any(|x| x == "--each");
    let read = |f: &str| -> Vec<C32> { std::fs::read(format!("{dir}/{f}")).unwrap().chunks_exact(8).map(|c| Complex::new(f32::from_le_bytes(c[..4].try_into().unwrap()), f32::from_le_bytes(c[4..].try_into().unwrap()))).collect() };
    let j: Value = serde_json::from_str(&std::fs::read_to_string(format!("{dir}/cases.json")).unwrap()).unwrap(); let f = |v: &Value| v.as_f64().unwrap(); let mut bad = 0;

    let mut worst = 0f64; let mut n = 0;
    for g in j["gamma"].as_array().unwrap() { let (x, a, want) = (f(&g[0]), f(&g[1]), f(&g[2])); let e = (gamma_sf(x, a) / want - 1.0).abs(); n += 1; if e > 1e-9 { println!("  gamma_sf({x}, {a}): off by {e:.1e}"); } worst = worst.max(e); }
    println!("gamma_sf: {n} values, furthest off {worst:.1e} (relative)"); bad += (worst > 1e-6) as usize;

    let loud = read("loud_in.c64"); let mut out = vec![]; rx::dsp::Loud::new(FS).run(&loud, false, &mut out); let e = far(&out, &read("loud_out.c64")); println!("Loud: furthest off {e:.1e} of the loud part's rms"); bad += (e > 1e-4) as usize;
    for (i, t) in j["thins"].as_array().unwrap().iter().enumerate() { let n = t[0].as_u64().unwrap() as usize; let e = far(&thin(&loud[..n], f(&t[1])), &read(&format!("thin{i}.c64"))); println!("thin {n} around {}: furthest off {e:.1e}", t[1]); bad += (e > 1e-4) as usize; }

    let mut worst = 0f64; let mut miss = 0;
    for s in j["sizes"].as_array().unwrap() {
        let exact = |v: &Value| f64::from_bits(v.as_u64().unwrap()); let m = tx::sizes::model(s["size"].as_u64().unwrap() as usize);
        for (a, b) in ladder(&m).iter().zip(s["ladder"].as_array().unwrap()) { worst = worst.max((a / exact(b) - 1.0).abs()); }
        for (n, h) in s["needs"].as_array().unwrap().iter().zip(s["hints"].as_array().unwrap()) { let n = exact(n); if hint(&m, n) as u64 != h.as_u64().unwrap() { miss += 1; println!("  hint({}) for {n}: {} not {h}", s["size"], hint(&m, n)); } }
    }
    println!("ladder: furthest off {worst:.1e} (relative); hint: {miss} wrong"); bad += miss;

    let gap = |a: f64, b: f64| if a == b { 0.0 } else { (a.max(1e-320).log10() - b.max(1e-320).log10()).abs() };
    let (mut heard, mut wrong, mut late, mut off, mut deep, mut quiet, mut over) = (0, 0, 0f64, 0f64, 0f64, 0, 0); let mut times = vec![]; let mut py = vec![]; let mut lows = vec![]; let (mut gn, mut goff, mut gdeep) = (0, 0f64, 0f64);
    for c in j["cases"].as_array().unwrap() {
        let y = read(c["file"].as_str().unwrap()); let body = hex(c["body"].as_str().unwrap()); let call = c["call"].as_str().unwrap(); let secs = f(&c["secs"]); let slots: Vec<i32> = c["slots"].as_array().unwrap().iter().map(|v| v.as_i64().unwrap() as i32).collect();
        let mut ear = Ear::new(call, &body, secs, &slots, c["off"].as_i64().unwrap() as i32); let (a, b, notch) = (f(&c["first"]), f(&c["last"]), c["notch"].as_bool().unwrap());
        let r = ear.hear(&y, a, b, notch); let t = std::time::Instant::now(); let again = ear.hear(&y, a, b, notch); let t = t.elapsed().as_secs_f64(); assert_eq!(r, again);
        let what = c["what"].as_str().unwrap(); if y.len() == 19600 && notch && slots.len() == 5 && secs == 1.0 { times.push(t); py.push(f(&c["cpu"])); }
        let want = (f(&c["odds"]), c["hint"].as_u64().unwrap() as usize, f(&c["start"]), c["slot"].as_i64().unwrap() as i32); let d = gap(r.0, want.0); let dt = (r.2 - want.2).abs() * R;
        let same = r.1 == want.1 && r.3 == want.3 && dt < 1.01;
        if each { println!("{} {what:12} odds {:.3e} {:.3e} ({d:.4})  hint {} {}  start {:.4} {:.4}  slot {} {}", c["file"], r.0, want.0, r.1, want.1, r.2, want.2, r.3, want.3); }
        if want.0 < 1e-3 { heard += 1; if !same { wrong += 1; println!("  {} {what}: {r:?} not {want:?}", c["file"]); } else { late = late.max(dt); } } else { quiet += 1; if !same && want.0 < 1.0 { println!("  (not heard, and another best guess: {} {what}: {r:?} not {want:?})", c["file"]); } }
        if want.0 > 1e-30 { off = off.max(d); if d > 0.05 { over += 1; println!("  {} {what}: odds {:.3e} not {:.3e}", c["file"], r.0, want.0); } } else { deep = deep.max(d / -want.0.max(1e-320).log10()); }
        if what.starts_with("other") { lows.push(r.0); }
        // the reply as a known signal: cut out where it was put, and from the start of the stretch
        let k = c["sent"][0].as_u64().unwrap() as u8; let slot = f(&c["sent"][2]); let cut = c["cut"].as_u64().unwrap() as usize; let w = tx::stop::reply(call, &body, k, secs);
        let g: Vec<C32> = y[cut..].iter().enumerate().map(|(i, v)| { let (s, co) = (-2.0 * std::f64::consts::PI * slot * i as f64 / FS).sin_cos(); v * Complex::new(co as f32, s as f32) }).collect();
        for (got, want) in [(going(&g, &w, 0.004), f(&c["going"][0])), (going(&y, &w, 0.01), f(&c["going"][1]))] { gn += 1; let d = gap(got, want); if want > 1e-30 { goff = goff.max(d); if d > 0.05 { bad += 1; println!("  going {} {what}: {got:.3e} not {want:.3e}", c["file"]); } } else { gdeep = gdeep.max(d / -want.max(1e-320).log10()); } }
    }
    println!("hear: {} stretches; {heard} with odds under 1e-3: {wrong} with another hint, slot or start, start at most {late:.2} samples off; {quiet} above", heard + quiet);
    println!("  log10(odds) off by at most {off:.4} where above 1e-30 ({over} over 0.05); below, by at most {deep:.1e} of itself; another station's reply: smallest odds {:.2e}", lows.iter().fold(1f64, |a, &b| a.min(b)));
    bad += wrong + over;
    for c in j["going"].as_array().unwrap() {
        let v: Vec<u8> = c["v"].as_array().unwrap().iter().map(|x| x.as_u64().unwrap() as u8).collect(); let got = going(&read(c["file"].as_str().unwrap()), &tx::cpm::wave(&v), f(&c["slack"])); let want = f(&c["odds"]); let d = gap(got, want); gn += 1;
        if each { println!("{} {} {got:.3e} {want:.3e}", c["file"], c["what"]); }
        if want > 1e-30 { goff = goff.max(d); if d > 0.05 { bad += 1; println!("  going {} {}: {got:.3e} not {want:.3e}", c["file"], c["what"]); } } else { gdeep = gdeep.max(d / -want.max(1e-320).log10()); }
    }
    println!("going: {gn} compared; log10(odds) off by at most {goff:.4} where above 1e-30; below, by at most {gdeep:.1e} of itself");
    let mid = |v: &mut Vec<f64>| { v.sort_by(|a, b| a.total_cmp(b)); v[v.len() / 2] }; println!("seconds per hear of 2.45 s ({}): {:.4}, Python {:.4}", times.len(), mid(&mut times), mid(&mut py));
    println!("{}", if bad == 0 { "all good" } else { "some differ" }); std::process::exit((bad > 0) as i32);
}
