//! The stop signal: a short reply that says "done, I have this message" (stop.py).
use crate::cpm::wave;
use crate::npr::Rng;
use num_complex::Complex;
use sha2::{Digest, Sha256};

const RATE: f64 = 8000. / 30.;

/// Phases of the reply by station `call` to this message with hint k. k >= 8: decoys, never sent.
pub fn pattern(call: &str, body: &[u8], k: u8, secs: f64) -> Vec<u8> {
    let call = call.trim_matches(|c: char| c.is_whitespace() || ('\x1c'..='\x1f').contains(&c)).to_uppercase(); // Python's strip() also takes 1c-1f
    let h = Sha256::new().chain_update([k]).chain_update(call.as_bytes()).chain_update([0]).chain_update(body).finalize();
    let mut rng = Rng::new(u128::from_be_bytes(h[..16].try_into().unwrap()));
    (0..(secs * RATE).round_ties_even() as usize).map(|_| rng.integers(0, 8) as u8).collect()
}

pub fn reply(call: &str, body: &[u8], k: u8, secs: f64) -> Vec<Complex<f32>> {
    wave(&pattern(call, body, k, secs))
}
