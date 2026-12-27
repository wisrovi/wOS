mod calc;
mod files;
mod pty;

use serde_json::{json, Value};
use std::env;
use std::fs;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::Path;
use std::process::Command;
use std::thread;
use std::time::{SystemTime, UNIX_EPOCH};

const INDEX_HTML: &str = include_str!("../../../python/wos_runtime/static/index.html");
const LOGO_SVG: &[u8] = include_bytes!("../../../python/wos_runtime/static/logo.svg");
const WALLPAPER_PNG: &[u8] = include_bytes!("../../../python/wos_runtime/static/wallpaper.png");
const SPLASH_GIF: &[u8] = include_bytes!("../../../python/wos_runtime/static/splash.gif");
const XTERM_JS: &[u8] = include_bytes!("../../../python/wos_runtime/static/vendor/xterm.min.js");
const XTERM_CSS: &[u8] = include_bytes!("../../../python/wos_runtime/static/vendor/xterm.min.css");
const XTERM_FIT_JS: &[u8] = include_bytes!("../../../python/wos_runtime/static/vendor/addon-fit.min.js");

fn embedded_icon(route: &str) -> Option<&'static [u8]> {
    match route {
        "/static/icons/hardware.svg" => Some(include_bytes!("../../../python/wos_runtime/static/icons/hardware.svg")),
        "/static/icons/launcher.svg" => Some(include_bytes!("../../../python/wos_runtime/static/icons/launcher.svg")),
        "/static/icons/terminal.svg" => Some(include_bytes!("../../../python/wos_runtime/static/icons/terminal.svg")),
        "/static/icons/files.svg" => Some(include_bytes!("../../../python/wos_runtime/static/icons/files.svg")),
        "/static/icons/browser.svg" => Some(include_bytes!("../../../python/wos_runtime/static/icons/browser.svg")),
        "/static/icons/packages.svg" => Some(include_bytes!("../../../python/wos_runtime/static/icons/packages.svg")),
        "/static/icons/calc.svg" => Some(include_bytes!("../../../python/wos_runtime/static/icons/calc.svg")),
        "/static/icons/notes.svg" => Some(include_bytes!("../../../python/wos_runtime/static/icons/notes.svg")),
        "/static/icons/refresh.svg" => Some(include_bytes!("../../../python/wos_runtime/static/icons/refresh.svg")),
        _ => None,
    }
}

fn generate_boot_token() -> String {
    if let Ok(tok) = env::var("WOS_SESSION_TOKEN") {
        if !tok.is_empty() {
            return tok;
        }
    }
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_nanos())
        .unwrap_or(42);
    format!("wos-{:x}-{}", nanos, std::process::id())
}

fn url_decode(input: &str) -> String {
    let mut out = Vec::with_capacity(input.len());
    let b = input.as_bytes();
    let mut i = 0;
    while i < b.len() {
        if b[i] == b'%' && i + 2 < b.len() {
            if let Ok(hex) = std::str::from_utf8(&b[i + 1..i + 3]) {
                if let Ok(val) = u8::from_str_radix(hex, 16) {
                    out.push(val);
                    i += 3;
                    continue;
                }
            }
        } else if b[i] == b'+' {
            out.push(b' ');
            i += 1;
            continue;
        }
        out.push(b[i]);
        i += 1;
    }
    String::from_utf8_lossy(&out).to_string()
}

fn query_param(path: &str, key: &str) -> Option<String> {
    let (_, q) = path.split_once('?')?;
    for pair in q.split('&') {
        if let Some((k, v)) = pair.split_once('=') {
            if k == key {
                return Some(url_decode(v));
            }
        }
    }
    None
}

fn send_response(stream: &mut TcpStream, status: &str, content_type: &str, body: &[u8], extra_headers: &str) {
    let hdr = format!(
        "HTTP/1.1 {status}\r\nContent-Type: {content_type}\r\nContent-Length: {}\r\nX-Content-Type-Options: nosniff\r\n{extra_headers}Connection: close\r\n\r\n",
        body.len()
    );
    let _ = stream.write_all(hdr.as_bytes());
    let _ = stream.write_all(body);
}

