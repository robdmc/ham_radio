//! numpy's `default_rng(seed)`, bit for bit: SeedSequence, PCG64 (XSL-RR), and the draws the signal format uses.

const MULT: u128 = 0x2360ed051fc65da44385df649fccf645;

#[derive(Clone, Debug)]
pub struct Rng {
    state: u128,
    inc: u128,
    half: Option<u32>, // high half of the last 64-bit draw, not yet handed out
}

/// SeedSequence(seed).generate_state(4, uint64)
fn seed_words(seed: u128) -> [u64; 4] {
    let mut h: u32 = 0x43b0d7e5;
    let mut hash = |x: u32| {
        let x = x ^ h;
        h = h.wrapping_mul(0x931e8875);
        let x = x.wrapping_mul(h);
        x ^ x >> 16
    };
    let mix = |x: u32, y: u32| {
        let r = x.wrapping_mul(0xca01f9dd).wrapping_sub(y.wrapping_mul(0x4973f715));
        r ^ r >> 16
    };
    let mut pool = [0u32; 4];
    for (i, p) in pool.iter_mut().enumerate() {
        *p = hash((seed >> (32 * i)) as u32);
    }
    for src in 0..4 {
        for dst in 0..4 {
            if src != dst {
                pool[dst] = mix(pool[dst], hash(pool[src]));
            }
        }
    }
    let mut h: u32 = 0x8b51f9dd;
    let mut out = [0u64; 4];
    for i in 0..8 {
        let x = pool[i % 4] ^ h;
        h = h.wrapping_mul(0x58f38ded);
        let x = x.wrapping_mul(h);
        out[i / 2] |= ((x ^ x >> 16) as u64) << (32 * (i % 2));
    }
    out
}

impl Rng {
    /// `np.random.default_rng(seed)`
    pub fn new(seed: u128) -> Rng {
        let w = seed_words(seed);
        let wide = |hi: u64, lo: u64| (hi as u128) << 64 | lo as u128;
        let mut r = Rng { state: 0, inc: wide(w[2], w[3]) << 1 | 1, half: None };
        r.step();
        r.state = r.state.wrapping_add(wide(w[0], w[1]));
        r.step();
        r
    }

    fn step(&mut self) {
        self.state = self.state.wrapping_mul(MULT).wrapping_add(self.inc);
    }

    /// Leaves a waiting half draw waiting, as numpy does.
    pub fn next_u64(&mut self) -> u64 {
        self.step();
        ((self.state >> 64) as u64 ^ self.state as u64).rotate_right((self.state >> 122) as u32)
    }

    /// Low half of a fresh 64-bit draw, then its high half.
    pub fn next_u32(&mut self) -> u32 {
        if let Some(x) = self.half.take() {
            return x;
        }
        let x = self.next_u64();
        self.half = Some((x >> 32) as u32);
        x as u32
    }

    /// 0..=max, by Lemire's method; max 0 draws nothing.
    fn bounded(&mut self, max: u64) -> u64 {
        if max == 0 {
            0
        } else if max < u32::MAX as u64 {
            let n = max as u32 + 1;
            let mut m = self.next_u32() as u64 * n as u64;
            if (m as u32) < n {
                let bar = (u32::MAX - max as u32) % n;
                while (m as u32) < bar {
                    m = self.next_u32() as u64 * n as u64;
                }
            }
            m >> 32
        } else if max == u32::MAX as u64 {
            self.next_u32() as u64
        } else if max == u64::MAX {
            self.next_u64()
        } else {
            let n = max + 1;
            let mut m = self.next_u64() as u128 * n as u128;
            if (m as u64) < n {
                let bar = (u64::MAX - max) % n;
                while (m as u64) < bar {
                    m = self.next_u64() as u128 * n as u128;
                }
            }
            (m >> 64) as u64
        }
    }

    /// `integers(low, high)`: high left out.
    pub fn integers(&mut self, low: i64, high: i64) -> i64 {
        assert!(low < high, "low >= high");
        low.wrapping_add(self.bounded(high.wrapping_sub(low) as u64 - 1) as i64)
    }

    /// `integers(low, high, n)`
    pub fn integers_vec(&mut self, low: i64, high: i64, n: usize) -> Vec<i64> {
        (0..n).map(|_| self.integers(low, high)).collect()
    }

    /// `integers(0, 256, n, np.uint8)`: four bytes per 32-bit draw, lowest first; what is left of the last draw is dropped.
    pub fn bytes(&mut self, n: usize) -> Vec<u8> {
        let mut out = Vec::with_capacity(n + 3);
        while out.len() < n {
            out.extend_from_slice(&self.next_u32().to_le_bytes());
        }
        out.truncate(n);
        out
    }

    /// 0..=max by masking and drawing again (numpy's random_interval): what shuffles use, unlike `integers`.
    fn interval(&mut self, max: u32) -> u32 {
        let mask = u32::MAX.checked_shr(max.leading_zeros()).unwrap_or(0);
        loop {
            let x = self.next_u32() & mask;
            if x <= max {
                return x;
            }
        }
    }

    /// `shuffle(a)`, 1-d, under 2^32 long
    pub fn shuffle<T>(&mut self, a: &mut [T]) {
        for i in (1..a.len()).rev() {
            let j = self.interval(u32::try_from(i).unwrap()) as usize;
            a.swap(i, j);
        }
    }

    /// `permutation(n)`
    pub fn permutation(&mut self, n: usize) -> Vec<u32> {
        let mut a: Vec<u32> = (0..n as u32).collect();
        self.shuffle(&mut a);
        a
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Ranges around and beyond 32 bits, bytes, and the half draw kept across 64-bit ones; answers from numpy 2.5.5.
    #[test]
    fn wide_ranges() {
        let mut r = Rng::new(11);
        assert_eq!(r.integers_vec(0, 8, 3), [1, 1, 6]);
        assert_eq!(r.integers_vec(0, 1 << 32, 3), [2144382090, 2534171772, 2583415774]);
        assert_eq!(r.integers_vec(-5, 3 << 61, 4), [198457048187164778, 1023282984009841296, 897715062001269063, 4301897804982704992]);
        assert_eq!(r.integers(3, 4), 3);
        assert_eq!(r.integers_vec(0, (1 << 32) - 1, 2), [3729466511, 1584813397]);
        assert_eq!(r.integers_vec(0, (1 << 32) + 1, 2), [2196403419, 2846888804]);
        assert_eq!(r.integers_vec(0, 3 << 30, 6), [3203638094, 886831769, 2756461439, 1120170334, 2538453214, 797658017]);
        assert_eq!(r.bytes(5), [81, 192, 156, 171, 194]);
        assert_eq!(r.integers_vec(0, 8, 3), [4, 7, 6]);
    }
}
