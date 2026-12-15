#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
KERNEL_DIR="${KERNEL_DIR:-$ROOT_DIR/kernel}"
OUT_DIR="${OUT_DIR:-$KERNEL_DIR/out}"
TOOLCHAIN_BIN="${TOOLCHAIN_BIN:-}"
JOBS="${JOBS:-2}"
fail() { echo "ERROR: $*" >&2; exit 1; }
[[ -d "$KERNEL_DIR" ]] || fail "Kernel source directory missing: $KERNEL_DIR"
[[ -s "$KERNEL_DIR/Makefile" ]] || fail "Kernel Makefile missing"
[[ -n "$TOOLCHAIN_BIN" && -x "$TOOLCHAIN_BIN/clang" ]] || fail "Neutron Clang missing"
[[ -x "$TOOLCHAIN_BIN/ld.lld" ]] || fail "Neutron LLD missing"
command -v aarch64-linux-gnu-gcc >/dev/null 2>&1 || fail "AArch64 GCC missing"
command -v arm-linux-gnueabi-gcc >/dev/null 2>&1 || fail "ARM32 compat GCC missing"
command -v patch >/dev/null 2>&1 || fail "patch utility missing"
export PATH="$TOOLCHAIN_BIN:$PATH"
cd "$KERNEL_DIR"
[[ "$(sed -n 's/^VERSION = //p' Makefile)" == "5" ]] || fail "Source is not Linux 5.x"
[[ "$(sed -n 's/^PATCHLEVEL = //p' Makefile)" == "10" ]] || fail "Source is not Linux 5.10"
[[ -s arch/arm64/configs/beryllium_defconfig ]] || fail "beryllium_defconfig missing"
[[ -s arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts ]] || fail "POCO F1 DT missing"
mkdir -p "$OUT_DIR"
KVM_PATCH="$ROOT_DIR/patches/0001-KVM-arm64-avoid-short-range-hyp-panic-relocations.patch"
KVM_ENTRY="$KERNEL_DIR/arch/arm64/kvm/hyp/entry.S"
[[ -s "$KVM_PATCH" ]] || fail "KVM patch missing"
if grep -Eq 'cbnz[[:space:]]+x0, 1f' "$KVM_ENTRY" && grep -Eq 'adr_l[[:space:]]+x1, hyp_panic' "$KVM_ENTRY"; then
  echo "KVM hyp relocation patch already applied"
else
  grep -Eq 'cbz[[:space:]]+x0, hyp_panic' "$KVM_ENTRY" || fail "Unexpected KVM entry.S source context"
  grep -Eq 'adr[[:space:]]+x1, hyp_panic' "$KVM_ENTRY" || fail "Expected hyp_panic ADR not found"
  patch --directory="$KERNEL_DIR" -p1 --forward --batch < "$KVM_PATCH"
  grep -Eq 'cbnz[[:space:]]+x0, 1f' "$KVM_ENTRY" || fail "KVM branch patch verification failed"
  grep -Eq 'adr_l[[:space:]]+x1, hyp_panic' "$KVM_ENTRY" || fail "KVM ADR patch verification failed"
fi
MAKE_ARGS=(
  "O=$OUT_DIR" V=1 ARCH=arm64 CC=clang HOSTCC=gcc LD=ld.lld LLVM_IAS=1
  AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy OBJDUMP=llvm-objdump
  READELF=llvm-readelf STRIP=llvm-strip
  CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi-
)
echo "== Verify host GCC can execute generated binaries =="
HOSTCC_BIN="$(command -v gcc)"
HOST_PROBE="$OUT_DIR/.host-compiler-probe"
printf '#include <stdio.h>\nint main(void) { puts("host gcc ok"); return 0; }\n' > "$OUT_DIR/.host-compiler-probe.c"
gcc "$OUT_DIR/.host-compiler-probe.c" -o "$HOST_PROBE"
"$HOST_PROBE"
rm -f "$OUT_DIR/.host-compiler-probe.c" "$HOST_PROBE"
echo "HOSTCC: $HOSTCC_BIN ($(gcc --version | head -n 1))"
echo "Target compiler: $(command -v clang)"
clang --version | head -n 1
make "${MAKE_ARGS[@]}" beryllium_defconfig
grep -q '^CONFIG_ARCH_QCOM=y$' "$OUT_DIR/.config" || fail "CONFIG_ARCH_QCOM is not enabled"
grep -q '^CONFIG_ANDROID=y$' "$OUT_DIR/.config" || fail "CONFIG_ANDROID is not enabled"
grep -q '^CONFIG_EXT4_FS=y$' "$OUT_DIR/.config" || fail "CONFIG_EXT4_FS is not enabled"
make -j"$JOBS" "${MAKE_ARGS[@]}" vmlinux dtbs
IMAGE="$OUT_DIR/arch/arm64/boot/Image.gz"
DTB="$OUT_DIR/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dtb"
[[ -s "$IMAGE" ]] || fail "Image.gz was not produced"
[[ -s "$DTB" ]] || fail "POCO F1 DTB was not produced"
mkdir -p "$OUT_DIR/dist"
cp "$OUT_DIR/vmlinux" "$DTB" "$OUT_DIR/dist/"
cp "$OUT_DIR/.config" "$OUT_DIR/dist/kernel.config"
sha256sum "$OUT_DIR/dist/vmlinux" "$OUT_DIR/dist/sdm845-xiaomi-beryllium.dtb" > "$OUT_DIR/dist/SHA256SUMS"
ls -lh "$OUT_DIR/dist/"
