//! Optional portable relocation-query cache. Only compact resolved results are
//! persisted; large indexes remain load-scoped. No dataset scan or extra source
//! reads: identities are computed from overlays already parsed by the caller.
use std::{collections::BTreeMap, fs, io::{Read, Write}, path::{Path, PathBuf}};

const MAGIC: &[u8; 8] = b"RROVQ001"; // Bump when matching/extent/masking semantics change.
const MAX_FILE: usize = 4 * 1024 * 1024;
const MAX_CACHE: u64 = 32 * 1024 * 1024;

#[derive(Debug, Default)]
pub(crate) struct Queries {
    pub copies: BTreeMap<u32, Vec<u32>>,
    pub data: BTreeMap<u32, Option<u32>>,
    path: Option<PathBuf>,
    identity: Vec<u8>,
    pub dirty: bool,
}

fn root() -> Option<PathBuf> {
    let p = PathBuf::from(std::env::var_os("RC_RELOCATION_CACHE_DIR")?);
    if !p.is_absolute() || p.ancestors().any(Path::is_symlink) { return None; }
    fs::create_dir_all(&p).ok()?;
    Some(p)
}

impl Queries {
    pub fn load(reference: &[u8; 32], target: &[u8; 32]) -> Self {
        let Some(root) = root() else { return Self::default() };
        let identity = [reference.as_slice(), target.as_slice()].concat();
        let name = blake3::hash(&identity).to_hex().to_string() + ".ovq";
        let path = root.join(name);
        let mut q = Self::default();
        q.path = Some(path.clone());
        q.identity = identity;
        let read = || -> Option<Vec<u8>> {
            if path.is_symlink() || !path.is_file() { return None; }
            let file = fs::File::open(&path).ok()?;
            if file.metadata().ok()?.len() > MAX_FILE as u64 { return None; }
            let mut bytes = Vec::new();
            file.take(MAX_FILE as u64 + 1).read_to_end(&mut bytes).ok()?;
            Some(bytes)
        };
        if let Some(bytes) = read() {
            if let Some((copies, data)) = decode(&bytes, &q.identity) {
                q.copies = copies;
                q.data = data;
                if std::env::var("RC_LOAD_TIMINGS").as_deref() == Ok("1") {
                    println!("overlay queries: hit {} ({} copies, {} data)", path.display(), q.copies.len(), q.data.len());
                }
            } else {
                eprintln!("overlay queries: invalid entry ignored: {}", path.display());
            }
        }
        q
    }

    fn encode(&self) -> Vec<u8> {
        let mut payload = Vec::new();
        payload.extend_from_slice(&(self.copies.len() as u32).to_le_bytes());
        for (&address, copies) in &self.copies {
            payload.extend_from_slice(&address.to_le_bytes());
            payload.extend_from_slice(&(copies.len() as u32).to_le_bytes());
            for v in copies { payload.extend_from_slice(&v.to_le_bytes()); }
        }
        payload.extend_from_slice(&(self.data.len() as u32).to_le_bytes());
        for (&address, result) in &self.data {
            payload.extend_from_slice(&address.to_le_bytes());
            payload.extend_from_slice(&u32::from(result.is_some()).to_le_bytes());
            payload.extend_from_slice(&result.unwrap_or(0).to_le_bytes());
        }
        let mut bytes = MAGIC.to_vec();
        bytes.extend_from_slice(&self.identity);
        bytes.extend_from_slice(blake3::hash(&payload).as_bytes());
        bytes.extend(payload);
        bytes
    }
}

impl Drop for Queries {
    fn drop(&mut self) {
        if !self.dirty { return; }
        let Some(path) = self.path.as_ref() else { return };
        let write = || -> std::io::Result<()> {
            let bytes = self.encode();
            if bytes.len() > MAX_FILE || path.is_symlink() { return Ok(()); }
            let root = path.parent().unwrap();
            if root.ancestors().any(Path::is_symlink) { return Ok(()); }
            let used: u64 = fs::read_dir(root)?.filter_map(Result::ok)
                .filter(|e| e.path().extension().is_some_and(|e| e == "ovq"))
                .filter_map(|e| e.metadata().ok()).map(|m| m.len()).sum();
            let old = path.metadata().map_or(0, |m| m.len());
            if used.saturating_sub(old).saturating_add(bytes.len() as u64) > MAX_CACHE { return Ok(()); }
            // One final write when the target's load-scoped query owner drops;
            // warm hits never rewrite. Cross-process races only lose cache hits.
            static NEXT: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
            let temp = path.with_extension(format!("{}.{}.tmp", std::process::id(), NEXT.fetch_add(1, std::sync::atomic::Ordering::Relaxed)));
            let result = (|| {
                let mut f = fs::OpenOptions::new().write(true).create_new(true).open(&temp)?;
                f.write_all(&bytes)?;
                f.sync_all()?;
                fs::rename(&temp, path)
            })();
            if result.is_err() { let _ = fs::remove_file(&temp); }
            result
        };
        if let Err(e) = write() { eprintln!("overlay queries: cache write skipped: {e}"); }
    }
}

type Decoded = (BTreeMap<u32, Vec<u32>>, BTreeMap<u32, Option<u32>>);
fn decode(bytes: &[u8], identity: &[u8]) -> Option<Decoded> {
    if bytes.len() > MAX_FILE || bytes.get(..8)? != MAGIC || bytes.get(8..72)? != identity { return None; }
    let mut payload = bytes.get(104..)?;
    if blake3::hash(payload).as_bytes().as_slice() != bytes.get(72..104)? { return None; }
    fn word(p: &mut &[u8]) -> Option<u32> {
        let v = u32::from_le_bytes(p.get(..4)?.try_into().ok()?); *p = &p[4..]; Some(v)
    }
    let mut copies = BTreeMap::new();
    let n = word(&mut payload)? as usize;
    if n > payload.len() / 8 { return None; }
    for _ in 0..n {
        let a = word(&mut payload)?;
        let n = word(&mut payload)? as usize;
        if n > payload.len() / 4 { return None; }
        let values = (0..n).map(|_| word(&mut payload)).collect::<Option<Vec<_>>>()?;
        if copies.insert(a, values).is_some() { return None; }
    }
    let mut data = BTreeMap::new();
    let n = word(&mut payload)? as usize;
    if n > payload.len() / 12 { return None; }
    for _ in 0..n {
        let a = word(&mut payload)?;
        let present = word(&mut payload)?;
        let value = word(&mut payload)?;
        let value = match present { 0 if value == 0 => None, 1 => Some(value), _ => return None };
        if data.insert(a, value).is_some() { return None; }
    }
    payload.is_empty().then_some((copies, data))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn query_encoding_preserves_missing_ambiguous_order_and_rejects_damage() {
        let mut q = Queries::default();
        q.identity = vec![7; 64];
        q.copies.insert(1, vec![]);
        q.copies.insert(2, vec![8, 4]);
        q.data.insert(3, None);
        q.data.insert(4, Some(0));
        let bytes = q.encode();
        let (copies, data) = decode(&bytes, &q.identity).unwrap();
        assert_eq!(copies, q.copies); assert_eq!(data, q.data);
        for len in [0, 7, 72, 103, bytes.len()-1] { assert!(decode(&bytes[..len], &q.identity).is_none()); }
        let mut broken = bytes.clone(); *broken.last_mut().unwrap() ^= 1;
        assert!(decode(&broken, &q.identity).is_none());
        assert!(decode(&bytes, &[8; 64]).is_none());
    }
}
