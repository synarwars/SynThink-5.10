# Per-ROM compatibility records

This directory tracks the exact Android ROM builds targeted by SynThink Linux
5.10 on POCO F1 (beryllium). Compatibility is assessed per ROM build; never
assume that all ROMs using Linux 4.9 share the same boot chain or vendor ABI.

## Workflow

1. Copy `templates/ROM_PROFILE.md` into a new profile named for the ROM and
   build identifier.
2. Record the original boot image, ramdisk, active fstab, first-stage init,
   system partition layout, DTB/DTBO and vendor module evidence.
3. Confirm system is ext4 and all first-stage mount dependencies are built in
   or otherwise available before system mount.
4. Compare boot image header, offsets, cmdline/bootconfig, ramdisk and DTB
   handling with the SynThink packaging method.
5. Identify 4.9 vendor modules and their symbol/ABI dependencies. Do not assume
   binary modules can be reused with 5.10.
6. Define a recovery/rollback method before attempting a flash.
7. Record boot logs and proof of system mounted as ext4 after physical testing.

## Status meanings

- `UNKNOWN`: ROM/build not yet identified or evidence missing.
- `AUDIT IN PROGRESS`: images and configuration are being inspected.
- `READY FOR DEVICE TEST`: static compatibility review is complete; this is
  not a boot success.
- `BOOT PASS`: physical POCO F1 boot, system ext4 mount and basic hardware
  checks passed for this exact ROM build.
- `FAIL`: include exact stage, logs and recovery result.

No ROM profile is marked compatible until it has device evidence.

## Current project baseline — 2026-12-15

The kernel-side prerequisite is now BUILD PASS on Linux 5.10: Source audit #23 and Build #26 passed, with ext4 and JBD2 built in and EROFS disabled. The generated configuration also contains DM crypt/verity and common filesystem encryption/verification options. See docs/ROM_4.9_COMPATIBILITY.md for the exact config audit and docs/DEVELOPMENT_STATUS.md for run IDs and artifact checksums.

No target ROM profile exists yet because no exact ROM name/build or ROM image has been selected. Do not create a generic compatibility claim. The next profile must be based on one actual Linux 4.9 beryllium ROM and its boot image/ramdisk, active fstab, first-stage init, partition metadata, DTB/DTBO and vendor modules. Until those files are inspected, profile status remains UNKNOWN and device boot remains NOT TESTED.


## User-supplied ArrowOS reference — audit in progress

A ROM reference was supplied from [SynThink-5.15 release SourceArrow](https://github.com/synarwars/SynThink-5.15/releases/tag/SourceArrow). Its project README identifies ArrowOS Extended Android 13 for POCO F1, updated 22 June 2025, and records a System-Ext recovery requirement. GitHub lists an attached `arrowos.zip` asset of 34,681,579 bytes with SHA-256 `679d3f6f860628d770bc15411174af0baebaf7922aa0c9a2f3a02ce7848da77d`.

A dedicated profile is recorded at [roms/arrowos-extended-android13-2025-06-22/README.md](arrowos-extended-android13-2025-06-22/README.md). The 34.7 MB asset's contents are not yet inspected; do not treat it as the complete ROM ZIP or infer boot.img/fstab/partition facts from the release label. Confirm the exact currently installed ROM and its Linux 4.9 kernel before treating this reference as the active target.


## New source-ROM release — Arrosos13 (2026-12-15)

The user supplied [release Arrosos13](https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13) as the source ROM for the next compatibility audit. GitHub metadata identifies asset `source-romarrow13.zip` (1,166,800,305 bytes; SHA-256 `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`). See [the dedicated profile](arrowos13-release-2026-12-15/README.md).

The asset metadata is confirmed, but the ZIP bytes and contents are not yet inspected. No claim is made about archive integrity, boot.img, fstab, DTBO, partition mapping, vendor modules or system filesystem. The source-audit workflow passing does not inspect release binaries. The next step is to obtain readable archive bytes, list and test the ZIP, then inspect boot-chain and ext4 dependencies. Preserve system ext4 as the first target and do not proceed to optional CPU/GPU/thermal tuning before this gate.


## Automated release ZIP download and audit

A manual workflow now downloads a selected asset from a GitHub Release, validates size and available SHA-256 digest, checks ZIP CRC integrity, inventories members and inspects Android boot header metadata. It then uploads the original ZIP as a downloadable Actions artifact (7-day retention) and the audit report (30-day retention). See [the Arrosos13 profile](arrowos13-release-2026-12-15/README.md) for instructions and limitations. The workflow defaults to tag `Arrosos13` and asset `source-romarrow13.zip`; it does not overwrite or modify the release asset.
