#!/usr/bin/env bash
set -Eeuo pipefail

KERNEL_DIR="${KERNEL_DIR:-$PWD/kernel}"
OUT_DIR="${OUT_DIR:-$KERNEL_DIR/out}"
TOOLCHAIN_DIR="${TOOLCHAIN_DIR:-$HOME/toolchains/neutron-clang}"
TOOLCHAIN_BIN="${TOOLCHAIN_BIN:-$TOOLCHAIN_DIR/bin}"
JOBS="${JOBS:-$(nproc)}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

test -s "$KERNEL_DIR/Makefile"
for tool in clang ld.lld llvm-ar llvm-nm llvm-objcopy llvm-objdump llvm-readelf llvm-strip; do
  test -x "$TOOLCHAIN_BIN/$tool"
done
for tool in gcc g++ ld ar; do
  command -v "$tool" >/dev/null
done
export PATH="$TOOLCHAIN_BIN:$PATH"

# Linux 5.10 sets Clang-only HOSTLDFLAGS when LLVM=1 is set. Select target
# LLVM tools individually and retain native GCC/GNU binutils for host tools.
unset LLVM
HOST_TMP="$(mktemp -d)"
trap 'rm -rf "$HOST_TMP"' EXIT
printf 'int main(void) { return 0; }\n' > "$HOST_TMP/host-test.c"
gcc -Wall -Werror "$HOST_TMP/host-test.c" -o "$HOST_TMP/host-test"
"$HOST_TMP/host-test"
echo "Host compiler sanity check passed: $(gcc -dumpfullversion)"

cd "$KERNEL_DIR"

# Adapt the upstream SMP CSD pointer contract fix to this exact 5.10.3 tree.
python3 "$SCRIPT_DIR/apply-smp-csd-alignment.py" "$KERNEL_DIR"

# Clang 24 diagnoses the intentionally unused const-qualified typeof(x)
# temporary in typecheck(). Initialize it without changing the type check.
TYPECHECK_PATCH="$SCRIPT_DIR/../patches/beryllium/0010-clang-typecheck-const-init.patch"
if grep -Fq 'typeof(x) __dummy2;' include/linux/typecheck.h; then
  test -s "$TYPECHECK_PATCH"
  git apply --check "$TYPECHECK_PATCH"
  git apply "$TYPECHECK_PATCH"
fi
grep -Fq 'typeof(x) __dummy2 = (typeof(x))0;' include/linux/typecheck.h
! grep -Fq 'typeof(x) __dummy2;' include/linux/typecheck.h
echo "Clang typecheck const-initialization fix verified."

# Apply reviewed warning cleanups without changing eager DT property evaluation.
python3 "$SCRIPT_DIR/apply-clang-warning-cleanups.py" "$KERNEL_DIR"

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "Kernel source revision: $(git rev-parse HEAD)"
  echo "Kernel source branch: $(git branch --show-current)"
else
  echo "WARNING: kernel source checkout has no Git metadata; exact revision cannot be recorded."
fi

# Apply the reviewed Beryllium NT36672A OF-match correction before Kconfig/build.
# Keep the legacy nt36525 alias in the driver for compatibility with older DTS.
PATCH_FILE="$SCRIPT_DIR/../patches/beryllium/0001-nt36xxx-add-nt36672a-compatible.patch"
NVT_DRIVER="drivers/input/touchscreen/nt36xxx.c"
NVT_BINDING="Documentation/devicetree/bindings/input/touchscreen/nt36xxx.yaml"
BERYLLIUM_DTS="arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts"
if ! grep -Fq '{ .compatible = "novatek,nt36672a" }' "$NVT_DRIVER"; then
  grep -Fq '{ .compatible = "novatek,nt36525" }' "$NVT_DRIVER"
  test -s "$PATCH_FILE"
  git apply --check "$PATCH_FILE"
  git apply "$PATCH_FILE"
fi

python3 - "$BERYLLIUM_DTS" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text()
replacements = (
    (
        'compatible = "novatek,nt36525"; /* Should be novatek,nt36672A instead #TODO */',
        'compatible = "novatek,nt36672a";',
    ),
    (
        'reset-gpio = <&tlmm 32 0x00 /* GPIO_ACTIVE_HIGH */ >;',
        'reset-gpios = <&tlmm 32 GPIO_ACTIVE_HIGH>;',
    ),
    (
        'vddi0-supply = <&vreg_l14a_1p88>;',
        'vddio-supply = <&vreg_l14a_1p88>;',
    ),
)
for old, new in replacements:
    if old in text:
        if text.count(old) != 1:
            raise SystemExit(f"expected one occurrence of {old!r}, found {text.count(old)}")
        text = text.replace(old, new)
    elif new not in text:
        raise SystemExit(f"neither old nor new DTS property found: {old!r}")

reset_property = 'reset-gpios = <&tlmm 32 GPIO_ACTIVE_HIGH>;'
if reset_property not in text:
    raise SystemExit("Beryllium NVT reset-gpios property missing")
# Do not opt the generic MP v2.1 DTS into touchscreen wake gestures by
# default. The ROM contains multiple alternative panels/controllers and the
# active Beryllium panel has not been identified on the target handset.
# Gesture wake must be enabled only in a verified panel-specific DTS overlay.
if 'wakeup-source;' in text:
    raise SystemExit("generic Beryllium DTS unexpectedly enables touchscreen wake; move opt-in to a verified panel-specific overlay")

# panel@0 is a child of the DSI controller and reg=<0> is its virtual
# channel. Declare the one-cell, zero-size child address format on &dsi0;
# do not inherit the SoC bus's two-cell address/one-cell size format.
dsi_start = '&dsi0 {\n'
dsi_cells = '\t#address-cells = <1>;\n\t#size-cells = <0>;\n'
if text.count(dsi_start) != 1:
    raise SystemExit("expected exactly one Beryllium &dsi0 overlay")
if dsi_cells.strip() not in text:
    text = text.replace(dsi_start, dsi_start + dsi_cells, 1)
if text.count(dsi_cells.strip()) != 1:
    raise SystemExit("DSI child address/size cell declarations are ambiguous")
path.write_text(text)
PY

