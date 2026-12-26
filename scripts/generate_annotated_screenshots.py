"""Generates annotated, publication-grade screenshots for the wOS README."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"
OUT_DIR = MEDIA_DIR / "annotated"


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def draw_callout(
    draw: ImageDraw.ImageDraw,
    target: tuple[int, int],
    box_pos: tuple[int, int],
    badge: str,
    title: str,
    desc: str,
    accent: tuple[int, int, int] = (56, 189, 248),
) -> None:
    font_b = load_font(16, bold=True)
    font_t = load_font(16, bold=True)
    font_d = load_font(13, bold=False)

    bx, by = box_pos
    bw, bh = 310, 62
    # Connector line from callout box to target point
    anchor_x = bx + bw // 2
    anchor_y = by + bh if target[1] > by + bh else by
    draw.line([(anchor_x, anchor_y), target], fill=(*accent, 230), width=3)
    tx, ty = target
    draw.ellipse([(tx - 6, ty - 6), (tx + 6, ty + 6)], fill=(*accent, 255), outline=(255, 255, 255, 255), width=2)

    # Glassmorphic callout card
    draw.rounded_rectangle(
        [(bx, by), (bx + bw, by + bh)],
        radius=10,
        fill=(2, 6, 23, 230),
        outline=(*accent, 220),
        width=2,
    )
    # Numbered badge
    draw.ellipse([(bx + 10, by + 15), (bx + 40, by + 45)], fill=(*accent, 255))
    draw.text((bx + 20, by + 20), badge, font=font_b, fill=(2, 6, 23, 255))
    draw.text((bx + 50, by + 11), title, font=font_t, fill=(248, 250, 252, 255))
    draw.text((bx + 50, by + 35), desc, font=font_d, fill=(148, 163, 184, 255))


def annotate(src_name: str, out_name: str, callouts: list[tuple]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    base = Image.open(MEDIA_DIR / src_name).convert("RGBA").resize((1440, 900), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", (1440, 900), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for target, box_pos, badge, title, desc, accent in callouts:
        draw_callout(draw, target, box_pos, badge, title, desc, accent)
    out = Image.alpha_composite(base, overlay).convert("RGB")
    out.save(OUT_DIR / out_name, optimize=True)
    print(f"Saved {out_name}")


def main() -> None:
    annotate(
        "00_clean_desktop.png",
        "01_desktop_annotated.png",
        [
            ((65, 17), (30, 80), "1", "Official wOS Logo", "Vector brand & About wOS", (249, 115, 22)),
            ((220, 17), (370, 80), "2", "Rust PID 1 + Python 3.15", "Live runtime status pills", (56, 189, 248)),
            ((1340, 17), (1080, 80), "3", "24 Kernel Drivers", "Live hardware telemetry", (16, 185, 129)),
            ((720, 410), (1040, 380), "4", "Binary Universe Wallpaper", "Official wOS center emblem", (168, 85, 247)),
            ((720, 845), (565, 700), "5", "9 Custom SVG App Icons", "Zero generic emojis in Dock", (249, 115, 22)),
        ],
    )
    annotate(
        "06_browser_wisrovi_dev.png",
        "02_browser_annotated.png",
        [
            ((390, 170), (1090, 85), "1", "Rust URL & Scheme Guard", "Blocks file:// & javascript:", (249, 115, 22)),
            ((340, 210), (30, 250), "2", "Instant Bookmarks", "1-click portal navigation", (56, 189, 248)),
            ((480, 420), (30, 520), "3", "HTML Parser in Rust", "Renders https://wisrovi.dev", (16, 185, 129)),
            ((860, 420), (1090, 420), "4", "Extracted Hyperlinks", "40 clickable resolved links", (168, 85, 247)),
        ],
    )
    annotate(
        "07_pkg_store_wpokemon.png",
        "03_pkg_store_annotated.png",
        [
            ((420, 260), (40, 180), "1", "wpokemon-kids (On-Demand)", "Available, NOT pre-installed", (249, 115, 22)),
            ((810, 260), (1070, 180), "2", "1-Click Rust Install", "wos-pkg install / remove", (16, 185, 129)),
            ((420, 440), (1070, 440), "3", "Wisrovi Suite Catalog", "23 PyPI libs & MLOps profiles", (56, 189, 248)),
        ],
    )
    annotate(
        "09_terminal_zsh_pro.png",
        "04_terminal_and_hw_annotated.png",
        [
            ((360, 520), (960, 340), "1", "wos-hw Real Drivers", "GTX 1650 Ti + 7x ESP32 + ALSA", (249, 115, 22)),
            ((360, 410), (960, 180), "2", "wos-pkg CLI Search", "Native Rust package search", (16, 185, 129)),
            ((360, 650), (960, 520), "3", "Zsh 5.9 (jonathan) + History", "Up/Down history, clear & cd", (56, 189, 248)),
        ],
    )


if __name__ == "__main__":
    main()
