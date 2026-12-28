//! What can be known of a block's padding before it is read. A block is the text, zero bytes up to the size, all of it masked: so a padding bit equals the mask's bit.
//! In use as Guess, with the START gate (Receiver::pad, Receiver::loose); the other kinds are for measuring and checking.
use crate::turbo::known_bits;
use tx::code::crc24;
use tx::sizes::{mask, SIZES};

#[derive(Clone, Copy, PartialEq, Debug, Default)]
pub enum Pad {
    Off,
    Oracle, // told where the text ends: every padding bit pinned (the best any receiver could do)
    Lean,   // fixed: how likely each byte is padding, if every length that needs this size is as likely as any other
    #[default] Guess, // in use: the end of the text weighed from the soft bits, again after every round of the decoder
    All,    // check: every message bit pinned to the truth
    Wrong,  // check: every padding bit pinned to the opposite
}

const PIN: f32 = 30.0; // the most the guess may claim
const SURE: f32 = 1e3; // the truth: more than wrong soft bits can outvote

/// The text's length in a masked block.
pub fn text_len(sent: &[u8]) -> usize { mask(sent).iter().rposition(|&b| b != 0).map_or(0, |i| i + 1) }

impl std::str::FromStr for Pad {
    type Err = String;
    fn from_str(s: &str) -> Result<Pad, String> {
        Ok(match s { "off" => Pad::Off, "oracle" => Pad::Oracle, "lean" => Pad::Lean, "guess" => Pad::Guess, "all" => Pad::All, "wrong" => Pad::Wrong, _ => return Err(format!("--pad {s} is not one of off, lean, guess (and for corpus oracle, all, wrong)")) })
    }
}

/// Receiver::loose, added up: which gates count only the bits the prior does not supply.
pub const FIRST: u8 = 1; // the earliest time a size is tried
pub const WORTH: u8 = 2; // bits heard against bits needed, before a full try
pub const START: u8 = 4; // the same inside a full try
pub const RISE: u8 = 8;  // whether a full try is getting anywhere

/// For one try at one size.
pub struct Prior { pad: Pad, size: usize, below: usize, sign: Vec<f32>, pub l: Vec<f32> }

impl Prior {
    /// l: log odds of 0 for each of the k message bits, before anything is heard.
    pub fn new(pad: Pad, sent: &[u8], size: usize) -> Prior {
        let signs = |b: &[u8]| -> Vec<f32> { b.iter().flat_map(|&x| (0..8).rev().map(move |i| 1.0 - 2.0 * (x >> i & 1) as f32)).collect() };
        let sign = signs(&mask(&vec![0; size])); let below = SIZES.iter().rev().find(|&&s| s < size).map_or(0, |&s| s);
        let mut p = Prior { pad, size, below, sign, l: vec![0.0; 8 * size + 24] };
        match pad {
            Pad::Off => {}
            Pad::Oracle | Pad::Wrong => if sent.len() == size { let v = if pad == Pad::Oracle { SURE } else { -1e4 }; // wrong: more than any amount of signal can outvote
                for i in 8 * text_len(sent)..8 * size { p.l[i] = v * p.sign[i]; } },
            Pad::All => if sent.len() == size { let crc = crc24(sent).to_be_bytes(); let b: Vec<u8> = sent.iter().chain(&crc[1..]).cloned().collect(); p.l = signs(&b).iter().map(|s| SURE * s).collect(); },
            Pad::Lean | Pad::Guess => p.weigh(None),
        }
        p
    }

    /// Bits of the block the prior does not supply: what still has to come from the signal.
    pub fn need(&self) -> f64 { self.l.len() as f64 - known_bits(&self.l) }

    pub fn moves(&self) -> bool { self.pad == Pad::Guess }

    /// heard: soft message bits with this prior left out. Every end of the text from below + 1 to size is as likely as any other beforehand;
    /// a bit in the padding must be the mask's, one in the text is either. Each bit's prior is what the other bits say, not itself.
    pub fn weigh(&mut self, heard: Option<&[f32]>) {
        let (lo, s) = (self.below, self.size); let ln2 = std::f64::consts::LN_2;
        // for each bit: how much likelier what was heard is if it is the mask's than if it is either
        let own: Vec<f64> = (0..8 * s).map(|i| heard.map_or(0.0, |h| { let t = (h[i] * self.sign[i]).clamp(-40.0, 40.0) as f64; ln2 - (-t).exp().ln_1p() })).collect();
        // score[e - lo]: all bytes from e on are padding
        let mut score = vec![0f64; s - lo + 1]; for e in (lo + 1..s).rev() { score[e - lo] = score[e - lo + 1] + own[8 * e..8 * e + 8].iter().sum::<f64>(); }
        let add = |a: f64, b: f64| { let m = a.max(b); if m == f64::NEG_INFINITY { m } else { m + (-(a - b).abs()).exp().ln_1p() } };
        // over[e - lo]: the text ends at e or later
        let mut over = score.clone(); for e in (lo + 1..s).rev() { over[e - lo] = add(over[e - lo], over[e - lo + 1]); }
        let mut under = f64::NEG_INFINITY; // the text ends at j or before: byte j is padding
        for j in lo..s {
            if j > lo { under = add(under, score[j - lo]); }
            for i in 8 * j..8 * j + 8 { let odds = under - over[j + 1 - lo] - own[i]; self.l[i] = self.sign[i] * (add(0.0, odds + ln2) as f32).min(PIN); }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn lean_is_the_share_of_ends_before() {
        let p = Prior::new(Pad::Lean, &[], 16); // 13, 14, 15 or 16 bytes of text
        for (j, q) in [(11, 0.0f32), (12, 0.0), (13, 0.25), (14, 0.5), (15, 0.75)] { for i in 0..8 { assert!((p.l[8 * j + i].abs() - ((1.0 + q) / (1.0 - q)).ln()).abs() < 1e-5); } }
        assert!(p.l[128..].iter().all(|&v| v == 0.0));
    }

    #[test]
    fn guess_finds_the_end() {
        let mut b = vec![0u8; 48]; for i in 0..37 { b[i] = (i * 89 + 7) as u8 | 1; } let sent = mask(&b); assert_eq!(text_len(&sent), 37);
        let (o, all) = (Prior::new(Pad::Oracle, &sent, 48), Prior::new(Pad::All, &sent, 48)); let mut g = Prior::new(Pad::Guess, &sent, 48);
        for i in 8 * 37..8 * 48 { assert_eq!(o.l[i], all.l[i]); }
        g.weigh(Some(&all.l)); for i in 8 * 37 + 8..8 * 48 { assert!(g.l[i] * o.l[i] > 0.0 && g.l[i].abs() > 3.0, "{i} {}", g.l[i]); } for i in 0..8 * 36 { assert!(g.l[i].abs() < 0.1); }
    }
}
