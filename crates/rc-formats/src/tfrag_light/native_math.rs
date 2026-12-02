//! Native arithmetic behind the FPU/VU interfaces. Raw words still carry
//! float values through the existing disc, animation, and gameplay records.

pub const SIGN: u32 = 0x8000_0000;
pub const MAX: u32 = 0x7fff_ffff;
pub const ONE: u32 = 1.0_f32.to_bits();

#[inline]
pub fn add(a: u32, b: u32) -> u32 {
    (f32::from_bits(a) + f32::from_bits(b)).to_bits()
}

#[inline]
pub fn sub(a: u32, b: u32) -> u32 {
    (f32::from_bits(a) - f32::from_bits(b)).to_bits()
}

#[inline]
pub fn mul(a: u32, b: u32) -> u32 {
    (f32::from_bits(a) * f32::from_bits(b)).to_bits()
}

#[inline]
pub fn div(a: u32, b: u32) -> u32 {
    (f32::from_bits(a) / f32::from_bits(b)).to_bits()
}

#[inline]
pub fn sqrt(x: u32) -> u32 {
    // The game's square-root instruction takes the magnitude of its operand.
    f32::from_bits(x).abs().sqrt().to_bits()
}

#[inline]
pub fn rsqrt(a: u32, b: u32) -> u32 {
    let numerator = f32::from_bits(a);
    let length = f32::from_bits(b).abs().sqrt();
    // Normalizing an empty light or an all-zero pose must leave its lanes zero.
    if length == 0.0 { return f32::MAX.copysign(numerator).to_bits(); }
    (numerator / length).to_bits()
}

#[inline]
pub fn max(a: u32, b: u32) -> u32 {
    f32::from_bits(a).max(f32::from_bits(b)).to_bits()
}

#[inline]
pub fn min(a: u32, b: u32) -> u32 {
    f32::from_bits(a).min(f32::from_bits(b)).to_bits()
}

#[inline]
pub fn itof12(i: i32) -> u32 {
    (i as f32 * (1.0 / 4096.0)).to_bits()
}
