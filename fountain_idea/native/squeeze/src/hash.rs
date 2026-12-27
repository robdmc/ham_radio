//! Fingerprints of the text so far: what the guess is based on.

pub const KINDS: usize = 14;
pub type Prints = [u64; KINDS];

#[inline(always)]
pub fn mix(a: u64, b: u64) -> u64 {
    let mut x = (a ^ b.wrapping_add(0x9E37_79B9_7F4A_7C15)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    x ^= x >> 29;
    x = x.wrapping_mul(0x94D0_49BB_1331_11EB);
    x ^ (x >> 32)
}

fn low(c: u8) -> u8 {
    c.to_ascii_lowercase()
}

fn in_word(c: u8) -> bool {
    c.is_ascii_alphanumeric()
}

/// 1 capital, 2 small letter, 3 digit, 4 space, 5 newline, 6 end of message or before the start, 7 the rest
fn class(c: u8) -> u64 {
    match c {
        b'A'..=b'Z' => 1,
        b'a'..=b'z' => 2,
        b'0'..=b'9' => 3,
        b' ' => 4,
        b'\n' => 5,
        0 | 1 => 6,
        _ => 7,
    }
}

/// If a callsign has just ended, its prefix and number (where that station is); otherwise what it was. `t` is the text so far.
pub fn caller(t: &[u8], who: u64) -> u64 {
    let i = t.len();
    if i < 1 || t[i - 1] <= 1 {
        return 0;
    }
    if in_word(t[i - 1]) || i < 5 {
        return who;
    }
    let mut a = i - 1;
    while a > 0 && i - a < 9 && in_word(t[a - 1]) {
        a -= 1;
    }
    let w = &t[a..i - 1];
    if w.len() < 4 || w.len() > 7 {
        return who;
    }
    // letters or a digit, then the number, then 1-4 letters
    let digit = |j: usize| w[j].is_ascii_digit();
    let d = if digit(2) {
        2
    } else if digit(1) {
        1
    } else {
        return who;
    };
    let tail = &w[d + 1..];
    if tail.is_empty() || tail.len() > 4 || tail.iter().any(u8::is_ascii_digit) || digit(0) && (d == 1 || digit(1)) {
        return who;
    }
    w[..=d].iter().fold(9, |h, &c| mix(h, low(c) as u64))
}

/// Fingerprints for the next letter, from what precedes it (`t`, at most the last 60 letters). Case is ignored.
pub fn before(t: &[u8], who: u64) -> Prints {
    let mut f = [0; KINDS];
    f[0] = mix(0, 1000);
    let (mut h, mut shape) = (0, 7);
    for k in 1..=8 {
        let c = if t.len() >= k { low(t[t.len() - k]) } else { 0 };
        h = mix(h, c as u64 + 1);
        if k <= 6 {
            f[k] = mix(h, 1000 + k as u64);
            let s = match c {
                b'a'..=b'z' => b'a',
                b'0'..=b'9' => b'0',
                _ => c,
            };
            shape = mix(shape, s as u64);
        }
    }
    f[7] = mix(h, 1008);
    // the last three words, newest first
    let mut w = [5u64; 3];
    let mut j = t.len();
    for g in &mut w {
        while j > 0 && (in_word(t[j - 1]) || t[j - 1] == b'\'') {
            *g = mix(*g, low(t[j - 1]) as u64);
            j -= 1;
        }
        while j > 0 && !in_word(t[j - 1]) {
            j = if t[j - 1] <= 1 { 0 } else { j - 1 };
        }
    }
    let ab = mix(w[0], w[1]);
    f[8] = mix(w[0], 2000);
    f[9] = mix(ab, 2001);
    f[10] = mix(mix(ab, w[2]), 2002);
    f[11] = mix(mix(w[0], w[2]), 2003);
    f[12] = mix(shape, 2004);
    f[13] = mix(mix(ab, who), 2006);
    f
}

/// Fingerprints for "is it a capital?", once the (small) letter `l` is known. `f` is what `before` gave.
pub fn capital(t: &[u8], l: u8, f: &Prints) -> Prints {
    let n = t.len();
    let back = |k: usize| if n >= k { class(t[n - k]) } else { 6 };
    let (a, b, c, l) = (back(1), back(2), back(3), l as u64);
    let (mut r, mut seen) = (0u64, 0);
    for &c in t.iter().rev().take(39) {
        if seen == 6 {
            break;
        }
        let q = class(c);
        if q <= 2 {
            r = r * 2 + (q == 1) as u64;
            seen += 1;
        }
    }
    r += 1 << seen;
    let (s, ab) = (l * 8 + a, a * 8 + b);
    let mut v = [
        a,
        ab,
        a * 64 + b * 8 + c,
        mix(r, a),
        mix(r, ab),
        mix(l, ab),
        mix(f[8], s),
        mix(f[9], s),
        mix(f[10], s),
        mix(f[3], l),
        mix(f[5], l),
        mix(r & 7, ab),
        mix(r, l),
        mix(f[13], s),
    ];
    for (k, x) in v.iter_mut().enumerate() {
        *x = mix(*x, 3000 + k as u64);
    }
    v
}
