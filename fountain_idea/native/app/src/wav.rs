//! Reading I/Q recordings: two-channel WAV, 16-bit whole numbers or 32-bit floating point.
use num_complex::Complex;
use std::io::{Read, Seek, SeekFrom};

pub struct Wav { f: std::io::BufReader<std::fs::File>, pub rate: f64, float: bool, left: u64 }

impl Wav {
    pub fn open(path: &str) -> std::io::Result<Wav> {
        let mut f = std::io::BufReader::with_capacity(1 << 20, std::fs::File::open(path)?); let mut h = [0u8; 12]; f.read_exact(&mut h)?;
        if &h[0..4] != b"RIFF" || &h[8..12] != b"WAVE" { return Err(std::io::Error::new(std::io::ErrorKind::InvalidData, "not a WAV file")); }
        let (mut rate, mut float) = (0f64, false);
        loop {
            let mut c = [0u8; 8]; f.read_exact(&mut c)?; let n = u32::from_le_bytes(c[4..8].try_into().unwrap()) as u64;
            if &c[0..4] == b"fmt " {
                let mut b = vec![0u8; n as usize]; f.read_exact(&mut b)?; let fmt = u16::from_le_bytes([b[0], b[1]]); let ch = u16::from_le_bytes([b[2], b[3]]); let bits = u16::from_le_bytes([b[14], b[15]]);
                rate = u32::from_le_bytes(b[4..8].try_into().unwrap()) as f64; float = fmt == 3;
                if ch != 2 || !((fmt == 1 && bits == 16) || (fmt == 3 && bits == 32)) { return Err(std::io::Error::new(std::io::ErrorKind::InvalidData, "need two channels (I and Q), 16-bit or float")); }
            } else if &c[0..4] == b"data" { return Ok(Wav { f, rate, float, left: n }); } else { f.seek(SeekFrom::Current((n + n % 2) as i64))?; }
        }
    }

    /// The next samples, up to out's capacity; empty at the end.
    pub fn read(&mut self, out: &mut Vec<Complex<f32>>, most: usize) -> std::io::Result<()> {
        out.clear(); let per = if self.float { 8 } else { 4 }; let n = most.min((self.left / per) as usize); let mut b = vec![0u8; n * per as usize]; self.f.read_exact(&mut b)?; self.left -= n as u64 * per;
        if self.float { out.extend(b.chunks_exact(8).map(|c| Complex::new(f32::from_le_bytes(c[0..4].try_into().unwrap()), f32::from_le_bytes(c[4..8].try_into().unwrap())))); }
        else { out.extend(b.chunks_exact(4).map(|c| Complex::new(i16::from_le_bytes([c[0], c[1]]) as f32, i16::from_le_bytes([c[2], c[3]]) as f32))); }
        Ok(())
    }
}
