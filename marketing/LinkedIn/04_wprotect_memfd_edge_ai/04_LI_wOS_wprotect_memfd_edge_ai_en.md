Decrypting .onnx or .pt weights into /tmp leaves plaintext models exposed on disk. Loading via Ed25519 + AES-256-GCM + memfd_create keeps 0 bytes on disk—and beats /tmp p99 tail latency at 32 MB.

Built FROM scratch (no Ubuntu/Debian base), wOS Python 3.15.3 includes native os.memfd_create(2) alongside kernel process hardening (RLIMIT_CORE=(0,0) and prctl(PR_SET_DUMPABLE, 0)). Encrypted payloads (WENC\x02 AAD) are Ed25519-verified and AES-256-GCM decrypted directly into anonymous RAM file descriptors (/proc/self/fd/<fd>).

Across N=30 runs on 32 MB payloads, encrypted memfd_create completes in 91.847 ms (p95) and 94.638 ms (p99) with std=1.576 ms, outperforming plaintext /tmp disk I/O (103.452 ms p95, 124.509 ms p99, std=18.744 ms) with 11.9x lower jitter.

▸ Zero plaintext bytes written to /tmp or overlayfs during model load
▸ Ed25519 signature + AES-256-GCM AEAD + RLIMIT_CORE=(0,0) + PR_SET_DUMPABLE=0
▸ Native os.memfd_create verified in wisrovi/wos:v0.1.0-python3.15 (Python 3.15.3)

Try & verify in 10 seconds:
# 1. Verify memfd_create + RLIMIT_CORE=(0,0) in wOS Python 3.15.3
docker run --rm --entrypoint python3 \
  wisrovi/wos:v0.1.0-python3.15 -c '
import os, resource
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
fd = os.memfd_create("wenc_model")
os.write(fd, b"WENC\x02_RAM_ONLY")
print("RLIMIT_CORE:", resource.getrlimit(resource.RLIMIT_CORE))
print("fd:", fd); os.close(fd)'
# Output: RLIMIT_CORE: (0, 0) | fd: 3
# 32 MB p99: 94.638 ms (memfd) vs 124.509 ms (/tmp)

Swipe through the attached 7-slide A6 engineering guide (companion_en.pdf) for the architecture diagram, both N=30 benchmark charts, and full Wisrovi Suite references.

❓ How are you preventing /tmp and core-dump weight extraction on edge AI devices today?

Author: William Steve Rodriguez Villamizar (Wisrovi)
🔗 GitHub repo, Zenodo DOI, Wisrovi Suite portal & ORCID in the first comment and Slide 7 of the attached PDF.

#EdgeAI #CyberSecurity #Linux #memfd #WisroviSuite
