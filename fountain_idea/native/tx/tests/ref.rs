//! Against the Python modem's answers in ref.json (made by native/tools/ref.py).
use serde_json::Value;
use sha2::{Digest, Sha256};
use tx::{code::crc24, cpm::Cpm, npr::Rng, sizes, stop};

fn answers() -> Value {
    serde_json::from_str(include_str!("ref.json")).unwrap()
}
fn ints(v: &Value) -> Vec<i64> {
    v.as_array().unwrap().iter().map(|x| x.as_i64().unwrap()).collect()
}
fn wide<T: Copy + Into<i64>>(v: &[T]) -> Vec<i64> {
    v.iter().map(|&x| x.into()).collect()
}
fn sha(b: &[u8]) -> String {
    Sha256::digest(b).iter().map(|x| format!("{x:02x}")).collect()
}
fn sha32(v: &[u32]) -> String {
    sha(&v.iter().flat_map(|x| x.to_le_bytes()).collect::<Vec<_>>())
}
fn raw(s: usize) -> Vec<u8> {
    (0..s).map(|i| ((i * 37 + s) % 256) as u8).collect()
}

#[test]
fn rng() {
    let a = &answers()["rng"];
    let (mut r, w) = (Rng::new(7), &a["seed7"]);
    assert_eq!(r.integers_vec(0, 8, 6), ints(&w["ints8"]));
    assert_eq!(r.integers(-10, 11), w["one"].as_i64().unwrap());
    assert_eq!(wide(&r.permutation(10)), ints(&w["perm10"]));
    assert_eq!(r.integers_vec(0, 2, 9), ints(&w["ints2"]));
    let mut x: Vec<i64> = (100..120).collect();
    r.shuffle(&mut x);
    assert_eq!(x, ints(&w["shuffled"]));
    assert_eq!(r.integers_vec(0, 1 << 20, 4), ints(&w["big"]));
    assert_eq!(wide(&Rng::new(5).bytes(9)), ints(&a["seed5_u8"]));
    let w = &a["wide_seed"];
    assert_eq!(Rng::new(w["seed"].as_str().unwrap().parse().unwrap()).integers_vec(0, 8, 12), ints(&w["ints8"]));
    assert_eq!(sha32(&Rng::new(0).permutation(5000)), a["seed0_perm"].as_str().unwrap());
}

#[test]
fn crc() {
    let all: Vec<u8> = (0..=255).collect();
    assert_eq!(wide(&[crc24(b""), crc24(b"123456789"), crc24(&all)]), ints(&answers()["crc24"]));
}

#[test]
fn all_sizes() {
    let a = &answers()["sizes"];
    assert_eq!(a.as_object().unwrap().len(), sizes::SIZES.len());
    for s in sizes::SIZES {
        let (w, m) = (&a[s.to_string()], sizes::model(s));
        let same = |name: &str, got: String| assert_eq!(got, w[name].as_str().unwrap(), "size {s}: {name}");
        let count = |name: &str, got: usize| assert_eq!(got as u64, w[name].as_u64().unwrap(), "size {s}: {name}");
        let near = |name: &str, got: f64| {
            let want = w[name].as_f64().unwrap();
            assert!((got / want - 1.).abs() < 1e-12, "size {s}: {name} {got} {want}")
        };
        let b = sizes::mask(&raw(s));
        assert_eq!(sizes::mask(&b), raw(s));
        let v = m.symbols(&b);
        count("n", v.len());
        count("n", m.known.len());
        count("nd", m.data.len());
        count("k", m.code.k);
        near("longest", sizes::longest(s));
        near("seconds", m.seconds);
        near("first", m.first);
        same("known", sha(&m.known.iter().map(|&x| x as u8).collect::<Vec<_>>()));
        same("v", sha(&m.v));
        same("data", sha32(&m.data));
        same("flip", sha(m.flip.as_flattened()));
        same("order", sha32(&m.code.order));
        same("perm", sha32(&m.code.perm));
        same("starts", sha32(&m.starts));
        assert_eq!(wide(&m.starts[..8]), ints(&w["starts8"]));
        same("mask", if s <= 32 { b.iter().map(|x| format!("{x:02x}")).collect() } else { sha(&b) });
        let crc = crc24(&b).to_be_bytes();
        let u: Vec<u8> = b.iter().chain(&crc[1..]).flat_map(|x| (0..8).rev().map(move |i| x >> i & 1)).collect();
        same("coded", sha(&m.code.send(&u)));
        assert_eq!(wide(&v[..40]), ints(&w["symbols40"]), "size {s}: symbols40");
        same("symbols", sha(&v));
    }
}

#[test]
fn wave() {
    let a = &answers()["wave"];
    let w = sizes::model(8).send(&sizes::mask(&(0..8).collect::<Vec<u8>>()));
    assert_eq!(w.len() as u64, a["n"].as_u64().unwrap());
    for (j, i) in ints(&a["at"]).into_iter().enumerate() {
        let (re, im) = (a["re"][j].as_f64().unwrap(), a["im"][j].as_f64().unwrap());
        let e = (w[i as usize].re as f64 - re).hypot(w[i as usize].im as f64 - im);
        assert!(e < 2e-6, "sample {i}: off by {e}");
    }
}

#[test]
fn stop_signal() {
    let a = &answers()["stop"];
    let hex = a["body"].as_str().unwrap();
    let body: Vec<u8> = (0..hex.len() / 2).map(|i| u8::from_str_radix(&hex[2 * i..2 * i + 2], 16).unwrap()).collect();
    let call = a["call"].as_str().unwrap();
    for (j, k) in [0, 7, 15].into_iter().enumerate() {
        assert_eq!(wide(&stop::pattern(call, &body, k, 1.)[..24]), ints(&a["patterns"][j]), "hint {k}");
    }
    assert_eq!(stop::pattern(call, &body, 0, 1.), stop::pattern("AA1AA", &body, 0, 1.));
    assert_eq!(stop::pattern(call, &body, 0, 1.).len() as u64, a["n"].as_u64().unwrap());
    assert_eq!(stop::reply(call, &body, 0, 1.).len() as u64, a["wave_n"].as_u64().unwrap());
}

/// cargo test -p tx --release -- --nocapture build_time
#[test]
fn build_time() {
    let all = std::time::Instant::now();
    let each: Vec<String> = sizes::SIZES
        .iter()
        .map(|&s| {
            let t = std::time::Instant::now();
            std::hint::black_box(Cpm::new(s, sizes::longest(s)));
            format!("{s}: {:.1}", t.elapsed().as_secs_f64() * 1e3)
        })
        .collect();
    println!("building all 16: {:.1} ms ({})", all.elapsed().as_secs_f64() * 1e3, each.join(", "));
}
