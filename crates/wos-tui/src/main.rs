use crossterm::{
    event::{self, Event, KeyCode, KeyEventKind},
    execute,
    terminal::{disable_raw_mode, enable_raw_mode, EnterAlternateScreen, LeaveAlternateScreen},
};
use ratatui::{
    backend::CrosstermBackend,
    layout::{Constraint, Direction, Layout},
    style::{Color, Modifier, Style},
    text::{Line, Span},
    widgets::{Block, Borders, List, ListItem, Paragraph, Tabs, Wrap},
    Terminal,
};
use std::env;
use std::fs;
use std::io;
use std::process::ExitCode;
use std::time::Duration;

const TAB_TITLES: [&str; 4] = [
    "1: Hardware (wos-hw)",
    "2: App Center (wos-pkg)",
    "3: Proyectos Wisrovi",
    "4: Navegador (wos-browser)",
];

struct AppState {
    tab: usize,
    pkg_idx: usize,
    prof_idx: usize,
    status_msg: String,
    browser_url: String,
    browser_text: String,
}

impl AppState {
    fn new() -> Self {
        Self {
            tab: 0,
            pkg_idx: 0,
            prof_idx: 0,
            status_msg: "Tab/1-4: cambiar pestaña | ↑↓: seleccionar | Enter: acción | q: salir".into(),
            browser_url: "https://wisrovi.dev".into(),
            browser_text: "Pulsa Enter en esta pestaña para cargar https://wisrovi.dev en Rust.".into(),
        }
    }
}

fn list_profiles() -> Vec<String> {
    let dir = env::var("WOS_PROFILES_DIR").unwrap_or_else(|_| "/opt/wos/profiles".into());
    let mut out: Vec<String> = fs::read_dir(&dir)
        .ok()
        .into_iter()
        .flatten()
        .filter_map(Result::ok)
        .filter_map(|e| {
            let p = e.path();
            if p.extension().and_then(|s| s.to_str()) == Some("toml") {
                p.file_stem().map(|s| s.to_string_lossy().into_owned())
            } else {
                None
            }
        })
        .collect();
    out.sort();
    out
}

fn draw_ui(f: &mut ratatui::Frame, state: &AppState) {
    let chunks = Layout::default()
        .direction(Direction::Vertical)
        .constraints([Constraint::Length(3), Constraint::Min(6), Constraint::Length(3)])
        .split(f.size());

    let titles: Vec<Line> = TAB_TITLES.iter().map(|t| Line::from(*t)).collect();
    let tabs = Tabs::new(titles)
        .block(Block::default().borders(Borders::ALL).title(" wOS Control Center TUI (Rust + ratatui) "))
        .select(state.tab)
        .style(Style::default().fg(Color::Gray))
        .highlight_style(Style::default().fg(Color::Cyan).add_modifier(Modifier::BOLD));
    f.render_widget(tabs, chunks[0]);

    match state.tab {
        0 => {
            let hw = wos_hw::scan_all();
            let mut lines = vec![
                Line::from(Span::styled(
                    format!("Kernel: {} ({}) | Drivers activos: {}", hw.kernel_release, hw.architecture, hw.readiness.active_driver_count),
                    Style::default().fg(Color::Green).add_modifier(Modifier::BOLD),
                )),
                Line::from(format!(
                    "GPUs: {} | Serial/ESP32: {} | Audio ALSA: {} | Red: {} | Discos: {}",
                    hw.gpus.len(), hw.serial_devices.len(), hw.audio_devices.len(), hw.network_interfaces.len(), hw.block_devices.len()
                )),
                Line::from(""),
            ];
            for g in &hw.gpus {
                lines.push(Line::from(format!("  [GPU] {} ({}) CUDA={}", g.name, g.vendor, g.cuda_ready)));
            }
            for s in hw.serial_devices.iter().take(8) {
                lines.push(Line::from(format!("  [ESP32/Serial] {} ({})", s.dev_node, s.driver.as_deref().unwrap_or("?"))));
            }
            let body = Paragraph::new(lines)
                .block(Block::default().borders(Borders::ALL).title(" Hardware & Drivers en Vivo "))
                .wrap(Wrap { trim: true });
            f.render_widget(body, chunks[1]);
        }
        1 => {
            let pkgs = wos_pkg::list_packages();
            let items: Vec<ListItem> = pkgs
                .iter()
                .enumerate()
                .map(|(i, p)| {
                    let st = if p.installed { "[INSTALADO]" } else { "[disponible]" };
                    let marker = if i == state.pkg_idx { "▶ " } else { "  " };
                    let style = if i == state.pkg_idx {
                        Style::default().fg(Color::Yellow).add_modifier(Modifier::BOLD)
                    } else {
                        Style::default()
                    };
                    ListItem::new(format!("{marker}{:<20} {:<12} {}", p.name, st, p.description)).style(style)
                })
                .collect();
            let list = List::new(items)
                .block(Block::default().borders(Borders::ALL).title(" wOS App Center (Enter: instalar/desinstalar) "));
            f.render_widget(list, chunks[1]);
        }
        2 => {
            let profs = list_profiles();
            let items: Vec<ListItem> = profs
                .iter()
                .enumerate()
                .map(|(i, name)| {
                    let marker = if i == state.prof_idx { "▶ " } else { "  " };
                    let style = if i == state.prof_idx {
                        Style::default().fg(Color::Green).add_modifier(Modifier::BOLD)
                    } else {
                        Style::default()
                    };
                    ListItem::new(format!("{marker}{name}")).style(style)
                })
                .collect();
            let list = List::new(items)
                .block(Block::default().borders(Borders::ALL).title(" Perfiles de Proyectos Wisrovi (/opt/wos/profiles) "));
            f.render_widget(list, chunks[1]);
        }
        _ => {
            let body = Paragraph::new(format!("URL: {}\n\n{}", state.browser_url, state.browser_text))
                .block(Block::default().borders(Borders::ALL).title(" wOS Browser TUI (Enter: cargar URL) "))
                .wrap(Wrap { trim: true });
            f.render_widget(body, chunks[1]);
        }
    }

    let footer = Paragraph::new(state.status_msg.as_str())
        .block(Block::default().borders(Borders::ALL).title(" Estado "));
    f.render_widget(footer, chunks[2]);
}