grep -Fq '{ .compatible = "novatek,nt36672a" }' "$NVT_DRIVER"
grep -Fq 'compatible = "novatek,nt36672a";' "$BERYLLIUM_DTS"
grep -Fq 'reset-gpios = <&tlmm 32 GPIO_ACTIVE_HIGH>;' "$BERYLLIUM_DTS"
grep -Fq 'vddio-supply = <&vreg_l14a_1p88>;' "$BERYLLIUM_DTS"
grep -Fq 'vddpos-supply = <&lab>;' "$BERYLLIUM_DTS"
grep -Fq 'vddneg-supply = <&ibb>;' "$BERYLLIUM_DTS"
grep -Fq 'reg = <0x62>;' "$BERYLLIUM_DTS"
grep -Fq '#define NT36XXX_FW_ADDR 0x01' "$NVT_DRIVER"
grep -Fq '"vddio"' drivers/gpu/drm/panel/panel-tianma-nt36672a.c
if grep -Fq 'wakeup-source;' "$BERYLLIUM_DTS"; then
  echo "ERROR: generic Beryllium DTS must not enable touchscreen gesture wake before panel identification." >&2
  exit 1
fi
echo "Touchscreen gesture wake remains opt-in; no unverified controller is armed by the generic DTS."

! grep -Fq 'reset-gpio = ' "$BERYLLIUM_DTS"
grep -Fq '      - novatek,nt36672a' "$NVT_BINDING"
echo "Beryllium NT36672A driver/DTS compatible contract verified."

# Add generic EDT driver match data for FT5452/FT8719 without changing the
# selected Beryllium panel node until its exact wiring is identified.
FTS_PATCH="$SCRIPT_DIR/../patches/beryllium/0003-edt-ft5452-ft8719-compatible.patch"
FTS_DRIVER="drivers/input/touchscreen/edt-ft5x06.c"
FTS_BINDING="Documentation/devicetree/bindings/input/touchscreen/edt-ft5x06.yaml"
if ! grep -Fq '"focaltech,ft5452"' "$FTS_DRIVER" ||
   ! grep -Fq '"focaltech,ft8719"' "$FTS_DRIVER"; then
  test -s "$FTS_PATCH"
  git apply --check "$FTS_PATCH"
  git apply "$FTS_PATCH"
fi
grep -Fq '{ .compatible = "focaltech,ft5452", .data = &edt_ft5452_data }' "$FTS_DRIVER"
grep -Fq '{ .compatible = "focaltech,ft8719", .data = &edt_ft8719_data }' "$FTS_DRIVER"
grep -Fq '      - focaltech,ft5452' "$FTS_BINDING"
grep -Fq '      - focaltech,ft8719' "$FTS_BINDING"
echo "FT5452/FT8719 driver match and DT binding contracts verified; no panel node selected."

# The EBBG FT8719 touchscreen needs both IOVCC and VCC. Keep IOVCC optional
# so existing EDT panels with only VCC retain their previous behavior.
IOVCC_PATCH="$SCRIPT_DIR/../patches/beryllium/0004-edt-ft5x06-iovcc-regulator.patch"
if ! grep -Fq 'struct regulator *iovcc;' "$FTS_DRIVER"; then
  test -s "$IOVCC_PATCH"
  git apply --check "$IOVCC_PATCH"
  git apply "$IOVCC_PATCH"
fi
grep -Fq 'devm_regulator_get_optional(&client->dev, "iovcc")' "$FTS_DRIVER"
grep -Fq 'regulator_enable(tsdata->iovcc)' "$FTS_DRIVER"
grep -Fq '  iovcc-supply:' "$FTS_BINDING"
echo "EDT optional IOVCC/VCC power sequencing contract verified."

# FT8719 gesture registers are vendor-specific; enable the path only for
# the FT8719 match data and an EBBG DT node explicitly marked wakeup-source.
FTS_GESTURE_PATCH="$SCRIPT_DIR/../patches/beryllium/0006-edt-ft8719-double-tap-wake.patch"
if ! grep -Fq 'FTS_GESTURE_DOUBLE_TAP' "$FTS_DRIVER"; then
  test -s "$FTS_GESTURE_PATCH"
  git apply --check "$FTS_GESTURE_PATCH"
  git apply "$FTS_GESTURE_PATCH"
fi
grep -Fq 'FTS_GESTURE_DOUBLE_TAP' "$FTS_DRIVER"
grep -Fq 'device_may_wakeup(dev) && tsdata->has_gesture' "$FTS_DRIVER"
grep -Fq '.has_gesture = true' "$FTS_DRIVER"
grep -Fq 'wakeup-source: true' "$FTS_BINDING"

# FT5452 uses a separate firmware gesture mask protocol (D1) and a separate
# input device. This is intentionally independent from the FT8719 D1/D2/D5-D8
# vendor protocol above. The DT event child plus wakeup-source opt in.
python3 "$SCRIPT_DIR/apply-ft5452-gestures.py" "$KERNEL_DIR"

# BakaSU v4.2.0-rc3 is pinned as a full Git checkout because its Kbuild
# verifies the parent .git directory and derives its version from Git tags.
KSU_COMMIT="239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb"
KSU_DIR="$KERNEL_DIR/KernelSU"
if [ ! -d "$KSU_DIR/.git" ]; then
  rm -rf "$KSU_DIR"
  git clone --filter=blob:none --no-checkout \
    https://github.com/Baka-SU/BakaSU.git "$KSU_DIR"
  git -C "$KSU_DIR" fetch --depth=1 origin "$KSU_COMMIT"
fi
git -C "$KSU_DIR" checkout --detach "$KSU_COMMIT"
test "$(git -C "$KSU_DIR" rev-parse HEAD)" = "$KSU_COMMIT"
rm -rf "$KERNEL_DIR/drivers/kernelsu"
ln -s ../KernelSU/kernel "$KERNEL_DIR/drivers/kernelsu"

python3 - "$KERNEL_DIR/drivers/Kconfig" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text()
entry = 'source "drivers/kernelsu/Kconfig"'
if entry not in source:
    pos = source.rfind("endmenu")
    if pos < 0:
        raise SystemExit("drivers/Kconfig has no endmenu insertion point")
    source = source[:pos] + entry + "\n\n" + source[pos:]
    path.write_text(source)
