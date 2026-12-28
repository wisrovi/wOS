Un escritorio web no necesita 80 MB de React/Electron ni subprocesos Python lentos. wos-desktop embebe 10 apps en 141.816 B de HTML5/JS puro dentro de un binario Rust de 1.888,6 KB y responde 125,1x más rápido que Python.

Construido FROM scratch (sin base Ubuntu ni Debian), wos-desktop (1.933.936 B / 1.888,6 KB release; 1.722.872 B stripped en OCI) embebe static/index.html (141.816 B, 10 ventanas) vía include_str! y los iconos SVG/media vía include_bytes!. calc.rs ejecuta un parser científico por descenso recursivo en 0,381 ms p50, y net.rs impone aislamiento literal argv con Command::new('/usr/bin/nmcli').args(...).

Cero dependencias CDN/SPA externas (0 hits de React/Vue/Angular) con entrega submilisegundo de HTML (0,724 ms p50), notas (0,385-0,445 ms) y aritmética (0,381 ms frente a 47,661 ms en subproceso Python, N=30).

▸ 10 apps de escritorio en 141.816 B de HTML5/CSS/JS puro (0 React/CDN)
▸ Parser calc.rs por descenso recursivo: 0,381 ms p50 vs 47,661 ms Python (125,1x)
▸ Aislamiento literal argv en net.rs rechaza SSIDs maliciosos de forma segura (HTTP 400)

Pruébalo y verifícalo en 10 segundos:
# 1. Inicia wOS Desktop (:8899) con token CSRF y prueba /api/calc
docker run -d --rm -p 8899:8899 --name wos_ui \
  -e WOS_SESSION_TOKEN=wos-demo wisrovi/wos:v0.1.0-desktop
sleep 1 && curl -s -X POST 127.0.0.1:8899/api/calc \
  -H 'X-WOS-Token: wos-demo' \
  -H 'Content-Type: application/json' \
  -d '{"expr":"(128*4)+255/5"}'
# {"bin":"1000110011","hex":"233","oct":"1063","ok":true,"result":563.0}

# 2. Verifica el binario sin frameworks y limpia el contenedor
docker exec wos_ui wc -c /usr/local/bin/wos-desktop
docker rm -f wos_ui
# 1722872 B stripped | calc.rs: 0,381 ms p50 (125,1x frente a Python)

Desliza la guía técnica A6 de 7 diapositivas adjunta (companion_es.pdf) para ver el diagrama de arquitectura, ambos gráficos N=30 y las referencias de Suite Wisrovi.

❓ Al construir consolas administrativas o escritorios embebidos, ¿seguís usando React/Vite por defecto o creéis que HTML puro + HTTP en Rust está infravalorado?

Autor: William Steve Rodriguez Villamizar (Wisrovi)
🔗 Repositorio GitHub, DOI Zenodo, portal Suite Wisrovi y ORCID en el primer comentario y en la Diapositiva 7 del PDF adjunto.

#Rust #SinFrameworks #Rendimiento #SuiteWisrovi
