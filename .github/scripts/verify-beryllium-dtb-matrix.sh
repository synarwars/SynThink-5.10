#!/usr/bin/env bash
set -Eeuo pipefail

# Verify all five Linux 5.10 Beryllium DTBs against the exact identity tuples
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
check_tuple sdm845-xiaomi-beryllium-p2-v2.1 "3e 0" "141 20001"
check_tuple sdm845-xiaomi-beryllium "45 0" "141 20001"

test "$checked" -eq 5
echo "PASS: all five Beryllium board identity tuples match the ArrowOS 4.9 references."
echo "NOTE: identity matching does not prove all hardware nodes, panel selection, or physical boot."