PY
if ! grep -Fq 'obj-$(CONFIG_KSU) += kernelsu/' "$KERNEL_DIR/drivers/Makefile"; then
  printf '\nobj-$(CONFIG_KSU) += kernelsu/\n' >> "$KERNEL_DIR/drivers/Makefile"
fi

python3 "$SCRIPT_DIR/apply-bakasu-manual-hooks.py" "$KERNEL_DIR"
grep -Fq 'ksu_handle_execveat' fs/exec.c
grep -Fq 'ksu_handle_post_execveat' fs/exec.c
grep -Fq 'ksu_handle_faccessat' fs/open.c
grep -Fq 'ksu_handle_stat' fs/stat.c
grep -Fq 'ksu_handle_newfstat_ret' fs/stat.c
grep -Fq 'ksu_handle_fstat64_ret' fs/stat.c
grep -Fq 'ksu_handle_sys_reboot' kernel/reboot.c
echo "BakaSU v4.2.0-rc3 source and manual hook contracts staged."

# The Beryllium NT36672A firmware supports host command 0x13 and double-tap
# gesture ID 15. Only enable wake mode when the DT node opts in.
NVT_GESTURE_PATCH="$SCRIPT_DIR/../patches/beryllium/0005-nt36xxx-double-tap-wake.patch"
if ! grep -Fq 'NT36XXX_GESTURE_DOUBLE_TAP' "$NVT_DRIVER"; then
  test -s "$NVT_GESTURE_PATCH"
  git apply --check "$NVT_GESTURE_PATCH"
  git apply "$NVT_GESTURE_PATCH"
fi
grep -Fq 'NT36XXX_CMD_ENTER_WKUP_GESTURE' "$NVT_DRIVER"
grep -Fq 'device_may_wakeup(dev)' "$NVT_DRIVER"
grep -Fq 'input_report_key(ts->input, KEY_WAKEUP, 1)' "$NVT_DRIVER"
grep -Fq 'wakeup-source: true' "$NVT_BINDING"

# Match the XBL reservation only in the Beryllium board DTS. The generic
# SDM845 xbl_mem node remains unchanged for other devices.
XBL_PATCH="$SCRIPT_DIR/../../patches/beryllium/0002-match-xbl-reservation-to-vendor-dtb.patch"
if grep -Fq '/delete-node/ &xbl_mem;' "$BERYLLIUM_DTS" &&
   grep -Fq 'xbl-mem@85d00000 {' "$BERYLLIUM_DTS" &&
   grep -Fq 'reg = <0 0x85d00000 0 0x200000>;' "$BERYLLIUM_DTS"; then
  echo "Beryllium device-specific XBL reservation already matches vendor DTB."
else
  grep -Fq '/delete-node/ &rmtfs_mem;' "$BERYLLIUM_DTS"
  grep -Fq 'tz_mem: memory@86200000 {' "$BERYLLIUM_DTS"
  test -s "$XBL_PATCH"
  git apply --check "$XBL_PATCH"
  git apply "$XBL_PATCH"
fi
grep -Fq '/delete-node/ &xbl_mem;' "$BERYLLIUM_DTS"
grep -Fq 'xbl-mem@85d00000 {' "$BERYLLIUM_DTS"
grep -Fq 'reg = <0 0x85d00000 0 0x200000>;' "$BERYLLIUM_DTS"
echo "Beryllium device-specific XBL reservation contract verified."

# Restore and audit the full ArrowOS 4.9.337 Beryllium reserved-memory contract.
python3 "$SCRIPT_DIR/apply-beryllium-rom-memory-map.py" "$KERNEL_DIR"
python3 "$SCRIPT_DIR/audit-beryllium-rom-memory-map.py" "$KERNEL_DIR" --output "$OUT_DIR/dist/beryllium-rom-memory-audit.md"
# Explicitly initialize the KVM CLIDR descriptor to clear the compiler warning
# without changing the value supplied by the invariant-register read helper.
KVM_CLIDR_PATCH="$SCRIPT_DIR/../patches/beryllium/0007-kvm-clidr-explicit-init.patch"
if ! grep -Fq 'struct sys_reg_desc clidr = {};' arch/arm64/kvm/sys_regs.c; then
  test -s "$KVM_CLIDR_PATCH"
  git apply --check "$KVM_CLIDR_PATCH"
  git apply "$KVM_CLIDR_PATCH"
fi
grep -Fq 'struct sys_reg_desc clidr = {};' arch/arm64/kvm/sys_regs.c
echo "KVM CLIDR descriptor initialization patch verified."

# Enforce the NVT, FT8719 and FT5452 wake protocol separation before Kconfig/build.
python3 "$SCRIPT_DIR/audit-touch-wake.py" "$KERNEL_DIR" --output "$OUT_DIR/dist/touch-wake-audit.md"

# Add the PMI8998 WLED backlight node using the 5.10 qcom,pmi8998-wled binding.
python3 "$SCRIPT_DIR/apply-beryllium-wled.py" "$KERNEL_DIR"
# Stage the EBBG FT8719 DSI panel driver as a separate build capability.
# Its EBBG DTS profile remains a separate bring-up gate; generic Tianma stays selected.
python3 "$SCRIPT_DIR/apply-ebbg-ft8719-panel.py" "$KERNEL_DIR"
# Catch DT overlay property-order regressions before dtc runs.
python3 "$SCRIPT_DIR/verify-kgsl-overlay-order.py" "$SCRIPT_DIR/../overlays/beryllium-kgsl-overlay.dtsi"
# Generate exact board identity variants from the reviewed MP v2.1 DTS.
python3 "$SCRIPT_DIR/generate-beryllium-dtbs.py" "$KERNEL_DIR"
python3 "$SCRIPT_DIR/audit-beryllium-dtb-profiles.py" "$KERNEL_DIR/arch/arm64/boot/dts/qcom" --output "$OUT_DIR/dist/beryllium-dtb-profile-audit.md"

test "$(sed -n 's/^VERSION = //p' Makefile)" = "5"
test "$(sed -n 's/^PATCHLEVEL = //p' Makefile)" = "10"
test -s arch/arm64/configs/beryllium_defconfig
test -s arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts

