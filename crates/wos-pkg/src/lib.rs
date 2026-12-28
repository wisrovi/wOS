use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PackageSpec {
    pub name: String,
    pub version: String,
    pub category: String,
    pub description: String,
    pub source_type: String, // "git", "pip", or "binary"
    pub source: String,
    pub sha256: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct InstalledRecord {
    pub name: String,
    pub version: String,
    pub install_dir: String,
    pub installed_at_epoch: u64,
}

#[derive(Debug, Clone, Serialize)]
pub struct PackageStatus {
    pub name: String,
    pub version: String,
    pub category: String,
    pub description: String,
    pub source_type: String,
    pub source: String,
    pub installed: bool,
    pub install_dir: Option<String>,
}

pub fn builtin_catalog() -> Vec<PackageSpec> {
    vec![
        PackageSpec {
            name: "wpokemon-kids".to_string(),
            version: "1.0.0".to_string(),
            category: "games-kids".to_string(),
            description: "Juego educativo interactivo Pokemon Pets / Kids de Wisrovi (instalable bajo demanda)".to_string(),
            source_type: "git".to_string(),
            source: "https://github.com/wisrovi/pokemon-pets-game.git".to_string(),
            sha256: None,
        },
        PackageSpec {
            name: "suite-wisrovi".to_string(),
            version: "2.5.14".to_string(),
            category: "orchestration".to_string(),
            description: "Orquestador central wpipe, wdecorators, wutils y wsqlite".to_string(),
            source_type: "pip".to_string(),
            source: "wpipe wdecorators wutils wsqlite".to_string(),
            sha256: None,
        },
        PackageSpec {
            name: "neuralforge-mlops".to_string(),
            version: "1.0.0".to_string(),
            category: "mlops-gpu".to_string(),
            description: "Suite de entrenamiento distribuido wyolo y wcontainer".to_string(),
            source_type: "pip".to_string(),
            source: "wyolo wcontainer".to_string(),
            sha256: None,
        },
        PackageSpec {
            name: "process-audio".to_string(),
            version: "1.0.0".to_string(),
            category: "audio-dsp".to_string(),
            description: "Transformadores DSP, FFT y espectrogramas Mel ProcessAudio".to_string(),
            source_type: "pip".to_string(),
            source: "ProcessAudio".to_string(),
            sha256: None,
        },
        PackageSpec {
            name: "data-fabric".to_string(),
            version: "1.0.0".to_string(),
            category: "databases".to_string(),
            description: "Conectores de datos Wisrovi: wredis, wkafka, wpostgresql, wclickhouse".to_string(),
            source_type: "pip".to_string(),
            source: "wredis wkafka wpostgresql wclickhouse".to_string(),
            sha256: None,
        },
        PackageSpec {
            name: "wagents-toolkit".to_string(),
            version: "1.0.0".to_string(),
            category: "mlops-gpu".to_string(),
            description: "Stack DevSecOps de wisrovi/wAgents: ruff, bandit y dvc bajo demanda".to_string(),
            source_type: "pip".to_string(),
            source: "ruff bandit dvc".to_string(),
            sha256: None,
        },
        PackageSpec {
            name: "brave-full".to_string(),
            version: "1.0.0".to_string(),
            category: "orchestration".to_string(),
            description: "Perfil pesado Brave/Chromium (Blink + V8 completo) instalable bajo demanda".to_string(),
            source_type: "binary".to_string(),
            source: "https://wisrovi.dev/packages/brave-full.tar.gz".to_string(),
            sha256: Some("pending-upstream-release".to_string()),
        },
        PackageSpec {
            name: "libreoffice-full".to_string(),
            version: "1.0.0".to_string(),
            category: "orchestration".to_string(),
            description: "Suite LibreOffice completa (.docx/.xlsx/.pptx binarios) bajo demanda".to_string(),
            source_type: "binary".to_string(),
            source: "https://wisrovi.dev/packages/libreoffice-full.tar.gz".to_string(),
            sha256: Some("pending-upstream-release".to_string()),
        },
    ]
}

fn state_file() -> PathBuf {
    let dir = env::var("WOS_PKG_STATE_DIR").unwrap_or_else(|_| "/var/lib/wos-pkg".to_string());
    Path::new(&dir).join("installed.json")
}

fn apps_root() -> PathBuf {
    let dir = env::var("WOS_APPS_DIR").unwrap_or_else(|_| "/opt/wos/apps".to_string());
    PathBuf::from(dir)
}

pub fn load_installed() -> BTreeMap<String, InstalledRecord> {
    let path = state_file();
    let Ok(raw) = fs::read_to_string(&path) else {
        return BTreeMap::new();
    };
    serde_json::from_str(&raw).unwrap_or_default()
}

fn save_installed(map: &BTreeMap<String, InstalledRecord>) -> Result<(), String> {
    let path = state_file();
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| e.to_string())?;
    }
    let json = serde_json::to_string_pretty(map).map_err(|e| e.to_string())?;
    fs::write(&path, json).map_err(|e| e.to_string())
}

