use serde::Serialize;
use std::process::Command;

#[derive(Debug, Clone, Serialize)]
pub struct WebLink {
    pub text: String,
    pub href: String,
}

#[derive(Debug, Clone, Serialize)]
pub struct ShieldsReport {
    pub blocked_scripts: usize,
    pub blocked_trackers: usize,
    pub https_upgraded: bool,
    pub blocked_domains: Vec<String>,
}

#[derive(Debug, Clone, Serialize)]
pub struct WebPage {
    pub url: String,
    pub title: String,
    pub text: String,
    pub links: Vec<WebLink>,
    pub shields: ShieldsReport,
}

const TRACKER_PATTERNS: &[&str] = &[
    "google-analytics.com",
    "googletagmanager.com",
    "doubleclick.net",
    "googlesyndication.com",
    "connect.facebook.net",
    "hotjar.com",
    "mixpanel.com",
    "segment.io",
    "clarity.ms",
    "ads.",
];

/// Upgrades `http://` URLs to `https://` (Brave HTTPS Everywhere), keeping localhost untouched.
pub fn upgrade_https(url: &str) -> (String, bool) {
    if let Some(rest) = url.strip_prefix("http://") {
        let host = rest.split('/').next().unwrap_or("");
        if !host.starts_with("localhost") && !host.starts_with("127.0.0.1") {
            return (format!("https://{rest}"), true);
        }
    }
    (url.to_string(), false)
}

/// Applies Brave Shields in pure Rust: blocks scripts, trackers, and inline handlers,
/// injects `<base>` inside `<head>`, and guarantees `<!DOCTYPE html>`.
pub fn apply_brave_shields(html: &str, base_url: &str) -> (String, ShieldsReport) {
    let lower = html.to_ascii_lowercase();
    let mut cleaned = String::with_capacity(html.len());
    let mut pos = 0;
    let mut blocked_scripts = 0usize;
    let mut blocked_domains: Vec<String> = Vec::new();

    while let Some(s) = lower[pos..].find("<script") {
        let abs = pos + s;
        cleaned.push_str(&html[pos..abs]);
        blocked_scripts += 1;
        if let Some(e) = lower[abs..].find("</script>") {
            let block_lower = &lower[abs..abs + e];
            for pat in TRACKER_PATTERNS {
                if block_lower.contains(pat) && !blocked_domains.iter().any(|d| d == pat) {
                    blocked_domains.push((*pat).to_string());
                }
            }
            pos = abs + e + 9;
        } else {
            break;
        }
    }
    cleaned.push_str(&html[pos..]);

    // Scan remaining HTML (e.g. <img> tracking pixels, <iframe> beacons) for tracker domains
    let clean_lower = cleaned.to_ascii_lowercase();
    let mut blocked_trackers = blocked_domains.len();
    for pat in TRACKER_PATTERNS {
        if clean_lower.contains(pat) && !blocked_domains.iter().any(|d| d == pat) {
            blocked_domains.push((*pat).to_string());
            blocked_trackers += 1;
        }
    }

    // Neutralize inline on*= event attributes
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
                    let trimmed_start = cleaned[after_eq..]
                        .find(|c: char| !c.is_ascii_whitespace())
                        .map(|i| after_eq + i)
                        .unwrap_or(after_eq);
                    if trimmed_start < c_bytes.len()
                        && (c_bytes[trimmed_start] == b'"' || c_bytes[trimmed_start] == b'\'')
                    {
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

    let report = ShieldsReport {
        blocked_scripts,
        blocked_trackers,
        https_upgraded: base_url.starts_with("https://"),
        blocked_domains,
    };
    (out, report)
}

/// Validates that a URL uses only `http://` or `https://` (prevents `file://` / SSRF abuse).
pub fn validate_url(raw: &str) -> Result<String, String> {
    let trimmed = raw.trim();
    if trimmed.is_empty() || trimmed.len() > 2048 {
        return Err("Invalid URL length".to_string());
    }
    let lower = trimmed.to_ascii_lowercase();
    for bad in ["javascript:", "data:", "vbscript:", "file:"] {
        if lower.starts_with(bad) {
            return Err("Disallowed URL scheme".to_string());
        }
    }
    let normalized = if !trimmed.contains("://") {
        format!("https://{trimmed}")
    } else {
        trimmed.to_string()
    };
    if !(normalized.starts_with("http://") || normalized.starts_with("https://")) {
        return Err("Only http:// and https:// URLs are allowed".to_string());
    }
    Ok(normalized)
}

fn resolve_href(base_url: &str, href: &str) -> Option<String> {
    let h = href.trim();
    if h.is_empty() || h.starts_with('#') || h.starts_with("javascript:") || h.starts_with("mailto:") {
        return None;
    }
    if h.starts_with("http://") || h.starts_with("https://") {
        return Some(h.to_string());
    }
    let scheme_end = base_url.find("://")?;
    let rest = &base_url[scheme_end + 3..];
    let host = rest.split('/').next()?;
    let origin = format!("{}{}", &base_url[..scheme_end + 3], host);
    if h.starts_with("//") {
        let scheme = &base_url[..scheme_end];
        Some(format!("{scheme}:{h}"))
    } else if h.starts_with('/') {
        Some(format!("{origin}{h}"))
    } else {
        Some(format!("{origin}/{h}"))
    }
}

fn decode_entities(s: &str) -> String {
    s.replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", "\"")
        .replace("&#39;", "'")
        .replace("&nbsp;", " ")
}