# The shared SDM845 DTSI wires CPU domains to cpufreq_hw and defines
# TSENS sensors/thermal-zones. THERMAL=y alone does not provide sensor readings.
SDM845_DTSI="arch/arm64/boot/dts/qcom/sdm845.dtsi"
grep -Fq 'cpufreq_hw: cpufreq@17d43000 {' "$SDM845_DTSI"
grep -Fq 'compatible = "qcom,sdm845-tsens", "qcom,tsens-v2";' "$SDM845_DTSI"
grep -Fq 'thermal-zones {' "$SDM845_DTSI"

# Neutron prints "Neutron LLD 24.0.0", while this older 5.10 branch's
# lld-version.sh assumes the version is the second whitespace-separated word.
# Normalize only the version parser; actual linker invocations still use LLD.
python3 - scripts/lld-version.sh <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text()
old = "VERSION=$(echo $linker_string | cut -d ' ' -f 2)"
new = 'VERSION=$(echo "$linker_string" | sed -nE "s/.*LLD ([0-9]+\\.[0-9]+\\.[0-9]+).*/\\1/p")\n[ -n "$VERSION" ] || VERSION=$(echo "$linker_string" | cut -d " " -f 2)'
if old not in source:
    raise SystemExit("ERROR: unexpected scripts/lld-version.sh format; refusing silent patch")
path.write_text(source.replace(old, new))
PY

MAKE_ARGS=(
  O="$OUT_DIR"
  ARCH=arm64
  CC=clang
  LD=ld.lld
  AR=llvm-ar
  NM=llvm-nm
  OBJCOPY=llvm-objcopy
  OBJDUMP=llvm-objdump
  READELF=llvm-readelf
  STRIP=llvm-strip
  LLVM_IAS=1
  HOSTCC=gcc
  HOSTCXX=g++
  HOSTLD=ld
  HOSTAR=ar
  CROSS_COMPILE=aarch64-linux-gnu-
  CROSS_COMPILE_COMPAT=arm-linux-gnueabi-
  V=1
)

# Clear only stale, untracked Kbuild-generated source-tree state before the first O= defconfig.\nbash "$SCRIPT_DIR/clean-kernel-generated-state.sh" "$KERNEL_DIR"\n\nmake "${MAKE_ARGS[@]}" beryllium_defconfig
bash scripts/config --file "$OUT_DIR/.config" --set-str LOCALVERSION "-SynThinkV1"

# Stage the complete Qualcomm SSR/PIL dependency group from the pinned 5.10.246 reference.
SSR_PIL_DONOR_DIR="${SSR_PIL_DONOR_DIR:-$KERNEL_DIR/../ssr-pil-donor}"
test -d "$SSR_PIL_DONOR_DIR/.git" || { echo "ERROR: pinned SSR/PIL donor checkout is missing." >&2; exit 1; }
bash "$SCRIPT_DIR/stage-ssr-pil-framework.sh" "$KERNEL_DIR" "$SSR_PIL_DONOR_DIR"
if [[ "${KGSL_PRESERVE_DONOR:-0}" == "1" ]]; then
  echo "RebaseEXP preservation mode: no edits, patches, or source rewrites are permitted under drivers/gpu/msm."
  if [[ -n "${REBASEEXP_ARCHIVE:-}" ]]; then
    python3 "$SCRIPT_DIR/compare-rebaseexp-kgsl.py" "$REBASEEXP_ARCHIVE" "$KERNEL_DIR"
  fi
else
  # The original/main KGSL lane may receive Linux 5.10 compatibility work.
  # RebaseEXP is built in a separate pristine tree with KGSL_PRESERVE_DONOR=1.
  bash "$SCRIPT_DIR/stage-kgsl-compat-headers.sh" "$KERNEL_DIR" "$SSR_PIL_DONOR_DIR" "$SCRIPT_DIR/../.."
  python3 "$SCRIPT_DIR/port-rebaseexp-kgsl-linux510.py" "$KERNEL_DIR"
fi
# Build the framework as modules first; do not expose an untested SSR/PIL runtime in the base boot image.
bash scripts/config --file "$OUT_DIR/.config" --module MSM_SUBSYSTEM_RESTART
bash scripts/config --file "$OUT_DIR/.config" --module MSM_PIL_SSR_GENERIC
grep -qx "CONFIG_DRM_PANEL_EBBG_FT8719=y" "$OUT_DIR/.config" || {
  echo "ERROR: EBBG FT8719 panel driver was not selected by beryllium_defconfig" >&2
  exit 1
}

# KGSL donor source and DTB overlay are staged, but this donor is not
# API-compatible with the pinned 5.10.3 target (mmap_sem, set_dma_ops,
# of_fdt_get_ddrtype and place_marker). Keep it out of the normal kernel until
# those semantics are ported; never hide these failures with dummy stubs.
KGSL_EXPERIMENTAL="${KGSL_EXPERIMENTAL:-0}"
KGSL_STATUS_FILE="$OUT_DIR/dist/kgsl-source-status.txt"
mkdir -p "$OUT_DIR/dist"
if [[ -s drivers/gpu/msm/Kconfig && -s drivers/gpu/msm/Makefile && \
      -s drivers/gpu/msm/kgsl.c && -s drivers/gpu/msm/adreno_a6xx.c && \
      -s drivers/gpu/msm/adreno_a6xx_gmu.c ]] && \
   grep -Eq '^config QCOM_KGSL([[:space:]]|$)' drivers/gpu/msm/Kconfig; then
  if [[ "$KGSL_EXPERIMENTAL" == "1" ]]; then
    if [[ "${KGSL_PRESERVE_DONOR:-0}" == "1" ]]; then
      printf '%s\n' "RebaseEXP KGSL: exact donor source preserved byte-for-byte; compile requested; runtime/boot not validated." > "$KGSL_STATUS_FILE"
    else
      printf '%s\n' "Original/main KGSL: Linux 5.10 compatibility adaptations applied in this isolated source tree; compile requested; runtime/boot not validated." > "$KGSL_STATUS_FILE"
    fi
    bash scripts/config --file "$OUT_DIR/.config" --enable QCOM_KGSL
  else
    printf '%s\n' "Production variant: rebaseexp KGSL staged but disabled pending Linux 5.10 API port." > "$KGSL_STATUS_FILE"
    bash scripts/config --file "$OUT_DIR/.config" --disable QCOM_KGSL
  fi
  bash scripts/config --file "$OUT_DIR/.config" --disable QCOM_KGSL_A630_LEGACY_SQE
  bash scripts/config --file "$OUT_DIR/.config" --disable DEVFREQ_GOV_QCOM_ADRENO_TZ
  bash scripts/config --file "$OUT_DIR/.config" --disable QCOM_KGSL_CORESIGHT
  bash scripts/config --file "$OUT_DIR/.config" --disable QCOM_KGSL_QDSS_STM
  bash scripts/config --file "$OUT_DIR/.config" --disable QCOM_KGSL_IOCOHERENCY_DEFAULT
