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
test -x bin/clang
test -x bin/ld.lld
test -x bin/llvm-ar
test -x bin/llvm-nm
test -x bin/llvm-objcopy
test -x bin/llvm-objdump
test -x bin/llvm-strip

echo "Neutron Clang release: $NEUTRON_CLANG_TAG"
bin/clang --version
bin/ld.lld --version
for tool in llvm-ar llvm-nm llvm-objcopy llvm-objdump llvm-strip; do
  test -x "bin/$tool"
done
