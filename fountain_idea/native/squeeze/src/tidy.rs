//! Turning whatever was typed into the characters that can be sent, and the marks for "all capitals" and "no capitals".

/// Plain keyboard characters only: newline and 0x20 to 0x7e. Everything else is replaced, as `pred.tidy` does.
///
/// The Python uses full Unicode NFKD, which std does not have. Covered here, with the same result as Python:
///   - "\r\n" becomes "\n"; tab and the curly quotes, dashes, ellipsis, degree, ohm and micro signs of `SWAP`
///   - every character from U+0080 to U+017F (Latin-1 and Latin Extended-A): accents are dropped, and signs such as
///     the superscripts, fractions and no-break space come out as in Python. Letters that are not a plain letter plus an
///     accent (ß æ ø ð þ đ ħ ı ł ŋ œ ŧ and their capitals) become '?', in Python too
///   - separate combining accents U+0300 to U+036F (how macOS may write é) are dropped
/// NOT covered: everything else that NFKD can take apart, which becomes '?' here but something readable in Python:
/// Vietnamese and other letters from U+0180 up (ế, ǎ, ș), full-width letters, ligatures such as ﬁ, Roman numeral
/// signs, ™, the special-width spaces U+2000 to U+200A and U+202F, and so on. The two ends still agree, because tidying happens before sending.
pub fn tidy(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    let mut it = s.chars().peekable();
    while let Some(c) = it.next() {
        match c {
            '\r' if it.peek() == Some(&'\n') => {}
            '\n' | ' '..='~' => out.push(c),
            '\u{300}'..='\u{36f}' => {}
            _ => out.push_str(swap(c)),
        }
    }
    out
}

/// Made by running pred.tidy on every character from U+0080 to U+017F, plus `SWAP`.
fn swap(c: char) -> &'static str {
    match c {
        '\t' => " ",
        '\u{2018}' | '\u{2019}' => "'",
        '\u{201c}' | '\u{201d}' => "\"",
        '\u{2013}' | '\u{2014}' => "-",
        '\u{2026}' => "...",
        '\u{3a9}' | '\u{2126}' => " ohm",
        '\u{3bc}' => "u",
        '\u{a0}' | '¨' | '¯' | '´' | '¸' => " ",
        'ª' | 'à' | 'á' | 'â' | 'ã' | 'ä' | 'å' | 'ā' | 'ă' | 'ą' => "a",
        '°' => " deg",
        '²' => "2",
        '³' => "3",
        'µ' | 'ù' | 'ú' | 'û' | 'ü' | 'ũ' | 'ū' | 'ŭ' | 'ů' | 'ű' | 'ų' => "u",
        '¹' => "1",
        'º' | 'ò' | 'ó' | 'ô' | 'õ' | 'ö' | 'ō' | 'ŏ' | 'ő' => "o",
        '¼' => "1?4",
        '½' => "1?2",
        '¾' => "3?4",
        'À' | 'Á' | 'Â' | 'Ã' | 'Ä' | 'Å' | 'Ā' | 'Ă' | 'Ą' => "A",
        'Ç' | 'Ć' | 'Ĉ' | 'Ċ' | 'Č' => "C",
        'È' | 'É' | 'Ê' | 'Ë' | 'Ē' | 'Ĕ' | 'Ė' | 'Ę' | 'Ě' => "E",
        'Ì' | 'Í' | 'Î' | 'Ï' | 'Ĩ' | 'Ī' | 'Ĭ' | 'Į' | 'İ' => "I",
        'Ñ' | 'Ń' | 'Ņ' | 'Ň' => "N",
        'Ò' | 'Ó' | 'Ô' | 'Õ' | 'Ö' | 'Ō' | 'Ŏ' | 'Ő' => "O",
        'Ù' | 'Ú' | 'Û' | 'Ü' | 'Ũ' | 'Ū' | 'Ŭ' | 'Ů' | 'Ű' | 'Ų' => "U",
        'Ý' | 'Ŷ' | 'Ÿ' => "Y",
        'ç' | 'ć' | 'ĉ' | 'ċ' | 'č' => "c",
        'è' | 'é' | 'ê' | 'ë' | 'ē' | 'ĕ' | 'ė' | 'ę' | 'ě' => "e",
        'ì' | 'í' | 'î' | 'ï' | 'ĩ' | 'ī' | 'ĭ' | 'į' => "i",
        'ñ' | 'ń' | 'ņ' | 'ň' => "n",
        'ý' | 'ÿ' | 'ŷ' => "y",
        'Ď' => "D",
        'ď' => "d",
        'Ĝ' | 'Ğ' | 'Ġ' | 'Ģ' => "G",
        'ĝ' | 'ğ' | 'ġ' | 'ģ' => "g",
        'Ĥ' => "H",
        'ĥ' => "h",
        'Ĳ' => "IJ",
        'ĳ' => "ij",
        'Ĵ' => "J",
        'ĵ' => "j",
        'Ķ' => "K",
        'ķ' => "k",
        'Ĺ' | 'Ļ' | 'Ľ' => "L",
        'ĺ' | 'ļ' | 'ľ' => "l",
        'Ŀ' => "L?",
        'ŀ' => "l?",
        'ŉ' => "?n",
        'Ŕ' | 'Ŗ' | 'Ř' => "R",
        'ŕ' | 'ŗ' | 'ř' => "r",
        'Ś' | 'Ŝ' | 'Ş' | 'Š' => "S",
        'ś' | 'ŝ' | 'ş' | 'š' | 'ſ' => "s",
        'Ţ' | 'Ť' => "T",
        'ţ' | 'ť' => "t",
        'Ŵ' => "W",
        'ŵ' => "w",
        'Ź' | 'Ż' | 'Ž' => "Z",
        'ź' | 'ż' | 'ž' => "z",
        _ => "?",
    }
}

/// Three ways to write: Proper needs no mark; ALL CAPITALS and no capitals get one mark in front and are sent in small letters.
/// `s` must be tidy already.
pub(crate) fn lock(s: String) -> String {
    let upper = !s.bytes().any(|c| c.is_ascii_lowercase());
    let lower = !s.bytes().any(|c| c.is_ascii_uppercase());
    if s.bytes().filter(u8::is_ascii_alphabetic).count() < 8 || !(upper || lower) {
        return s;
    }
    let mut out = String::with_capacity(s.len() + 1);
    out.push(if upper { '\u{2}' } else { '\u{3}' });
    out.push_str(&s.to_ascii_lowercase());
    out
}

pub(crate) fn unlock(s: String) -> String {
    match s.as_bytes().first() {
        Some(2) => s[1..].to_ascii_uppercase(),
        Some(3) => s[1..].to_string(),
        _ => s,
    }
}
