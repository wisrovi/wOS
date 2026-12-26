use std::env;
use std::process::ExitCode;

fn main() -> ExitCode {
    let args: Vec<String> = env::args().skip(1).collect();
    if args.is_empty() || args[0] == "--help" || args[0] == "-h" {
        println!("wOS Browser v{} (Built From Scratch in Rust)\nUsage: wos-browser <url> [--json]", env!("CARGO_PKG_VERSION"));
        return ExitCode::SUCCESS;
    }

    let url = &args[0];
    let as_json = args.get(1).map(String::as_str) == Some("--json");

    match wos_browser::fetch_page(url) {
        Ok(page) => {
            if as_json {
                println!("{}", serde_json::to_string_pretty(&page).unwrap());
            } else {
                println!("=== {} ({}) ===", page.title, page.url);
                println!("{}\n", page.text);
                if !page.links.is_empty() {
                    println!("--- Links ({}) ---", page.links.len());
                    for (i, l) in page.links.iter().take(15).enumerate() {
                        println!("  [{}] {} -> {}", i + 1, l.text, l.href);
                    }
                }
            }
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("[wos-browser] Error: {e}");
            ExitCode::from(1)
        }
    }
}
