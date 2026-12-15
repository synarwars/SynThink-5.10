# ArrowOS Extended Android 13 — Beryllium ROM reference

Status: **AUDIT IN PROGRESS — NOT BOOT-VERIFIED**

## Source supplied for this project

- User-provided reference repository: https://github.com/synarwars/SynThink-5.15
- Release: https://github.com/synarwars/SynThink-5.15/releases/tag/SourceArrow
- Release tag: `SourceArrow`
- Release name: `Arrowos13`
- Uploaded asset: `arrowos.zip`
- Asset size reported by GitHub: 34,681,579 bytes
- GitHub-reported SHA-256: `679d3f6f860628d770bc15411174af0baebaf7922aa0c9a2f3a02ce7848da77d`
- Reference project identifies the ROM as ArrowOS Extended Android 13 for POCO F1 / Beryllium, updated 22 June 2025, June security patch, signed build, KSU Next included.
- The reference project records a **System-Ext recovery** requirement.

The supplied asset is only 34.7 MB. Its archive contents have not yet been inspected, so it is not assumed to be the complete installable ROM ZIP. The release metadata and reference README are leads, not image-level proof.

## Compatibility objective

Use this ROM material as a reference while preserving the actual SynThink 5.10 goal: boot Linux 5.10 on the user's POCO F1 ROM environment that currently uses Linux 4.9. Do not silently replace that requirement with a generic ArrowOS target. Confirm the exact currently installed ROM/build and `uname -a` before treating this profile as the definitive active-ROM profile.

The first filesystem/partition stage remains **system ext4**. System-Ext recovery is a separate partition/recovery detail; it does not itself prove that `/system` is ext4 or establish a system partition mapping.

## Evidence still required

- Inspect `arrowos.zip` manifest and identify exactly what the 34.7 MB archive contains.
- Obtain the complete ROM ZIP or extracted ROM images from the same exact build.
- Extract and inspect `boot.img`, `dtbo.img`, `vbmeta.img` if present, vendor image/tree, and partition metadata.
- Read active `vendor/etc/fstab*`, init rc files, modules.load lists, firmware inventory and relevant SELinux policy.
- Record boot image header/version, page size, cmdline, bootconfig, offsets, ramdisk compression and DTB placement.
- Verify actual `/system` filesystem type and block/logical device mapping.
- Inventory Linux 4.9 vendor modules and determine which drivers/interfaces must be ported or rebuilt for Linux 5.10. Do not assume 4.9 binary modules are loadable on 5.10.
- Define a tested recovery path using the original boot image before any flash attempt.

## Acceptance gates

1. Archive manifest and ROM build identity confirmed.
2. System-ext / system partition map and ext4 mount requirements confirmed from images/device.
3. Boot image, ramdisk, DTB/DTBO and vendor module integration reviewed.
4. Package can be generated and statically checked without overwriting unverified partitions.
5. Physical POCO F1 boot succeeds, Android userspace starts, and mount output proves system is ext4.
6. Basic display, touch, storage, charging, radio and suspend/resume checks pass.

A successful Linux 5.10 CI build is only **BUILD PASS**. This ROM remains **NOT BOOT TESTED** until physical-device evidence is recorded.
