#!/usr/bin/env bash
set -euo pipefail
KERNEL_DIR=${1:?usage: stage-kgsl-compat-headers.sh KERNEL_DIR DONOR_DIR [REPO_DIR]}
DONOR_DIR=${2:?usage: stage-kgsl-compat-headers.sh KERNEL_DIR DONOR_DIR [REPO_DIR]}
REPO_DIR=${3:-$(cd "$(dirname "$0")/../.." && pwd)}
KGSL_DIR="$KERNEL_DIR/drivers/gpu/msm"
PATCH_FILE="$REPO_DIR/.github/patches/0001-kgsl-sdm845-gpucc-genpd.patch"
[[ -d "$KGSL_DIR" ]] || { echo "KGSL source not staged: $KGSL_DIR" >&2; exit 1; }
[[ -d "$DONOR_DIR/include" ]] || { echo "Pinned donor include tree missing: $DONOR_DIR" >&2; exit 1; }
[[ -f "$PATCH_FILE" ]] || { echo "KGSL SDM845 patch missing: $PATCH_FILE" >&2; exit 1; }
copy_header() {
  local rel="$1"
  [[ -f "$DONOR_DIR/$rel" ]] || { echo "Missing pinned donor header: $rel" >&2; exit 1; }
  mkdir -p "$KERNEL_DIR/$(dirname "$rel")"
  cp -f "$DONOR_DIR/$rel" "$KERNEL_DIR/$rel"
}
for rel in \
  include/dt-bindings/regulator/qcom,rpmh-regulator-levels.h \
  include/linux/clk/qcom.h \
  include/linux/msm_kgsl.h \
  include/linux/qtee_shmbridge.h \
  include/soc/qcom/minidump.h \
  include/soc/qcom/msm_performance.h \
  include/uapi/linux/msm_ion.h \
  include/uapi/linux/msm_ion_ids.h \
  include/uapi/linux/msm_kgsl.h; do
  copy_header "$rel"
done

# Keep Linux 5.10's generic ION UAPI untouched. Qualcomm msm_ion.h needs the
# legacy Beryllium heap ABI (including ion_user_handle_t and CUSTOM=5), so the
# build workflow stages that exact header under a private name.
LEGACY_ION="$KERNEL_DIR/include/uapi/linux/msm_ion_legacy.h"
MSM_ION="$KERNEL_DIR/include/uapi/linux/msm_ion.h"
[[ -s "$LEGACY_ION" ]] || { echo "Missing pinned Beryllium legacy ION ABI header: $LEGACY_ION" >&2; exit 1; }
grep -Fq 'typedef int ion_user_handle_t;' "$LEGACY_ION"
grep -Eq 'ION_HEAP_TYPE_CUSTOM[[:space:]]*=[[:space:]]*5' "$LEGACY_ION"
python3 - "$LEGACY_ION" "$MSM_ION" <<'PY'
from pathlib import Path
import sys
legacy = Path(sys.argv[1])
msm = Path(sys.argv[2])
s = legacy.read_text()
s = s.replace("_UAPI_LINUX_ION_H", "_UAPI_LINUX_MSM_ION_LEGACY_H")
legacy.write_text(s)
header = msm.read_text()
old = '#include "ion.h"'
new = '#include "msm_ion_legacy.h"'
if old in header:
    if header.count(old) != 1:
        raise SystemExit("unexpected Qualcomm msm_ion.h legacy include count")
    header = header.replace(old, new, 1)
elif new not in header:
    raise SystemExit("Qualcomm msm_ion.h does not include the expected ION header")
msm.write_text(header)
if new not in header or old in header:
    raise SystemExit("Qualcomm ION header routing failed")
PY
grep -Fq '#include "msm_ion_legacy.h"' "$MSM_ION"
grep -Fq 'typedef int ion_user_handle_t;' "$LEGACY_ION"
grep -Eq 'ION_HEAP_TYPE_CUSTOM[[:space:]]*=[[:space:]]*5' "$LEGACY_ION"

if grep -q 'SDM845 GPUCC owns CX/GX' "$KGSL_DIR/adreno_a6xx_gmu.c"; then
  gmu_patched=1
else
  gmu_patched=0
fi
if grep -q 'of_address_to_resource(node, 0, &res)' "$KGSL_DIR/kgsl_iommu.c"; then
  iommu_patched=1
else
  iommu_patched=0
fi
if [[ "$gmu_patched" = 0 && "$iommu_patched" = 0 ]]; then
  patch -d "$KERNEL_DIR" -p1 < "$PATCH_FILE"
elif [[ "$gmu_patched" = 1 && "$iommu_patched" = 1 ]]; then
  echo "KGSL SDM845 GMU and 64-bit IOMMU compatibility patches already applied."
else
  echo "ERROR: partial KGSL compatibility patch state; refusing to skip or reapply hunks." >&2
  exit 1
fi
while IFS= read -r -d '' file; do
  sed -i '/^[[:space:]]*#include[[:space:]]*[<"]soc\/qcom\/boot_stats\.h[>"]/d' "$file"
done < <(find "$KGSL_DIR" -type f \( -name '*.c' -o -name '*.h' \) -print0)
if ! grep -q 'select MSM_PIL_SSR_GENERIC' "$KGSL_DIR/Kconfig"; then
  sed -i '/select MSM_SUBSYSTEM_RESTART/a\	select MSM_PIL_SSR_GENERIC' "$KGSL_DIR/Kconfig"
fi
AUDIT_OUT="$KERNEL_DIR/out/dist/kgsl-header-dependency-audit.md"
mkdir -p "$(dirname "$AUDIT_OUT")"
python3 "$REPO_DIR/.github/scripts/audit-kgsl-header-deps.py" "$KERNEL_DIR" --output "$AUDIT_OUT"
grep -q -- '- Headers not found in the pinned target source tree: 0' "$AUDIT_OUT" || {
  echo "KGSL header dependency audit still has unresolved headers" >&2
  exit 1
}
echo "KGSL compatibility headers staged; SDM845 genpd/GMU patch applied; secure contexts remain disabled pending SCM backport."