else
  echo "ERROR: KGSL source or compatibility staging is incomplete." >&2
  exit 1
fi

# Non-GKI Beryllium requires BakaSU's manual syscall hook path. Automatic
# LSM/input hooks remain enabled; SUSFS is intentionally not enabled here.
bash scripts/config --file "$OUT_DIR/.config" --enable KSU
bash scripts/config --file "$OUT_DIR/.config" --enable KSU_MANUAL_HOOK
bash scripts/config --file "$OUT_DIR/.config" --disable KSU_TRACEPOINT_HOOK
bash scripts/config --file "$OUT_DIR/.config" --enable KSU_MANUAL_HOOK_AUTO_SETUID_HOOK
bash scripts/config --file "$OUT_DIR/.config" --enable KSU_MANUAL_HOOK_AUTO_INITRC_HOOK
bash scripts/config --file "$OUT_DIR/.config" --enable KSU_MANUAL_HOOK_AUTO_INPUT_HOOK
bash scripts/config --file "$OUT_DIR/.config" --disable KSU_SUSFS
bash scripts/config --file "$OUT_DIR/.config" --set-str KSU_FULL_NAME_FORMAT "BakaSU-%TAG_NAME%-%COMMIT_SHA%"

# This ROM uses vendor/device services that may need loadable modules.
# The base defconfig has CONFIG_MODULES disabled; explicitly enable it.
bash scripts/config --file "$OUT_DIR/.config" --enable MODULES
bash scripts/config --file "$OUT_DIR/.config" --enable BLOCK
bash scripts/config --file "$OUT_DIR/.config" --enable SYSFS
bash scripts/config --file "$OUT_DIR/.config" --enable CRYPTO
# ArrowOS init configures blkio.bfq.weight; compile BFQ group scheduling for that interface.
bash scripts/config --file "$OUT_DIR/.config" --enable BLK_CGROUP
bash scripts/config --file "$OUT_DIR/.config" --enable IOSCHED_BFQ
bash scripts/config --file "$OUT_DIR/.config" --enable BFQ_GROUP_IOSCHED
# Android 13 bpfloader requires the eBPF JIT and its sysctl interfaces.
bash scripts/config --file "$OUT_DIR/.config" --enable BPF_JIT
bash scripts/config --file "$OUT_DIR/.config" --enable I2C
bash scripts/config --file "$OUT_DIR/.config" --enable BACKLIGHT_CLASS_DEVICE
bash scripts/config --file "$OUT_DIR/.config" --enable BACKLIGHT_QCOM_WLED
bash scripts/config --file "$OUT_DIR/.config" --enable TOUCHSCREEN_EDT_FT5X06
# Enable the Qualcomm TSENS driver used by the SDM845 thermal-sensor nodes.
# QCOM_TSENS depends on QCOM_QFPROM, enabled by the Beryllium defconfig.
bash scripts/config --file "$OUT_DIR/.config" --enable QCOM_TSENS
# Beryllium's included PM8998 DTSI exposes an active PMIC die-temperature
# alarm and an SPMI ADC5 node (qcom,spmi-temp-alarm / qcom,spmi-adc-rev2).
# Enable the matching IIO ADC and thermal sensor drivers, not just TSENS.
bash scripts/config --file "$OUT_DIR/.config" --enable SPMI
bash scripts/config --file "$OUT_DIR/.config" --enable IIO
bash scripts/config --file "$OUT_DIR/.config" --enable QCOM_SPMI_ADC5
bash scripts/config --file "$OUT_DIR/.config" --enable QCOM_SPMI_TEMP_ALARM
# Beryllium's active SDM845 USB controller uses the Qualcomm DWC3 glue
# (qcom,sdm845-dwc3) in addition to the generic DWC3 core.
bash scripts/config --file "$OUT_DIR/.config" --enable USB_DWC3_QCOM
# ArrowOS fstab requests zram swap. Build it in so early init can use it
# without depending on a vendor module loader.
bash scripts/config --file "$OUT_DIR/.config" --enable SWAP
bash scripts/config --file "$OUT_DIR/.config" --enable ZSMALLOC
bash scripts/config --file "$OUT_DIR/.config" --enable ZRAM
# ArrowOS fstab requests a 512 MiB backing file. Android 13 fs_mgr creates
# /data/per_boot/zram_swap, attaches a loop device, and writes it to backing_dev.
# Compile the interface for fs_mgr compatibility. Kernel config alone does not
# schedule page writeback; userspace must request it. Do not enable an automatic policy.
bash scripts/config --file "$OUT_DIR/.config" --enable ZRAM_WRITEBACK
# Android boot ramdisk and Magisk systemless overlay prerequisites.
for option in BLK_DEV_INITRD RD_GZIP DEVTMPFS DEVTMPFS_MOUNT TMPFS TMPFS_XATTR TMPFS_POSIX_ACL OVERLAY_FS SECCOMP SECCOMP_FILTER; do
  bash scripts/config --file "$OUT_DIR/.config" --enable "$option"
done
# Keep kernel tracing/kprobe diagnostics available for later root/debug
# evaluation. These options do not replace BakaSU's separately compiled
# non-GKI Manual Hook integration; runtime root behavior remains untested.
for option in KPROBES KPROBE_EVENTS TRACING KALLSYMS KALLSYMS_ALL; do
  bash scripts/config --file "$OUT_DIR/.config" --enable "$option"
