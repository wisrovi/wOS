use std::env;
use std::process::ExitCode;

fn print_help() {
    println!(
        "wos-pkg v{} — Native Rust Package Manager for wOS\n\n\
         USAGE:\n\
           wos-pkg list               List available and installed packages\n\
           wos-pkg search <query>     Search packages (e.g. wos-pkg search pokemon)\n\
           wos-pkg install <pkg>      Install a package (e.g. wos-pkg install wpokemon-kids)\n\
           wos-pkg remove <pkg>       Remove an installed package\n",
        env!("CARGO_PKG_VERSION")
    );
}

fn main() -> ExitCode {
    let args: Vec<String> = env::args().skip(1).collect();
    if args.is_empty() || args[0] == "--help" || args[0] == "-h" {
        print_help();
        return ExitCode::SUCCESS;
    }

    match args.iter().map(String::as_str).collect::<Vec<_>>().as_slice() {
        ["list"] => {
            for p in wos_pkg::list_packages() {
                let st = if p.installed { "INSTALLED" } else { "available" };
                println!("- {:20} {:8} [{}] {}", p.name, p.version, st, p.description);
            }
            ExitCode::SUCCESS
        }
        ["search", q] => {
            for p in wos_pkg::search_packages(q) {
                let st = if p.installed { "INSTALLED" } else { "available" };
                println!("- {:20} {:8} [{}] {}", p.name, p.version, st, p.description);
            }
            ExitCode::SUCCESS
        }
        ["install", pkg] => match wos_pkg::install_package(pkg) {
            Ok(log) => {
                println!("[wos-pkg] Installed '{pkg}':\n{log}");
                ExitCode::SUCCESS
            }
            Err(e) => {
                eprintln!("[wos-pkg] Error installing '{pkg}': {e}");
                ExitCode::from(1)
            }
        },
        ["remove", pkg] => match wos_pkg::remove_package(pkg) {
            Ok(msg) => {
                println!("[wos-pkg] {msg}");
                ExitCode::SUCCESS
            }
            Err(e) => {
                eprintln!("[wos-pkg] Error removing '{pkg}': {e}");
                ExitCode::from(1)
            }
        },
        _ => {
            print_help();
            ExitCode::from(2)
        }
    }
}
