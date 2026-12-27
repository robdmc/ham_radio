//! Time of the path fit, nanoseconds per sample: best of many runs. cargo run --release --example pathfit
use num_complex::Complex;
use std::time::Instant;

fn main() {
    let mut z = 88172645463325252u64;
    let mut u = move || { z ^= z << 13; z ^= z >> 7; z ^= z << 17; (z >> 40) as f32 / (1u64 << 24) as f32 * 2.0 - 1.0 };
    let d = 5; let power = [0.003f32, 0.6, 1.6, 1.1, 0.01];
    for n in [400usize, 1600, 12800, 48000] {
        let y: Vec<_> = (0..n).map(|_| Complex::new(u(), u())).collect();
        let s: Vec<_> = (0..n * d).map(|_| Complex::new(u(), u())).collect();
        let w: Vec<f32> = (0..n).map(|_| 10f32.powf(1.5 * u())).collect();
        let mut fit = rx::path::PathFit::default(); let mut h = vec![]; let mut best = f64::MAX;
        for _ in 0..(20_000_000 / n).min(3000) {
            let t = Instant::now(); fit.fit(&y, &s, d, &w, &power, 800.0, &mut h);
            best = best.min(t.elapsed().as_secs_f64()); std::hint::black_box(&h);
        }
        println!("n = {n:6}: {:7.2} ns per sample", best * 1e9 / n as f64);
    }
}
