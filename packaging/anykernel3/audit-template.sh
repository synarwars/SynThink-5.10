#!/usr/bin/env bash
# Static safety audit for the POCO F1 AnyKernel3 template.
# This does not build a ZIP or certify a boot image/partition layout.
set -euo pipefail

root="${1:-packaging/anykernel3}"
installer="$root/anykernel.sh"
test -s "$installer"
bash -n "$installer"

require() {
  grep -Fq -- "$1" "$installer" || {
    echo "FAIL: missing installer contract: $1" >&2
    exit 1
  }
}
require 'do.devicecheck=1'
require 'device.name1=beryllium'
require 'BLOCK=/dev/block/bootdevice/by-name/boot;'
require 'IS_SLOT_DEVICE=0;'
require 'dump_boot;'
require 'write_boot;'

# Only the expected boot partition may be assigned as a block target.
mapfile -t block_assignments < <(grep -E '^[[:space:]]*BLOCK=' "$installer" | sed 's/[[:space:]]//g')
test "${#block_assignments[@]}" -eq 1
test "${block_assignments[0]}" = 'BLOCK=/dev/block/bootdevice/by-name/boot;'

# Keep this installer limited to AnyKernel3's boot dump/write API.
if grep -En '(^|[;&|[:space:]])(dd|flash_image|write_raw_image|erase_partition|flash_partition)([;&|[:space:]]|$)' "$installer"; then
  echo "FAIL: direct/raw partition writer found" >&2
  exit 1
fi
if grep -En '(/dev/block/[^[:space:]]*(vendor|modem|radio|system|userdata|vbmeta)|BLOCK=.*(vendor|modem|radio|system|userdata|vbmeta))' "$installer"; then
  echo "FAIL: non-boot partition reference found" >&2
  exit 1
fi
test "$(grep -Fc 'dump_boot;' "$installer")" -eq 1
test "$(grep -Fc 'write_boot;' "$installer")" -eq 1

echo "PASS: AnyKernel3 template shell syntax and boot-only write contract."
echo "NOTE: template audit only; no ZIP, boot image, DTB selection, AVB, or device boot is validated."