done
# Keep MMC/SDHCI built-in for the removable microSD path; internal /data uses UFS 2.1.
bash scripts/config --file "$OUT_DIR/.config" --enable MMC_BLOCK
# ArrowOS hw-init.rc writes scheduler sysctls gated by CONFIG_SCHED_DEBUG.
bash scripts/config --file "$OUT_DIR/.config" --enable DEBUG_KERNEL
bash scripts/config --file "$OUT_DIR/.config" --enable SCHED_DEBUG
# POCO F1 uses UFS 2.1; the storage inline-crypto path is SCSI UFS, not MMC crypto.
make "${MAKE_ARGS[@]}" olddefconfig
grep -qx 'CONFIG_LOCALVERSION="-SynThinkV1"' "$OUT_DIR/.config"

# KGSL's Kconfig selects MSM_SUBSYSTEM_RESTART=y in the experimental
# variant. Respect the resolved tristate and validate the corresponding real
# Kbuild output (built-in inventory or .ko) instead of forcing an impossible m.
for symbol in MSM_PIL MSM_SUBSYSTEM_RESTART MSM_PIL_SSR_GENERIC; do
  state="$(bash scripts/config --file "$OUT_DIR/.config" --state "$symbol")"
  [[ "$state" == "y" || "$state" == "m" ]] || {
    echo "ERROR: SSR/PIL compile gate $symbol expected=y or m, got=$state" >&2; exit 1;
  }
  echo "SSR/PIL compile gate: CONFIG_$symbol=$state"
done

if [[ "$KGSL_EXPERIMENTAL" == "1" ]]; then
  grep -qx "CONFIG_QCOM_KGSL=y" "$OUT_DIR/.config" || { echo "ERROR: experimental KGSL=m was pruned by olddefconfig." >&2; exit 1; }
else
  grep -qx "# CONFIG_QCOM_KGSL is not set" "$OUT_DIR/.config" || { echo "ERROR: production KGSL must remain disabled." >&2; exit 1; }
fi
for symbol in MSM_SUBSYSTEM_RESTART MSM_PIL_SSR_GENERIC; do
  state="$(bash scripts/config --file "$OUT_DIR/.config" --state "$symbol")"
  [[ "$state" == "y" || "$state" == "m" ]] || {
    echo "ERROR: required SSR/PIL symbol CONFIG_$symbol is disabled." >&2; exit 1;
  }
done
if [[ "$KGSL_EXPERIMENTAL" == "1" ]]; then
  printf '%s\n' "CONFIG_QCOM_KGSL=y; experimental built-in compile requested." >> "$KGSL_STATUS_FILE"
else
  printf '%s\n' "CONFIG_QCOM_KGSL=n; production build excludes unported KGSL." >> "$KGSL_STATUS_FILE"
fi

# Print resolved dependency states before enforcing the ZRAM contract. This
# makes Kconfig dependency pruning visible in the Actions log.
for symbol in MODULES SWAP BLOCK SYSFS MMU CRYPTO ZSMALLOC ZRAM ZRAM_WRITEBACK KSU KSU_MANUAL_HOOK KSU_MANUAL_HOOK_AUTO_SETUID_HOOK KSU_MANUAL_HOOK_AUTO_INITRC_HOOK KSU_MANUAL_HOOK_AUTO_INPUT_HOOK; do
  printf "Kconfig state %-18s " "$symbol"
  bash scripts/config --file "$OUT_DIR/.config" --state "$symbol"
done

# Core Android + Qualcomm + ROM filesystem/encryption requirements.
for symbol in \
  MODULES KSU KSU_MANUAL_HOOK KSU_MANUAL_HOOK_AUTO_SETUID_HOOK KSU_MANUAL_HOOK_AUTO_INITRC_HOOK KSU_MANUAL_HOOK_AUTO_INPUT_HOOK SWAP ZSMALLOC ZRAM BLK_DEV_INITRD RD_GZIP DEVTMPFS DEVTMPFS_MOUNT TMPFS TMPFS_XATTR TMPFS_POSIX_ACL OVERLAY_FS SECCOMP SECCOMP_FILTER KPROBES KPROBE_EVENTS TRACING KALLSYMS KALLSYMS_ALL HAVE_KPROBES ARCH_QCOM ANDROID DRM_MSM SDM_GPUCC_845 BACKLIGHT_CLASS_DEVICE BACKLIGHT_QCOM_WLED \
  EXT4_FS EXT4_FS_SECURITY F2FS_FS VFAT_FS \
  BLOCK BLK_CGROUP BLK_DEV_LOOP IOSCHED_BFQ BFQ_GROUP_IOSCHED MMC MMC_BLOCK MMC_SDHCI MMC_SDHCI_PLTFM MMC_SDHCI_MSM SYSFS CRYPTO CRYPTO_LZO CRYPTO_LZ4 \
  BLK_DEV_DM DM_VERITY DM_VERITY_AVB DM_CRYPT DM_DEFAULT_KEY \
  SCSI_UFSHCD SCSI_UFSHCD_PLATFORM SCSI_UFS_QCOM SCSI_UFS_CRYPTO \
  FS_ENCRYPTION FS_ENCRYPTION_INLINE_CRYPT BLK_INLINE_ENCRYPTION BLK_INLINE_ENCRYPTION_FALLBACK \
  ANDROID_BINDER_IPC ANDROID_BINDERFS ASHMEM SECURITY_SELINUX \
  USB_DWC3 USB_DWC3_QCOM USB_CONFIGFS TYPEC INPUT_EVDEV \
  I2C I2C_QUP QCOM_GPI_DMA PINCTRL_SDM845 REGULATOR_QCOM_LABIBB TOUCHSCREEN_NT36XXX TOUCHSCREEN_EDT_FT5X06 \
  DRM_PANEL_TIANMA_FHD_NT36672A THERMAL THERMAL_OF THERMAL_GOV_USER_SPACE CPU_THERMAL DEVFREQ_THERMAL QCOM_QFPROM QCOM_TSENS \
  CPU_FREQ ARM_QCOM_CPUFREQ_HW PSI CGROUPS MEMCG CPUSETS CGROUP_SCHED UCLAMP_TASK UCLAMP_TASK_GROUP \
  BLK_CGROUP CGROUP_FREEZER CGROUP_CPUACCT BPF BPF_SYSCALL BPF_JIT HAVE_EBPF_JIT CGROUP_BPF NET_CLS_BPF SCHEDSTATS DEBUG_KERNEL SCHED_DEBUG \
  QCOM_LLCC QCOM_RPMH QCOM_GENI_SE QCOM_SMEM QCOM_SMP2P QCOM_SPMI_ADC5 QCOM_SPMI_TEMP_ALARM \
  OVERLAY_FS; do
  if ! grep -qx "CONFIG_${symbol}=y" "$OUT_DIR/.config"; then
    echo "ERROR: required kernel option is not enabled: CONFIG_${symbol}=y" >&2
    exit 1
  fi
