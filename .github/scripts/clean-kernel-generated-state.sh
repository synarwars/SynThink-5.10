#!/usr/bin/env bash
# Remove only Kbuild-generated source-tree state that makes O= builds refuse
# to configure. Never delete tracked source paths or the separate OUT_DIR.
set -Eeuo pipefail

KERNEL_DIR="$(cd "${1:?usage: clean-kernel-generated-state.sh KERNEL_SOURCE}" && pwd)"
cd "$KERNEL_DIR"

paths=(.config include/config arch/arm64/include/generated)
for path in "${paths[@]}"; do
  if git rev-parse --is-inside-work-tree >/dev/null 2>&1 && [[ -e "$path" ]]; then
    if git ls-files --error-unmatch -- "$path" >/dev/null 2>&1 ||
       [[ -n "$(git ls-files -- "$path")" ]]; then
      echo "ERROR: refusing to remove tracked kernel source path: $path" >&2
      exit 1
    fi
  fi
done

rm -f .config
rm -rf include/config arch/arm64/include/generated
for path in "${paths[@]}"; do
  [[ ! -e "$path" ]] || { echo "ERROR: generated state remains: $path" >&2; exit 1; }
done
echo "PASS: removed only untracked Kbuild source-tree generated state; source overlays and OUT_DIR were preserved."
