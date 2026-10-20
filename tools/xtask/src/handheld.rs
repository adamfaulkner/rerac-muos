//! Handheld lanes have their own fixture gates and runner; desktop flags stay unchanged.

use std::ffi::OsString;
use std::process::{Command, ExitCode};

pub fn test(args: &[OsString]) -> ExitCode {
    let status = Command::new("python3")
        .arg("-B")
        .arg(crate::repo_root().join("tools/handheld/src/main.py"))
        .args(args)
        .current_dir(crate::repo_root())
        .env("RC_SETTINGS_FILE", "0")
        .env("RC_SAVE_DIR", "0")
        .env("RC_CACHE", "0")
        .status();
    match status {
        Ok(status) => ExitCode::from(status.code().and_then(|code| u8::try_from(code).ok()).unwrap_or(1)),
        Err(error) => {
            eprintln!("error: cannot run handheld lane: {error}");
            ExitCode::FAILURE
        }
    }
}

pub fn index(args: &[OsString]) -> ExitCode {
    let mut argv = vec![OsString::from("index")];
    argv.extend_from_slice(args);
    test(&argv)
}

pub fn image(args: &[OsString]) -> ExitCode {
    let mut argv = vec![OsString::from("image")];
    argv.extend_from_slice(args);
    test(&argv)
}

pub fn build(args: &[OsString]) -> ExitCode {
    let mut argv = vec![OsString::from("build")];
    argv.extend_from_slice(args);
    test(&argv)
}
