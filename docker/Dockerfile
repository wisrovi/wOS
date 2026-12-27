# =============================================================================
# wOS — 100% Built-From-Scratch OS (FROM scratch)
# Zero Ubuntu, Zero Debian, Zero Alpine, Zero Windows.
# Compiled from upstream sources: Linux BusyBox + Zsh (jonathan) + Python 3.15.3 + Rust
# Author: William Steve Rodriguez Villamizar (Wisrovi)
# =============================================================================

# -----------------------------------------------------------------------------
# Stage 1: Cross/Native Toolchain Builder (compiles all OS components from source)
# -----------------------------------------------------------------------------
FROM rust:1.85-bookworm AS wos-builder

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    bzip2 \
    xz-utils \
    curl \
    git \
    ca-certificates \
    pkg-config \
    libssl-dev \
    zlib1g-dev \
    libffi-dev \
    libncursesw5-dev \
    libreadline-dev \
    libsqlite3-dev \
    libbz2-dev \
    liblzma-dev \
    libudev-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src

# 1. Compile BusyBox 1.37.0 statically from upstream source (core UNIX, network & vi)
RUN curl -fsSL https://busybox.net/downloads/busybox-1.37.0.tar.bz2 -o busybox.tar.bz2 \
    && tar -xjf busybox.tar.bz2 \
    && cd busybox-1.37.0 \
    && make defconfig \
    && sed -i 's/# CONFIG_STATIC is not set/CONFIG_STATIC=y/' .config \
    && sed -i 's/CONFIG_TC=y/# CONFIG_TC is not set/' .config \
    && make -j"$(nproc)" \
    && make CONFIG_PREFIX=/rootfs install \
    && cd /src && rm -rf busybox*

# 2. Compile Zsh 5.9 from upstream source
RUN curl -fsSL https://sourceforge.net/projects/zsh/files/zsh/5.9/zsh-5.9.tar.xz/download -o zsh.tar.xz \
    && tar -xJf zsh.tar.xz \
    && cd zsh-5.9 \
    && ./configure --prefix=/usr --enable-multibyte --with-tcsetpgrp \
    && make -j"$(nproc)" \
    && make DESTDIR=/rootfs install \
    && make install \
    && cd /src && rm -rf zsh*

# 2.5 Compile nano 8.3, curl 8.11.1, and git 2.47.1 from upstream sources
RUN curl -fsSL https://www.nano-editor.org/dist/v8/nano-8.3.tar.xz -o nano.tar.xz \
    && tar -xJf nano.tar.xz \
    && cd nano-8.3 \
    && ./configure --prefix=/usr \
    && make -j"$(nproc)" \
    && make DESTDIR=/rootfs install \
    && cd /src && rm -rf nano*

RUN curl -fsSL https://curl.se/download/curl-8.11.1.tar.xz -o curl.tar.xz \
    && tar -xJf curl.tar.xz \
    && cd curl-8.11.1 \
    && ./configure --prefix=/usr --with-openssl --without-libpsl --disable-static \
    && make -j"$(nproc)" \
    && make DESTDIR=/rootfs install \
    && cd /src && rm -rf curl*

RUN curl -fsSL https://www.kernel.org/pub/software/scm/git/git-2.47.1.tar.xz -o git.tar.xz \
    && tar -xJf git.tar.xz \
    && cd git-2.47.1 \
    && make prefix=/usr NO_TCLTK=1 NO_GETTEXT=1 -j"$(nproc)" all \
    && make prefix=/usr NO_TCLTK=1 NO_GETTEXT=1 DESTDIR=/rootfs install \
    && cd /src && rm -rf git*

RUN curl -fsSL https://matt.ucc.asn.au/dropbear/releases/dropbear-2024.86.tar.bz2 -o dropbear.tar.bz2 \
    && tar -xjf dropbear.tar.bz2 \
    && cd dropbear-2024.86 \
    && ./configure --prefix=/usr \
    && make PROGRAMS="dropbear dbclient dropbearkey scp" -j"$(nproc)" \
    && make PROGRAMS="dropbear dbclient dropbearkey scp" DESTDIR=/rootfs install \
    && ln -sf /usr/bin/dbclient /rootfs/usr/bin/ssh \
    && cd /src && rm -rf dropbear*

