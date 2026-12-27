//! Letters per second, both ways: cargo run -p squeeze --release --example speed
use squeeze::{tidy, Model, Tables};
use std::{path::Path, time::{Duration, Instant}};

fn main() {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../explore");
    let t = Instant::now();
    let tables = Tables::load(&dir.join("squeeze/model.bin")).unwrap();
    println!("load {:?}", t.elapsed());
    let moby = std::fs::read_to_string(dir.join("moby.txt")).unwrap();
    let long = tidy(moby.split('\u{c}').max_by_key(|s| s.chars().count()).unwrap());
    let first = Model::new(tables);
    first.clone().send("warm up");
    let t = Instant::now();
    for _ in 0..20 {
        std::hint::black_box(first.clone());
    }
    println!("clone {:?}", t.elapsed() / 20);
    for (name, m, n) in [("long", long.as_str(), 50u32), ("short", "Hi Pat, copy you fine on 7.104 MHz tonight.", 200)] {
        let (mut send, mut take, mut bytes) = (Duration::ZERO, Duration::ZERO, 0);
        for _ in 0..n {
            let (mut a, mut b) = (first.clone(), first.clone());
            let t = Instant::now();
            let code = a.send(m);
            send += t.elapsed();
            let t = Instant::now();
            let back = b.take(&code);
            take += t.elapsed();
            assert_eq!(back, m);
            bytes = code.len();
        }
        let rate = |d: Duration| (m.len() as f64 * n as f64 / d.as_secs_f64()).round();
        println!("{name}: {} letters, {bytes} bytes, send {} take {} letters/s", m.len(), rate(send), rate(take));
    }
}
