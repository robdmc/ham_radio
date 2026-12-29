use num_complex::Complex;
use std::time::Instant;
type C32 = Complex<f32>;
mod wav;
mod text;
mod bench;
mod stopcmd;
mod live;
use rx::pad::Pad;

fn read_c64(path: &str) -> Vec<C32> {
    let b = std::fs::read(path).expect(path);
    b.chunks_exact(8).map(|c| Complex::new(f32::from_le_bytes(c[0..4].try_into().unwrap()), f32::from_le_bytes(c[4..8].try_into().unwrap()))).collect()
}

fn hex(s: &str) -> Vec<u8> { (0..s.len() / 2).map(|i| u8::from_str_radix(&s[2 * i..2 * i + 2], 16).unwrap()).collect() }

/// --pad WHAT: what the decoder is told of the padding.
fn pad_arg(args: &[String]) -> Pad { args.iter().position(|a| a == "--pad").map_or(Pad::default(), |i| args.get(i + 1).map_or("", |s| s).parse().unwrap_or_else(|e| { eprintln!("{e}"); std::process::exit(2) })) }

/// --loose [N]: which gates count only the bits the padding prior does not supply (rx::pad; all of them unless N is given).
fn loose_arg(args: &[String]) -> u8 { args.iter().position(|a| a == "--loose").map_or(rx::pad::START, |i| args.get(i + 1).and_then(|s| s.parse().ok()).unwrap_or(7)) }

/// --weak off: no gentler loop for weak signals (rx::recv::Receiver::weak).
fn weak_arg(args: &[String]) -> bool { args.iter().position(|a| a == "--weak").map_or(true, |i| match args.get(i + 1).map_or("", |s| s) { "on" => true, "off" => false, s => { eprintln!("--weak {s} is not on or off"); std::process::exit(2) } }) }