# 3. Compile Python 3.15.3 from official python.org source
RUN curl -fsSL https://www.python.org/ftp/python/3.15.3/Python-3.15.3.tar.xz -o python.tar.xz \
    && tar -xJf python.tar.xz \
    && cd Python-3.15.3 \
    && ./configure --prefix=/usr/local --enable-shared --with-ensurepip=install \
    && make -j"$(nproc)" \
    && make install \
    && make DESTDIR=/rootfs install \
    && ldconfig \
    && cd /src && rm -rf Python-3.15.3* python.tar.xz

ENV PATH="/usr/local/bin:${PATH}"
ENV LD_LIBRARY_PATH="/usr/local/lib"
ENV PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1

# 4. Compile Rust workspace (wos-init PID 1, wos-cli) & PyO3 wheel (wos-sys)
WORKDIR /build
COPY Cargo.toml ./
COPY crates ./crates
COPY python/wos_runtime/static ./python/wos_runtime/static

RUN cargo test --workspace --exclude wos-sys
RUN cargo build --release --bin wos-init --bin wos-cli --bin wos-desktop --bin wos-browser --bin wos-pkg --bin wos-tui
RUN pip3 install --no-cache-dir maturin
RUN maturin build --release -m crates/wos-sys/Cargo.toml --interpreter python3 --out /dist

# 5. Install wos-sys, wos-runtime & pytest into /rootfs/usr/local
COPY python /opt/wos/python
COPY profiles /opt/wos/profiles
COPY tests /opt/wos/tests
COPY scripts /opt/wos/scripts

