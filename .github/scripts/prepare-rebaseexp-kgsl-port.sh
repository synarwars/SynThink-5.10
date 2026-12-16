#!/usr/bin/env bash
# Stage the user-supplied rebaseexp KGSL donor into a Linux 5.10 checkout.
# This deliberately does NOT enable KGSL or alter the active GPU DT node.
set -Eeuo pipefail
KERNEL_DIR="${KERNEL_DIR:-$PWD/kernel}"
ARCHIVE="${REBASEEXP_ARCHIVE:-$PWD/source-input/rebaseexp.zip}"
EXPECTED_SHA256="551dc9770b09728628478fc9cb016bb4a4d622dd82652a99b87d327140faf26d"
DEST="$KERNEL_DIR/drivers/gpu/msm"
[[ -s "$KERNEL_DIR/Makefile" && -s "$ARCHIVE" ]]
actual="$(sha256sum "$ARCHIVE" | awk '{print $1}')"
[[ "$actual" == "$EXPECTED_SHA256" ]] || { echo "rebaseexp archive hash mismatch: $actual" >&2; exit 1; }
python3 "$(dirname "$0")/audit-rebaseexp-donor.py" "$ARCHIVE"
[[ ! -e "$DEST" ]] || { echo "Refusing to overwrite existing $DEST" >&2; exit 1; }
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
python3 - "$ARCHIVE" "$stage" <<'PY'
import pathlib, sys, zipfile
archive, stage = sys.argv[1:]
with zipfile.ZipFile(archive) as z:
    for name in z.namelist():
        if name.startswith('gpu-msm/') and not name.endswith('/'):
            rel = pathlib.PurePosixPath(name).relative_to('gpu-msm')
            out = pathlib.Path(stage) / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(z.read(name))
PY
mkdir -p "$(dirname "$DEST")"
mv "$stage" "$DEST"
DRIVERS_KCONFIG="$KERNEL_DIR/drivers/Kconfig"
GPU_MAKEFILE="$KERNEL_DIR/drivers/gpu/Makefile"
grep -Fq 'source "drivers/gpu/msm/Kconfig"' "$DRIVERS_KCONFIG" || printf '\nsource "drivers/gpu/msm/Kconfig"\n' >> "$DRIVERS_KCONFIG"
grep -Fq 'obj-$(CONFIG_QCOM_KGSL) += msm/' "$GPU_MAKEFILE" || printf '\nobj-$(CONFIG_QCOM_KGSL) += msm/\n' >> "$GPU_MAKEFILE"
grep -Fq 'obj-$(CONFIG_QCOM_KGSL) += msm_kgsl.o' "$DEST/Makefile"
grep -Fq 'config QCOM_KGSL' "$DEST/Kconfig"
grep -Fq 'obj-$(CONFIG_QCOM_KGSL) += msm/' "$GPU_MAKEFILE"
echo "rebaseexp KGSL source staged and Kconfig/Makefile wired."
echo "KGSL remains disabled by default pending API/dependency and DT resource ownership gates."
