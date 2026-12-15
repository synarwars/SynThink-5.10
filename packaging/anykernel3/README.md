# SynThink 5.10 AnyKernel3 device overlay

This directory contains the POCO F1-specific installer configuration/reference.
The complete upstream AnyKernel3 implementation is pinned separately at
`packaging/AnyKernel3/` and includes the real installer core, update-binary,
tools, and license.

## Device settings

- Device assertion: `beryllium`
- Expected device class: A-only POCO F1
- Candidate boot block path: `/dev/block/bootdevice/by-name/boot`
- Install flow: AnyKernel3 `dump_boot` then `write_boot`
- No vendor, modem, firmware, or unrelated partition writes.

## Release blockers

This overlay is not a flashable release. Before packaging, verify on the actual
target recovery and phone:

1. The resolved boot block path and permissions.
2. Boot image header/version and page size.
3. Whether the target ROM stores the DTB in the boot image or a separate
   partition, and whether DTBO must remain untouched.
4. Ramdisk preservation and compression behavior.
5. Device assertion behavior on supported POCO F1 ROMs.
6. Successful installation, recovery from abort, and first boot.

Do not infer that the candidate block path is safe merely because the device
codename matches. The AnyKernel3 source submodule is a template dependency,
not permission to flash.