RUN pip3 install --ignore-installed --no-cache-dir --root=/rootfs --prefix=/usr/local pip /dist/*.whl /opt/wos/python pytest \
    && ln -sf /usr/local/bin/pip3 /rootfs/usr/local/bin/pip || true

RUN cp /build/target/release/wos-init /rootfs/usr/local/bin/wos-init \
    && cp /build/target/release/wos-cli /rootfs/usr/local/bin/wos \
    && cp /build/target/release/wos-desktop /rootfs/usr/local/bin/wos-desktop \
    && cp /build/target/release/wos-browser /rootfs/usr/local/bin/wos-browser \
    && cp /build/target/release/wos-pkg /rootfs/usr/local/bin/wos-pkg \
    && cp /build/target/release/wos-tui /rootfs/usr/local/bin/wos-tui \
    && mkdir -p /rootfs/opt/wos /rootfs/opt/wos/apps /rootfs/var/lib/wos-pkg /rootfs/run/wos /rootfs/var/log/wos /rootfs/etc/wos /rootfs/tmp /rootfs/root \
    && chmod 1777 /rootfs/tmp \
    && cp -r /opt/wos/python /opt/wos/profiles /opt/wos/tests /opt/wos/scripts /rootfs/opt/wos/ \
    && chmod +x /rootfs/opt/wos/scripts/wos-welcome.sh

# 5.5 Install wAgents Rust TUI/CLI Suite (microsoft/edit, zellij, bat, rg, fd, zoxide, btm, dust, gitui, xh)
RUN set -e; mkdir -p /tmp/rusttools; cd /tmp/rusttools; \
    curl -fsSL https://github.com/microsoft/edit/releases/download/v2.1.0/edit-2.1.0-x86_64-linux-gnu.tar.gz | tar -xz && install -m 755 edit /rootfs/usr/local/bin/edit; \
    curl -fsSL https://github.com/zellij-org/zellij/releases/download/v0.46.2/zellij-no-web-x86_64-unknown-linux-musl.tar.gz | tar -xz && install -m 755 zellij /rootfs/usr/local/bin/zellij; \
    curl -fsSL https://github.com/sharkdp/bat/releases/download/v0.27.0/bat-v0.27.0-x86_64-unknown-linux-musl.tar.gz | tar -xz && install -m 755 bat-v0.27.0-x86_64-unknown-linux-musl/bat /rootfs/usr/local/bin/bat; \
    curl -fsSL https://github.com/BurntSushi/ripgrep/releases/download/14.1.1/ripgrep-14.1.1-x86_64-unknown-linux-musl.tar.gz | tar -xz && install -m 755 ripgrep-14.1.1-x86_64-unknown-linux-musl/rg /rootfs/usr/local/bin/rg; \
    curl -fsSL https://github.com/sharkdp/fd/releases/download/v10.5.2/fd-v10.5.2-x86_64-unknown-linux-musl.tar.gz | tar -xz && install -m 755 fd-v10.5.2-x86_64-unknown-linux-musl/fd /rootfs/usr/local/bin/fd; \
    curl -fsSL https://github.com/ajeetdsouza/zoxide/releases/download/v0.11.0/zoxide-0.11.0-x86_64-unknown-linux-musl.tar.gz | tar -xz && install -m 755 zoxide /rootfs/usr/local/bin/zoxide; \
    curl -fsSL https://github.com/ClementTsang/bottom/releases/download/0.16.1/bottom_x86_64-unknown-linux-musl.tar.gz | tar -xz && install -m 755 btm /rootfs/usr/local/bin/btm; \
    curl -fsSL https://github.com/bootandy/dust/releases/download/v1.2.8/dust-v1.2.8-x86_64-unknown-linux-musl.tar.gz | tar -xz && install -m 755 dust-v1.2.8-x86_64-unknown-linux-musl/dust /rootfs/usr/local/bin/dust; \
    curl -fsSL https://github.com/extrawurst/gitui/releases/download/v0.28.1/gitui-linux-x86_64.tar.gz | tar -xz && install -m 755 gitui /rootfs/usr/local/bin/gitui; \
    curl -fsSL https://github.com/ducaale/xh/releases/download/v0.26.3/xh-v0.26.3-x86_64-unknown-linux-musl.tar.gz | tar -xz && install -m 755 xh-v0.26.3-x86_64-unknown-linux-musl/xh /rootfs/usr/local/bin/xh; \
    curl -fsSL https://github.com/eza-community/eza/releases/download/v0.23.5/eza_x86_64-unknown-linux-musl.tar.gz | tar -xz && install -m 755 eza /rootfs/usr/local/bin/eza; \
    curl -fsSL https://dystroy.org/broot/download/x86_64-unknown-linux-musl/broot -o broot && install -m 755 broot /rootfs/usr/local/bin/broot; \
    curl -fsSL https://github.com/muesli/duf/releases/download/v0.9.1/duf_0.9.1_linux_x86_64.tar.gz | tar -xz && install -m 755 duf /rootfs/usr/local/bin/duf; \
    curl -fsSL https://github.com/junegunn/fzf/releases/download/v0.77.0/fzf-0.77.0-linux_amd64.tar.gz | tar -xz && install -m 755 fzf /rootfs/usr/local/bin/fzf; \
    curl -fsSL https://github.com/01mf02/jaq/releases/download/v3.2.0/jaq-x86_64-unknown-linux-musl -o jaq && install -m 755 jaq /rootfs/usr/local/bin/jaq && ln -sf /usr/local/bin/jaq /rootfs/usr/local/bin/jq; \
    curl -fsSL https://github.com/orf/gping/releases/download/gping-v1.21.0/gping-Linux-musl-x86_64.tar.gz | tar -xz && install -m 755 gping /rootfs/usr/local/bin/gping; \
    rm -rf /tmp/rusttools

# 6. Install Oh My Zsh (`jonathan` + autosuggestions + syntax-highlighting + completions) into /rootfs/root
RUN git clone --depth=1 https://github.com/ohmyzsh/ohmyzsh.git /rootfs/root/.oh-my-zsh \
    && git clone --depth=1 https://github.com/zsh-users/zsh-autosuggestions /rootfs/root/.oh-my-zsh/custom/plugins/zsh-autosuggestions \
    && git clone --depth=1 https://github.com/zsh-users/zsh-syntax-highlighting /rootfs/root/.oh-my-zsh/custom/plugins/zsh-syntax-highlighting \
    && git clone --depth=1 https://github.com/zsh-users/zsh-completions /rootfs/root/.oh-my-zsh/custom/plugins/zsh-completions \
    && cp /rootfs/root/.oh-my-zsh/templates/zshrc.zsh-template /rootfs/root/.zshrc \
    && sed -i 's/^ZSH_THEME=.*/ZSH_THEME="jonathan"/' /rootfs/root/.zshrc \
    && sed -i 's/^plugins=(git)/plugins=(git zsh-autosuggestions zsh-syntax-highlighting zsh-completions)/' /rootfs/root/.zshrc \
    && printf '\nexport PATH="/usr/local/bin:/usr/bin:/bin:/sbin:/usr/sbin"\nexport LD_LIBRARY_PATH="/usr/local/lib:/lib:/usr/lib"\nalias ls="eza --icons=auto --group-directories-first"\nalias ll="eza -lah --icons=auto --group-directories-first --git"\nalias la="eza -a --icons=auto --group-directories-first"\nalias tree="eza --tree --icons=auto"\nalias cat="bat --paging=never"\nalias top="btm"\nalias htop="btm"\nalias df="duf"\nalias du="dust"\nalias grep="rg"\nalias jq="jaq"\nalias ping="gping"\nalias nano="edit"\nalias files="broot"\nalias panel="wos-tui"\nalias split="zellij"\nalias help="wos help"\nalias cheat="wos help"\neval "$(fzf --zsh)" 2>/dev/null || true\neval "$(zoxide init zsh)"\n[ -t 1 ] && sh /opt/wos/scripts/wos-welcome.sh\n' >> /rootfs/root/.zshrc

