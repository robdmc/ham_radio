//! The text compressor of explore/squeeze (plain.py is the rule book), giving exactly the same bytes.
//! It guesses each bit from what followed the last letters and words, both in long training (`Tables`, read-only)
//! and in this contact (`Model`), and an arithmetic coder spends few bits where the guess was good.
//! Everything that decides the bytes is whole numbers.

mod hash;
mod tidy;

use hash::{before, caller, capital, mix, Prints, KINDS};
use std::{io, path::Path, sync::Arc};
pub use tidy::tidy;

const PLACE_BITS: usize = 18; // this contact's memory: 2^18 places for each kind
const PLACES: usize = 1 << PLACE_BITS;
const ROW: usize = 2 * KINDS * 16; // one set of weights: training then contact, 14 kinds each, 16 amounts of evidence
const ROWS1: usize = 24;
const ROWS2: usize = 129;
const RATE: i64 = 262; // how fast it learns: .004 of 2^16
const KEEP: usize = 60; // letters that can matter to the next guess
const MOST: usize = 60000; // letters `take` will read before giving up on finding the end
const BUCKETS: usize = 1 << 21;
const CELLS_AT: usize = 4 * (256 + 1538 + 64) + 64 + 4 * ROW * (ROWS1 + ROWS2);
const FILE: usize = CELLS_AT + 8 * BUCKETS;

/// model.bin. Never changes, so one copy serves every `Model`.
pub struct Tables {
    ln: [i32; 256],
    sq: [i32; 1538],
    /// for each of the 64 things training can say: the evidence, and which weight it uses
    trained: [(i32, u8); 64],
    w1: Box<[i32]>,
    w2: Box<[i32]>,
    raw: Vec<u8>,
}

impl Tables {
    pub fn load(path: &Path) -> io::Result<Arc<Tables>> {
        let raw = std::fs::read(path)?;
        if raw.len() != FILE {
            return Err(io::Error::new(io::ErrorKind::InvalidData, format!("model file is {} bytes, expected {FILE}", raw.len())));
        }
        Ok(Self::from_bytes(raw))
    }

    /// Panics if `raw` is not the length of a model file.
    pub fn from_bytes(raw: Vec<u8>) -> Arc<Tables> {
        assert_eq!(raw.len(), FILE, "wrong length for a model file");
        let mut at = 0;
        let mut ints = |n: usize| -> Vec<i32> {
            let part = &raw[at..at + 4 * n];
            at += 4 * n;
            part.chunks_exact(4).map(|b| i32::from_le_bytes(b.try_into().unwrap())).collect()
        };
        let ln = ints(256).try_into().unwrap();
        let sq = ints(1538).try_into().unwrap();
        let xs = ints(64);
        at += 64;
        let bs = &raw[at - 64..at];
        let trained = std::array::from_fn(|e| (xs[e], bs[e] & 15));
        let mut ints = |n: usize| -> Box<[i32]> {
            let part = &raw[at..at + 4 * n];
            at += 4 * n;
            part.chunks_exact(4).map(|b| i32::from_le_bytes(b.try_into().unwrap())).collect()
        };
        let w1 = ints(ROWS1 * ROW);
        let w2 = ints(ROWS2 * ROW);
        Arc::new(Tables { ln, sq, trained, w1, w2, raw })
    }

    /// What training says about pattern h: 1-63, or 0 if nothing. A bucket is four patterns of 16 bits: 10 to recognise it, 6 for what it says.
    #[inline(always)]
    fn find(&self, h: u64) -> usize {
        let at = CELLS_AT + 8 * ((h >> 1) as usize & (BUCKETS - 1));
        let four = u64::from_le_bytes(self.raw[at..at + 8].try_into().unwrap());
        for s in 0..4 {
            let e = (four >> (16 * s)) & 0xFFFF;
            if e >> 6 == h >> 54 && e & 63 != 0 {
                return (e & 63) as usize;
            }
        }
        0
    }

