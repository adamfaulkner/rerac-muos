# Separate cross/lab image: never alters rerac-dev, rerac-play or their Cargo cache.
ARG RUST_IMAGE=docker.io/library/rust:1-bookworm@sha256:5f29c3b4cb8ad8c6f10df979595582dd67dd146ffebc70718e24ff2e5b4a194d
FROM ${RUST_IMAGE}
ARG DEBIAN_SNAPSHOT=20261016T000000Z

# Debian 12's glibc 2.36 is an explicitly compatible-build candidate for target
# glibc 2.38. The device runtime remains separate and is checked by the ABI lane.
RUN sed -i "s|http://deb.debian.org/debian$|https://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT}|; s|http://deb.debian.org/debian-security$|https://snapshot.debian.org/archive/debian-security/${DEBIAN_SNAPSHOT}|" /etc/apt/sources.list.d/debian.sources \
    && printf '\nAcquire::Check-Valid-Until "false";\n' > /etc/apt/apt.conf.d/99snapshot \
    && dpkg --add-architecture arm64 \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
       gcc-aarch64-linux-gnu g++-aarch64-linux-gnu binutils-aarch64-linux-gnu \
       qemu-user qemu-system-arm qemu-utils proot \
       python3 python3-pil e2fsprogs squashfs-tools libarchive-tools \
       curl ca-certificates pkg-config xz-utils file \
    && mkdir -p /opt/handheld/sysroot /opt/handheld/debs \
    && apt-get -y --download-only -o Dir::Cache::archives=/opt/handheld/debs install \
       libc6-dev:arm64 libstdc++-12-dev:arm64 libasound2-dev:arm64 libudev-dev:arm64 \
       libx11-dev:arm64 libxcursor-dev:arm64 libxi-dev:arm64 libxrandr-dev:arm64 \
       libxkbcommon-dev:arm64 libwayland-dev:arm64 libegl1-mesa-dev:arm64 libgles2-mesa-dev:arm64 \
    # Already-installed all-architecture packages are omitted by download-only.
    # Explicitly retain the protocol headers as SDK inputs as well.
    && apt-get -y --download-only --reinstall -o Dir::Cache::archives=/opt/handheld/debs install x11proto-dev=2022.1-1 \
    && for package in /opt/handheld/debs/*.deb; do \
         case "$(dpkg-deb --field "$package" Architecture)" in \
           arm64|all) dpkg-deb --extract "$package" /opt/handheld/sysroot ;; \
         esac; \
       done \
    && dpkg-query -W > /opt/handheld/build-packages.tsv \
    && sha256sum /opt/handheld/debs/*.deb > /opt/handheld/sysroot-packages.sha256 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*
RUN rustup target add aarch64-unknown-linux-gnu \
    && rustup component add clippy rustfmt llvm-tools

# Debian's PRoot 5.1 predates modern filesystem syscall translation. Pin the
# upstream static host tool; it is lab-only and never included in the game.
ARG PROOT_VERSION=v5.5.0
ARG PROOT_SHA256=db185300a9daabbce86aca7632d8c7fdc4249f6f153171954013b70c5f491ec0
RUN curl -fsSL --retry 3 "https://github.com/proot-me/proot/releases/download/${PROOT_VERSION}/proot" -o /usr/local/bin/proot \
    && printf '%s  /usr/local/bin/proot\n' "$PROOT_SHA256" | sha256sum -c - \
    && chmod 755 /usr/local/bin/proot \
    && /usr/local/bin/proot --version

# Device orchestration stays in the lab. Install after sysroot extraction so
# host SSH dependencies cannot change the audited target SDK.
RUN apt-get update \
    && apt-get install -y --no-install-recommends openssh-client sshpass rsync zstd \
    && dpkg-query -W > /opt/handheld/device-tool-packages.tsv \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

COPY linker.sh /usr/local/bin/handheld-linker
COPY cxx.sh /usr/local/bin/handheld-cxx
COPY pkg-config.sh /usr/local/bin/handheld-pkg-config
RUN chmod 755 /usr/local/bin/handheld-linker /usr/local/bin/handheld-cxx /usr/local/bin/handheld-pkg-config \
    && useradd --create-home --uid 1000 dev \
    && mkdir -p /home/dev/.cargo /home/dev/target-handheld /workspace/rerac \
    && chown -R dev:dev /home/dev /workspace
ENV CARGO_HOME=/home/dev/.cargo \
    CARGO_TARGET_DIR=/home/dev/target-handheld \
    CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER=/usr/local/bin/handheld-linker \
    CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_RUSTFLAGS="-C target-cpu=cortex-a53" \
    CC_aarch64_unknown_linux_gnu=/usr/local/bin/handheld-linker \
    CXX_aarch64_unknown_linux_gnu=/usr/local/bin/handheld-cxx \
    AR_aarch64_unknown_linux_gnu=aarch64-linux-gnu-ar \
    CFLAGS_aarch64_unknown_linux_gnu="--sysroot=/opt/handheld/sysroot -mcpu=cortex-a53" \
    CXXFLAGS_aarch64_unknown_linux_gnu="--sysroot=/opt/handheld/sysroot -mcpu=cortex-a53" \
    PKG_CONFIG_aarch64_unknown_linux_gnu=/usr/local/bin/handheld-pkg-config \
    PKG_CONFIG_SYSROOT_DIR_aarch64_unknown_linux_gnu=/opt/handheld/sysroot \
    RC_SETTINGS_FILE=0 RC_SAVE_DIR=0 RC_CACHE=0
USER dev
WORKDIR /workspace/rerac
