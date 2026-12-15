#!/usr/bin/env bash
set -Eeuo pipefail

TOOLCHAIN_DIR="${TOOLCHAIN_DIR:-$HOME/toolchains/neutron-clang}"
NEUTRON_CLANG_TAG="${NEUTRON_CLANG_TAG:-06092026}"

mkdir -p "$TOOLCHAIN_DIR"
cd "$TOOLCHAIN_DIR"

if [[ ! -x ./antman ]]; then
  curl --fail --location --retry 4 --retry-all-errors \
    https://raw.githubusercontent.com/Neutron-Toolchains/antman/main/antman \
    --output ./antman
  chmod 0755 ./antman
fi

./antman "-S=$NEUTRON_CLANG_TAG"
# Neutron builds may require a newer glibc than Ubuntu 22.04 provides.
./antman --patch=glibc

# AntMan extracts the toolchain in the current directory. Resolve its bin
# directory instead of assuming an archive layout silently.
CLANG_PATH="$(find -L "$TOOLCHAIN_DIR" -maxdepth 5 -type f -name clang -perm /111 -print -quit)"
if [[ -z "$CLANG_PATH" ]]; then
  echo "ERROR: clang executable not found after AntMan sync." >&2
  find "$TOOLCHAIN_DIR" -maxdepth 3 -type d -print >&2
  exit 1
fi
TOOLCHAIN_BIN="$(dirname "$CLANG_PATH")"
export TOOLCHAIN_BIN
for tool in clang ld.lld llvm-ar llvm-nm llvm-objcopy llvm-objdump llvm-strip; do
  if [[ ! -x "$TOOLCHAIN_BIN/$tool" ]]; then
    echo "ERROR: required Neutron LLVM tool missing: $TOOLCHAIN_BIN/$tool" >&2
    find "$TOOLCHAIN_DIR" -maxdepth 3 -type f -o -type l >&2
    exit 1
  fi
done

echo "Neutron Clang release: $NEUTRON_CLANG_TAG"
echo "Neutron toolchain bin: $TOOLCHAIN_BIN"
"$TOOLCHAIN_BIN/clang" --version
"$TOOLCHAIN_BIN/ld.lld" --version

if [[ -n "${GITHUB_ENV:-}" ]]; then
  echo "TOOLCHAIN_BIN=$TOOLCHAIN_BIN" >> "$GITHUB_ENV"
fi
if [[ -n "${GITHUB_PATH:-}" ]]; then
  echo "$TOOLCHAIN_BIN" >> "$GITHUB_PATH"
fi