    /// Evidence to chance (1.0 is 2^16), by table and straight lines between.
    #[inline(always)]
    fn chance(&self, u: i64) -> i64 {
        let u = (u.clamp(-49152, 49151) + 49152) as usize;
        let (i, f) = (u >> 6, (u & 63) as i64);
        (self.sq[i] as i64 * (64 - f) + self.sq[i + 1] as i64 * f + 32) >> 6
    }
}

/// One place in the contact's memory, packed so a lookup touches one word: name (16 bits), times a 1 followed (8), times a 0 followed (8).
#[inline(always)]
fn pack(name: u32, zeros: u32, ones: u32) -> u32 {
    name << 16 | ones << 8 | zeros
}
#[inline(always)]
fn counts(place: u32) -> (u32, u32) {
    (place & 255, place >> 8 & 255)
}

/// How much evidence: 0-7 by count, and 8 more if both 0 and 1 have been seen.
#[inline(always)]
fn amount(zeros: u32, ones: u32) -> usize {
    let n = zeros + ones;
    let b: usize = [1, 2, 4, 8, 16, 48, 150].iter().map(|&m| (n > m) as usize).sum();
    b + 8 * (zeros > 0 && ones > 0) as usize
}

/// Count one more y after pattern h. `at` is where `h` lives in `mem`, if the lookup found it.
#[inline(always)]
fn count(mem: &mut [u32], base: usize, h: u64, at: Option<usize>, y: bool) {
    let total = |p: u32| {
        let (a, z) = counts(p);
        a + z
    };
    let (j, name, zeros, ones) = match at {
        Some(j) => {
            let (a, z) = counts(mem[j]);
            (j, mem[j] >> 16, a, z)
        }
        None => {
            // take one of two places: an empty one, else the one with less in it, and usually leave a busy one alone
            let mut j = base | (h as usize & (PLACES - 1));
            let (here, other) = (mem[j], mem[j ^ 1]);
            if other >> 16 == 0 || (here >> 16 != 0 && total(other) < total(here)) {
                j ^= 1;
            }
            if mem[j] >> 16 != 0 && total(mem[j]) > 1 && (h >> 40) & 3 != 0 {
                return;
            }
            (j, (h >> 48) as u32 | 1, 0, 0)
        }
    };
    let (mut same, mut opposite) = if y { (ones, zeros) } else { (zeros, ones) };
    if same == 255 {
        same = 128;
        opposite = (opposite + 1) / 2;
    }
    if opposite > 1 {
        opposite = (opposite + 2) / 2; // surprised: half forget the opposite
    }
    same += 1;
    mem[j] = if y { pack(name, opposite, same) } else { pack(name, same, opposite) };
}

/// Where in the letter we are, which chooses the weights.
#[derive(Clone, Copy)]
enum Ask {
    Letter(usize), // the bits so far, with a 1 in front
    Capital,
}

/// Who settles each bit: the text being sent, or the bytes being read.
trait Coder {
    /// `p`: chance of a 1, of 2^16. `known`: the bit, if this end knows it.
    fn bit(&mut self, p: u32, known: bool) -> bool;
}

struct Learn;
impl Coder for Learn {
    fn bit(&mut self, _: u32, known: bool) -> bool {
        known
    }
}

/// The interval both ends narrow. lo <= hi always, so nothing here can overflow.
struct Range {
    lo: u32,
    hi: u32,
}
impl Range {
    fn new() -> Range {
        Range { lo: 0, hi: u32::MAX }
    }
    fn middle(&self, p: u32) -> u32 {
        self.lo + ((self.hi - self.lo) >> 16) * p
    }
    /// Keep one side of `mid`, then hand each settled top byte to `out`.
    fn narrow(&mut self, mid: u32, y: bool, mut out: impl FnMut(u8)) {
        if y {
            self.hi = mid;
        } else {
            self.lo = mid + 1;
        }
        while (self.lo ^ self.hi) < 1 << 24 {
            out((self.hi >> 24) as u8);
            self.lo <<= 8;
            self.hi = self.hi << 8 | 255;
        }
    }
}

