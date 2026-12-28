//! The receiving side: one signal (recv), and later the whole band.
pub type C32 = num_complex::Complex<f32>;
pub mod dsp;
pub mod pad;
pub mod path;
pub mod phase;
pub mod recv;
pub mod band;
mod lanes;
pub mod search;
pub mod confirm;
pub mod track;
pub mod pool;
pub mod whole;
pub mod told;
pub mod turbo;
pub mod stop;
