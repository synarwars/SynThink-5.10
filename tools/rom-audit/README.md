# ArrowOS 13 / Linux 4.9 boot compatibility audit

This directory contains read-only parsers used by `.github/workflows/audit-arrowos-rom.yml`.

The audit downloads the pinned `source-romarrow13.zip` release asset, verifies its SHA-256, inventories stock and alternate Beryllium boot images, extracts their ramdisks and appended DTBs, reconstructs vendor/system partitions, and inventories vendor modules, firmware, graphics HALs, init/VINTF/SELinux metadata and service references.

## Why this is a release gate

SynThink targets Linux 5.10 while the intended ArrowOS 13 userspace/vendor environment is based on Linux 4.9. A successful kernel compile does not establish compatibility with 4.9 vendor modules or the ROM's boot image format. Before packaging, inspect:

- boot image header version, page size, kernel/ramdisk/second/DTB sizes and offsets;
- whether DTB is appended to the kernel or carried separately, plus DTB/DTBO selection;
- ramdisk compression, init scripts, fstab, cmdline, AVB flags and recovery expectations;
- vendor module list and `vermagic`, firmware, graphics HAL kernel ABI, camera, display, charging and USB dependencies.

The workflow is intentionally read-only and publishes an audit artifact. It does not flash partitions or prove that a Linux 5.10 kernel boots on hardware.

Do not create a flashable release by guessing the boot payload layout. Use the audit output to determine whether the installer should replace only the kernel payload, append a DTB, or preserve a separate DTB/DTBO arrangement.