done
grep -qx "CONFIG_ZRAM_WRITEBACK=y" "$OUT_DIR/.config"
echo "ZRAM backing contract: writeback interface enabled; no automatic writeback policy is applied."

echo "Resolved storage/root config:"
grep -E '^CONFIG_(MODULES|SWAP|ZSMALLOC|ZRAM|ZRAM_WRITEBACK|BLK_CGROUP|IOSCHED_BFQ|BFQ_GROUP_IOSCHED|EXT4_FS|F2FS_FS|VFAT_FS|DM_VERITY|DM_CRYPT|FS_ENCRYPTION|FS_ENCRYPTION_INLINE_CRYPT|BLK_INLINE_ENCRYPTION)=' "$OUT_DIR/.config"

# Build the kernel core, uncompressed ARM64 Image, loadable modules and DTBs.
# Image.gz remains deferred; the raw Image is exported for boot-image integration.
make -j"$JOBS" "${MAKE_ARGS[@]}" vmlinux Image modules dtbs

# MSM_PIL may resolve to built-in (y) because another selected symbol selects it.
# Handle its real Kbuild output correctly; never require a .ko for a built-in.
PIL_STATE="$(bash scripts/config --file "$OUT_DIR/.config" --state MSM_PIL)"
case "$PIL_STATE" in
  m)
    test -s "$OUT_DIR/drivers/soc/qcom/peripheral-loader.ko" || {
      echo "ERROR: CONFIG_MSM_PIL=m but peripheral-loader.ko is missing." >&2; exit 1;
    }
    cp "$OUT_DIR/drivers/soc/qcom/peripheral-loader.ko" "$OUT_DIR/dist/"
    printf '%s\n' peripheral-loader.ko > "$OUT_DIR/dist/modules.load"
    ;;
  y)
    grep -Fq 'drivers/soc/qcom/peripheral-loader.ko' "$OUT_DIR/modules.builtin" || {
      echo "ERROR: CONFIG_MSM_PIL=y but Kbuild modules.builtin has no peripheral-loader entry." >&2; exit 1;
    }
    : > "$OUT_DIR/dist/modules.load"
    echo "PASS: peripheral-loader is built into vmlinux (CONFIG_MSM_PIL=y)."
    ;;
  *)
    echo "ERROR: CONFIG_MSM_PIL has invalid state: $PIL_STATE" >&2; exit 1
    ;;
esac
# Resolve each SSR/PIL target according to its final Kconfig state.
# Built-ins are recorded in modules.builtin and must never be put in modules.load.
for spec in "MSM_SUBSYSTEM_RESTART:subsystem_restart" "MSM_PIL_SSR_GENERIC:subsys-pil-tz"; do
  symbol="${spec%%:*}"
  module="${spec#*:}"
  state="$(bash scripts/config --file "$OUT_DIR/.config" --state "$symbol")"
  object="drivers/soc/qcom/$module.ko"
  if [[ "$state" == "m" ]]; then
    test -s "$OUT_DIR/$object" || { echo "ERROR: CONFIG_$symbol=m but $module.ko is missing." >&2; exit 1; }
    cp "$OUT_DIR/$object" "$OUT_DIR/dist/"
    printf '%s\n' "$module.ko" >> "$OUT_DIR/dist/modules.load"
    echo "PASS: compiled loadable module $object"
  elif [[ "$state" == "y" ]]; then
    grep -Fq "$object" "$OUT_DIR/modules.builtin" || {
      echo "ERROR: CONFIG_$symbol=y but $object is absent from modules.builtin." >&2; exit 1;
    }
    echo "PASS: $object is built into vmlinux."
  else
    echo "ERROR: CONFIG_$symbol has unsupported state $state." >&2; exit 1
  fi
done
printf '%s\n' "SSR/PIL outputs verified: peripheral-loader=$PIL_STATE; subsystem-restart and generic TrustZone PIL states validated against Kbuild outputs. Secure-buffer remains deferred because the 5.10.246 implementation requires newer qcom_scm APIs absent from the 5.10.3 target; protected GPU contexts are not enabled." >> "$KGSL_STATUS_FILE"
if [[ "$KGSL_EXPERIMENTAL" == "1" ]]; then
  grep -qx "CONFIG_QCOM_KGSL=y" "$OUT_DIR/.config"
  test -s "$OUT_DIR/vmlinux"
  if [[ "${KGSL_PRESERVE_DONOR:-0}" == "1" ]]; then
    echo "PASS: unchanged RebaseEXP KGSL built into vmlinux; runtime remains unvalidated."
  else
    echo "PASS: original/main KGSL built into vmlinux; runtime remains unvalidated."
  fi
else
  echo "INFO: production variant excludes KGSL; experimental build is separate."
fi

# Validate identity tuples for Beryllium DTBs actually present in this source.
# Missing vendor board variants are reported as deferred, never synthesized.
# This is an identity gate; hardware-node comparison and device boot remain separate.
DTB_DIR="$OUT_DIR/arch/arm64/boot/dts/qcom"
bash "$SCRIPT_DIR/verify-beryllium-dtb-matrix.sh" "$DTB_DIR"
bash "$SCRIPT_DIR/verify-beryllium-dtb.sh" p0-v2 "$DTB_DIR/sdm845-xiaomi-beryllium-p0-v2.dtb"
bash "$SCRIPT_DIR/verify-beryllium-dtb.sh" p0-v2.1 "$DTB_DIR/sdm845-xiaomi-beryllium-p0-v2.1.dtb"
bash "$SCRIPT_DIR/verify-beryllium-dtb.sh" p1-v2.1 "$DTB_DIR/sdm845-xiaomi-beryllium-p1-v2.1.dtb"
bash "$SCRIPT_DIR/verify-beryllium-dtb.sh" p2-v2.1 "$DTB_DIR/sdm845-xiaomi-beryllium-p2-v2.1.dtb"
KGSL_DTB="$DTB_DIR/sdm845-xiaomi-beryllium-p2-v2.1-kgsl.dtb"
bash "$SCRIPT_DIR/verify-beryllium-dtb.sh" p2-v2.1-kgsl "$KGSL_DTB"
python3 "$SCRIPT_DIR/audit-kgsl-dtb.py" "$KGSL_DTB" --output "$OUT_DIR/dist/kgsl-dtb-audit.md"
# Every board profile in this single KGSL kernel must carry the GPU/GMU/IOMMU nodes.
for profile in p0-v2 p0-v2.1 p1-v2.1 p2-v2.1; do
  python3 "$SCRIPT_DIR/audit-kgsl-dtb.py" "$DTB_DIR/sdm845-xiaomi-beryllium-$profile.dtb" >/dev/null
