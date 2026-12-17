#!/usr/bin/env bash
set -Eeuo pipefail

# Verify all six Linux 5.10 Beryllium DTBs against both supplied Linux 4.9 reference sets.
# extracted from the ArrowOS 4.9 boot image. This is an identity gate, not a
# complete hardware-node equivalence or physical boot certification.

DTB_DIR="${1:-${DTB_DIR:-kernel/out/arch/arm64/boot/dts/qcom}}"
command -v fdtget >/dev/null 2>&1 || {
  echo "ERROR: fdtget is required (install device-tree-compiler)." >&2
  exit 2
}

checked=0
check_tuple() {
  local name="$1" board_expected="$2" msm_expected="$3"
  local file="$DTB_DIR/$name.dtb" board msm
  test -s "$file" || {
    echo "ERROR: required Beryllium DTB is missing: $file" >&2
    return 1
  }
  board="$(fdtget -t x "$file" / qcom,board-id | xargs)"
  msm="$(fdtget -t x "$file" / qcom,msm-id | xargs)"
  if [[ "$board" != "$board_expected" || "$msm" != "$msm_expected" ]]; then
    echo "ERROR: $name identity mismatch: board=[$board] msm=[$msm]" >&2
    echo "       expected: board=[$board_expected] msm=[$msm_expected]" >&2
    return 1
  fi
  checked=$((checked + 1))
  echo "PASS: $name board-id=[$board] msm-id=[$msm]"
}

check_tuple sdm845-xiaomi-beryllium-p0-v2 "3c 0" "141 20000"
check_tuple sdm845-xiaomi-beryllium-p0-v2.1 "3c 0" "141 20001"
check_tuple sdm845-xiaomi-beryllium-p1-v2.1 "3d 0" "141 20001"
# ROM golden FDT confirms P2 is 0x44; reject the historical 0x3e value.
check_tuple sdm845-xiaomi-beryllium-p2-v2.1 "44 0" "141 20001"
# Separate GUA Linux 4.9 boot reference records P2 v2.1 as board-id 0x3e.
check_tuple sdm845-xiaomi-beryllium-p2-v2.1-gua "3e 0" "141 20001"
check_tuple sdm845-xiaomi-beryllium "45 0" "141 20001"

p0="$DTB_DIR/sdm845-xiaomi-beryllium-p0-v2.dtb"
fdtget "$p0" /soc@0/spmi@c440000 qcom,enable-ahb-bus-workaround >/dev/null
fdtget "$p0" /soc@0/iommu@15000000 qcom,no-asid-retention >/dev/null
gcc_compat="$(fdtget -t s "$p0" /soc@0/clock-controller@100000 compatible)"
[[ "$gcc_compat" == "qcom,gcc-sdm845-v2 syscon" ]] || {
  echo "ERROR: P0 v2 GCC compatible mismatch: $gcc_compat" >&2
  exit 1
}
for name in sdm845-xiaomi-beryllium-p0-v2.1 sdm845-xiaomi-beryllium-p1-v2.1 sdm845-xiaomi-beryllium-p2-v2.1 sdm845-xiaomi-beryllium-p2-v2.1-gua sdm845-xiaomi-beryllium; do
  file="$DTB_DIR/$name.dtb"
  if fdtget "$file" /soc@0/spmi@c440000 qcom,enable-ahb-bus-workaround >/dev/null 2>&1 ||
     fdtget "$file" /soc@0/iommu@15000000 qcom,no-asid-retention >/dev/null 2>&1; then
    echo "ERROR: P0 v2-only SPMI/SMMU flags leaked into $name" >&2
    exit 1
  fi
done
echo "PASS: P0 v2-only SPMI/SMMU/GCC revision deltas are isolated."

test "$checked" -eq 6
echo "PASS: all six Beryllium board identity tuples cover the ArrowOS and GUA Linux 4.9 references."
echo "NOTE: identity matching does not prove all hardware nodes, panel selection, or physical boot."