pub fn list_packages() -> Vec<PackageStatus> {
    let installed = load_installed();
    builtin_catalog()
        .into_iter()
        .map(|spec| {
            let rec = installed.get(&spec.name);
            PackageStatus {
                name: spec.name,
                version: spec.version,
                category: spec.category,
                description: spec.description,
                source_type: spec.source_type,
                source: spec.source,
                installed: rec.is_some(),
                install_dir: rec.map(|r| r.install_dir.clone()),
            }
        })
        .collect()
}

pub fn search_packages(query: &str) -> Vec<PackageStatus> {
    let q = query.to_ascii_lowercase();
    list_packages()
        .into_iter()
        .filter(|p| {
            p.name.to_ascii_lowercase().contains(&q)
                || p.description.to_ascii_lowercase().contains(&q)
                || p.category.to_ascii_lowercase().contains(&q)
        })
        .collect()
}

fn is_valid_pkg_name(name: &str) -> bool {
    !name.is_empty()
        && name.len() <= 64
        && name
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_')
}

pub fn install_package(name: &str) -> Result<String, String> {
    if !is_valid_pkg_name(name) {
        return Err("Invalid package name".to_string());
    }
    let spec = builtin_catalog()
        .into_iter()
        .find(|p| p.name == name)
        .ok_or_else(|| format!("Package '{name}' not found in wos-pkg catalog"))?;

    let app_dir = apps_root().join(&spec.name);
    fs::create_dir_all(&app_dir).map_err(|e| e.to_string())?;

    let mut log = String::new();
    if spec.source_type == "git" {
        if !Path::new("/usr/bin/git").exists() {
            let _ = fs::remove_dir_all(&app_dir);
            return Err("git is not installed in this edition (e.g. wOS Lite). Use wOS Python or Desktop to install git packages.".to_string());
        }
        let out = Command::new("/usr/bin/git")
            .env("GIT_TERMINAL_PROMPT", "0")
            .args(["clone", "--depth=1", &spec.source, &app_dir.to_string_lossy()])
            .output()
            .map_err(|e| {
                let _ = fs::remove_dir_all(&app_dir);
                format!("Failed to run git: {e}")
            })?;
        if !out.status.success() {
            let _ = fs::remove_dir_all(&app_dir);
            return Err(format!(
                "git clone failed: {}",
                String::from_utf8_lossy(&out.stderr).trim()
            ));
        }
        log.push_str(&format!("Cloned {} into {}\n", spec.source, app_dir.display()));
        let req = app_dir.join("requirements.txt");
        if req.exists() {
            let pip = Command::new("pip3")
                .args(["install", "--no-cache-dir", "-r", &req.to_string_lossy()])
                .output()
                .map_err(|e| e.to_string())?;
            if !pip.status.success() {
                return Err(format!(
                    "pip3 requirements failed: {}",
                    String::from_utf8_lossy(&pip.stderr)
                ));
            }
            log.push_str("Installed Python dependencies from requirements.txt\n");
        }
    } else if spec.source_type == "pip" {
        if !Path::new("/usr/local/bin/pip3").exists() && !Path::new("/usr/bin/pip3").exists() {
            let _ = fs::remove_dir_all(&app_dir);
            return Err("pip3 is not installed in this edition (e.g. wOS Lite). Use wOS Python or Desktop to install Python packages.".to_string());
        }
        let pkgs: Vec<&str> = spec.source.split_whitespace().collect();
        let mut args = vec!["install", "--no-cache-dir"];
        args.extend(pkgs);
        let pip = Command::new("pip3")
            .args(&args)
            .output()
            .map_err(|e| {
                let _ = fs::remove_dir_all(&app_dir);
                format!("Failed to run pip3: {e}")
            })?;
        if !pip.status.success() {
            let _ = fs::remove_dir_all(&app_dir);
            return Err(format!(
                "pip3 install failed: {}",
                String::from_utf8_lossy(&pip.stderr).trim()
            ));
        }
        log.push_str(&format!("Installed PyPI packages: {}\n", spec.source));
    } else if spec.source_type == "binary" {
        let Some(expected) = spec.sha256.as_deref().filter(|s| s.len() == 64 && s.bytes().all(|b| b.is_ascii_hexdigit())) else {
            let _ = fs::remove_dir_all(&app_dir);
            return Err(format!("Package '{}' requires a valid 64-char SHA-256 checksum before binary install", spec.name));
        };
        let archive = app_dir.join("package.tar.gz");
        let dl = Command::new("/usr/bin/curl")
            .args(["-fsSL", "--max-time", "30", &spec.source, "-o", &archive.to_string_lossy()])
            .output()
            .map_err(|e| { let _ = fs::remove_dir_all(&app_dir); e.to_string() })?;
        if !dl.status.success() {
            let _ = fs::remove_dir_all(&app_dir);
            return Err("Failed to download verified binary package".to_string());
        }
        let sum = Command::new("sha256sum").arg(&archive).output().map_err(|e| e.to_string())?;
        let actual = String::from_utf8_lossy(&sum.stdout).split_whitespace().next().unwrap_or("").to_ascii_lowercase();
        if actual != expected.to_ascii_lowercase() {
            let _ = fs::remove_dir_all(&app_dir);
            return Err(format!("SHA-256 mismatch: expected {expected}, got {actual}"));
        }
        log.push_str(&format!("Verified SHA-256 ({expected}) and staged {}", spec.name));
    }

    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0);
    let mut installed = load_installed();
    installed.insert(
        spec.name.clone(),
        InstalledRecord {
            name: spec.name,
            version: spec.version,
            install_dir: app_dir.to_string_lossy().to_string(),
            installed_at_epoch: now,
        },
    );
    save_installed(&installed)?;
    Ok(log)
}