# 7. Populate minimal /etc identity (pure wOS, no Debian/Ubuntu/Alpine) & CA certs
RUN printf 'NAME="wOS"\nVERSION="0.1.0"\nID=wos\nVERSION_ID="0.1.0"\nPRETTY_NAME="wOS 0.1.0 (Built From Scratch)"\nHOME_URL="https://wisrovi.dev"\n' > /rootfs/etc/os-release \
    && printf 'root:x:0:0:Wisrovi Root:/root:/usr/bin/zsh\n' > /rootfs/etc/passwd \
    && printf 'root:*:19000:0:99999:7:::\n' > /rootfs/etc/shadow \
    && chmod 600 /rootfs/etc/shadow \
    && printf 'root:x:0:\n' > /rootfs/etc/group \
    && printf '/usr/bin/zsh\n/bin/sh\n/bin/ash\n' > /rootfs/etc/shells \
    && printf 'hosts: files dns\n' > /rootfs/etc/nsswitch.conf \
    && printf '127.0.0.1 localhost wos-node\n' > /rootfs/etc/hosts \
    && printf 'export PATH="/usr/local/bin:/usr/bin:/bin:/sbin:/usr/sbin"\nexport LD_LIBRARY_PATH="/usr/local/lib:/lib:/lib/x86_64-linux-gnu:/usr/lib:/usr/lib/x86_64-linux-gnu"\nexport WOS_PROFILES_DIR="/opt/wos/profiles"\nexport WOS_STATE_DIR="/run/wos"\nexport WOS_VERSION="0.1.0"\n' > /rootfs/etc/zshenv \
    && cp /rootfs/etc/zshenv /rootfs/etc/profile \
    && mkdir -p /rootfs/etc/ssl/certs /rootfs/etc/dropbear /rootfs/root/.ssh /rootfs/lib/terminfo /rootfs/usr/share/terminfo \
    && chmod 700 /rootfs/root/.ssh \
    && cp -r /lib/terminfo/* /rootfs/lib/terminfo/ 2>/dev/null || true \
    && cp -r /usr/share/terminfo/* /rootfs/usr/share/terminfo/ 2>/dev/null || true \
    && cp -n /usr/bin/iconv /rootfs/usr/bin/iconv 2>/dev/null || true \
    && cp /etc/ssl/certs/ca-certificates.crt /rootfs/etc/ssl/certs/ca-certificates.crt

# 8. Resolve and copy exact ELF shared library dependencies into /rootfs
RUN set -e; \
    copy_deps() { \
      ldd "$1" 2>/dev/null | awk '/=> \//{print $3} /^[[:space:]]*\//{print $1}' | while read -r lib; do \
        [ -f "$lib" ] || continue; \
        dest="/rootfs$(dirname "$lib")"; \
        mkdir -p "$dest"; \
        cp -nL "$lib" "$dest/" || true; \
      done; \
    }; \
    copy_deps /rootfs/usr/local/bin/wos-init; \
    copy_deps /rootfs/usr/local/bin/wos; \
    copy_deps /rootfs/usr/local/bin/wos-desktop; \
    copy_deps /rootfs/usr/local/bin/wos-browser; \
    copy_deps /rootfs/usr/local/bin/wos-pkg; \
    copy_deps /rootfs/usr/local/bin/wos-tui; \
    copy_deps /rootfs/usr/local/bin/edit; \
    copy_deps /rootfs/usr/local/bin/gitui; \
    copy_deps /rootfs/usr/bin/zsh; \
    copy_deps /rootfs/usr/bin/nano; \
    copy_deps /rootfs/usr/bin/curl; \
    copy_deps /rootfs/usr/bin/git; \
    copy_deps /rootfs/usr/sbin/dropbear; \
    copy_deps /rootfs/usr/bin/dbclient; \
    copy_deps /rootfs/usr/bin/iconv; \
    copy_deps /rootfs/usr/local/bin/python3.15; \
    for extra in /lib/x86_64-linux-gnu/libpthread.so.0 /lib/x86_64-linux-gnu/libdl.so.2 /lib/x86_64-linux-gnu/librt.so.1 /lib/x86_64-linux-gnu/libnss_files.so.2 /lib/x86_64-linux-gnu/libnss_dns.so.2 /lib/x86_64-linux-gnu/libresolv.so.2; do \
      [ -f "$extra" ] && mkdir -p /rootfs/lib/x86_64-linux-gnu && cp -nL "$extra" /rootfs/lib/x86_64-linux-gnu/ || true; \
    done; \
    for so in /rootfs/usr/local/lib/python3.15/lib-dynload/*.so /rootfs/usr/local/lib/python3.15/site-packages/wos_sys/*.so; do \
      [ -f "$so" ] && copy_deps "$so"; \
    done; \
    # Prune heavy CPython test suite, static archives, docs, and strip debug symbols
    rm -rf /rootfs/usr/local/lib/python3.15/test \
           /rootfs/usr/local/lib/python3.15/idlelib \
           /rootfs/usr/local/lib/python3.15/tkinter \
           /rootfs/usr/local/lib/python3.15/turtledemo \
           /rootfs/usr/local/lib/python3.15/pydoc_data \
           /rootfs/usr/local/lib/python3.15/config-3.15-*/libpython*.a \
           /rootfs/usr/share/man /rootfs/usr/share/doc /rootfs/usr/include; \
    find /rootfs/usr/local/lib/python3.15 -type d -name "__pycache__" -exec rm -rf {} +; \
    find /rootfs/usr/bin /rootfs/usr/sbin /rootfs/usr/local/bin /rootfs/usr/libexec -type f -exec strip --strip-unneeded {} + 2>/dev/null || true

