#!/usr/bin/env bash
set -Eeuo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 <p0-v2|p0-v2.1|p1-v2.1|p2-v2.1|p2-v2.1-gua|p2-v2.1-gua-kgsl|mp-v2.1> <dtb>" >&2
  exit 2
fi

variant="$1"
dtb="$2"
test -s "$dtb"
command -v fdtget >/dev/null || {
  echo "ERROR: fdtget is required (install device-tree-compiler)." >&2
  exit 1
}

case "$variant" in
  p0-v2)
    expected_board="60 0"
    expected_msm="321 131072"
    ;;
  p0-v2.1)
    expected_board="60 0"
    expected_msm="321 131073"
    ;;
  p1-v2.1)
    expected_board="61 0"
    expected_msm="321 131073"
    ;;
  p2-v2.1)
    expected_board="68 0"
    expected_msm="321 131073"
    ;;
  p2-v2.1-gua|p2-v2.1-gua-kgsl)
    expected_board="62 0"
    expected_msm="321 131073"
    ;;
  mp-v2.1)
    expected_board="69 0"
    expected_msm="321 131073"
    ;;
  *)
    echo "ERROR: unknown Beryllium variant: $variant" >&2
    exit 2
    ;;
esac

actual_model="$(fdtget -t s "$dtb" / model)"
actual_compatible="$(fdtget -t s "$dtb" / compatible)"
actual_board="$(fdtget -t u "$dtb" / qcom,board-id)"
actual_msm="$(fdtget -t u "$dtb" / qcom,msm-id)"

[[ "$actual_model" == "Xiaomi Pocophone F1" ]] || {
  echo "ERROR: unexpected model for $variant: $actual_model" >&2
  exit 1
}
[[ "$actual_compatible" == "xiaomi,beryllium qcom,sdm845" ]] || {
  echo "ERROR: unexpected root compatible for $variant: $actual_compatible" >&2
  exit 1
}
[[ "$actual_board" == "$expected_board" ]] || {
  echo "ERROR: $variant board-id mismatch: expected '$expected_board', got '$actual_board'" >&2
  exit 1
}
[[ "$actual_msm" == "$expected_msm" ]] || {
  echo "ERROR: $variant msm-id mismatch: expected '$expected_msm', got '$actual_msm'" >&2
  exit 1
}

printf 'DTB identity verified: variant=%s board-id=[%s] msm-id=[%s]\n' \
  "$variant" "$actual_board" "$actual_msm"
