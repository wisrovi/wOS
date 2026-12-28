Web desktops don't need 80 MB of React/Electron or slow Python subprocesses. wos-desktop embeds 10 interactive apps in 141,816 B of vanilla HTML5/JS inside a 1,888.6 KB Rust binary—serving /api/calc 125.1x faster than Python.

Built FROM scratch (no Ubuntu/Debian base), wos-desktop (1,933,936 B / 1,888.6 KB unstripped release; 1,722,872 B stripped in OCI) embeds static/index.html (141,816 B, 10 windows: win-term, win-files, win-browser, win-calc, win-notes, win-hw, win-pkg, win-office, win-apps, win-about) via include_str! and SVG/media assets via include_bytes!. calc.rs runs a recursive-descent scientific parser in 0.381 ms p50, and net.rs enforces literal argv isolation via Command::new('/usr/bin/nmcli').args(...).

Zero external CDN/SPA dependencies (0 React/Vue/Angular hits) plus sub-millisecond HTML (0.724 ms p50), notes I/O (0.385-0.445 ms), and arithmetic (0.381 ms vs 47.661 ms Python subprocess, N=30).

▸ 10 interactive desktop apps in 141,816 B vanilla HTML5/CSS/JS (0 React/CDN)
▸ calc.rs recursive-descent parser: 0.381 ms p50 vs 47.661 ms Python (125.1x speedup)
▸ Literal argv isolation in net.rs rejects metacharacter SSIDs safely (HTTP 400)

Try & verify in 10 seconds:
# 1. Launch wOS Desktop (:8899) with CSRF token & test /api/calc
docker run -d --rm -p 8899:8899 --name wos_ui \
  -e WOS_SESSION_TOKEN=wos-demo wisrovi/wos:v0.1.0-desktop
sleep 1 && curl -s -X POST 127.0.0.1:8899/api/calc \
  -H 'X-WOS-Token: wos-demo' \
  -H 'Content-Type: application/json' \
  -d '{"expr":"(128*4)+255/5"}'
# {"bin":"1000110011","hex":"233","oct":"1063","ok":true,"result":563.0}

# 2. Verify zero-framework binary size & clean up
docker exec wos_ui wc -c /usr/local/bin/wos-desktop
docker rm -f wos_ui
# 1722872 B stripped | calc.rs: 0.381 ms p50 (125.1x vs Python)

Swipe through the attached 7-slide A6 engineering guide (companion_en.pdf) for the architecture diagram, both N=30 benchmark charts, and full Wisrovi Suite references.

❓ When building internal or container admin UIs, do you still default to React/Vite, or is zero-framework HTML + Rust HTTP underrated?

Author: William Steve Rodriguez Villamizar (Wisrovi)
🔗 GitHub repo, Zenodo DOI, Wisrovi Suite portal & ORCID in the first comment and Slide 7 of the attached PDF.

#Rust #ZeroFramework #Performance #WisroviSuite
