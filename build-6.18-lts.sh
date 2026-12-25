#!/usr/bin/env bash
# Download upstream Linux 6.18.68 LTS, apply all 25 zero-fuzz TB-J716F patches (--fuzz=0),
# restore the live-verified configs/j716f-6.18-lts.config (or merge configs/j716f-6.18-lts.fragment when USE_FRAGMENT=1),
# and build Image, Image.gz, qcom/sm8250-lenovo-j716f.dtb, and modules.
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
WORK=${1:-"$HERE/build"}
KVER=${KVER:-6.18.68}
TARBALL="linux-${KVER}.tar.xz"
URL="https://cdn.kernel.org/pub/linux/kernel/v6.x/${TARBALL}"

mkdir -p "$WORK"
cd "$WORK"

if [ ! -f "$TARBALL" ]; then
    echo "== Downloading $URL =="
    curl -fL -o "$TARBALL" "$URL"
fi

if [ ! -d "linux-${KVER}" ]; then
    echo "== Extracting $TARBALL =="
    tar -xJf "$TARBALL"
fi

cd "linux-${KVER}"

if [ ! -f .j716f-618-patched ]; then
    echo "== Applying TB-J716F Linux 6.18.68 LTS 25-patch series (--fuzz=0) =="
    while IFS= read -r p; do
        case "$p" in
            ""|\#*) continue ;;
        esac
        echo "  -> $p"
        patch -p1 --fuzz=0 --forward --batch < "$HERE/patches/$p"
    done < "$HERE/patches/series"
    touch .j716f-618-patched
fi

export ARCH=arm64
if [ "$(uname -m)" != "aarch64" ]; then
    export CROSS_COMPILE=${CROSS_COMPILE:-aarch64-unknown-linux-gnu-}
    if ! command -v "${CROSS_COMPILE}gcc" >/dev/null 2>&1; then
        export CROSS_COMPILE=aarch64-linux-gnu-
    fi
fi

if [ ! -f .config ]; then
    if [ "${USE_FRAGMENT:-0}" = "1" ]; then
        echo "== Generating arm64 defconfig + j716f-6.18-lts.fragment =="
        make defconfig
        ./scripts/kconfig/merge_config.sh -m .config "$HERE/configs/j716f-6.18-lts.fragment"
        make olddefconfig
    else
        echo "== Restoring live-verified configs/j716f-6.18-lts.config =="
        cp "$HERE/configs/j716f-6.18-lts.config" .config
        make olddefconfig
    fi
fi

echo "== Building Image, Image.gz, qcom/sm8250-lenovo-j716f.dtb, and modules =="
make -j"$(nproc)" Image Image.gz qcom/sm8250-lenovo-j716f.dtb modules

echo ""
echo "Build complete:"
echo "  Kernel : $(pwd)/arch/arm64/boot/Image.gz"
echo "  DTB    : $(pwd)/arch/arm64/boot/dts/qcom/sm8250-lenovo-j716f.dtb"
