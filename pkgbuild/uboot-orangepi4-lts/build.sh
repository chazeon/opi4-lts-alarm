#!/usr/bin/env bash
# Build in a new subdirectory. No device or firmware input.
set -euo pipefail
case ${1-} in
    install|mmc) variant=$1 ;;
    *) echo "Usage: bash build.sh {install|mmc}" >&2; exit 2 ;;
esac

recipe=$(cd "$(dirname "$0")" && pwd)
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1798502400 CROSS_COMPILE=aarch64-linux-gnu-
sha256sum -c <<'SUM'
3f856da3cbbc93af51ff95fde18588a348b4a26723b01d9841e999d988481015  u-boot-2026.10.tar.bz2
SUM
(cd "$recipe" && sha256sum -c <<'SUM'
10538e4ccc128ff9e1190384d8870c44e55b324d4e245182c977061916ed4f55  ../orangepi4-lts-dtb/rk3399-orangepi-4-lts.dts
50cf57006120bd97cc5b937a09702713ac508043a0d3601dbce1d25df7f015f8  rk3399-orangepi-4-lts-u-boot.dtsi
a466adbc0792f9d66fc09204161885102a3d15cb9065d5017d11ad8382ecb051  orangepi-4-lts-install-rk3399_defconfig
7a31b7e9552a516eb8e5f5473c08d8ed4ace4da11b6983ca87ad989ec155ceaf  chain.S
46285ab1b28965ef50114191a03e46ab461ea516436b2e334c97ab5a04826692  pack.py
SUM
)

mkdir "$variant"
cd "$variant"
mkdir u
tar -xf ../u-boot-2026.10.tar.bz2 --strip-components=1 -C u
cp "$recipe/../orangepi4-lts-dtb/rk3399-orangepi-4-lts.dts" u/dts/upstream/src/arm64/rockchip/
cp "$recipe/rk3399-orangepi-4-lts-u-boot.dtsi" u/arch/arm/dts/
config=orangepi-4-lts-$variant-rk3399_defconfig
cp "$recipe/orangepi-4-lts-install-rk3399_defconfig" "u/configs/$config"
if [[ $variant == install ]]; then
    sed -i '/^#include <configs\/rk3399_common.h>/i #define BOOT_TARGETS "mmc1 mmc0"' u/include/configs/evb_rk3399.h
else
    u/scripts/config --file "u/configs/$config" --set-str LOCALVERSION -opi4lts-mmc \
        --set-val TEXT_BASE 0x00800000 -e CMD_MMC -d AUTOBOOT -d USE_BOOTCOMMAND \
        -d BOOTSTD_BOOTCOMMAND -u BOOTDELAY -u BOOTCOMMAND -u CMD_MEMORY -u CMD_GO -u CMD_ELF -u CMD_SOURCE
fi

make -C u O="$PWD/obj" "$config"
make -C u O="$PWD/obj" -j"${JOBS:-8}" CONFIG_PYLIBFDT= HOSTCFLAGS=-DOPENSSL_ENGINE_STUBS u-boot.bin u-boot.dtb

if [[ $variant == install ]]; then
    python3 "$recipe/pack.py"
    sha256sum uboot-slot.img
else
    aarch64-linux-gnu-gcc -c -o chain.o "$recipe/chain.S"
    aarch64-linux-gnu-gcc -nostdlib -static -no-pie -Wl,--build-id=none,-Ttext=0x7ff000 -o chain.elf chain.o
    aarch64-linux-gnu-objcopy -O binary -j .text chain.elf chain.Image
    sha256sum -c <<'SUM'
25745f23b10d4a16c7020b1f71b24eb6684fe364b809071f02d59f4c82ec35c0  chain.Image
SUM
fi