fn run_tui() -> io::Result<()> {
    enable_raw_mode()?;
    let mut stdout = io::stdout();
    execute!(stdout, EnterAlternateScreen)?;
    let backend = CrosstermBackend::new(stdout);
    let mut terminal = Terminal::new(backend)?;
    let mut state = AppState::new();

    loop {
        terminal.draw(|f| draw_ui(f, &state))?;
        if event::poll(Duration::from_millis(200))? {
            if let Event::Key(k) = event::read()? {
                if k.kind != KeyEventKind::Press {
                    continue;
                }
                match k.code {
                    KeyCode::Char('q') | KeyCode::Esc => break,
                    KeyCode::Tab | KeyCode::Right => state.tab = (state.tab + 1) % 4,
                    KeyCode::Left => state.tab = (state.tab + 3) % 4,
                    KeyCode::Char('1') => state.tab = 0,
                    KeyCode::Char('2') => state.tab = 1,
                    KeyCode::Char('3') => state.tab = 2,
                    KeyCode::Char('4') => state.tab = 3,
                    KeyCode::Down => {
                        if state.tab == 1 {
                            let len = wos_pkg::list_packages().len().max(1);
                            state.pkg_idx = (state.pkg_idx + 1) % len;
                        } else if state.tab == 2 {
                            let len = list_profiles().len().max(1);
                            state.prof_idx = (state.prof_idx + 1) % len;
                        }
                    }
                    KeyCode::Up => {
                        if state.tab == 1 {
                            let len = wos_pkg::list_packages().len().max(1);
                            state.pkg_idx = (state.pkg_idx + len - 1) % len;
                        } else if state.tab == 2 {
                            let len = list_profiles().len().max(1);
                            state.prof_idx = (state.prof_idx + len - 1) % len;
                        }
                    }
                    KeyCode::Enter => {
                        if state.tab == 1 {
                            let pkgs = wos_pkg::list_packages();
                            if let Some(p) = pkgs.get(state.pkg_idx) {
                                let res = if p.installed {
                                    wos_pkg::remove_package(&p.name)
                                } else {
                                    wos_pkg::install_package(&p.name)
                                };
                                state.status_msg = match res {
                                    Ok(m) => m.lines().next().unwrap_or("OK").to_string(),
                                    Err(e) => format!("Error: {e}"),
                                };
                            }
                        } else if state.tab == 3 {
                            state.status_msg = format!("Cargando {}...", state.browser_url);
                            match wos_browser::fetch_page(&state.browser_url) {
                                Ok(page) => {
                                    state.browser_text = format!("[{}]\n\n{}", page.title, page.text);
                                    state.status_msg = format!("Cargado: {} ({} enlaces)", page.title, page.links.len());
                                }
                                Err(e) => state.status_msg = format!("Error: {e}"),
                            }
                        }
                    }
                    _ => {}
                }
            }
        }
    }

    disable_raw_mode()?;
    execute!(terminal.backend_mut(), LeaveAlternateScreen)?;
    terminal.show_cursor()?;
    Ok(())
}

fn main() -> ExitCode {
    let args: Vec<String> = env::args().skip(1).collect();
    if args.iter().any(|a| a == "--check" || a == "--help" || a == "-h" || a == "--version" || a == "-V") {
        let hw = wos_hw::scan_all();
        let pkgs = wos_pkg::list_packages();
        println!(
            "wos-tui v{} READY | drivers={} | packages={} | profiles={}",
            env!("CARGO_PKG_VERSION"),
            hw.readiness.active_driver_count,
            pkgs.len(),
            list_profiles().len()
        );
        return ExitCode::SUCCESS;
    }
    if let Err(e) = run_tui() {
        eprintln!("[wos-tui] error: {e}");
        return ExitCode::from(1);
    }
    ExitCode::SUCCESS
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_app_state_defaults() {
        let st = AppState::new();
        assert_eq!(st.tab, 0);
        assert_eq!(st.browser_url, "https://wisrovi.dev");
        assert_eq!(TAB_TITLES.len(), 4);
    }
}
