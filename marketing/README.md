# wOS Multi-Platform Marketing Campaign

Automated bilingual (`EN` / `ES`) campaign generator and assets for **wOS**, aligned with `.agents/skills/wos-marketing-master/SKILL.md`, `wos-marketing-linkedin`, `wos-marketing-medium-devto`, `wos-marketing-community-social`, `wos-youtube-shorts-studio`, and `wos-conversion-funnel-and-lead-capture`.

## Key Technologies and Libraries
- **Python 3**: Campaign builder (`build_wos_marketing.py`) and CSV state tracker (`media/marketing_master_tracking.csv`).
- **Google Chrome Headless**: Renders 7-slide A6 (`105mm x 148mm`) LinkedIn companion PDFs (`companion_en.pdf`, `companion_es.pdf`).
- **Studio v2 (`FFmpeg` + `edge_tts` + `Pillow` + `Matplotlib`)**: Produces `1920x1080` and `1080x1920` Shorts with `WordBoundary` `.srt` captions and `.youtube.json` metadata packs.

## Usage
```bash
python3 marketing/build_wos_marketing.py
```
