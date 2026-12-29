//! The whole receiver: a stream of wide I/Q goes in, the blocks of every signal of ours found anywhere in it come out.
//! The search and the second looks run where push is called; reading the signals found is done by worker threads.
use crate::band::{Band, CH_RATE};
use crate::confirm::{Confirm, Found, Watch};
use crate::pad::Pad;
use crate::pool::{Pool, Slot};
use crate::search::{Hit, Search};
use crate::track::{band_filter, feed, mixed, Track};
use crate::C32;
use std::sync::atomic::Ordering;
use std::sync::Arc;
use tx::sizes::model;

pub struct Heard {
    pub t: f64, pub f: f64,           // when the signal began (seconds into the input) and where (Hz from the middle)
    pub block: Option<Vec<u8>>,       // as sent, still masked and padded; None: found but never read
    pub size: usize, pub air: f64,    // block size; seconds of signal it took
    pub seen: f64, pub over: f32, pub tries: usize, pub full: usize, pub cpu: f64, pub checks: usize, pub passes: usize,
}

/// A signal being read, as the search side sees it.
pub struct Live { pub chan: usize, pub df: f64, pub start: usize, slot: Arc<Slot>, taps: Vec<C32>, fed: usize, watch: Option<Watch>, buf: Vec<C32> }

pub struct Whole {
    pub band: Band, pub search: Search, confirm: Confirm, pool: Pool, pub live: Vec<Live>, hits: Vec<Hit>, watches: Vec<Watch>,
    ghosts: Vec<(f64, usize, usize)>,       // signals dealt with: Hz, first and last channel sample in which hits there are theirs
    failed: Vec<(f64, usize, usize, f32)>,  // places a second look turned down: Hz, channel sample, half-seconds it had to go on, how strong the search's find was
    pub heard: Vec<Heard>, pub looks: usize, pub clock: [f64; 4],
    pub patient: bool, // see Track::patient; true unless the input arrives live
    pub pad: Pad, pub loose: u8, pub thrifty: bool, pub weak: bool, // see Receiver
}

impl Whole {
    /// fs: input samples per second; lo..hi: the part wanted, Hz from the middle; lean: coarser search, for small computers; threads: workers that read the signals.
    /// The search is spread over up to four threads of its own, half as many as the computer has cores.
    pub fn new(fs: f64, lo: f64, hi: f64, lean: bool, threads: usize) -> Whole {
        let cores = std::thread::available_parallelism().map_or(1, |n| n.get()); Whole::with(fs, lo, hi, lean, threads, (cores / 2).clamp(1, 4))
    }

    /// As new, the search spread over `lanes` threads.
    pub fn with(fs: f64, lo: f64, hi: f64, lean: bool, threads: usize, lanes: usize) -> Whole {
        let band = Band::new(fs, lo, hi, 10.5); let search = Search::spread(&band, lean, lanes); let confirm = Confirm::new(); let pool = Pool::new(threads, confirm.runs.clone());
        Whole { band, search, confirm, pool, live: vec![], hits: vec![], watches: vec![], ghosts: vec![], failed: vec![], heard: vec![], looks: 0, clock: [0.0; 4], patient: true, pad: Pad::default(), loose: crate::pad::START, thrifty: true, weak: true }
    }

    fn near(&self, f: f64, k: usize) -> bool {
        let tenth = (CH_RATE / 10.0) as usize;
        self.live.iter().any(|t| (f - (self.band.freq[t.chan] + t.df)).abs() < 250.0 && k + tenth > t.start) || self.ghosts.iter().any(|g| (f - g.0).abs() < 250.0 && k + tenth > g.1 && k < g.2)
    }

    /// A second look said yes: start reading the signal, unless it is one already in hand.
    fn take_up(&mut self, found: &Found, w: Watch) {
        let f = self.band.freq[found.chan] + found.df; let k = found.start.round() as usize;
        if self.near(f, k) { return; }
        let mut track = Track::new(found, (self.band.count - w.k0) as f64 / CH_RATE); track.patient = self.patient; track.rx.pad = self.pad; track.rx.loose = self.loose; track.rx.thrifty = self.thrifty; track.rx.weak = self.weak;
        let slot = self.pool.slot(track);
        self.live.push(Live { chan: found.chan, df: found.df, start: k, slot, taps: mixed(&band_filter(), found.df), fed: 0, watch: Some(w), buf: vec![] });
    }