/// Run the receiver over the test signals made by tools/corpus.py and set the results beside the Python receiver's.
fn corpus(dir: &str, args: &[String]) {
    let cases: serde_json::Value = serde_json::from_str(&std::fs::read_to_string(format!("{dir}/cases.json")).unwrap()).unwrap();
    let cases = cases.as_array().unwrap().clone();
    let only: Option<String> = args.iter().position(|a| a == "--what").map(|i| args[i + 1].clone());
    let jobs: usize = args.iter().position(|a| a == "--jobs").map(|i| args[i + 1].parse().unwrap()).unwrap_or(6);
    let exact = args.iter().any(|a| a == "--exact"); let grow = args.iter().any(|a| a == "--grow"); let track = args.iter().any(|a| a == "--track"); let whole = args.iter().any(|a| a == "--whole"); let plain = args.iter().any(|a| a == "--python"); let file: Option<String> = args.iter().position(|a| a == "--file").map(|i| args[i + 1].clone());
    let pad = if plain { Pad::Off } else { pad_arg(args) }; let loose = loose_arg(args); /* --python: as the Python receiver was first built, which knew nothing of padding */ let step: f64 = args.iter().position(|a| a == "--step").map_or(1.05, |i| args[i + 1].parse().unwrap()); let eager = args.iter().any(|a| a == "--eager");
    let weak = !plain && weak_arg(args); // --python: the Python receiver has no such loop
    let py = if track { "blind" } else { "told" };
    let next = std::sync::atomic::AtomicUsize::new(0); let rows = std::sync::Mutex::new(vec![]);
    std::thread::scope(|sc| {
        for _ in 0..jobs {
            sc.spawn(|| loop {
                let i = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if i >= cases.len() { break; }
                let c = &cases[i]; let what = c["what"].as_str().unwrap();
                if let Some(o) = &only { if o != what { continue; } }
                if let Some(o) = &file { if !c["file"].as_str().unwrap().starts_with(o.as_str()) { continue; } }
                let y = read_c64(&format!("{dir}/{}", c["file"].as_str().unwrap()));
                let size = c["size"].as_u64().unwrap() as usize; let sent = hex(c["sent"].as_str().unwrap()); let m = tx::sizes::model(size);
                let (t0, off, longest) = (c["t0"].as_f64().unwrap(), c["off"].as_f64().unwrap(), c["longest"].as_f64().unwrap());
                let t = Instant::now();
                let st = rx::told::front_at(&y, t0 * 8000.0, off, if track { 5 } else if exact { 1 } else { 2 }); let tf = t.elapsed().as_secs_f64();
                let mut r = rx::recv::Receiver::new(st.rate); if plain { r.honest = 0.0; r.thrifty = false; } let set = |r: &mut rx::recv::Receiver| { r.pad = pad; r.loose = loose; r.step = step; r.sent = sent.clone(); r.weak = weak; if eager { r.thrifty = false; } }; set(&mut r); let t = Instant::now();
                let got = if track {
                    // as the whole-band receiver reads a signal it has found: size not given, the stream arriving a twentieth of a second at a time
                    let mut tr = rx::track::Track::new(&rx::confirm::Found { start: i as f64, chan: 0, df: 0.0, over: 0.0, secs: 0.0 }, 0.0); tr.rx.piecewise = !whole && args.iter().any(|a| a == "--piecewise"); if plain { tr.rx.honest = 0.0; tr.rx.thrifty = false; } set(&mut tr.rx);
                    let have = (((longest + 0.264) * 1600.0) as usize).min(st.u.len());
                    for c in st.u[..have].chunks(80) { tr.take(c); if tr.advance(None) { break; } }
                    r.checks = tr.rx.checks; r.passes = tr.rx.passes; r.clock = tr.rx.clock; r.clock[5] = tr.full as f64; r.clock[4] = tr.tries as f64; r.clock[0] = tr.cpu_full;
                    tr.body.take().map(|b| { let ok = tr.size == size; (if ok { b } else { vec![] }, tr.air) })
                } else { rx::told::receive(&mut r, &m, &st, longest, grow) }; let cpu = t.elapsed().as_secs_f64();
                let (ok, air, wrong) = match &got { Some((b, t)) if *b == sent => (true, *t, false), Some(_) => (false, longest, true), None => (false, longest, false) };
                rows.lock().unwrap().push((what.to_string(), c["snr"].as_f64().unwrap(), size, ok, air, wrong, cpu, tf, c[py][0].as_bool().unwrap(), c[py][1].as_f64().unwrap(), c[py][2].as_f64().unwrap(), r.clock, c["file"].as_str().unwrap().to_string(), [r.checks, r.passes]));
            });
        }
    });
    let rows = rows.into_inner().unwrap();
    println!("{:8}{:>5} {:>6} {:>9} {:>6} {:>9} {:>10} {:>10} {:>9} {:>9} {:>8}   seconds in: believed, fit, noise, search, loud, tune, code", "", "SNR", "cases", "ours ok", "wrong", "python ok", "ours air", "python air", "ours cpu", "python cpu", "cpu/air");
    for what in ["contact", "page"] {
        let mut snrs: Vec<f64> = rows.iter().filter(|r| r.0 == what).map(|r| r.1).collect(); snrs.sort_by(|a, b| a.partial_cmp(b).unwrap()); snrs.dedup();
        for s in snrs {
            let v: Vec<_> = rows.iter().filter(|r| r.0 == what && r.1 == s).collect(); let n = v.len() as f64;
            let mut cl = [0f64; 8]; for r in &v { for i in 0..8 { cl[i] += r.11[i]; } }
            println!("{:8}{:5} {:6} {:9} {:6} {:9} {:10.2} {:10.2} {:9.3} {:9.3} {:8.4}   {}", what, s, v.len(), v.iter().filter(|r| r.3).count(), v.iter().filter(|r| r.5).count(), v.iter().filter(|r| r.8).count(),
                v.iter().map(|r| r.4).sum::<f64>() / n, v.iter().map(|r| r.9).sum::<f64>() / n, v.iter().map(|r| r.6).sum::<f64>() / n, v.iter().map(|r| r.10).sum::<f64>() / n,
                v.iter().map(|r| r.6).sum::<f64>() / v.iter().map(|r| r.4).sum::<f64>(), cl[..7].iter().map(|x| format!("{:.2}", x / n)).collect::<Vec<_>>().join(" ") + &format!("  us/symbol-pass {:.2}", 1e6 * v.iter().map(|r| r.6).sum::<f64>() / cl[7]));
        }
    }
    if args.iter().any(|a| a == "--each") { let mut r: Vec<_> = rows.iter().collect(); r.sort_by(|a, b| a.12.cmp(&b.12)); for r in r { println!("{} {} {:5} size {:4} ours {} {:.3} python {} {:.3} wrong {} full {} checks {} passes {} cpu {:.4}", r.12, r.0, r.1, r.2, r.3, r.4, r.8, r.9, r.5 as u8, if track { r.11[5] as usize } else { 0 }, r.13[0], r.13[1], r.6); } }
}

