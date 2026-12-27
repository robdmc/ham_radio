//! Time per message bit of one Siso::run, best of many runs. cargo run --release --example turbo_speed
use rx::turbo::Siso;
use std::{hint::black_box, time::Instant};

fn main() {
    let mut x = 0x9E37_79B9_7F4A_7C15u64;
    let mut soft = |k: usize| -> Vec<f32> {
        (0..k).map(|_| { x ^= x << 13; x ^= x >> 7; x ^= x << 17; (x >> 40) as f32 / (1u32 << 24) as f32 * 12.0 - 6.0 }).collect()
    };
    let mut siso = Siso::new();
    for k in [280, 8216] {
        let (u, p, q) = (soft(k), soft(k), soft(k));
        let (mut a, mut b, mut c) = (vec![0f32; k], vec![0f32; k], vec![0f32; k]);
        for parity in [true, false] {
            let mut best = f64::MAX;
            for _ in 0..200_000_000 / (k * 100) {
                let t = Instant::now();
                siso.run(black_box(&u), black_box(&p), black_box(&q), &mut a, if parity { Some((&mut b, &mut c)) } else { None });
                best = best.min(t.elapsed().as_nanos() as f64);
                black_box((&a, &b, &c));
            }
            println!("k = {k:5}, parity outputs {parity:5}: {:6.1} ns per bit", best / k as f64);
        }
    }
}
