#!/usr/bin/env bash
# Static contract check for the Beryllium AnyKernel3 installer.
set -euo pipefail
root="${1:-packaging/anykernel3}"
installer="$root/anykernel.sh"
test -s "$installer"
bash -n "$installer"
require() { grep -Fq -- "$1" "$installer" || { echo "FAIL: missing $1" >&2; exit 1; }; }
require 'do.devicecheck=1'
grep -Fq 'kernel.string=SynThinkV1 for POCO F1' "$installer"
require 'device.name1=beryllium'
require 'block=/dev/block/bootdevice/by-name/boot;'
require 'is_slot_device=0;'
require 'ramdisk_compression=auto;'
require 'dump_boot;'
require 'write_boot;'
mapfile -t blocks < <(grep -E '^[[:space:]]*block=' "$installer" | sed 's/[[:space:]]//g')
test "${#blocks[@]}" -eq 1
test "${blocks[0]}" = 'block=/dev/block/bootdevice/by-name/boot;'
if grep -En '(^|[;&|[:space:]])(dd|flash_image|write_raw_image|erase_partition|flash_partition)([;&|[:space:]]|$)' "$installer"; then
 echo "FAIL: raw partition writer found" >&2; exit 1
fi
if grep -En '(/dev/block/[^[:space:]]*(vendor|modem|radio|system|userdata|vbmeta)|block=.*(vendor|modem|radio|system|userdata|vbmeta))' "$installer"; then
 echo "FAIL: non-boot partition reference found" >&2; exit 1
fi
test "$(grep -Fc 'dump_boot;' "$installer")" -eq 1
test "$(grep -Fc 'write_boot;' "$installer")" -eq 1
echo "PASS: AnyKernel3 boot-only installer contract."
