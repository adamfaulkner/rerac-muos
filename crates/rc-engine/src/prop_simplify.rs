//! Optional lossy prop simplification; the library is loaded only on request.
use std::{ffi::CString, sync::OnceLock};

type Simplify = unsafe extern "C" fn(
    *mut u32, usize, *mut f32, usize, usize, *mut f32, usize,
    *const f32, usize, *const u8, usize, f32, u32, *mut f32,
) -> usize;

fn library() -> Option<Simplify> {
    static LIBRARY: OnceLock<Option<Simplify>> = OnceLock::new();
    *LIBRARY.get_or_init(|| {
        let path = CString::new(std::env::var("RC_PROP_SIMPLIFY_LIBRARY").ok()?).ok()?;
        let handle = unsafe { libc::dlopen(path.as_ptr(), libc::RTLD_NOW | libc::RTLD_LOCAL) };
        if handle.is_null() { eprintln!("experimental: prop simplifier library failed to load"); return None; }
        let symbol = unsafe { libc::dlsym(handle, c"meshopt_simplifyWithUpdate".as_ptr()) };
        if symbol.is_null() { unsafe { libc::dlclose(handle); } return None; }
        // Keep the handle loaded while the cached function pointer can be used.
        Some(unsafe { std::mem::transmute::<*mut libc::c_void, Simplify>(symbol) })
    })
}

/// Input is an isolated group, so vertex updates cannot alter a different
/// texture/LOD or another instance. Return None to preserve the original.
pub(crate) fn simplify(mut indices: Vec<u32>, mut positions: Vec<[f32; 3]>, mut attrs: Vec<[f32; 5]>)
    -> Option<(Vec<u32>, Vec<[f32; 3]>, Vec<[f32; 5]>)> {
    if indices.len() < 12 || !indices.len().is_multiple_of(3) || positions.len() != attrs.len()
        || indices.iter().any(|&i| i as usize >= positions.len())
        || !positions.iter().flatten().all(|v| v.is_finite())
        || !attrs.iter().flatten().all(|v| v.is_finite()) { return None; }
    let function = library()?;
    let original_positions = positions.clone();
    let target = (indices.len() / 6).max(1) * 3;
    let weights = [1.0f32, 1.0, 0.5, 0.5, 0.5];
    let mut error = 0.0;
    // Deliberately permit border/seam collapse, with an absolute error target.
    let count = unsafe { function(indices.as_mut_ptr(), indices.len(), positions.as_mut_ptr().cast(),
        positions.len(), std::mem::size_of::<[f32; 3]>(), attrs.as_mut_ptr().cast(),
        std::mem::size_of::<[f32; 5]>(), weights.as_ptr(), weights.len(), std::ptr::null(),
        target, 0.5, 4 | 32, &mut error) };
    if count == 0 || count >= indices.len() || !count.is_multiple_of(3) || !error.is_finite()
        || indices[..count].iter().any(|&i| i as usize >= positions.len())
        || !positions.iter().flatten().all(|v| v.is_finite())
        || !attrs.iter().flatten().all(|v| v.is_finite())
        || positions.iter().zip(&original_positions).any(|(next, prior)| {
            next.iter().zip(prior).map(|(a, b)| (a - b) * (a - b)).sum::<f32>() > 0.25
        }) { return None; }
    indices.truncate(count);
    Some((indices, positions, attrs))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires the local meshoptimizer shared library"]
    fn local_meshoptimizer_update_simplifies_grid() {
        std::env::var_os("RC_PROP_SIMPLIFY_LIBRARY").expect("set RC_PROP_SIMPLIFY_LIBRARY");
        let mut positions = Vec::new();
        let mut attrs = Vec::new();
        for y in 0..9 { for x in 0..9 {
            positions.push([x as f32 * 0.1, y as f32 * 0.1, 0.0]);
            attrs.push([x as f32 / 8.0, y as f32 / 8.0, 0.5, 0.5, 0.5]);
        }}
        let mut indices = Vec::new();
        for y in 0..8 { for x in 0..8 {
            let a = (y * 9 + x) as u32;
            indices.extend_from_slice(&[a, a + 1, a + 9, a + 1, a + 10, a + 9]);
        }}
        let previous_count = indices.len();
        let (reduced, positions, attrs) = simplify(indices, positions, attrs).expect("simplify grid");
        assert!(reduced.len() < previous_count);
        assert!(reduced.iter().all(|&i| (i as usize) < positions.len()));
        assert_eq!(positions.len(), attrs.len());
        println!("meshoptimizer update grid ran");
    }
}
