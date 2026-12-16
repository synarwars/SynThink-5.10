#!/usr/bin/env bash
set -Eeuo pipefail

# Check identity tuples only for Beryllium DTBs that this Linux 5.10 source
# actually builds. The current upstream branch exposes one Beryllium DTS;
# the other vendor board revisions are tracked as pending port work, not
# fabricated by renaming/copying a DTB or changing only its root IDs.

DTB_DIR="${1:-${DTB_DIR:-kernel/out/arch/arm64/boot/dts/qcom}}"
command -v fdtget >/dev/null 2>&1 || {
  echo "ERROR: fdtget is required (install device-tree-compiler)." >&2
  exit 2
}

checked=0
deferred=0
check_tuple() {
  local name="$1" board_expected="$2" msm_expected="$3"
  local file="$DTB_DIR/$name.dtb" board msm
  if [[ ! -s "$file" ]]; then
    echo "DEFERRED: $name (no corresponding source/build target in this kernel tree)"
    deferred=$((deferred + 1))
    return 0
  fi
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
# The current source builds the MP v2.1 board as the generic target filename.
check_tuple sdm845-xiaomi-beryllium "45 0" "141 20001"

if (( checked == 0 )); then
  echo "ERROR: no known Beryllium board DTB was available for identity checking." >&2
  exit 1
fi

echo "Available Beryllium DTB identity checks passed: $checked; deferred board variants: $deferred."
echo "NOTE: four absent variants remain unimplemented; identity checks do not prove hardware-node correctness or physical boot."
