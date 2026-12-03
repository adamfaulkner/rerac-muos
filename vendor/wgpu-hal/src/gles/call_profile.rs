// Record GL call wall time on the presenting thread, with one row per frame.
// The build switch lets the optimizer remove every probe from ordinary builds.
macro_rules! profile_gl_call {
    ($name:expr, $call:expr) => {{
        #[cfg(all(gles_with_std, not(any(windows, webgl))))]
        let start = $crate::gles::call_profile::start();
        let result = $call;
        #[cfg(all(gles_with_std, not(any(windows, webgl))))]
        if let Some(start) = start {
            $crate::gles::call_profile::record($name, file!(), line!(), start.elapsed());
        }
        result
    }};
}

macro_rules! profile_gl {
    ($gl:ident.$method:ident($($args:tt)*)) => {
        profile_gl_call!(stringify!($method), $gl.$method($($args)*))
    };
    ($owner:ident.$gl:ident.$method:ident($($args:tt)*)) => {
        profile_gl_call!(stringify!($method), $owner.$gl.$method($($args)*))
    };
}

#[cfg(all(gles_with_std, not(any(windows, webgl))))]
mod native {
    use std::{
        cell::RefCell,
        collections::BTreeMap,
        fmt::Write,
        sync::LazyLock,
        time::{Duration, Instant},
    };

    const BUILT: bool = option_env!("RERAC_BUILD_GLES_CALL_PROFILE").is_some();
    static ENABLED: LazyLock<bool> =
        LazyLock::new(|| std::env::var("WGPU_GLES_CALL_PROFILE").as_deref() == Ok("1"));

    #[derive(Default)]
    struct CallStats {
        count: u32,
        total: Duration,
        max: Duration,
    }

    #[derive(Default)]
    struct Frame {
        previous_present: Option<Instant>,
        number: u64,
        calls: BTreeMap<(&'static str, &'static str, u32), CallStats>,
    }

    std::thread_local! {
        static FRAME: RefCell<Frame> = RefCell::new(Frame::default());
    }

    #[inline]
    pub(in crate::gles) fn start() -> Option<Instant> {
        (BUILT && *ENABLED).then(Instant::now)
    }

    pub(in crate::gles) fn record(
        name: &'static str,
        file: &'static str,
        line: u32,
        elapsed: Duration,
    ) {
        let _ = FRAME.try_with(|frame| {
            let mut frame = frame.borrow_mut();
            let stats = frame.calls.entry((name, file, line)).or_default();
            stats.count += 1;
            stats.total += elapsed;
            stats.max = stats.max.max(elapsed);
        });
    }

    pub(in crate::gles) fn presented() {
        let Some(now) = start() else { return };
        let _ = FRAME.try_with(|frame| {
            let mut frame = frame.borrow_mut();
            frame.number += 1;
            if let Some(previous) = frame.previous_present.replace(now) {
                let mut row = std::format!(
                    "GLES call profile v1 frame={} interval_ns={}",
                    frame.number,
                    (now - previous).as_nanos(),
                );
                for ((name, file, line), stats) in &frame.calls {
                    if stats.count == 0 {
                        continue;
                    }
                    let file = file.rsplit('/').next().unwrap_or(file);
                    write!(
                        row, " {name}@{file}:{line}={},{},{}",
                        stats.count, stats.total.as_nanos(), stats.max.as_nanos(),
                    ).expect("format profile row");
                }
                std::eprintln!("{row}");
            }
            // Keep the keys allocated on this thread for the next frame.
            frame.calls.retain(|_, stats| {
                let used = stats.count != 0;
                *stats = CallStats::default();
                used
            });
        });
    }
}

#[cfg(all(gles_with_std, not(any(windows, webgl))))]
pub(super) use native::{presented, record, start};
