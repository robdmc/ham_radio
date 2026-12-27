//! Worker threads that read the signals found, so that a long try on one signal holds up neither the others nor the search.
use crate::confirm::Runs;
use crate::track::Track;
use crate::C32;
use std::collections::VecDeque;
use std::sync::atomic::{AtomicBool, AtomicU32, AtomicUsize, Ordering};
use std::sync::{Arc, Condvar, Mutex};

/// One signal being read: the track itself (a worker's while it works), and what the search side hands it.
pub struct Slot {
    pub track: Mutex<Track>,
    inbox: Mutex<Vec<C32>>,   // stream samples not yet taken in
    proof: AtomicU32,         // the second look's result after its full 8 s (f32 bits; all ones: not yet)
    queued: AtomicBool,
    pub finished: AtomicBool,
}

struct Shared { queue: Mutex<VecDeque<Arc<Slot>>>, wake: Condvar, idle: Condvar, busy: AtomicUsize, stop: AtomicBool, runs: Arc<Runs> }

pub struct Pool { shared: Arc<Shared>, threads: Vec<std::thread::JoinHandle<()>> }

impl Pool {
    pub fn new(threads: usize, runs: Arc<Runs>) -> Pool {
        let shared = Arc::new(Shared { queue: Mutex::new(VecDeque::new()), wake: Condvar::new(), idle: Condvar::new(), busy: AtomicUsize::new(0), stop: AtomicBool::new(false), runs });
        let threads = (0..threads.max(1)).map(|_| { let s = shared.clone(); std::thread::spawn(move || work(&s)) }).collect();
        Pool { shared, threads }
    }

    pub fn slot(&self, track: Track) -> Arc<Slot> {
        Arc::new(Slot { track: Mutex::new(track), inbox: Mutex::new(vec![]), proof: AtomicU32::new(u32::MAX), queued: AtomicBool::new(false), finished: AtomicBool::new(false) })
    }

    /// Hand a signal more of its stream (and, once, the second look's final word); a worker will get to it.
    pub fn give(&self, slot: &Arc<Slot>, more: &[C32], proof: Option<f32>) {
        if more.is_empty() && proof.is_none() { return; }
        slot.inbox.lock().unwrap().extend_from_slice(more);
        if let Some(p) = proof { slot.proof.store(p.to_bits(), Ordering::Release); }
        if !slot.queued.swap(true, Ordering::AcqRel) { self.shared.queue.lock().unwrap().push_back(slot.clone()); self.shared.wake.notify_one(); }
    }

    /// Wait until every signal has done all it can with what it was given.
    pub fn settle(&self) {
        let mut q = self.shared.queue.lock().unwrap();
        while !q.is_empty() || self.shared.busy.load(Ordering::Acquire) > 0 { q = self.shared.idle.wait(q).unwrap(); }
    }
}

impl Drop for Pool {
    fn drop(&mut self) {
        self.shared.stop.store(true, Ordering::Release); self.shared.wake.notify_all();
        for t in self.threads.drain(..) { let _ = t.join(); }
    }
}

fn work(s: &Shared) {
    loop {
        let slot = {
            let mut q = s.queue.lock().unwrap();
            loop {
                if s.stop.load(Ordering::Acquire) { return; }
                if let Some(v) = q.pop_front() { s.busy.fetch_add(1, Ordering::AcqRel); break v; }
                q = s.wake.wait(q).unwrap();
            }
        };
        let mut track = slot.track.lock().unwrap();
        loop {
            let more = std::mem::take(&mut *slot.inbox.lock().unwrap()); track.take(&more);
            let p = slot.proof.swap(u32::MAX, Ordering::AcqRel); if p != u32::MAX { track.proof = Some(f32::from_bits(p)); }
            if !slot.finished.load(Ordering::Acquire) && track.run(&s.runs) { slot.finished.store(true, Ordering::Release); }
            // anything come in meanwhile? then go round again rather than leave it lying
            slot.queued.store(false, Ordering::Release);
            let again = (!slot.inbox.lock().unwrap().is_empty() || slot.proof.load(Ordering::Acquire) != u32::MAX) && !slot.queued.swap(true, Ordering::AcqRel);
            if !again { break; }
        }
        drop(track);
        let q = s.queue.lock().unwrap(); s.busy.fetch_sub(1, Ordering::AcqRel); if q.is_empty() { s.idle.notify_all(); }
    }
}