struct Write {
    range: Range,
    out: Vec<u8>,
}
impl Coder for Write {
    fn bit(&mut self, p: u32, known: bool) -> bool {
        let mid = self.range.middle(p);
        self.range.narrow(mid, known, |b| self.out.push(b));
        known
    }
}
impl Write {
    /// The shortest ending inside the interval. Missing bytes are read as zeros, so closing zeros are dropped.
    fn finish(mut self) -> Vec<u8> {
        let (lo, hi) = (self.range.lo as u64, self.range.hi as u64);
        for m in 0..5 {
            let k = 32 - 8 * m;
            let e = ((lo + (1u64 << k) - 1) >> k) << k;
            if lo <= e && e <= hi {
                self.out.extend_from_slice(&(e as u32).to_be_bytes()[..m]);
                break;
            }
        }
        while self.out.last() == Some(&0) {
            self.out.pop();
        }
        self.out
    }
}

struct Read<'a> {
    range: Range,
    got: u32,
    rest: std::slice::Iter<'a, u8>,
}
impl<'a> Read<'a> {
    fn new(code: &'a [u8]) -> Read<'a> {
        let mut rest = code.iter();
        let got = (0..4).fold(0, |g, _| g << 8 | *rest.next().unwrap_or(&0) as u32);
        Read { range: Range::new(), got, rest }
    }
}
impl Coder for Read<'_> {
    fn bit(&mut self, p: u32, _: bool) -> bool {
        let mid = self.range.middle(p);
        let y = self.got <= mid;
        let (got, rest) = (&mut self.got, &mut self.rest);
        self.range.narrow(mid, y, |_| *got = *got << 8 | *rest.next().unwrap_or(&0) as u32);
        y
    }
}

/// The compressor. Each `read`, `send` and `take` is remembered, and both ends must do the same ones in the same order: so the system reads the example contacts
/// once, then uses a fresh copy for every message, and no message needs another.
#[derive(Clone)]
pub struct Model {
    tables: Arc<Tables>,
    w1: Box<[i32]>,
    w2: Box<[i32]>,
    mem: Box<[u32]>, // KINDS x PLACES
    hist: Vec<u8>,
}

impl Model {
    pub fn new(t: Arc<Tables>) -> Model {
        Model { w1: t.w1.clone(), w2: t.w2.clone(), mem: vec![0; KINDS * PLACES].into(), hist: vec![0], tables: t }
    }

    /// Learn from a text without sending it.
    pub fn read(&mut self, text: &str) {
        self.run(text, &mut Learn);
    }

    /// Compress. What the other end gets back is `tidy(text)`.
    pub fn send(&mut self, text: &str) -> Vec<u8> {
        let mut w = Write { range: Range::new(), out: Vec::new() };
        self.run(text, &mut w);
        w.finish()
    }

    /// Decompress. Any bytes at all give some text, of at most 60000 letters.
    pub fn take(&mut self, code: &[u8]) -> String {
        let mut coder = Read::new(code);
        let mut t = std::mem::take(&mut self.hist);
        let start = t.len();
        let (mut lock, mut who) = (false, 0);
        while t.len() < start + MOST {
            match self.letter(&t, None, &mut lock, &mut who, &mut coder) {
                0 => break,
                l => t.push(l),
            }
        }
        // letters are 7 bits, so this is always plain ASCII
        let text = t[start..].iter().map(|&c| c as char).collect();
        self.remember(t);
        tidy::unlock(text)
    }

    fn run(&mut self, text: &str, coder: &mut impl Coder) {
        let text = tidy::lock(tidy(text));
        let mut t = std::mem::take(&mut self.hist);
        let start = t.len();
        t.extend_from_slice(text.as_bytes());
        let (mut lock, mut who) = (false, 0);
        for i in start..t.len() {
            self.letter(&t[..i], Some(t[i]), &mut lock, &mut who, coder);
        }
        self.letter(&t, Some(0), &mut lock, &mut who, coder);
        self.remember(t);
    }

    fn remember(&mut self, mut t: Vec<u8>) {
        t.push(0);
        self.hist = t[t.len().saturating_sub(KEEP)..].to_vec();
    }

