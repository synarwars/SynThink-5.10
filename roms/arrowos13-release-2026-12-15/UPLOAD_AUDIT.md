# Arrosos13 uploaded ZIP — static boot audit

Audit date: 2026-12-15  
Input: user-uploaded `arrowos.zip` (the same bytes are identified by SHA-256 below).

## Input identity and archive integrity

- Size: 34,681,579 bytes
- SHA-256: `679d3f6f860628d770bc15411174af0baebaf7922aa0c9a2f3a02ce7848da77d`
- ZIP entries: 6
- ZIP CRC/integrity test: PASS

Archive members:
| Member | Size |
|---|---:|
| `boot-4.9-gua.img` | 67,108,864 bytes |
| `boot.img` | 67,092,480 bytes |
| `system.transfer.list` | 7,952 bytes |
| `system_ext.transfer.list` | 2,127 bytes |
| `vbmeta.img` | 4,096 bytes |
| `vendor.transfer.list` | 3,481 bytes |

This ZIP is a boot/evidence bundle plus transfer-list metadata, **not a complete ROM image set**. It does not contain `system.new.dat`, `system.new.dat.br`, `vendor.new.dat`, `vendor.new.dat.br`, `system.img`, `vendor.img`, `super.img`, or a payload image. The transfer lists describe block update operations but the corresponding partition data is absent. Therefore system/vendor contents cannot be reconstructed from this archive.

## Boot image findings

Both images have Android boot image magic `ANDROID!`, page size 4096 and boot header version 1. Both embed a gzip-compressed ARM64 kernel followed by an appended FDT/DTB.

| Field | `boot.img` | `boot-4.9-gua.img` |
|---|---|---|
| Image size | 67,092,480 | 67,108,864 |
| Kernel payload size | 22,779,258 | 16,749,844 |
| Ramdisk payload size | 1,364,576 | 1,362,149 |
| Kernel release string | `4.9.337-Etude-Op.13-No.2-g7c7048d2` | `4.9.337-SynThink` |
| Ramdisk gzip output | 3,029,760 bytes | 3,030,432 bytes |
| DTB FDT total size | 407,027 bytes | 446,385 bytes |
| DTB SHA-256 | `de090ad500d9fa00ca77a49192a9b194e029f45aebadec8c6455d3e16bcd4b49` | `46f091ab0a75423c1f0d776afc1b0f27d06e051dad5ec2c360a6fb3acca44801` |
| DTB model/compatible strings | `Qualcomm Technologies, Inc. SDM845 QRD`; `qcom,sdm845-qrd` | `Xiaomi Technologies, Inc. Beryllium P2 v2.1`; `qcom,sdm845-mtp` |

Kernel release strings are extracted from the decompressed kernel payload. They identify both images as Linux 4.9.337, not 5.10.

**Important DTB mismatch/risk:** the DTB appended to `boot.img` identifies the generic SDM845 QRD platform, while `boot-4.9-gua.img` carries a Beryllium P2 v2.1 model string. Do not reuse the generic QRD DTB blindly for a POCO F1 5.10 boot image. The Beryllium DTB is the more device-specific reference in this bundle, but it still requires comparison against the pinned 5.10 DTS/DTB and physical board behavior.

Both ramdisks were decompressed and their cpio archives listed/extracted. The primary ramdisk contains `init`, `fstab.qcom`, and minimal ramdisk directories. The SynThink boot ramdisk additionally has `fstab.tuna` and `init.tuna.rc`; these are not a substitute for vendor partition contents.

## Filesystem and first-stage mount evidence

The `boot.img` ramdisk `fstab.qcom` explicitly declares:
- `/dev/block/by-name/system` -> `/system`, type `ext4`, `ro,barrier=1,discard`, `wait,first_stage_mount`.
- `/dev/block/by-name/cust` -> `/system_ext`, type `ext4`, `ro,barrier=1,discard`, `wait,first_stage_mount`.
- `/dev/block/by-name/vendor` -> `/vendor`, type `ext4`, `ro,barrier=1,discard`, `wait,first_stage_mount`.

This is direct evidence of the filesystem and first-stage mount configuration **declared by this boot ramdisk**. It does not prove the actual on-device partition table, current mounted filesystem, or that the absent system/vendor partition images use ext4. Physical device or partition image evidence is still needed to confirm actual runtime mapping.

The boot command line includes Qualcomm serial console settings, `androidboot.hardware=qcom`, `androidboot.boot_devices=soc/1d84000.ufshc`, and `buildvariant=user`.

## What remains unavailable from this upload

- System, system_ext and vendor filesystem contents.
- Vendor `fstab` variants and complete first-stage init configuration.
- Vendor kernel modules, `modules.load*`, firmware inventory and module ABI.
- Complete partition table / logical partition metadata and actual block device sizes.
- DTBO image and boot-chain verification policy details beyond the raw 4 KiB vbmeta header.
- Runtime mount proof, boot logs and physical boot evidence.

## Implications for Linux 5.10 bring-up

1. Keep system ext4 as the first boot target; the boot ramdisk explicitly configures ext4 first-stage mounts.
2. Keep the Android boot header/ramdisk integration compatible with this ROM; both supplied images are header v1 with 4 KiB pages.
3. Use the Beryllium-specific DTB/DTS as the device reference; audit its differences against the 5.10 Beryllium DTS before packaging. Do not copy the generic QRD DTB.
4. Do not assume Linux 4.9 vendor modules will load on 5.10. Their absence from this ZIP means the module ABI audit is still blocked.
5. Do not attempt to reconstruct or flash system/vendor using transfer lists without the matching block data files.
6. No ROM-specific flashable ZIP is approved yet. Preserve a full backup and rollback path before any physical boot test.

## Status

- ZIP integrity: PASS.
- Boot image headers and ramdisks: INSPECTED.
- Linux 4.9.337 kernel identity: CONFIRMED for both boot images.
- Declared system/system_ext/vendor ext4 first-stage mounts: CONFIRMED in boot.img fstab.
- Beryllium DTB reference: FOUND in `boot-4.9-gua.img`.
- Actual partition map and runtime ext4: NOT VERIFIED.
- Vendor modules/firmware ABI: NOT AVAILABLE.
- Linux 5.10 physical boot: NOT TESTED.


## Additional identifiers and binary digests

- `boot.img` SHA-256: `40aa0fc9aa015793eddc6153b32794bdc88004ea3b2507cfe40971d68c7c8682`.
- `boot-4.9-gua.img` SHA-256: `7ee552be8c2351a096c908ea99bf55dcf75a2b75fbf5509343a980aff5b68f5e`.
- `vbmeta.img` SHA-256: `c02468648b0842475ee9c3211afd8465bee63924be64eafe91672e23eb63d653`.
- Both boot ramdisks contain `system/etc/ramdisk/build.prop` declaring device `beryllium`, model `POCO F1`, Android release `13`, SDK `33`, and bootimage build date `Sun Jun 22 09:53:55 UTC 2025` (incremental `eng.dheera.20250622.095634`). The bootimage fingerprint property is `Xiaomi/beryllium/beryllium:10/QKQ1.190828.002/V12.0.3.0.QEJMIXM:user/release-keys`; treat this as a bootimage property, not proof of the full ROM's active build fingerprint.
- The raw vbmeta header identifies AVB version 1.0 and release string `avbtool 1.2.0`. No full AVB descriptor/chain audit is claimed because avbtool is not available in this inspection environment.
- The `fstab.qcom` also lists userdata as ext4 and f2fs alternatives, and cache as ext4 and f2fs alternatives. These are candidate fstab entries, not proof of the active runtime filesystem for those partitions.
