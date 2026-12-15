# POCO F1 ROM Linux 4.9 Compatibility Plan

## Goal

Boot the SynThink Linux 5.10 kernel on POCO F1 (beryllium) ROMs whose current
kernel is Linux 4.9. The first target is a ROM whose system partition is ext4.
This document is a per-ROM validation framework, not a blanket compatibility
claim.

## Gate 0 — Kernel build — PASS (2026-12-15)

Required evidence before device integration:
- [x] Pinned Linux 5.10 source and beryllium defconfig verified.
- [x] KVM relocation backport applies cleanly.
- [x] `beryllium_defconfig` completes with `CONFIG_EXT4_FS=y`.
- [x] `Image.gz` and `sdm845-xiaomi-beryllium.dtb` are generated and hashed.
- [x] No unverified tuning, filesystem, or memory-management feature is mixed in.

## Gate 1 — Identify the target ROM

For each ROM, record:
- ROM name, version/build date, Android version and security patch.
- Current kernel release (`uname -a`) and source provenance if known.
- Boot image layout, header version, page size, base/offset/cmdline fields.
- Whether the device uses A/B slots.
- Whether system is physical or logical/dynamic.
- Exact system filesystem type and mount options from the active fstab.

Do not assume all ROMs using Linux 4.9 have the same vendor interface or boot
image layout.

## Gate 2 — ext4 system baseline

Confirm from the actual ROM image/device:
- The active fstab entry for system points to the expected block/logical device.
- Filesystem type is ext4 and required ext4 features are supported by this
  kernel configuration.
- ext4 is built in (`CONFIG_EXT4_FS=y`), not a module unavailable at first mount.
- Required block, device-mapper (if applicable), crypto and fs dependencies
  needed by that ROM are available before first-stage mount.
- First-stage init can discover and mount the system partition with this kernel.
- Vendor modules and symbols are compatible with the 5.10 kernel ABI; do not
  assume 4.9 vendor modules can be loaded unchanged.

## Gate 3 — Boot chain and device tree

Compare and validate:
- Boot image header and ramdisk preservation/repacking.
- DTB placement and format; DTBO overlay requirements.
- Kernel command line and bootconfig arguments.
- Vendor ramdisk / first-stage init expectations.
- Recovery installation path and a tested rollback to the original boot image.

Do not flash until a recoverable backup and restore path are confirmed.

## Gate 4 — First boot evidence

Capture:
- Full serial/logcat or recovery/kernel logs from boot attempt.
- `dmesg` from successful boot.
- Mount table proving system mounted as ext4.
- Android userspace startup, storage, touch, display, audio, Wi-Fi, modem,
  sensors, charging and thermal behavior.
- Suspend/resume and reboot behavior.

A build artifact is not a boot pass. A boot pass is specific to the exact ROM
version and device tested.

## Status template

| ROM / build | Current kernel | system FS | Build | Boot | Evidence |
|---|---|---|---|---|---|
| Not selected | Linux 4.9 target | ext4 target | BUILD PASS (#26) | NOT TESTED | Awaiting exact ROM/build and boot/fstab evidence |

## Later stages

Only after ext4 first-stage mount and a stable boot pass:
1. Evaluate EROFS as a separate filesystem configuration.
2. Audit logical/dynamic partition metadata and required device-mapper targets.
3. Validate each ROM independently.
4. Add optional tuning/features only after kernel interfaces and thermal safety
   are validated.


### Gate 0 CI record

- Source audit #23: `49617678215` — SUCCESS.
- Build #26: `49617678203` — SUCCESS, commit `26040e473efb18c7c635b990f8a4dfa6be2d9fac`.
- Artifact ID: `16917322539`; Image.gz and beryllium DTB checksums verified.
- Generated config confirms `CONFIG_EXT4_FS=y`; EROFS remains disabled.

Gate 0 is a build pass only. Gates 1–4 remain pending until a specific Linux
4.9 ROM is identified and tested on physical POCO F1. The target is per-ROM
compatibility, not a blanket claim for all ROMs.
