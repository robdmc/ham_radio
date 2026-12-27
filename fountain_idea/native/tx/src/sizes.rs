//! The block sizes in use and their signals (talk.py).
use crate::cpm::Cpm;
use crate::npr::Rng;
use std::collections::HashMap;
use std::sync::{Arc, Mutex, OnceLock};

/// Useful bytes per block.
pub const SIZES: [usize; 16] = [8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536];

/// Seconds until the sender gives up.
pub fn longest(size: usize) -> f64 {
    (size as f64 / 8.).max(16.)
}

/// The signal for blocks of this size; built once, then shared.
pub fn model(size: usize) -> Arc<Cpm> {
    static MADE: OnceLock<Mutex<HashMap<usize, Arc<OnceLock<Arc<Cpm>>>>>> = OnceLock::new();
    let slot = MADE.get_or_init(Default::default).lock().unwrap_or_else(|e| e.into_inner()).entry(size).or_default().clone();
    slot.get_or_init(|| Arc::new(Cpm::new(size, longest(size)))).clone() // built outside the map's lock: other sizes need not wait
}

/// Scrambles a block, differently for each size; twice gives it back.
pub fn mask(b: &[u8]) -> Vec<u8> {
    b.iter().zip(Rng::new(b.len() as u128).bytes(b.len())).map(|(x, r)| x ^ r).collect()
}