fn send_json(stream: &mut TcpStream, status: &str, val: &Value) {
    let body = serde_json::to_vec(val).unwrap_or_else(|_| b"{}".to_vec());
    send_response(stream, status, "application/json; charset=utf-8", &body, "");
}

fn run_python_json(args: &[&str]) -> Value {
    let Ok(out) = Command::new("python3").args(args).output() else {
        return json!({"error": "python3 unavailable"});
    };
    serde_json::from_slice(&out.stdout).unwrap_or_else(|_| json!({"error": "invalid json"}))
}

fn notes_path() -> String {
    let state_dir = env::var("WOS_STATE_DIR").unwrap_or_else(|_| "/run/wos".to_string());
    format!("{state_dir}/notes.txt")
}

fn strip_scripts_for_iframe(html: &str, base_url: &str) -> String {
    let lower = html.to_ascii_lowercase();
    let mut cleaned = String::with_capacity(html.len());
    let mut pos = 0;
    while let Some(s) = lower[pos..].find("<script") {
        let abs = pos + s;
        cleaned.push_str(&html[pos..abs]);
        if let Some(e) = lower[abs..].find("</script>") {
            pos = abs + e + 9;
        } else {
            break;
        }
    }
    cleaned.push_str(&html[pos..]);
    // Also neutralize inline on*= event attributes so sandboxed iframe produces 0 console errors
    let mut no_inline = String::with_capacity(cleaned.len());
    let mut bytes_pos = 0;
    let c_bytes = cleaned.as_bytes();
    while bytes_pos < c_bytes.len() {
        if c_bytes[bytes_pos..].len() >= 4
            && c_bytes[bytes_pos].is_ascii_whitespace()
            && (c_bytes[bytes_pos + 1] == b'o' || c_bytes[bytes_pos + 1] == b'O')
            && (c_bytes[bytes_pos + 2] == b'n' || c_bytes[bytes_pos + 2] == b'N')
            && c_bytes[bytes_pos + 3].is_ascii_alphabetic()
        {
            if let Some(eq_rel) = cleaned[bytes_pos..].find('=') {
                let attr_name = &cleaned[bytes_pos + 1..bytes_pos + eq_rel];
                if attr_name.len() <= 20 && attr_name.bytes().all(|b| b.is_ascii_alphabetic()) {
                    let after_eq = bytes_pos + eq_rel + 1;
                    let trimmed_start = cleaned[after_eq..].find(|c: char| !c.is_ascii_whitespace()).map(|i| after_eq + i).unwrap_or(after_eq);
                    if trimmed_start < c_bytes.len() && (c_bytes[trimmed_start] == b'"' || c_bytes[trimmed_start] == b'\'') {
                        let q = c_bytes[trimmed_start] as char;
                        if let Some(end_q) = cleaned[trimmed_start + 1..].find(q) {
                            no_inline.push(' ');
                            bytes_pos = trimmed_start + 1 + end_q + 1;
                            continue;
                        }
                    }
                }
            }
        }
        let ch = cleaned[bytes_pos..].chars().next().unwrap();
        no_inline.push(ch);
        bytes_pos += ch.len_utf8();
    }
    let base_tag = format!("<base href=\"{base_url}\" target=\"_blank\">");
    let c_lower = no_inline.to_ascii_lowercase();
    let mut out = if let Some(h) = c_lower.find("<head") {
        if let Some(gt) = c_lower[h..].find('>') {
            let insert_at = h + gt + 1;
            format!("{}{}{}", &no_inline[..insert_at], base_tag, &no_inline[insert_at..])
        } else {
            format!("{base_tag}{no_inline}")
        }
    } else {
        format!("{base_tag}{no_inline}")
    };
    if !out.to_ascii_lowercase().trim_start().starts_with("<!doctype") {
        out = format!("<!DOCTYPE html>\n{out}");
    }
    out
}

