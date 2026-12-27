//! Message bits + checksum -> endless coded stream: checksum, 8-state encoder, and the order the coded bits go out in (gmsk.py).
use crate::npr::Rng;

const POLY: u32 = 0x864CFB;

pub fn crc24(b: &[u8]) -> u32 {
    let mut c: u32 = 0xB704CE;
    for &x in b {
        c ^= (x as u32) << 16;
        for _ in 0..8 {
            c = c << 1 ^ if c & 0x800000 != 0 { POLY | 1 << 24 } else { 0 };
        }
    }
    c
}

/// 8-state recursive encoder, feedback 13, outputs 15 and 17 (octal).
const fn make_trellis() -> ([[u8; 2]; 8], [[[u8; 2]; 2]; 8]) {
    let (mut nxt, mut out) = ([[0u8; 2]; 8], [[[0u8; 2]; 2]; 8]);
    let mut s = 0;
    while s < 8 {
        let (r0, r1, r2) = ((s >> 2 & 1) as u8, (s >> 1 & 1) as u8, (s & 1) as u8); // newest first
        let mut u = 0;
        while u < 2 {
            let f = u as u8 ^ r1 ^ r2;
            out[s][u] = [f ^ r0 ^ r2, f ^ r0 ^ r1 ^ r2];
            nxt[s][u] = f << 2 | r0 << 1 | r1;
            u += 1;
        }
        s += 1;
    }
    (nxt, out)
}

/// NXT[state][bit]: next state. OUT[state][bit]: the two parity bits.
pub const NXT: [[u8; 2]; 8] = make_trellis().0;
pub const OUT: [[[u8; 2]; 2]; 8] = make_trellis().1;

/// Appends all first parities, then all second parities.
fn encode(u: impl ExactSizeIterator<Item = u8>, all: &mut Vec<u8>) {
    let (n, at, mut s) = (u.len(), all.len(), 0usize);
    all.resize(at + 2 * n, 0);
    for (i, b) in u.enumerate() {
        let [p, q] = OUT[s][b as usize];
        all[at + i] = p;
        all[at + n + i] = q;
        s = NXT[s][b as usize] as usize;
    }
}

/// Takes the first number at least s from each of the last s taken, over and over; None if it gets stuck.
/// near[x]: how many of the last s taken are closer than s to x.
fn apart(mut left: Vec<u32>, s: usize) -> Option<Vec<u32>> {
    let k = left.len();
    let mut near = vec![0u32; k];
    let mut out: Vec<u32> = Vec::with_capacity(k);
    let span = |w: u32| (w as usize + 1).saturating_sub(s)..(w as usize + s).min(k);
    for i in 0..k {
        let j = left.iter().position(|&x| near[x as usize] == 0)?;
        let x = left.remove(j);
        out.push(x);
        near[span(x)].iter_mut().for_each(|c| *c += 1);
        if i >= s {
            near[span(out[i - s])].iter_mut().for_each(|c| *c -= 1);
        }
    }
    Some(out)
}

/// A shuffle in which neighbours land at least s apart; s shrinks until one is found.
fn spread(rng: &mut Rng, k: usize, mut s: usize) -> Vec<u32> {
    loop {
        if let Some(out) = apart(rng.permutation(k), s) {
            return out;
        }
        s = ((s as f64 * 0.95) as usize).max(1);
    }
}

/// k message bits -> an endless stream. order[i]: which of the 5k coded bits (message, then each encoder's two parities) goes out i-th.
#[derive(Clone, Debug)]
pub struct Code {
    pub k: usize,
    pub perm: Vec<u32>,
    pub order: Vec<u32>,
}

impl Code {
    pub fn new(k: usize, n: usize) -> Code {
        let mut rng = Rng::new(k as u128);
        let perm = spread(&mut rng, k, (k as f64 / 2.).sqrt() as usize);
        rng.permutation(k); // drawn and never used in the Python; the later draws depend on it
        let step = k / (k / 24).max(1);
        let w = k as u32;
        // first out: the message bits and a few parities of each encoder; then the other first parities; then the second ones
        let mut first: Vec<u32> = (0..w).chain((w..2 * w).step_by(step)).chain((3 * w..4 * w).step_by(step)).collect();
        let mut rest: Vec<u32> = (w..2 * w).chain(3 * w..4 * w).filter(|x| (x % w) as usize % step != 0).collect();
        let mut last: Vec<u32> = (2 * w..3 * w).chain(4 * w..5 * w).collect();
        rng.shuffle(&mut first);
        rng.shuffle(&mut rest);
        rng.shuffle(&mut last);
        let mut order = first;
        order.append(&mut rest);
        order.append(&mut last);
        while order.len() < n {
            order.extend(rng.permutation(5 * k));
        }
        order.truncate(n);
        Code { k, perm, order }
    }

    /// u: k bits (0/1) -> the n coded bits in sending order.
    pub fn send(&self, u: &[u8]) -> Vec<u8> {
        assert_eq!(u.len(), self.k);
        let mut all = Vec::with_capacity(5 * self.k);
        all.extend_from_slice(u);
        encode(u.iter().copied(), &mut all);
        encode(self.perm.iter().map(|&i| u[i as usize]), &mut all);
        self.order.iter().map(|&i| all[i as usize]).collect()
    }
}