pub fn remove_package(name: &str) -> Result<String, String> {
    if !is_valid_pkg_name(name) {
        return Err("Invalid package name".to_string());
    }
    let mut installed = load_installed();
    let Some(rec) = installed.remove(name) else {
        return Err(format!("Package '{name}' is not installed"));
    };
    let app_dir = PathBuf::from(&rec.install_dir);
    if app_dir.exists() && app_dir.starts_with(apps_root()) {
        fs::remove_dir_all(&app_dir).map_err(|e| e.to_string())?;
    }
    save_installed(&installed)?;
    Ok(format!("Removed {name} cleanly"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_catalog_contains_wpokemon_kids_uninstalled_by_default() {
        let tmp = std::env::temp_dir().join(format!("wos_pkg_test_{}", std::process::id()));
        let _ = fs::remove_dir_all(&tmp);
        unsafe {
            env::set_var("WOS_PKG_STATE_DIR", tmp.to_string_lossy().to_string());
            env::set_var("WOS_APPS_DIR", tmp.join("apps").to_string_lossy().to_string());
        }
        let list = list_packages();
        let poke = list.iter().find(|p| p.name == "wpokemon-kids").unwrap();
        assert!(!poke.installed);
        assert_eq!(search_packages("pokemon").len(), 1);
        assert!(install_package("../bad").is_err());
        let _ = fs::remove_dir_all(&tmp);
    }
}