/// Search a recording for places where a signal of ours seems to start; with the .json beside it (tools/wide.py), say which of the signals put in were found.
fn find(path: &str, args: &[String]) {
    let lean = args.iter().any(|a| a == "--lean"); let mut w = wav::Wav::open(path).unwrap(); let fs = w.rate;
    let mut band = rx::band::Band::new(fs, -0.45 * fs, 0.45 * fs, 10.5); let mut se = rx::search::Search::spread(&band, lean, args.iter().position(|a| a == "--threads").map_or(1, |i| args[i + 1].parse().unwrap()));
    let mut x = vec![]; let mut hits = vec![]; let t = Instant::now(); let (mut tb, mut ts) = (0.0, 0.0); let mut secs = 0.0;
    loop {
        w.read(&mut x, (fs / 4.0) as usize).unwrap(); if x.is_empty() { break; } secs += x.len() as f64 / fs;
        let a = Instant::now(); band.push(&x); tb += a.elapsed().as_secs_f64(); let a = Instant::now(); se.run(&band, &mut hits); ts += a.elapsed().as_secs_f64();
    }
    let cpu = t.elapsed().as_secs_f64();
    if let Some(i) = args.iter().position(|a| a == "--dump") { use std::io::Write; let mut o = std::io::BufWriter::new(std::fs::File::create(&args[i + 1]).unwrap()); for h in &hits { writeln!(o, "{:.4} {:.1} {:.3} {}", band.time(se.sample(h.step) as f64), se.freq(&band, h.bin), h.over, h.window).unwrap(); } }
    // best first, leaving out weaker ones beside a better one (find.apart)
    let mut h: Vec<(f64, f64, f32, f64)> = hits.iter().map(|h| (band.time(se.sample(h.step) as f64), se.freq(&band, h.bin), h.over, rx::search::WINDOWS[h.window])).collect();
    h.sort_by(|a, b| b.2.partial_cmp(&a.2).unwrap()); let mut kept: Vec<(f64, f64, f32, f64)> = vec![];
    for v in h { if !kept.iter().any(|k| (k.1 - v.1).abs() < 250.0 && ((k.0 - v.0).abs() < 0.1 || ((k.0 - v.0).abs() < 8.0 && v.2 < 0.6 * k.2))) { kept.push(v); } }
    println!("{:.0} s of {:.0} kHz, {} channels, {} bins: {} raw hits, {} places; computing {:.3} s per second of band (channels {:.3}, search {:.3})", secs, fs / 1e3, band.chans.len(), se.bins, hits.len(), kept.len(), cpu / secs, tb / secs, ts / secs);
    if let Ok(j) = std::fs::read_to_string(path.replace(".wav", ".json")) {
        let j: serde_json::Value = serde_json::from_str(&j).unwrap(); if j["signals"].is_null() { return; } let mut used = vec![false; kept.len()]; let (mut n, mut got, mut py) = (std::collections::BTreeMap::new(), std::collections::BTreeMap::new(), std::collections::BTreeMap::new());
        for s in j["signals"].as_array().unwrap() {
            let (t, f, snr) = (s["t"].as_f64().unwrap(), s["f"].as_f64().unwrap(), s["snr"].as_f64().unwrap() as i64);
            let k = kept.iter().position(|k| (k.0 - t).abs() < 0.03 && (k.1 - f).abs() < 40.0); *n.entry(snr).or_insert(0) += 1; if !s["found"].is_null() { *py.entry(snr).or_insert(0) += 1; }
            if let Some(k) = k { used[k] = true; *got.entry(snr).or_insert(0) += 1; }
            if k.is_none() && args.iter().any(|a| a == "--missed") {
                let raw = hits.iter().map(|h| (band.time(se.sample(h.step) as f64), se.freq(&band, h.bin), h.over, h.window)).filter(|h| (h.0 - t).abs() < 0.03 && (h.1 - f).abs() < 40.0).fold(None, |b: Option<(f64, f64, f32, usize)>, h| if b.map_or(true, |b| h.2 > b.2) { Some(h) } else { b });
                let rival = kept.iter().filter(|k| (k.1 - f).abs() < 250.0 && (k.0 - t).abs() < 8.0).fold(None, |b: Option<&(f64, f64, f32, f64)>, h| if b.map_or(true, |b| h.2 > b.2) { Some(h) } else { b });
                println!("  missed snr {snr} t {t:.3} f {f:.1}: best raw hit there {:?}; strongest place within 250 Hz and 8 s {:?}; python {}", raw, rival, s["found"]);
            }
            if args.iter().any(|a| a == "--each") { println!("  snr {:4} t {:8.3} f {:9.1}  ours {}  python {}", snr, t, f, k.map(|k| format!("dt {:+.4} df {:+5.1} over {:5.2} window {}", kept[k].0 - t, kept[k].1 - f, kept[k].2, kept[k].3)).unwrap_or("-".into()), if s["found"].is_null() { "-".to_string() } else { format!("over {:.2} window {}", s["found"]["over"].as_f64().unwrap(), s["found"]["window"]) }); }
        }
        println!("  found, by SNR: {}   other places: {} (python's first look: {} in all)", n.iter().map(|(s, c)| format!("{s} dB: {}/{c} (python {})", got.get(s).unwrap_or(&0), py.get(s).unwrap_or(&0))).collect::<Vec<_>>().join(", "), used.iter().filter(|u| !**u).count(), j["first"]);
    }
}