done
python3 "$SCRIPT_DIR/audit-kgsl-dtb.py" "$DTB_DIR/sdm845-xiaomi-beryllium.dtb" >/dev/null

VMLINUX="$OUT_DIR/vmlinux"
IMAGE="$OUT_DIR/arch/arm64/boot/Image"
DTB="$OUT_DIR/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dtb"
test -s "$VMLINUX"
test -s "$IMAGE"
test -s "$DTB"
bash "$SCRIPT_DIR/verify-beryllium-dtb.sh" mp-v2.1 "$DTB"
mkdir -p "$OUT_DIR/dist"
# Preserve a reproducible inventory of all in-tree LZ4 consumers before any v1.10.0 backport.
bash "$SCRIPT_DIR/audit-lz4-callers.sh" "$KERNEL_DIR" "$OUT_DIR/dist/lz4-callsite-inventory.txt"
python3 "$SCRIPT_DIR/audit-lz4-kernel-api.py" "$KERNEL_DIR" --output "$OUT_DIR/dist/lz4-kernel-api-audit.md"
cp "$OUT_DIR/.config" "$OUT_DIR/dist/kernel.config"
# Keep a flat artifact copy and the canonical kernel-tree paths expected by CI.
cp "$VMLINUX" "$OUT_DIR/dist/vmlinux"
cp "$IMAGE" "$OUT_DIR/dist/Image"
cp "$DTB" "$OUT_DIR/dist/"
mkdir -p "$OUT_DIR/dist/arch/arm64/boot/dts/qcom"
cp "$DTB" "$OUT_DIR/dist/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dtb"
for variant in p0-v2 p0-v2.1 p1-v2.1 p2-v2.1 p2-v2.1-kgsl; do
  variant_dtb="$DTB_DIR/sdm845-xiaomi-beryllium-$variant.dtb"
  test -s "$variant_dtb"
  cp "$variant_dtb" "$OUT_DIR/dist/"
  cp "$variant_dtb" "$OUT_DIR/dist/arch/arm64/boot/dts/qcom/"
done
find "$OUT_DIR" -path "$OUT_DIR/dist" -prune -o -type f -name '*.ko' -print | sort > "$OUT_DIR/dist/modules.list"
test -f "$OUT_DIR/dist/modules.list"
MODULE_COUNT="$(wc -l < "$OUT_DIR/dist/modules.list" | tr -d ' ')"
[[ "$MODULE_COUNT" =~ ^[0-9]+$ ]]
printf '%s\n' "$MODULE_COUNT" > "$OUT_DIR/dist/modules.count"
test "$(cat "$OUT_DIR/dist/modules.count")" = "$MODULE_COUNT"
# A zero .ko count is not a driver-coverage report. Preserve Kbuild's
# modules.builtin inventory so each selected built-in driver can be audited.
BUILTIN_INVENTORY="$OUT_DIR/modules.builtin"
test -s "$BUILTIN_INVENTORY"
cp "$BUILTIN_INVENTORY" "$OUT_DIR/dist/modules.builtin"
BUILTIN_COUNT="$(wc -l < "$OUT_DIR/dist/modules.builtin" | tr -d ' ')"
printf '%s\n' "$BUILTIN_COUNT" > "$OUT_DIR/dist/modules.builtin.count"
grep -Fq 'drivers/input/touchscreen/nt36xxx' "$OUT_DIR/dist/modules.builtin"
grep -Fq 'drivers/input/touchscreen/edt-ft5x06' "$OUT_DIR/dist/modules.builtin"
grep -Fq 'drivers/gpu/drm/panel/panel-ebbg-ft8719' "$OUT_DIR/dist/modules.builtin"
grep -Fq 'drivers/thermal/qcom/qcom-spmi-temp-alarm' "$OUT_DIR/dist/modules.builtin"
grep -Fq 'drivers/iio/adc/qcom-spmi-adc5' "$OUT_DIR/dist/modules.builtin"
grep -Fq 'drivers/usb/dwc3/dwc3-qcom' "$OUT_DIR/dist/modules.builtin"
echo "Built-in driver inventory: $BUILTIN_COUNT entries; NVT/EDT, PM8998 ADC+thermal alarm and Qualcomm DWC3 glue confirmed."

HASH_INPUTS=(kernel.config Image sdm845-xiaomi-beryllium.dtb sdm845-xiaomi-beryllium-p0-v2.dtb sdm845-xiaomi-beryllium-p0-v2.1.dtb sdm845-xiaomi-beryllium-p1-v2.1.dtb sdm845-xiaomi-beryllium-p2-v2.1.dtb sdm845-xiaomi-beryllium-p2-v2.1-kgsl.dtb modules.load modules.list modules.count modules.builtin modules.builtin.count kgsl-source-status.txt kgsl-header-dependency-audit.md kgsl-dtb-audit.md lz4-callsite-inventory.txt lz4-kernel-api-audit.md)
for module in peripheral-loader.ko subsystem_restart.ko subsys-pil-tz.ko; do
  [[ ! -f "$OUT_DIR/dist/$module" ]] || HASH_INPUTS+=("$module")
done
(cd "$OUT_DIR/dist" && sha256sum "${HASH_INPUTS[@]}" > SHA256SUMS && sha256sum -c SHA256SUMS)
echo "Kernel core, five ArrowOS-matched Beryllium DTBs plus isolated P2 KGSL test DTB, SSR/PIL modules and audits verified. Production config keeps KGSL disabled; the experimental KGSL build and its test DTB remain isolated from the stable recovery ZIP."
