# ArrowOS 13 ROM Compatibility Audit — POCO F1 / Beryllium

Audit workflow: [run #33](https://github.com/synarwars/SynThink-5.10/actions/runs/49666658601)  
Run conclusion: SUCCESS  
Artifact: `ArrowOS13-beryllium-ROM-vendor-audit`  
Artifact SHA-256: `0addcd660551144bd43d90d10bec9ad3e447adcc8586101f1ec144961126a70d`  
ROM archive: `source-romarrow13.zip`  
ROM archive SHA-256: `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`  
Audit date: 2026-12-15

## Verified boot and partition baseline

- ROM ZIP CRC validation passed; archive contains nine entries and about 1.17 GB uncompressed.
- Main `boot.img`: Android boot image v1, 4096-byte page size, gzip kernel, 1.36 MB compressed ramdisk, appended Qualcomm DTB tail.
- Embedded kernel: `4.9.337-Etude-Op.13-No.2-g7c7048d2`; Android release 13 / SDK 33.
- Kernel command line identifies UFS boot device `soc/1d84000.ufshc`.
- `vbmeta.img` is 4096 bytes and has AVB0 magic.
- ZIP has no standalone `dtbo.img`, `vendor_boot.img`, `system.img`, `vendor.img`, or super image. It contains `system.new.dat.br`, `system_ext.new.dat.br`, `vendor.new.dat.br` and transfer lists.
- Ramdisk `fstab.qcom` has EXT4/F2FS alternatives for userdata with `fileencryption=ice`; system, system_ext and vendor are EXT4 first-stage mounts.
- The boot image contains 17 appended DTBs. Five are Beryllium board variants: P2 v2.1, P1 v2.1, MP v2.1, P0 v2, and P0 v2.1. The rest are other SDM845 boards and must not be selected for this device. The current 5.10 DTS board ID `<69 0>` maps to MP v2.1 only; it is not a universal DTB for P0/P1/P2 revisions. Preserve the distinct board IDs and validate the actual phone revision before selecting the DTB.

## Critical touchscreen and panel findings

The five Beryllium DTBs were decoded. Each contains both touchscreen nodes under the active GENI I2C controller at `0xa98000`:

### Novatek path

- Node: `novatek@62`, I2C address `0x62`.
- Compatible: `novatek,NVT-ts` (legacy vendor compatible; not `novatek,nt36525`).
- IRQ GPIO 31 and reset GPIO 32 are described by the node's GPIO properties.
- Two firmware variants are referenced: `novatek_nt36672_e10_hw01.fw` and `novatek_nt36672_e10_hw02.fw`.
- Supplies: VDDIO, LAB and IBB; active/suspend pinctrl states are present.

### FocalTech path

- Node: `focaltech@38`, I2C address `0x38`.
- Compatible: `focaltech,focal` (vendor-specific compatible; not the upstream `focaltech,ft8719` string).
- IRQ GPIO 31 and reset GPIO 32; maximum 10 touches; display coordinate range 0..1080 x 0..2246.
- Project name `e10`; lockdown-info address `0x1fa0`; timeout-read-reg 1000 ms; cutoff-power property.
- Supplies: VDDIO, LAB and IBB; active/suspend pinctrl states are present.

### Panel alternatives in the Beryllium DTBs

The DTBs contain these DSI panel definitions:
- Tianma RM69299 command mode, 1080x2248.
- Tianma NT36672A video mode, 1080x2246.
- EBBG FT8716 video mode, 1080x2160.
- EBBG FT8719 video mode, 1080x2246.

These are alternative board/display definitions, not four displays to enable simultaneously. The 5.10 port must preserve correct panel detection/selection and power sequencing. The selected 5.10.3 branch's current single Tianma DTS is not enough to cover all five ROM Beryllium DTBs.

**Important driver-port implication:** The current 5.10 tree's NT36xxx driver and its `novatek,nt36672a` compatible patch are not by themselves proof of compatibility with the ROM's `novatek,NVT-ts` binding or its firmware/config format. Likewise, EDT FT5x06 support is not a drop-in match for the ROM's `focaltech,focal` vendor driver contract. Port and test the actual required behavior, compatible strings, firmware handling, GPIOs, regulators and panel coupling before marking either panel family complete.

## Vendor modules and firmware inventory

- Audit did not find a populated `/vendor/lib/modules`, `/vendor_dlkm/lib/modules`, `/odm_dlkm/lib/modules`, `/system/lib/modules`, or `/system_dlkm/etc/modules.load` inventory in this ROM payload.
- No external vendor `.ko` files were identified in the audited module locations. This suggests the original 4.9 build carries many drivers built-in; it does **not** mean the replacement 5.10 kernel can omit those drivers.
- The audited firmware image exposes Adreno 630 files including `a630_gmu.bin`, `a630_sqe.fw` and `a630_zap.*`, plus IPA firmware. Verify exact firmware paths, hashes and the 5.10 KGSL/GMU request names before GPU validation.
- The two Novatek firmware names referenced by the DTB were not found in the audited `/firmware` listing. Their actual runtime source/path must be found in the original vendor driver/firmware package or confirmed as built-in/embedded; do not assume they are present.

## Android memory and scheduling userspace contract

- Android userspace has a dedicated `lmkd` service (`/system/bin/lmkd`) with reinitialization properties for PSI stalls, thrashing limits, swap utilization and file cache thresholds.
- Cgroup inventory includes blkio, cpu, cpuset and memory v1 controllers, plus cgroup v2 freezer.
- Ramdisk fstab configures zram swap with `zramsize=3221225472` (3 GiB), `max_comp_streams=8`, and `zram_backingdev_size=512M`.
- This is a userspace LMKD + kernel memory/cgroup/PSI + zram contract. Do not replace it blindly with Simple LMK or a custom killer. First preserve PSI, memcg, swap/zram and scheduler interfaces, then benchmark pressure/reclaim and stutter behavior on device.
- The ROM also relies on `blkio` cgroup and writes BFQ weight settings, so BFQ group scheduling support must be validated against the actual selected 5.10 Kconfig and blkcg behavior.

## Status and remaining gates

- [x] ROM archive CRC and SHA-256 verified.
- [x] Main boot image header, page size, ramdisk and command line inspected.
- [x] AVB vbmeta header inspected.
- [x] All 17 appended DTBs inventoried; five Beryllium board variants identified.
- [x] Beryllium NVT + FocalTech touchscreen nodes and four panel definitions decoded.
- [x] Vendor/system partition reconstruction and module-directory inventory completed.
- [x] LMKD, cgroup and zram userspace contract extracted.
- [ ] Compare all five Beryllium DTBs against 5.10 DTS/DTB output and preserve board IDs/reserved memory.
- [ ] Port/validate both ROM touchscreen driver contracts (NVT and FocalTech) and the matching panel variants.
- [ ] Locate and verify both NVT firmware files.
- [ ] Audit KGSL/GMU firmware ABI and power/thermal interfaces.
- [ ] Audit complete vendor HAL/service dependencies against kernel drivers and exported sysfs/proc interfaces.
- [ ] Boot and runtime test on physical Beryllium.

A green ROM-audit workflow validates extraction and analysis tooling only. It does not validate the new kernel build or boot.


## Five-variant DTB implementation plan

The five Beryllium entries are not interchangeable and must all be supported:
- P0 v2: board-id 60, msm-id 321/0x20000
- P0 v2.1: board-id 60, msm-id 321/0x20001
- P1 v2.1: board-id 61, msm-id 321/0x20001
- P2 v2.1: board-id 62, msm-id 321/0x20001
- MP v2.1: board-id 69, msm-id 321/0x20001

The current selected 5.10 DTS only describes MP v2.1. A single compiled DTB is therefore not an acceptable final result. Full board identity must include both `qcom,board-id` and `qcom,msm-id`; P0 v2 and P0 v2.1 share board-id 60 but use different MSM IDs. The four panel alternatives (Tianma RM69299, Tianma NT36672A, EBBG FT8716, EBBG FT8719) are a separate selection dimension, not four more board revisions.

The detailed port layout, source references, CI gates and remaining status are tracked in [BERYLLIUM_DTB_MATRIX.md](bringup/BERYLLIUM_DTB_MATRIX.md). The Qualcomm downstream reference DTS files are being used to recover board identity and hardware deltas, not copied verbatim into upstream-style 5.10 because their vendor-only include dependencies are incompatible.

**Current gate:** all-five DTS source port and CI compilation are not yet implemented. Do not flash the existing MP v2.1-only DTB to other Beryllium revisions.