fn handle_client(mut stream: TcpStream, token: &str) {
    let mut reader = BufReader::new(stream.try_clone().unwrap());
    let mut request_line = String::new();
    if reader.read_line(&mut request_line).unwrap_or(0) == 0 {
        return;
    }
    let parts: Vec<&str> = request_line.trim_end().split_whitespace().collect();
    if parts.len() < 2 {
        return;
    }
    let method = parts[0];
    let full_path = parts[1];
    let route = full_path.split('?').next().unwrap_or("/");

    let mut content_length = 0usize;
    let mut req_token = String::new();
    let mut ws_key = String::new();
    loop {
        let mut line = String::new();
        if reader.read_line(&mut line).unwrap_or(0) == 0 || line == "\r\n" || line == "\n" {
            break;
        }
        if let Some((k, v)) = line.split_once(':') {
            let kl = k.trim().to_ascii_lowercase();
            let vt = v.trim();
            if kl == "content-length" {
                content_length = vt.parse().unwrap_or(0);
            } else if kl == "x-wos-token" {
                req_token = vt.to_string();
            } else if kl == "sec-websocket-key" {
                ws_key = vt.to_string();
            }
        }
    }

    if method == "GET" && route == "/ws/terminal" {
        let q_tok = query_param(full_path, "token").unwrap_or_default();
        if q_tok != token || ws_key.is_empty() {
            send_json(&mut stream, "403 Forbidden", &json!({"error": "Invalid WebSocket token"}));
            return;
        }
        drop(reader);
        pty::handle_terminal_ws(stream, &ws_key);
        return;
    }

    let mut body_buf = vec![0u8; content_length.min(131_072)];
    if content_length > 0 && content_length <= 131_072 {
        let _ = reader.read_exact(&mut body_buf);
    }

    if method == "GET" {
        match route {
            "/" | "/index.html" => {
                let html = INDEX_HTML.replace("__WOS_TOKEN__", token);
                send_response(
                    &mut stream,
                    "200 OK",
                    "text/html; charset=utf-8",
                    html.as_bytes(),
                    "X-Frame-Options: DENY\r\n",
                );
            }
            "/static/logo.svg" | "/favicon.ico" => {
                send_response(
                    &mut stream,
                    "200 OK",
                    "image/svg+xml",
                    LOGO_SVG,
                    "Cache-Control: public, max-age=3600\r\n",
                );
            }
            "/static/wallpaper.png" => {
                send_response(
                    &mut stream,
                    "200 OK",
                    "image/png",
                    WALLPAPER_PNG,
                    "Cache-Control: public, max-age=3600\r\n",
                );
            }
            "/static/splash.gif" => {
                send_response(
                    &mut stream,
                    "200 OK",
                    "image/gif",
                    SPLASH_GIF,
                    "Cache-Control: public, max-age=3600\r\n",
                );
            }
            "/static/vendor/xterm.min.js" => {
                send_response(&mut stream, "200 OK", "application/javascript", XTERM_JS, "Cache-Control: public, max-age=3600\r\n");
            }
            "/static/vendor/xterm.min.css" => {
                send_response(&mut stream, "200 OK", "text/css", XTERM_CSS, "Cache-Control: public, max-age=3600\r\n");
            }
            "/static/vendor/addon-fit.min.js" => {
                send_response(&mut stream, "200 OK", "application/javascript", XTERM_FIT_JS, "Cache-Control: public, max-age=3600\r\n");
            }
            r if embedded_icon(r).is_some() => {
                send_response(
                    &mut stream,
                    "200 OK",
                    "image/svg+xml",
                    embedded_icon(r).unwrap(),
                    "Cache-Control: public, max-age=3600\r\n",
                );
            }
            "/api/hardware" => {
                let manifest = wos_hw::scan_all();
                send_json(&mut stream, "200 OK", &serde_json::to_value(manifest).unwrap());
            }
            "/api/status" => {
                let st = run_python_json(&["-m", "wos_runtime.orchestrator", "--status"]);
                send_json(&mut stream, "200 OK", &st);
            }
            "/api/profiles" => {
                let st = run_python_json(&[
                    "-c",
                    "import json, wos_sys; from wos_runtime.profiles import load_profiles, validate_profile_hardware; m=wos_sys.scan_hardware(); out=[{'name':n,'description':p.description,'category':p.category,'ready':validate_profile_hardware(p,m)['ready']} for n,p in load_profiles().items()]; print(json.dumps({'profiles':out}))",
                ]);
                send_json(&mut stream, "200 OK", &st);
            }
            "/api/files" => {
                let dir = query_param(full_path, "dir").unwrap_or_else(|| "/opt/wos".to_string());
                match files::list_directory(&dir) {
                    Ok(listing) => send_json(&mut stream, "200 OK", &serde_json::to_value(listing).unwrap()),
                    Err(e) => send_json(&mut stream, "403 Forbidden", &json!({"error": e})),
                }
            }
            "/api/file" => {
                let raw = query_param(full_path, "path").unwrap_or_default();
                match files::resolve_safe_path(&raw).filter(|p| p.is_file()) {
                    Some(p) => {
                        let content = fs::read_to_string(&p).unwrap_or_default();
                        send_json(
                            &mut stream,
                            "200 OK",
                            &json!({"path": p.to_string_lossy(), "content": content.chars().take(32768).collect::<String>()}),
                        );
                    }
                    None => send_json(&mut stream, "403 Forbidden", &json!({"error": "Invalid or disallowed file path"})),
                }
            }
            "/api/file/raw" => {
                let raw = query_param(full_path, "path").unwrap_or_default();
                match files::resolve_safe_path(&raw).filter(|p| p.is_file()) {
                    Some(p) => {
                        let ext = p.extension().and_then(|e| e.to_str()).unwrap_or("").to_ascii_lowercase();
                        let ctype = match ext.as_str() {
                            "png" => "image/png",
                            "svg" => "image/svg+xml",
                            "gif" => "image/gif",
                            "jpg" | "jpeg" => "image/jpeg",
                            _ => "application/octet-stream",
                        };
                        let bytes = fs::read(&p).unwrap_or_default();
                        send_response(&mut stream, "200 OK", ctype, &bytes, "");
                    }
                    None => send_json(&mut stream, "403 Forbidden", &json!({"error": "Invalid or disallowed file path"})),
                }
            }
            "/api/notes" => {
                let content = fs::read_to_string(notes_path()).unwrap_or_default();
                send_json(&mut stream, "200 OK", &json!({"content": content}));
            }
            "/api/packages" => {
                let pkgs = wos_pkg::list_packages();
                send_json(&mut stream, "200 OK", &json!({"packages": pkgs}));
            }
            "/api/browse/raw" => {
                let raw_url = query_param(full_path, "url").unwrap_or_default();
                match wos_browser::validate_url(&raw_url) {
                    Ok(url) => {
                        let out = Command::new("/usr/bin/curl")
                            .args(["-fsSL", "--max-time", "10", "-A", "wOS-Browser/0.1.0", &url])
                            .output();
                        match out {
                            Ok(o) if o.status.success() => {
                                let html = String::from_utf8_lossy(&o.stdout).to_string();
                                // Inject <base> and strip <script> tags for safe sandboxed visual rendering
                                let safe_html = strip_scripts_for_iframe(&html, &url);
                                send_response(&mut stream, "200 OK", "text/html; charset=utf-8", safe_html.as_bytes(), "");
                            }
                            _ => send_response(&mut stream, "502 Bad Gateway", "text/html; charset=utf-8", b"<h3>Failed to load page</h3>", ""),
                        }
                    }
                    Err(e) => send_response(&mut stream, "400 Bad Request", "text/plain", e.as_bytes(), ""),
                }
            }
            _ => send_json(&mut stream, "404 Not Found", &json!({"error": "Not found"})),
        }
        return;
    }

    if method == "POST" {
        if req_token != token {
            send_json(&mut stream, "403 Forbidden", &json!({"error": "Invalid or missing X-WOS-Token"}));
            return;
        }
        let Ok(body) = serde_json::from_slice::<Value>(&body_buf) else {
            send_json(&mut stream, "400 Bad Request", &json!({"error": "Invalid JSON"}));
            return;
        };

        match route {
            "/api/calc" => {
                let expr = body.get("expr").and_then(|v| v.as_str()).unwrap_or("");
                match calc::eval_expr(expr) {
                    Ok(res) => send_json(&mut stream, "200 OK", &json!({"ok": true, "result": res})),
                    Err(e) => send_json(&mut stream, "400 Bad Request", &json!({"ok": false, "error": e})),
                }
            }
            "/api/browse" => {
                let url = body.get("url").and_then(|v| v.as_str()).unwrap_or("");
                match wos_browser::fetch_page(url) {
                    Ok(page) => send_json(&mut stream, "200 OK", &serde_json::to_value(page).unwrap()),
                    Err(e) => send_json(&mut stream, "400 Bad Request", &json!({"error": e})),
                }
            }
            "/api/packages/install" => {
                let name = body.get("name").and_then(|v| v.as_str()).unwrap_or("");
                match wos_pkg::install_package(name) {
                    Ok(log) => send_json(&mut stream, "200 OK", &json!({"ok": true, "log": log})),
                    Err(e) => send_json(&mut stream, "400 Bad Request", &json!({"ok": false, "error": e})),
                }
            }
            "/api/packages/remove" => {
                let name = body.get("name").and_then(|v| v.as_str()).unwrap_or("");
                match wos_pkg::remove_package(name) {
                    Ok(msg) => send_json(&mut stream, "200 OK", &json!({"ok": true, "log": msg})),
                    Err(e) => send_json(&mut stream, "400 Bad Request", &json!({"ok": false, "error": e})),
                }
            }
            "/api/notes" => {
                let content = body.get("content").and_then(|v| v.as_str()).unwrap_or("");
                let np = notes_path();
                if let Some(parent) = Path::new(&np).parent() {
                    let _ = fs::create_dir_all(parent);
                }
                let _ = fs::write(&np, content);
                send_json(&mut stream, "200 OK", &json!({"ok": true}));
            }
            "/api/terminal" => {
                let cmd = body.get("command").and_then(|v| v.as_str()).unwrap_or("").trim();
                if cmd.is_empty() || cmd.len() > 512 {
                    send_json(&mut stream, "400 Bad Request", &json!({"error": "Invalid command length"}));
                    return;
                }
                let raw_cwd = body.get("cwd").and_then(|v| v.as_str()).unwrap_or("/opt/wos");
                let workdir = files::resolve_safe_path(raw_cwd)
                    .filter(|p| p.is_dir())
                    .map(|p| p.to_string_lossy().to_string())
                    .unwrap_or_else(|| "/opt/wos".to_string());
                match Command::new("/usr/bin/zsh").args(["-c", cmd]).current_dir(&workdir).output() {
                    Ok(out) => send_json(
                        &mut stream,
                        "200 OK",
                        &json!({
                            "stdout": String::from_utf8_lossy(&out.stdout),
                            "stderr": String::from_utf8_lossy(&out.stderr),
                            "returncode": out.status.code().unwrap_or(1),
                            "cwd": workdir
                        }),
                    ),
                    Err(e) => send_json(&mut stream, "500 Internal Server Error", &json!({"error": e.to_string()})),
                }
            }
            "/api/file/save" => {
                let raw_path = body.get("path").and_then(|v| v.as_str()).unwrap_or("");
                let content = body.get("content").and_then(|v| v.as_str());
                match (files::resolve_safe_path(raw_path), content) {
                    (Some(p), Some(text)) if text.len() <= 65536 => {
                        let _ = fs::write(&p, text);
                        send_json(&mut stream, "200 OK", &json!({"ok": true, "path": p.to_string_lossy()}));
                    }
                    _ => send_json(&mut stream, "403 Forbidden", &json!({"error": "Invalid or disallowed file path"})),
                }
            }
            "/api/file/mkdir" => {
                let raw_path = body.get("path").and_then(|v| v.as_str()).unwrap_or("");
                match files::resolve_safe_path(raw_path).filter(|p| !p.exists()) {
                    Some(p) => {
                        let _ = fs::create_dir(&p);
                        send_json(&mut stream, "200 OK", &json!({"ok": true, "path": p.to_string_lossy()}));
                    }
                    None => send_json(&mut stream, "403 Forbidden", &json!({"error": "Invalid or existing directory path"})),
                }
            }
            "/api/file/delete" => {
                let raw_path = body.get("path").and_then(|v| v.as_str()).unwrap_or("");
                match files::resolve_safe_path(raw_path) {
                    Some(p) if p != Path::new("/opt/wos") && p != Path::new("/etc/wos") && p != Path::new("/run/wos") => {
                        let res = if p.is_dir() { fs::remove_dir_all(&p) } else { fs::remove_file(&p) };
                        match res {
                            Ok(()) => send_json(&mut stream, "200 OK", &json!({"ok": true})),
                            Err(e) => send_json(&mut stream, "400 Bad Request", &json!({"ok": false, "error": e.to_string()})),
                        }
                    }
                    _ => send_json(&mut stream, "403 Forbidden", &json!({"error": "Cannot delete protected or invalid path"})),
                }
            }
            "/api/file/copy" => {
                let src = body.get("src").and_then(|v| v.as_str()).unwrap_or("");
                let dst = body.get("dst").and_then(|v| v.as_str()).unwrap_or("");
                match (files::resolve_safe_path(src), files::resolve_safe_path(dst)) {
                    (Some(s), Some(d)) if s.is_file() => match fs::copy(&s, &d) {
                        Ok(_) => send_json(&mut stream, "200 OK", &json!({"ok": true})),
                        Err(e) => send_json(&mut stream, "400 Bad Request", &json!({"ok": false, "error": e.to_string()})),
                    },
                    _ => send_json(&mut stream, "403 Forbidden", &json!({"error": "Invalid source or destination"})),
                }
            }
            "/api/file/move" => {
                let src = body.get("src").and_then(|v| v.as_str()).unwrap_or("");
                let dst = body.get("dst").and_then(|v| v.as_str()).unwrap_or("");
                match (files::resolve_safe_path(src), files::resolve_safe_path(dst)) {
                    (Some(s), Some(d)) if s.exists() => match fs::rename(&s, &d) {
                        Ok(()) => send_json(&mut stream, "200 OK", &json!({"ok": true})),
                        Err(e) => send_json(&mut stream, "400 Bad Request", &json!({"ok": false, "error": e.to_string()})),
                    },
                    _ => send_json(&mut stream, "403 Forbidden", &json!({"error": "Invalid source or destination"})),
                }
            }
            "/api/run" => {
                let prof = body.get("profile").and_then(|v| v.as_str()).unwrap_or("");
                let valid = !prof.is_empty() && prof.len() <= 64 && prof.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_');
                if !valid {
                    send_json(&mut stream, "400 Bad Request", &json!({"ok": false, "returncode": 2}));
                    return;
                }
                match Command::new("python3")
                    .args(["-m", "wos_runtime.orchestrator", "--run", prof])
                    .output()
                {
                    Ok(out) => {
                        let rc = out.status.code().unwrap_or(1);
                        send_json(
                            &mut stream,
                            "200 OK",
                            &json!({
                                "profile": prof,
                                "returncode": rc,
                                "ok": rc == 0,
                                "stdout": String::from_utf8_lossy(&out.stdout),
                                "stderr": String::from_utf8_lossy(&out.stderr)
                            }),
                        );
                    }
                    Err(e) => send_json(&mut stream, "500 Internal Server Error", &json!({"ok": false, "error": e.to_string()})),
                }
            }
            _ => send_json(&mut stream, "404 Not Found", &json!({"error": "Not found"})),
        }
        return;
    }

    send_json(&mut stream, "405 Method Not Allowed", &json!({"error": "Method not allowed"}));
}

fn main() {
    let port = env::var("WOS_GUI_PORT").unwrap_or_else(|_| "8899".to_string());
    let addr = format!("0.0.0.0:{port}");
    let token = generate_boot_token();
    let listener = TcpListener::bind(&addr).expect("Failed to bind wos-desktop");
    println!("[wos-desktop] Rust native Desktop OS ready at http://localhost:{port}");

    for stream in listener.incoming().flatten() {
        let tok = token.clone();
        thread::spawn(move || handle_client(stream, &tok));
    }
}
