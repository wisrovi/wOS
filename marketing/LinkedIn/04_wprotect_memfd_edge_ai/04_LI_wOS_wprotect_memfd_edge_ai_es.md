Descifrar pesos .onnx o .pt en /tmp deja los modelos expuestos en disco. Cargarlos con Ed25519 + AES-256-GCM + memfd_create deja 0 bytes en disco y bate al disco /tmp en la cola p99 a 32 MB.

Construido FROM scratch (sin base Ubuntu ni Debian), wOS Python 3.15.3 integra os.memfd_create(2) nativo junto con hardening de kernel (RLIMIT_CORE=(0,0) y prctl(PR_SET_DUMPABLE, 0)). Los artefactos cifrados (WENC\x02 AAD) se verifican con Ed25519 y se descifran con AES-256-GCM directo en descriptores anónimos en RAM (/proc/self/fd/<fd>).

En N=30 ejecuciones con 32 MB, memfd_create cifrado tarda 91,847 ms (p95) y 94,638 ms (p99) con std=1,576 ms, superando al disco /tmp (103,452 ms p95, 124,509 ms p99, std=18,744 ms) con 11,9x menos jitter.

▸ Cero bytes en texto plano escritos en /tmp u overlayfs al cargar modelos
▸ Firma Ed25519 + AES-256-GCM AEAD + RLIMIT_CORE=(0,0) + PR_SET_DUMPABLE=0
▸ os.memfd_create nativo verificado en wisrovi/wos:v0.1.0-python3.15 (Python 3.15.3)

Pruébalo y verifícalo en 10 segundos:
# 1. Verifica memfd_create + RLIMIT_CORE=(0,0) en wOS Python 3.15.3
docker run --rm --entrypoint python3 \
  wisrovi/wos:v0.1.0-python3.15 -c '
import os, resource
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
fd = os.memfd_create("wenc_model")
os.write(fd, b"WENC\x02_RAM_ONLY")
print("RLIMIT_CORE:", resource.getrlimit(resource.RLIMIT_CORE))
print("fd:", fd); os.close(fd)'
# Salida: RLIMIT_CORE: (0, 0) | fd: 3
# 32 MB p99: 94,638 ms (memfd) vs 124,509 ms (/tmp)

Desliza la guía técnica A6 de 7 diapositivas adjunta (companion_es.pdf) para ver el diagrama de arquitectura, ambos gráficos N=30 y las referencias de Suite Wisrovi.

❓ ¿Cómo protegéis hoy los pesos de vuestros modelos Edge AI frente a volcados en /tmp o core dumps?

Autor: William Steve Rodriguez Villamizar (Wisrovi)
🔗 Repositorio GitHub, DOI Zenodo, portal Suite Wisrovi y ORCID en el primer comentario y en la Diapositiva 7 del PDF adjunto.

#EdgeAI #Ciberseguridad #Linux #memfd #SuiteWisrovi
