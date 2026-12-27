//! Same bytes as the Python, both ways. fixed.json is the acceptance test; extra.txt (not in git) has more messages, garbage and odd characters, also made by pred.py.
use squeeze::{tidy, Model, Tables};
use std::{path::PathBuf, sync::Arc};

fn python(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../explore/squeeze").join(name)
}
fn tables() -> Arc<Tables> {
    Tables::load(&python("model.bin")).unwrap()
}
fn hex(s: &str) -> Vec<u8> {
    let s = if s == "-" { "" } else { s };
    (0..s.len()).step_by(2).map(|i| u8::from_str_radix(&s[i..i + 2], 16).unwrap()).collect()
}
fn text(s: &str) -> String {
    String::from_utf8(hex(s)).unwrap()
}

/// The strings of the JSON list of lists that follows `"key":`. Just enough JSON for fixed.json.
fn lists(json: &str, key: &str) -> Vec<Vec<String>> {
    let at = json.find(&format!("\"{key}\":")).unwrap() + key.len() + 3;
    let (mut depth, mut out, mut it) = (0, vec![], json[at..].chars());
    while let Some(c) = it.next() {
        match c {
            '[' => {
                depth += 1;
                if depth == 2 {
                    out.push(vec![]);
                }
            }
            ']' => {
                depth -= 1;
                if depth == 0 {
                    break;
                }
            }
            '"' => {
                let mut s = String::new();
                loop {
                    match it.next().unwrap() {
                        '"' => break,
                        '\\' => s.push(match it.next().unwrap() {
                            'n' => '\n',
                            c @ ('"' | '\\' | '/') => c,
                            c => panic!("escape {c} not handled"),
                        }),
                        c => s.push(c),
                    }
                }
                out.last_mut().unwrap().push(s);
            }
            _ => {}
        }
    }
    out
}

#[test]
fn fixed_json() {
    let json = std::fs::read_to_string(python("fixed.json")).unwrap();
    let (talk, bytes, t) = (lists(&json, "talk"), lists(&json, "bytes"), tables());
    let mut n = 0;
    assert_eq!(talk.len(), bytes.len());
    for (talk, bytes) in talk.iter().zip(&bytes) {
        assert_eq!(talk.len(), bytes.len());
        let (mut a, mut b) = (Model::new(t.clone()), Model::new(t.clone()));
        for (m, want) in talk.iter().zip(bytes) {
            let code = a.send(m);
            assert_eq!(code, hex(want), "{m:?}");
            assert_eq!(&b.take(&code), m);
            n += 1;
        }
    }
    assert_eq!(n, 27);
}

#[test]
fn extra() {
    let t = tables();
    let (mut a, mut b) = (Model::new(t.clone()), Model::new(t.clone()));
    let (mut sent, mut taken, mut tidied) = (0, 0, 0);
    // extra.txt is kept out of git (its garbage cases come out as text that looks like real callsigns); without it there is nothing to check here
    let Ok(all) = std::fs::read_to_string(concat!(env!("CARGO_MANIFEST_DIR"), "/tests/extra.txt")) else { eprintln!("tests/extra.txt is not here: skipped"); return };
    for line in all.lines().skip(1) {
        let w: Vec<&str> = line.split(' ').collect();
        match w[0] {
            "new" => (a, b) = (Model::new(t.clone()), Model::new(t.clone())),
            "send" => {
                let m = text(w[1]);
                let code = a.send(&m);
                assert_eq!(code, hex(w[2]), "{m:?}");
                assert_eq!(b.take(&code), tidy(&m));
                sent += 1;
            }
            "take" => {
                assert_eq!(b.take(&hex(w[1])), text(w[2]), "{}", w[1]);
                taken += 1;
            }
            "tidy" => {
                assert_eq!(tidy(&text(w[1])), text(w[2]), "{}", w[1]);
                tidied += 1;
            }
            _ => panic!("{line}"),
        }
    }
    println!("{sent} sent, {taken} garbage, {tidied} tidied");
    assert!(sent > 90 && taken > 200 && tidied > 490);
}

#[test]
fn read_is_send_without_the_bytes() {
    let t = tables();
    let (mut a, mut b) = (Model::new(t.clone()), Model::new(t));
    a.read("CQ CQ DE K1ABC K1ABC K");
    b.send("CQ CQ DE K1ABC K1ABC K");
    let mut c = a.clone();
    let code = a.send("K1ABC DE W9XYZ KN");
    assert_eq!(code, b.send("K1ABC DE W9XYZ KN"));
    assert_eq!(c.take(&code), "K1ABC DE W9XYZ KN");
}

/// Garbage always ends, within the cap, and the model still works afterwards.
#[test]
fn garbage_ends() {
    let t = tables();
    let (mut m, mut r, mut longest) = (Model::new(t), 1u64, 0);
    for n in 0..200 {
        let code: Vec<u8> = (0..n * 3)
            .map(|_| {
                r = r.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
                (r >> 56) as u8
            })
            .collect();
        let s = m.take(&code);
        assert!(s.is_ascii());
        longest = longest.max(s.len());
    }
    println!("longest {longest}");
    assert!(longest <= 60000);
    let mut other = m.clone();
    let code = m.send("Still here, 73");
    assert_eq!(other.take(&code), "Still here, 73");
}
