---
name: wos-git-marketing-sync
description: Sincronización entre /home/wisrovi/Documents/wOS y /home/wisrovi/Documents/w_libraries/wOS, pipeline de 15 vídeos (produce_15_videos.py) y despliegue de wos.wisrovi.dev y wisrovi.dev.
---

# Skill: wOS Git Mirror & Marketing Pipeline

Define la publicación continua del repositorio, la generación audiovisual y la sincronización de portales web.

## 1. Sincronización Git Obligatoria
```bash
cd /home/wisrovi/Documents/wOS && git add -A && git commit -m "<msg>"
rsync -a --delete --exclude='.git' --exclude='target' --exclude='__pycache__' --exclude='.pytest_cache' --exclude='dist-iso' \
  /home/wisrovi/Documents/wOS/ /home/wisrovi/Documents/w_libraries/wOS/
cd /home/wisrovi/Documents/w_libraries/wOS && git add -A && git commit -m "<msg>" && git push origin main
```

## 2. Capturas y Pipeline de 15 Vídeos (`scripts/`)
- `scripts/produce_15_videos.py`: genera los **15 vídeos narrados** (>= 5 min, en `media/marketing/`) usando `edge_tts` (`es-ES-AlvaroNeural` y `es-ES-ElviraNeural`) y especificaciones en `video_specs_lite.json`, `video_specs_server.json` y `video_specs_desktop.json`:
  - `#01–#05`: **wOS Lite** (captura terminal ANSI en vivo vía `pexpect` + `pyte` sobre SSH `:2224`).
  - `#06–#10`: **wOS Python 3.15** (captura terminal ANSI vía `pexpect` + `pyte` sobre SSH `:2223`).
  - `#11–#15`: **wOS Desktop** (interacción en vivo con Chrome vía `Playwright` sobre `:8899`).
- Scripts complementarios: `scripts/generate_annotated_screenshots.py`, `scripts/generate_app_videos.py`, `scripts/generate_marketing_videos.py`, `scripts/generate_promo_video.py`.

## 3. Portales Web (`wos.wisrovi.dev` y `wisrovi.dev`)
- **Portal oficial de wOS (`https://wos.wisrovi.dev`):** servido desde `docs/` mediante `.github/workflows/docs.yml` con `docs/CNAME` (`wos.wisrovi.dev`), `docs/index.html` (incluye `#videos` con reproductor modal HTML5 inline) y las 15 miniaturas en `docs/assets/thumbs/01.jpg`..`15.jpg`.
- **Web principal (`https://wisrovi.dev`):** mantenida en `/home/william.rodriguez/Documents/w_libraries/w_libraries/w-cli/index.html` (rama `gh-pages`), con sección flagship `#wos`, planeta en *Main Enterprise Projects (3)* y tarjeta en el catálogo apuntando a `https://wos.wisrovi.dev/#videos`.