/// Receive everything in a recording; with the .json beside it (tools/wide.py), set the result against what was put in and what the Python receiver did.
fn receive(path: &str, args: &[String]) {
    let lean = args.iter().any(|a| a == "--lean"); let mut w = wav::Wav::open(path).unwrap(); let fs = w.rate;
    let threads: usize = args.iter().position(|a| a == "--threads").map(|i| args[i + 1].parse().unwrap()).unwrap_or_else(|| std::thread::available_parallelism().map_or(1, |n| n.get().saturating_sub(1).max(1)));
    let pace = args.iter().any(|a| a == "--live"); // as if arriving live: no faster than the clock
    let mut r = rx::whole::Whole::new(fs, -0.45 * fs, 0.45 * fs, lean, threads); r.patient = !pace; r.pad = pad_arg(args); r.loose = loose_arg(args); r.thrifty = !args.iter().any(|a| a == "--eager"); r.weak = weak_arg(args); let mut x = vec![]; let mut secs = 0.0; let t = Instant::now(); let mut main = 0.0; let mut late = 0f64;
    loop {
        w.read(&mut x, (fs / 20.0) as usize).unwrap(); if x.is_empty() { break; } secs += x.len() as f64 / fs;
        if pace { let ahead = secs - t.elapsed().as_secs_f64(); if ahead > 0.0 { std::thread::sleep(std::time::Duration::from_secs_f64(ahead)); } }
        let c = Instant::now(); r.push(&x); main += c.elapsed().as_secs_f64();
        if pace { late = late.max(t.elapsed().as_secs_f64() - secs); }
    }
    let fed = t.elapsed().as_secs_f64(); r.settle(); let wall = t.elapsed().as_secs_f64();
    if pace { println!("live: the search fell at most {:.2} s behind the input; reading went on {:.1} s after the input ended", late, wall - fed); }
    println!("{:.0} s of {:.0} kHz in {:.1} s with {} workers: {} second looks, {} signals taken up, {} read; computing per second of band: {:.3} in all (channels {:.3}, search {:.3}, second looks {:.3}, reading {:.3})", secs, fs / 1e3, wall, threads, r.looks, r.heard.len() + r.live.len(), r.heard.iter().filter(|h| h.block.is_some()).count(), (main + r.reading() + r.search.others) / secs, r.clock[0] / secs, (r.clock[1] + r.search.others) / secs, r.clock[2] / secs, r.reading() / secs);
    let each = args.iter().any(|a| a == "--each");
    if let Ok(j) = std::fs::read_to_string(path.replace(".wav", ".json")) {
        let j: serde_json::Value = serde_json::from_str(&j).unwrap(); if j["signals"].is_null() { return; }
        let mut used = vec![false; r.heard.len()];
        for s in j["signals"].as_array().unwrap() {
            let (t, f, snr, size) = (s["t"].as_f64().unwrap(), s["f"].as_f64().unwrap(), s["snr"].as_f64().unwrap(), s["size"].as_u64().unwrap()); let sent = hex(s["sent"].as_str().unwrap());
            let k = r.heard.iter().position(|h| (h.t - t).abs() < 0.05 && (h.f - f).abs() < 40.0); let live = r.live.iter().any(|q| (r.band.time(q.start as f64) - t).abs() < 0.05 && (r.band.freq[q.chan] + q.df - f).abs() < 40.0);
            let (found, ok, wrong, air, seen, cpu) = match k { Some(k) => { used[k] = true; let h = &r.heard[k]; (true, h.block.as_ref() == Some(&sent), h.block.is_some() && h.block.as_ref() != Some(&sent), h.air, h.seen, h.cpu) } None => (live, false, false, 0.0, 0.0, 0.0) };
            println!("SIGNAL snr {snr} size {size} found {} ok {} wrong {} air {:.3} seen {:.1} cpu {:.3} python found {} told {} {:.3}", found as u8, ok as u8, wrong as u8, air, seen, cpu, !s["found"].is_null() as u8, s["told"][0].as_bool().unwrap() as u8, s["told"][1].as_f64().unwrap());
        }
        for (k, h) in r.heard.iter().enumerate() { if !used[k] { println!("OTHER t {:.3} f {:.1} read {} size {} air {:.2} over {:.2} tries {} full {} cpu {:.3}", h.t, h.f, h.block.is_some() as u8, h.size, h.air, h.over, h.tries, h.full, h.cpu); } }
        for q in &r.live { println!("STILL t {:.3} f {:.1}", r.band.time(q.start as f64), r.band.freq[q.chan] + q.df); }
    } else if each { for h in &r.heard { println!("t {:.3} f {:.1} size {} air {:.2}", h.t, h.f, h.size, h.air); } }
    let c = r.counts(); let read = r.heard.iter().filter(|h| h.block.is_some()).count();
    println!("TOTAL pad {} taken {} read {} given_up {} unfinished {} full_tries {} checks {} passes {} reading_cpu {:.3} seconds {:.1}", format!("{:?}", r.pad).to_lowercase(), r.heard.len() + r.live.len(), read, r.heard.len() - read, r.live.len(), c[0], c[1], c[2], r.reading(), secs);
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    match a.get(1).map(|s| s.as_str()) {
        Some("corpus") => corpus(&a[2], &a[3..]),
        Some("find") => find(&a[2], &a[3..]),
        Some("rx") => receive(&a[2], &a[3..]),
        Some("bench") => bench::run(&a[2..]),
        Some("live") => live::live(&a[2..]),
        Some("say") => text::say(&a[2..]),
        Some("hear") => text::listen(&a[2..]),
        Some("stop") => stopcmd::main(&a[2..]),
        Some("debug") => { // DIR FILE T: one try at T seconds, traced
            let cases: serde_json::Value = serde_json::from_str(&std::fs::read_to_string(format!("{}/cases.json", a[2])).unwrap()).unwrap();
            let c = cases.as_array().unwrap().iter().find(|c| c["file"].as_str().unwrap().starts_with(a[3].as_str())).unwrap(); let t: f64 = a[4].parse().unwrap();
            let y = read_c64(&format!("{}/{}", a[2], c["file"].as_str().unwrap())); let m = tx::sizes::model(c["size"].as_u64().unwrap() as usize);
            let st = rx::told::front_at(&y, c["t0"].as_f64().unwrap() * 8000.0, c["off"].as_f64().unwrap(), if a.iter().any(|x| x == "--exact") { 1 } else { 2 }); let per = (8000.0 / st.rate) as usize;
            let mut r = rx::recv::Receiver::new(st.rate); let end = ((0.25 + t + 0.014) * 8000.0) as usize - 120;
            let b = r.begin(&m, &st, end / per, (t * m.rate).round() as usize, false); println!("{:?}", r.attempt(&m, &b, 10).map(|b| b.len()));
        }
        _ => eprintln!("usage: fountain corpus DIR [--what contact|page] [--jobs N] [--each]"),
    }
}
