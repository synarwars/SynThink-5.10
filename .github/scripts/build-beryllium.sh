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
export PATH="$TOOLCHAIN_BIN:$PATH"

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
  CROSS_COMPILE=aarch64-linux-gnu-
  CROSS_COMPILE_COMPAT=arm-linux-gnueabi-
)

make "${MAKE_ARGS[@]}" beryllium_defconfig
grep -q '^CONFIG_ARCH_QCOM=y$' "$OUT_DIR/.config"
grep -q '^CONFIG_ANDROID=y$' "$OUT_DIR/.config"
grep -q '^CONFIG_DRM_MSM=y

make -j"$JOBS" "${MAKE_ARGS[@]}" Image.gz dtbs

IMAGE="$OUT_DIR/arch/arm64/boot/Image.gz"
DTB="$OUT_DIR/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dtb"
test -s "$IMAGE"
test -s "$DTB"
mkdir -p "$OUT_DIR/dist"
cp "$IMAGE" "$DTB" "$OUT_DIR/dist/"
cp "$OUT_DIR/.config" "$OUT_DIR/dist/kernel.config"
sha256sum "$OUT_DIR/dist/"* > "$OUT_DIR/dist/SHA256SUMS"
echo "Build outputs verified: $OUT_DIR/dist"
 "$OUT_DIR/.config"
grep -q '^CONFIG_SDM_GPUCC_845=y

make -j"$JOBS" "${MAKE_ARGS[@]}" Image.gz dtbs

IMAGE="$OUT_DIR/arch/arm64/boot/Image.gz"
DTB="$OUT_DIR/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dtb"
test -s "$IMAGE"
test -s "$DTB"
mkdir -p "$OUT_DIR/dist"
cp "$IMAGE" "$DTB" "$OUT_DIR/dist/"
cp "$OUT_DIR/.config" "$OUT_DIR/dist/kernel.config"
sha256sum "$OUT_DIR/dist/"* > "$OUT_DIR/dist/SHA256SUMS"
echo "Build outputs verified: $OUT_DIR/dist"
 "$OUT_DIR/.config"

make -j"$JOBS" "${MAKE_ARGS[@]}" Image.gz dtbs

IMAGE="$OUT_DIR/arch/arm64/boot/Image.gz"
DTB="$OUT_DIR/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dtb"
test -s "$IMAGE"
test -s "$DTB"
mkdir -p "$OUT_DIR/dist"
cp "$IMAGE" "$DTB" "$OUT_DIR/dist/"
cp "$OUT_DIR/.config" "$OUT_DIR/dist/kernel.config"
sha256sum "$OUT_DIR/dist/"* > "$OUT_DIR/dist/SHA256SUMS"
echo "Build outputs verified: $OUT_DIR/dist"