fn strip_tag_block(html: &str, tag: &str) -> String {
    let open = format!("<{tag}");
    let close = format!("</{tag}>");
    let lower = html.to_ascii_lowercase();
    let mut out = String::with_capacity(html.len());
    let mut pos = 0;
    while let Some(start) = lower[pos..].find(&open) {
        let abs_start = pos + start;
        out.push_str(&html[pos..abs_start]);
        if let Some(end) = lower[abs_start..].find(&close) {
            pos = abs_start + end + close.len();
        } else {
            break;
        }
    }
    out.push_str(&html[pos..]);
    out
}

/// Parses raw HTML into title, readable text, and resolved hyperlinks.
pub fn parse_html(url: &str, html: &str) -> WebPage {
    let clean = strip_tag_block(&strip_tag_block(html, "script"), "style");
    let lower = clean.to_ascii_lowercase();

    let title = if let (Some(s), Some(e)) = (lower.find("<title"), lower.find("</title>")) {
        if let Some(gt) = clean[s..].find('>') {
            let inner = &clean[s + gt + 1..e];
            decode_entities(inner.trim())
        } else {
            url.to_string()
        }
    } else {
        url.to_string()
    };

    // Extract hyperlinks
    let mut links = Vec::new();
    let mut pos = 0;
    while let Some(a_rel) = lower[pos..].find("<a ") {
        let a_start = pos + a_rel;
        let Some(gt_rel) = clean[a_start..].find('>') else { break };
        let tag_attr = &clean[a_start..a_start + gt_rel];
        let body_start = a_start + gt_rel + 1;
        let Some(end_rel) = lower[body_start..].find("</a>") else { break };
        let link_text_raw = &clean[body_start..body_start + end_rel];
        let link_text = strip_all_tags(link_text_raw).trim().to_string();

        if let Some(href_val) = extract_attr(tag_attr, "href") {
            if let Some(resolved) = resolve_href(url, &href_val) {
                let label = if link_text.is_empty() { resolved.clone() } else { link_text };
                if links.len() < 40 {
                    links.push(WebLink { text: label, href: resolved });
                }
            }
        }
        pos = body_start + end_rel + 4;
    }

    let text = strip_all_tags(&clean);
    let collapsed = text
        .lines()
        .map(str::trim)
        .filter(|l| !l.is_empty())
        .collect::<Vec<_>>()
        .join("\n");

    let (_, shields) = apply_brave_shields(html, url);
    WebPage {
        url: url.to_string(),
        title,
        text: collapsed.chars().take(12000).collect(),
        links,
        shields,
    }
}