# -----------------------------------------------------------------------------
# Stage 2: Pure FROM scratch wOS Operating System Image
# -----------------------------------------------------------------------------
FROM scratch AS wos-runtime

LABEL org.opencontainers.image.title="wOS" \
      org.opencontainers.image.description="100% Built-From-Scratch OS (Rust + Python 3.15.3 + Zsh jonathan + Glassmorphic Desktop)" \
      org.opencontainers.image.authors="William Steve Rodriguez Villamizar <wisrovi.rodriguez@gmail.com>" \
      org.opencontainers.image.version="0.1.0"

COPY --from=wos-builder /rootfs /

ENV WOS_VERSION="0.1.0" \
    WOS_PROFILES_DIR="/opt/wos/profiles" \
    WOS_STATE_DIR="/run/wos" \
    PATH="/usr/local/bin:/usr/bin:/bin:/sbin:/usr/sbin" \
    LD_LIBRARY_PATH="/usr/local/lib:/lib:/lib/x86_64-linux-gnu:/usr/lib:/usr/lib/x86_64-linux-gnu" \
    HOME="/root" \
    SHELL="/usr/bin/zsh" \
    TERM="xterm-256color" \
    LANG="C.UTF-8" \
    LC_ALL="C.UTF-8" \
    PYTHONUNBUFFERED="1"

WORKDIR /opt/wos
EXPOSE 8080

# Rust wos-init acts as PID 1 supervisor inside the From-Scratch OS
ENTRYPOINT ["/usr/local/bin/wos-init"]
CMD ["serve"]
