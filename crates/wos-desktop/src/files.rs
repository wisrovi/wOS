use serde::Serialize;
use std::fs;
use std::os::unix::fs::PermissionsExt;
use std::path::{Component, Path, PathBuf};
use std::time::UNIX_EPOCH;

const ALLOWED_ROOTS: &[&str] = &["/opt/wos", "/etc/wos", "/run/wos"];

#[derive(Debug, Serialize)]
pub struct FileEntry {
    pub name: String,
    pub path: String,
    pub is_dir: bool,
    pub size: u64,
    pub ext: String,
    pub mode_str: String,
    pub modified_epoch: u64,
    pub is_hidden: bool,
    pub items_count: Option<u64>,
}

#[derive(Debug, Serialize)]
pub struct DirListing {
    pub cwd: String,
    pub parent: Option<String>,
    pub entries: Vec<FileEntry>,
}

/// Normalizes a path lexicographically without requiring the leaf to exist yet.
fn normalize_path(path: &Path) -> Option<PathBuf> {
    let mut out = PathBuf::new();
    for comp in path.components() {
        match comp {
            Component::RootDir => out.push("/"),
            Component::Normal(p) => out.push(p),
            Component::CurDir => {}
            Component::ParentDir => {
                if !out.pop() {
                    return None;
                }
            }
            Component::Prefix(_) => return None,
        }
    }
    Some(out)
}

/// Confines file/directory access strictly to `ALLOWED_ROOTS` (preventing path traversal).
pub fn resolve_safe_path(raw: &str) -> Option<PathBuf> {
    let norm = normalize_path(Path::new(raw))?;
    // If parent exists on disk, canonicalize parent to block symlink escapes
    let check_path = if norm.exists() {
        fs::canonicalize(&norm).ok()?
    } else if let Some(parent) = norm.parent() {
        if parent.exists() {
            let canon_parent = fs::canonicalize(parent).ok()?;
            canon_parent.join(norm.file_name()?)
        } else {
            norm
        }
    } else {
        norm
    };

    for root_str in ALLOWED_ROOTS {
        let root = Path::new(root_str);
        if check_path == root || check_path.starts_with(root) {
            return Some(check_path);
        }
    }
    None
}

fn format_mode(is_dir: bool, mode: u32) -> String {
    let mut s = String::with_capacity(10);
    s.push(if is_dir { 'd' } else { '-' });
    for shift in [6, 3, 0] {
        let bits = (mode >> shift) & 0o7;
        s.push(if bits & 4 != 0 { 'r' } else { '-' });
        s.push(if bits & 2 != 0 { 'w' } else { '-' });
        s.push(if bits & 1 != 0 { 'x' } else { '-' });
    }
    s
}

pub fn copy_path(src: &Path, dst: &Path) -> Result<(), String> {
    if src.is_file() {
        fs::copy(src, dst).map(|_| ()).map_err(|e| e.to_string())
    } else if src.is_dir() {
        fs::create_dir_all(dst).map_err(|e| e.to_string())?;
        for entry in fs::read_dir(src).map_err(|e| e.to_string())?.flatten() {
            let child_src = entry.path();
            let child_dst = dst.join(entry.file_name());
            copy_path(&child_src, &child_dst)?;
        }
        Ok(())
    } else {
        Err("Unsupported source path".to_string())
    }
}

pub fn list_directory(raw_dir: &str) -> Result<DirListing, String> {
    let target = resolve_safe_path(raw_dir).ok_or_else(|| "Disallowed directory".to_string())?;
    if !target.is_dir() {
        return Err("Not a directory".to_string());
    }

    let mut entries = Vec::new();
    let rd = fs::read_dir(&target).map_err(|e| e.to_string())?;
    for entry in rd.flatten() {
        let name = entry.file_name().to_string_lossy().to_string();
        if name == "__pycache__" || name.starts_with(".pytest") {
            continue;
        }
        let path = entry.path();
        let is_dir = path.is_dir();
        let meta = entry.metadata().ok();
        let size = if is_dir {
            0
        } else {
            meta.as_ref().map(|m| m.len()).unwrap_or(0)
        };
        let mode_str = meta
            .as_ref()
            .map(|m| format_mode(is_dir, m.permissions().mode()))
            .unwrap_or_else(|| if is_dir { "drwxr-xr-x".into() } else { "-rw-r--r--".into() });
        let modified_epoch = meta
            .as_ref()
            .and_then(|m| m.modified().ok())
            .and_then(|t| t.duration_since(UNIX_EPOCH).ok())
            .map(|d| d.as_secs())
            .unwrap_or(0);
        let items_count = if is_dir {
            fs::read_dir(&path).ok().map(|r| r.count() as u64)
        } else {
            None
        };
        let ext = if is_dir {
            String::new()
        } else {
            path.extension()
                .and_then(|e| e.to_str())
                .map(|e| format!(".{}", e.to_lowercase()))
                .unwrap_or_default()
        };
        let is_hidden = name.starts_with('.');
        entries.push(FileEntry {
            name,
            path: path.to_string_lossy().to_string(),
            is_dir,
            size,
            ext,
            mode_str,
            modified_epoch,
            is_hidden,
            items_count,
        });
    }

    entries.sort_by(|a, b| match (a.is_dir, b.is_dir) {
        (true, false) => std::cmp::Ordering::Less,
        (false, true) => std::cmp::Ordering::Greater,
        _ => a.name.to_lowercase().cmp(&b.name.to_lowercase()),
    });

    let parent = target
        .parent()
        .and_then(|p| resolve_safe_path(&p.to_string_lossy()))
        .map(|p| p.to_string_lossy().to_string());

    Ok(DirListing {
        cwd: target.to_string_lossy().to_string(),
        parent,
        entries,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_path_confinement_blocks_traversal() {
        assert!(resolve_safe_path("/etc/passwd").is_none());
        assert!(resolve_safe_path("/opt/wos/../../etc/passwd").is_none());
        assert!(resolve_safe_path("/opt/wos/new_test_file.txt").is_some());
    }

    #[test]
    fn test_dolphin_mode_formatting() {
        assert_eq!(format_mode(true, 0o755), "drwxr-xr-x");
        assert_eq!(format_mode(false, 0o644), "-rw-r--r--");
    }
}
