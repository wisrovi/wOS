---
name: wos-git-marketing-sync
description: Sincronización entre /home/wisrovi/Documents/wOS y /home/wisrovi/Documents/w_libraries/wOS (rsync + git push) y scripts de capturas/videos.
---

# Skill: wOS Git Mirror & Marketing Pipeline

Define la publicación continua del repositorio y la generación de material audiovisual.

## 1. Sincronización Git Obligatoria
```bash
cd /home/wisrovi/Documents/wOS && git add -A && git commit -m "<msg>"
rsync -a --delete --exclude='.git' --exclude='target' --exclude='__pycache__' --exclude='.pytest_cache' --exclude='dist-iso' \
  /home/wisrovi/Documents/wOS/ /home/wisrovi/Documents/w_libraries/wOS/
cd /home/wisrovi/Documents/w_libraries/wOS && git add -A && git commit -m "<msg>" && git push origin main
```

## 2. Capturas y Videos (`scripts/`)
- `scripts/generate_annotated_screenshots.py`
- `scripts/generate_app_videos.py`
- `scripts/generate_marketing_videos.py`
- `scripts/generate_promo_video.py`
