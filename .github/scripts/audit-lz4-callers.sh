#!/usr/bin/env bash
set -Eeuo pipefail

KERNEL_DIR="${1:?usage: audit-lz4-callers.sh KERNEL_DIR OUTPUT_FILE}"
OUTPUT="${2:?usage: audit-lz4-callers.sh KERNEL_DIR OUTPUT_FILE}"
KERNEL_DIR="$(cd "$KERNEL_DIR" && pwd)"
mkdir -p "$(dirname "$OUTPUT")"

{
  echo "# Linux kernel LZ4 call-site inventory"
  echo
  echo "- Kernel source HEAD: $(git -C "$KERNEL_DIR" rev-parse HEAD)"
  echo "- Generated at: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "- This is an inventory only; it does not modify or upgrade LZ4."
  echo
  echo "## Current kernel LZ4 implementation files"
  find "$KERNEL_DIR/lib/lz4" -maxdepth 2 -type f -print | sort
  echo
  echo "## Implementation/header checksums"
  find "$KERNEL_DIR/lib/lz4" -maxdepth 2 -type f -print0 | sort -z | xargs -0 -r sha256sum
  if [ -f "$KERNEL_DIR/include/linux/lz4.h" ]; then
    sha256sum "$KERNEL_DIR/include/linux/lz4.h"
  fi
  echo
  echo "## LZ4 references outside lib/lz4 implementation"
  set +e
  git -C "$KERNEL_DIR" grep -nE 'LZ4[A-Za-z0-9_]*|lz4_[a-zA-Z0-9_]+' -- '*.c' '*.h' '*.S' ':!lib/lz4/**'
  grep_status=$?
  set -e
  if [ "$grep_status" -eq 1 ]; then
    echo "No tracked call sites matched."
  elif [ "$grep_status" -ne 0 ]; then
    echo "ERROR: git grep failed with status $grep_status" >&2
    exit "$grep_status"
  fi
  echo
  echo "## LZ4 Kconfig and Makefile references"
  git -C "$KERNEL_DIR" grep -nE 'LZ4|lz4' -- '*/Kconfig' '*/Makefile' 'Kconfig' 'Makefile' || true
  echo
  echo "## Consumer directories"
  for path in lib/decompress_unlz4.c lib/lz4 drivers/block/zram fs/f2fs crypto include/linux/lz4.h; do
    if [ -e "$KERNEL_DIR/$path" ]; then
      printf 'PRESENT %s\n' "$path"
    else
      printf 'ABSENT  %s\n' "$path"
    fi
  done
} > "$OUTPUT"

test -s "$OUTPUT"
echo "LZ4 call-site inventory written: $OUTPUT"
