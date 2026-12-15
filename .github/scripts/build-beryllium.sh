#!/usr/bin/env bash
set -Eeuo pipefail

KERNEL_DIR="${KERNEL_DIR:-$PWD/kernel}"
OUT_DIR="${OUT_DIR:-$KERNEL_DIR/out}"
TOOLCHAIN_DIR="${TOOLCHAIN_DIR:-$HOME/toolchains/neutron-clang}"
TOOLCHAIN_BIN="${TOOLCHAIN_BIN:-$TOOLCHAIN_DIR/bin}"
JOBS="${JOBS:-$(nproc)}"

test -s "$KERNEL_DIR/Makefile"
test -x "$TOOLCHAIN_BIN/clang"
test -x "$TOOLCHAIN_BIN/ld.lld"
command -v gcc >/dev/null
command -v g++ >/dev/null
command -v ld >/dev/null
export PATH="$TOOLCHAIN_BIN:$PATH"

# Linux Kbuild's LLVM=1 also switches HOSTCC/HOSTCXX/HOSTLD to LLVM.
# Keep the Android target compiler on Neutron Clang, but use the runner's
# native GCC/binutils for host utilities such as scripts/basic/fixdep.
HOST_TMP="$(mktemp -d)"
trap 'rm -rf "$HOST_TMP"' EXIT
printf 'int main(void) { return 0; }\n' > "$HOST_TMP/host-test.c"
gcc -Wall -Werror "$HOST_TMP/host-test.c" -o "$HOST_TMP/host-test"
"$HOST_TMP/host-test"
echo "Host compiler sanity check passed: $(gcc -dumpfullversion)"

cd "$KERNEL_DIR"
test "$(sed -n 's/^VERSION = //p' Makefile)" = "5"
test "$(sed -n 's/^PATCHLEVEL = //p' Makefile)" = "10"
test -s arch/arm64/configs/beryllium_defconfig
test -s arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts

MAKE_ARGS=(
  O="$OUT_DIR"
  ARCH=arm64
  CC=clang
  LD=ld.lld
  LLVM=1
  LLVM_IAS=1
  HOSTCC=gcc
  HOSTCXX=g++
  HOSTLD=ld
  HOSTAR=ar
  CROSS_COMPILE=aarch64-linux-gnu-
  CROSS_COMPILE_COMPAT=arm-linux-gnueabi-
)

make "${MAKE_ARGS[@]}" beryllium_defconfig

# Core Android + Qualcomm + system-storage requirements for the first bring-up.
for symbol in \
  ARCH_QCOM ANDROID DRM_MSM SDM_GPUCC_845 \
  EXT4_FS EXT4_FS_SECURITY BLK_DEV_DM DM_VERITY DM_CRYPT OVERLAY_FS; do
  if ! grep -qx "CONFIG_${symbol}=y" "$OUT_DIR/.config"; then
    echo "ERROR: required kernel option is not enabled: CONFIG_${symbol}=y" >&2
    exit 1
  fi
done

# Build the kernel core, loadable modules and device trees first.
# Image.gz is intentionally deferred until the kernel structure is validated.
make -j"$JOBS" "${MAKE_ARGS[@]}" V=1 vmlinux modules dtbs

VMLINUX="$OUT_DIR/vmlinux"
DTB="$OUT_DIR/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dtb"
test -s "$VMLINUX"
test -s "$DTB"
mkdir -p "$OUT_DIR/dist"
cp "$OUT_DIR/.config" "$OUT_DIR/dist/kernel.config"
cp "$DTB" "$OUT_DIR/dist/"
find "$OUT_DIR" -type f -name '*.ko' -print | sort > "$OUT_DIR/dist/modules.list"
sha256sum "$OUT_DIR/dist/kernel.config" "$OUT_DIR/dist/sdm845-xiaomi-beryllium.dtb" > "$OUT_DIR/dist/SHA256SUMS"
echo "Kernel core, modules and beryllium DTB verified. Image.gz remains deferred."
