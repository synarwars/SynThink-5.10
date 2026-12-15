#!/usr/bin/env bash
set -Eeuo pipefail

# Validate the Qualcomm board/MSM identity tuple in all five Beryllium DTBs.
# This is an identity gate only; it does not prove the board-specific hardware
# nodes, reserved-memory map, panel, touch, regulator or pinctrl are correct.

DTB_DIR="${1:-${DTB_DIR:-kernel/out/arch/arm64/boot/dts/qcom}}"
command -v fdtget >/dev/null 2>&1 || {
  echo "ERROR: fdtget is required (install device-tree-compiler)." >&2
  exit 2
}

check_tuple() {
  local name="$1" board_expected="$2" msm_expected="$3"
  local file="$DTB_DIR/$name.dtb" board msm
  test -s "$file" || {
    echo "ERROR: missing DTB: $file" >&2
    return 1
  }
  board="$(fdtget -t x "$file" / qcom,board-id | xargs)"
  msm="$(fdtget -t x "$file" / qcom,msm-id | xargs)"
  if [[ "$board" != "$board_expected" || "$msm" != "$msm_expected" ]]; then
    echo "ERROR: $name identity mismatch: board=[$board] msm=[$msm]" >&2
    echo "       expected: board=[$board_expected] msm=[$msm_expected]" >&2
    return 1
  fi
  echo "PASS: $name board-id=[$board] msm-id=[$msm]"
}

check_tuple sdm845-xiaomi-beryllium-p0-v2 "3c 0" "141 20000"
check_tuple sdm845-xiaomi-beryllium-p0-v2.1 "3c 0" "141 20001"
check_tuple sdm845-xiaomi-beryllium-p1-v2.1 "3d 0" "141 20001"
check_tuple sdm845-xiaomi-beryllium-p2-v2.1 "3e 0" "141 20001"
check_tuple sdm845-xiaomi-beryllium-mp-v2.1 "45 0" "141 20001"

echo "All five Beryllium DTB identity tuples passed."
echo "NOTE: hardware-content comparison and physical board boot tests remain required."