fn extract_attr(tag: &str, attr: &str) -> Option<String> {
    let lower = tag.to_ascii_lowercase();
    let needle = format!("{attr}=");
    let idx = lower.find(&needle)?;
    let rest = tag[idx + needle.len()..].trim_start();
    let quote = rest.bytes().next()?;
    if quote == b'"' || quote == b'\'' {
        let after = &rest[1..];
        let end = after.find(quote as char)?;
        Some(decode_entities(&after[..end]))
    } else {
        let end = rest.find(char::is_whitespace).unwrap_or(rest.len());
        Some(decode_entities(&rest[..end]))
    }
}

fn strip_all_tags(input: &str) -> String {
    let mut out = String::with_capacity(input.len());
    let mut in_tag = false;
    for ch in input.chars() {
        match ch {
            '<' => in_tag = true,
            '>' => {
                in_tag = false;
                out.push(' ');
            }
            _ if !in_tag => out.push(ch),
            _ => {}
        }
    }
    decode_entities(&out)
}

/// Fetches a web page over HTTP/HTTPS using the OS curl binary and parses it in Rust.
pub fn fetch_page(raw_url: &str) -> Result<WebPage, String> {
    let validated = validate_url(raw_url)?;
    let (url, upgraded) = upgrade_https(&validated);
    let out = Command::new("/usr/bin/curl")
        .args(["-fsSL", "--max-time", "10", "-A", "wOS-Brave/0.1.0", &url])
        .output()
        .map_err(|e| format!("Failed to invoke curl: {e}"))?;

    if !out.status.success() {
        let err = String::from_utf8_lossy(&out.stderr);
        return Err(format!("HTTP fetch failed: {}", err.trim()));
    }
    let html = String::from_utf8_lossy(&out.stdout);
    let mut page = parse_html(&url, &html);
    page.shields.https_upgraded = upgraded || url.starts_with("https://");
    Ok(page)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_url_validation_rejects_file_scheme() {
        assert!(validate_url("file:///etc/passwd").is_err());
        assert!(validate_url("javascript:alert(1)").is_err());
        assert_eq!(validate_url("wisrovi.dev").unwrap(), "https://wisrovi.dev");
        assert_eq!(validate_url("http://localhost:8899").unwrap(), "http://localhost:8899");
    }

    #[test]
    fn test_html_parser_extracts_title_links_and_text() {
        let html = r#"<html><head><title>Wisrovi OS</title><script>bad()</script></head>
        <body><h1>Welcome to wOS</h1><p>Rust + Python 3.15.3</p>
        <a href="/docs">Docs</a><a href="https://python.org">Python</a></body></html>"#;
        let page = parse_html("https://wisrovi.dev", html);
        assert_eq!(page.title, "Wisrovi OS");
        assert!(page.text.contains("Welcome to wOS"));
        assert!(!page.text.contains("bad()"));
        assert_eq!(page.links.len(), 2);
        assert_eq!(page.links[0].href, "https://wisrovi.dev/docs");
    }

    #[test]
    fn test_brave_shields_blocks_trackers_and_upgrades_https() {
        let (upgraded, did) = upgrade_https("http://wisrovi.dev/docs");
        assert!(did);
        assert_eq!(upgraded, "https://wisrovi.dev/docs");
        assert!(!upgrade_https("http://localhost:8899").1);

        let raw = r#"<html><head><script src="https://www.googletagmanager.com/gtag/js"></script></head><body onload="track()">Hi</body></html>"#;
        let (safe, report) = apply_brave_shields(raw, "https://wisrovi.dev");
        assert!(safe.starts_with("<!DOCTYPE html>"));
        assert!(!safe.contains("onload="));
        assert_eq!(report.blocked_scripts, 1);
        assert!(report.blocked_domains.iter().any(|d| d == "googletagmanager.com"));
    }
}
