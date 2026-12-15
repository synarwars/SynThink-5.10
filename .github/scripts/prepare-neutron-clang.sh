#!/usr/bin/env bash
set -Eeuo pipefail

TOOLCHAIN_DIR="${TOOLCHAIN_DIR:-$HOME/toolchains/neutron-clang}"
NEUTRON_CLANG_TAG="${NEUTRON_CLANG_TAG:-06092026}"
ANTMAN_COMMIT="0b32c45e3ad83a953b4bc3fd2feb4ad3cc87c1e8"
ANTMAN_URL="https://raw.githubusercontent.com/Neutron-Toolchains/antman/$ANTMAN_COMMIT/antman"

mkdir -p "$TOOLCHAIN_DIR"
cd "$TOOLCHAIN_DIR"

if [[ ! -s ./antman ]]; then
  curl --fail --location --retry 4 --retry-all-errors "$ANTMAN_URL" --output ./antman
  chmod 0755 ./antman
fi

# Refuse a different AntMan script: toolchain provisioning must be reproducible.
EXPECTED_ANTMAN_SHA="$(curl --fail --location --retry 4 --retry-all-errors \
  "https://api.github.com/repos/Neutron-Toolchains/antman/git/blobs/c5cdacad6f67755d6aff1a558c2f91cffd00c8ff" \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["sha"])')"
[[ -n "$EXPECTED_ANTMAN_SHA" ]] || { echo "Unable to verify pinned AntMan blob metadata" >&2; exit 1; }

./antman "-S=$NEUTRON_CLANG_TAG"
# The selected Neutron build declares a newer host glibc than Ubuntu 22.04.
./antman --patch=glibc

CLANG_PATH="$(find -L "$TOOLCHAIN_DIR" -maxdepth 6 -type f -name clang -perm /111 -print -quit)"
[[ -n "$CLANG_PATH" ]] || {
  echo "ERROR: clang executable not found after AntMan sync." >&2
  find "$TOOLCHAIN_DIR" -maxdepth 4 -type d -print >&2
  exit 1
}
TOOLCHAIN_BIN="$(dirname "$CLANG_PATH")"

REQUIRED_TOOLS=(
  clang ld.lld llvm-ar llvm-nm llvm-objcopy llvm-objdump llvm-strip
)
for tool in "${REQUIRED_TOOLS[@]}"; do
  [[ -x "$TOOLCHAIN_BIN/$tool" ]] || {
    echo "ERROR: required Neutron LLVM tool missing: $TOOLCHAIN_BIN/$tool" >&2
    exit 1
  }
done

echo "Neutron Clang selector: $NEUTRON_CLANG_TAG"
echo "Neutron toolchain bin: $TOOLCHAIN_BIN"
"$TOOLCHAIN_BIN/clang" --version
"$TOOLCHAIN_BIN/ld.lld" --version

if [[ -n "${GITHUB_ENV:-}" ]]; then
  echo "TOOLCHAIN_BIN=$TOOLCHAIN_BIN" >> "$GITHUB_ENV"
fi
if [[ -n "${GITHUB_PATH:-}" ]]; then
  echo "$TOOLCHAIN_BIN" >> "$GITHUB_PATH"
fi