    /// One letter after `t`: seven bits, then, unless a mark at the start settled it, whether it is a capital.
    fn letter(&mut self, t: &[u8], known: Option<u8>, lock: &mut bool, who: &mut u64, coder: &mut impl Coder) -> u8 {
        *who = caller(t, *who);
        let t = &t[t.len().saturating_sub(KEEP)..];
        let f = before(t, *who);
        let kinds = if *who != 0 { KINDS } else { KINDS - 1 }; // the last kind is about where a caller is: no caller, no use
        let c = known.unwrap_or(0);
        let small = c.to_ascii_lowercase();
        let mut node = 1;
        for b in (0..7).rev() {
            let g = f.map(|h| mix(h, node as u64));
            node = node * 2 + self.bit(&g[..kinds], Ask::Letter(node), small >> b & 1 == 1, coder) as usize;
        }
        let mut l = (node - 128) as u8;
        if !*lock && l.is_ascii_lowercase() {
            let g: Prints = capital(t, l, &f);
            if self.bit(&g[..kinds], Ask::Capital, c.is_ascii_uppercase(), coder) {
                l = l.to_ascii_uppercase();
            }
        }
        *lock = l == 2 || l == 3 || (*lock && l != 0);
        l
    }

    /// Guess one bit, let the coder settle it, learn from it.
    fn bit(&mut self, g: &[u64], ask: Ask, known: bool, coder: &mut impl Coder) -> bool {
        let tables = &*self.tables;
        let mut x = [0i64; 2 * KINDS]; // the evidence
        let mut w = [0usize; 2 * KINDS]; // which weight in the row it uses
        let mut at = [None; KINDS];
        let (mut longest, mut place) = (0, false);
        for (k, &h) in g.iter().enumerate() {
            let e = tables.find(h);
            let (evidence, amount_) = tables.trained[e];
            x[k] = evidence as i64;
            w[k] = k * 16 + amount_ as usize;
            if e != 0 {
                if k <= 7 {
                    longest = k;
                }
                place |= k == 13;
            }
            let j = k << PLACE_BITS | (h as usize & (PLACES - 1));
            let name = (h >> 48) as u32 | 1;
            at[k] = [j, j ^ 1].into_iter().find(|&j| self.mem[j] >> 16 == name);
            w[KINDS + k] = (KINDS + k) * 16;
            if let Some(j) = at[k] {
                let (a, z) = counts(self.mem[j]);
                x[KINDS + k] = (tables.ln[z as usize] - tables.ln[a as usize]) as i64;
                w[KINDS + k] += amount(a, z);
            }
        }
        // weights are chosen by the longest pattern known, and by the place in the letter
        let (group, r2) = match ask {
            Ask::Letter(node) => (if place { 2 } else { 0 }, node),
            Ask::Capital => (1, 128),
        };
        let r1 = longest + 8 * group;
        let w1: &mut [i32; ROW] = (&mut self.w1[r1 * ROW..][..ROW]).try_into().unwrap();
        let w2: &mut [i32; ROW] = (&mut self.w2[r2 * ROW..][..ROW]).try_into().unwrap();
        let (mut u, mut v) = (0i64, 0i64);
        for (&x, &w) in x.iter().zip(&w) {
            u += w1[w] as i64 * x;
            v += w2[w] as i64 * x;
        }
        let (u, v) = (u >> 20, v >> 20);
        let p = tables.chance((u + v) >> 1).clamp(1, 65535) as u32;
        let y = coder.bit(p, known);
        let e = (((y as i64) << 16) - tables.chance(u)) * RATE;
        let f = (((y as i64) << 16) - tables.chance(v)) * RATE;
        for (&x, &w) in x.iter().zip(&w) {
            // >> on i64 rounds down, as in Python
            w1[w] = w1[w].wrapping_add(((e * x + (1 << 23)) >> 24) as i32);
            w2[w] = w2[w].wrapping_add(((f * x + (1 << 23)) >> 24) as i32);
        }
        for (k, &h) in g.iter().enumerate() {
            count(&mut self.mem, k << PLACE_BITS, h, at[k], y);
        }
        y
    }
}