    pub fn push(&mut self, x: &[C32]) {
        let c = std::time::Instant::now(); self.band.push(x); self.clock[0] += c.elapsed().as_secs_f64();
        let c = std::time::Instant::now(); self.hits.clear(); self.search.run(&self.band, &mut self.hits); self.clock[1] += c.elapsed().as_secs_f64();
        let c = std::time::Instant::now(); let now = self.band.count; let tenth = (CH_RATE / 10.0) as usize;
        // places already being watched: look again where another half second has come in
        let mut i = 0;
        while i < self.watches.len() {
            let w = &mut self.watches[i]; let before = w.groups; let found = self.confirm.look(&self.band, w); if w.groups > before { self.looks += 1; }
            if let Some(found) = found { let w = self.watches.swap_remove(i); self.take_up(&found, w); }
            else if w.groups > 0 && (w.over < crate::confirm::hope() || w.groups >= 16) { let w = self.watches.swap_remove(i); self.failed.push((self.band.freq[w.chan] + w.df, w.k0, w.groups, w.hit)); }
            else { i += 1; }
        }
        self.hits.sort_by(|a, b| b.over.partial_cmp(&a.over).unwrap());
        for h in std::mem::take(&mut self.hits) {
            let f = self.search.freq(&self.band, h.bin); let k0 = self.search.sample(h.step);
            if self.near(f, k0) { continue; }
            let groups = (now - k0) / (CH_RATE as usize / 2);
            // one watch per neighbourhood (60 Hz, a tenth of a second): a clearly stronger find nearby takes its place
            if let Some(i) = self.watches.iter().position(|w| (f - (self.band.freq[w.chan] + w.df)).abs() < 60.0 && k0.abs_diff(w.k0) < tenth) {
                let w = &self.watches[i];
                if ((f - (self.band.freq[w.chan] + w.df)).abs() < 20.0 && k0.abs_diff(w.k0) < 13) || h.over <= 1.15 * w.hit { continue; }
                self.watches.swap_remove(i);
            }
            if self.failed.iter().any(|g| (f - g.0).abs() < 60.0 && k0.abs_diff(g.1) < tenth && groups <= g.2 && h.over <= 1.15 * g.3) { continue; }
            let chan = h.bin / self.search.nb;
            let Some(mut w) = self.confirm.watch(&self.band, chan, f - self.band.freq[chan], k0) else { continue };
            w.hit = h.over; self.looks += 1;
            match self.confirm.look(&self.band, &mut w) {
                Some(found) => self.take_up(&found, w),
                None => if w.groups == 0 || (w.over >= crate::confirm::hope() && w.groups < 16) { self.watches.push(w) } else { self.failed.push((f, k0, w.groups, h.over)) },
            }
        }
        self.failed.retain(|g| g.1 + 9 * CH_RATE as usize > now); self.ghosts.retain(|g| g.2 + tenth > now);
        self.clock[2] += c.elapsed().as_secs_f64(); let c = std::time::Instant::now();
        // each signal in hand gets what has arrived for it; its second look goes on to the full 8 s and its last word is passed along
        for t in self.live.iter_mut() {
            t.buf.clear(); feed(&self.band, t.chan, t.df, t.start as i64, &t.taps, t.fed, &mut t.buf); t.fed += t.buf.len(); let mut proof = None;
            if let Some(w) = t.watch.as_mut() { self.confirm.look(&self.band, w); if w.groups >= 16 { proof = Some(w.over); t.watch = None; } }
            self.pool.give(&t.slot, &t.buf, proof);
        }
        self.collect();
        self.clock[3] += c.elapsed().as_secs_f64();
    }

    /// Take the results of the signals that are finished.
    fn collect(&mut self) {
        let now = self.band.count; let mut i = 0;
        while i < self.live.len() {
            if !self.live[i].slot.finished.load(Ordering::Acquire) { i += 1; continue; }
            let l = self.live.swap_remove(i); let t = l.slot.track.lock().unwrap(); let f = self.band.freq[l.chan] + l.df;
            let until = l.start + if t.body.is_some() { (model(t.size).seconds * CH_RATE) as usize } else { 0 };
            self.ghosts.push((f, l.start, until.max(now)));
            self.heard.push(Heard { t: self.band.time(l.start as f64), f, block: t.body.clone(), size: t.size, air: t.air.max(t.noticed), seen: t.noticed, over: t.over, tries: t.tries, full: t.full, cpu: t.cpu, checks: t.rx.checks, passes: t.rx.passes });
        }
    }

    /// Wait for the workers to do all they can with what has arrived (at the end of a recording), and take their results.
    pub fn settle(&mut self) { self.pool.settle(); self.collect(); }

    /// Over all signals taken up, finished or not: [full tries, checksums looked at, checksums that fitted].
    pub fn counts(&self) -> [usize; 3] {
        let mut c = [0; 3]; for h in &self.heard { c[0] += h.full; c[1] += h.checks; c[2] += h.passes; }
        for l in &self.live { let t = l.slot.track.lock().unwrap(); c[0] += t.full; c[1] += t.rx.checks; c[2] += t.rx.passes; } c
    }

    /// Seconds the workers have spent reading signals so far (those finished).
    pub fn reading(&self) -> f64 { self.heard.iter().map(|h| h.cpu).sum::<f64>() + self.live.iter().map(|l| l.slot.track.lock().unwrap().cpu).sum::<f64>() }
}
