# Arrosos13 boot-critical compatibility closure — next engineering gate

Last updated: 2026-12-15

## Goal and safety boundary

Boot the pinned Beryllium Linux 5.10.3 kernel on the exact Arrosos13 Android 13 ROM whose existing boot/vendor environment is Linux 4.9. Preserve its ext4 first-stage mounts. Keep the Build #26 baseline immutable. This stage is audit and dependency closure only: do not modify ROM partitions, vendor firmware, or generate Image.gz/boot.img/flashable ZIP.

## Latest build evidence

- Build #165: [GitHub Actions run 49673989226](https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226), SUCCESS.
- Kernel source pin: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3).
- Outputs: `vmlinux`, Beryllium DTB, generated config, modules inventory and SHA256 manifest.
- FDT: board ID 0x45 / MP v2.1; MSM ID 0x141 / SDM845.
- Loadable module inventory: zero. Treat as built-in-only output, not as proof of complete hardware support.
- Build #165 did not generate Image.gz or boot package. Physical boot remains NOT TESTED.

## Confirmed ROM-side evidence

- Arrosos13 ramdisk fstab declares system, system_ext and vendor as ext4 first-stage mounts.
- ROM vendor fingerprint identifies POCO F1 / beryllium and Android 13 vendor userspace based on a MIUI Android 10 vendor fingerprint.
- Standard system/vendor DLKM/module paths were scanned; no external kernel module set was found in those standard locations.
- ROM DTB advertises Qualcomm KGSL, SDE/MDSS and vendor DSI interfaces; Build #26/#165 baseline uses upstream DRM/MSM DPU. These are distinct ABIs.
- ROM 4.9 legacy ION ABI differs from the newer donor UAPI in structure sizes and ioctl encodings. Existing KGSL audit also identifies one compat and six sparse ioctl gaps.

## Gate matrix

| Area | Current evidence | Status / required closure |
|---|---|---|
| Kernel compile | Build #165 full success | PASS (compile only) |
| Source pin | Linux 5.10.3 exact commit | PINNED |
| ext4 config | CONFIG_EXT4_FS=y in required config audit | CONFIGURED; runtime mount pending |
| Arrosos13 fstab | ext4 first-stage declarations parsed | STATIC PASS; runtime pending |
| Board identity | Build DTB MP v2.1 / ID 0x45 | Physical board ID UNKNOWN |
| Reserved memory | Comparison report generated | RANGE REVIEW REQUIRED |
| UFS/PHY/clocks | Source/config baseline exists | Probe and boot validation pending |
| DRM/DPU vs KGSL/SDE | Interface mismatch confirmed | BLOCKED for Android graphics |
| Legacy ION | ARM32/ARM64 ABI mismatch measured | BLOCKED; implementation required |
| KGSL compat/sparse | Seven ROM-vs-donor gaps recorded | BLOCKED; handler/usage resolution required |
| Touch NVT | NT36XXX config selected | CONFIGURED; physical probe pending |
| Touch FTS | No successful FTS inclusion/probe evidence | NOT VERIFIED |
| Tianma panel | NT36672A panel config selected | CONFIGURED; panel/DSI runtime pending |
| Thermal/CPU | Thermal and CPUFreq config selected | CONFIGURED; sensor/trip tests pending |
| USB/Type-C | DWC3 and Type-C options selected | CONFIGURED; role/transfer/charging tests pending |
| Camera/media/audio | Source and firmware inventory only | ABI/dependency closure pending |
| BakaSU | Exact release tag identified; no kernel code integrated | NOT INTEGRATED |
| Magisk | No boot ramdisk test | NOT TESTED |
| Image.gz | Explicitly deferred | NOT STARTED |
| Physical boot | No device test evidence | NOT TESTED |

## Next work packages (isolated, no bulk imports)

### A. Board and reserved-memory reconciliation

- Identify the physical board ID/revision from the handset or its original stock boot/DTB selection evidence.
- Compare the exact Arrosos13 appended FDT selected by the bootloader with the generated Beryllium DTB.
- Review all reserved-memory base/size/alignment pairs for TrustZone/QSEE, ADSP, CDSP, modem, WLAN, SLPI, MBA, Venus, SPSS, RMTFS and splash/framebuffer regions.
- Check overlaps, no-map/reusable flags, CMA placement, firmware-loader expectations and bootloader-owned regions.
- Do not change memory carveouts until exact range ownership is documented.

### B. First-stage storage and Android core

- Resolve UFS controller/PHY, clocks, resets, regulators, interconnect, SMMU and RPMh providers in Kconfig/Kbuild and DTS.
- Confirm ext4, journal, crypto, fscrypt, dm-verity and required device-mapper targets in the generated config.
- Audit Binder, ashmem/memfd, SELinux, namespaces, cgroups, PSI and init/vendor hooks against Arrosos13 expectations and Android 13 ACK delta.
- Verify no required early driver is only a missing external 4.9 module.

### C. Display, GPU and memory ABI

- Keep DRM/DPU and KGSL/SDE as separate candidate paths; compare vendor HWC/gralloc ioctl and sysfs dependencies.
- Finish KGSL native/compat/sparse ioctl analysis and provider closure (clocks, GMU, regulators, interconnect, SMMU, QMP/mailbox).
- Implement or explicitly replace the legacy ION contract only with correct semantics and tests for both ARM32 and ARM64.
- Do not enable secure/QTEE buffer paths without actual secure providers and firmware contract.

### D. Touch and panel

- Verify all supported Beryllium panel variants, including Tianma and any alternate panel, from the actual ROM DTB and panel IDs.
- Verify NVT and FTS driver source, Kconfig, Kbuild, DT compatible, firmware, IRQ/reset GPIO, pinctrl and regulator dependencies.
- Do not claim FTS support merely because a similarly named driver exists upstream.

### E. Power, USB and multimedia

- Verify TSENS sensors, PMIC thermal/ADC, cooling maps, battery/charger and thermal-engine interfaces.
- Trace DWC3/QMP PHY, Type-C role switching, extcon, USB gadget, charging and USB data transfer.
- Trace camera ICP/ISP, Venus/VIDC, FastRPC/CDSP, audio/ADSP, Wi-Fi/BT, modem and IPA firmware mount/init paths.
- Each subsystem needs a built-in/config closure report and later device logs/function tests.

### F. Root paths

- BakaSU v4.2.0-rc3 is the requested downstream ReSukiSU lineage. Use non-GKI Manual Hook, not GKI2 tracepoint redirect, for this custom Beryllium kernel.
- Audit exact release tree, hook sites and manager UAPI before a separate revertible patch series.
- Magisk remains a separate ramdisk/boot-image integration test. Do not claim simultaneous root paths without independent validation.

## Release gate

Do not resume Image.gz, repackaging or flashable ZIP until packages A–F have explicit pass/blocker records, the physical board ID and reserved-memory ranges are reconciled, and the boot-image/partition rollback plan is verified. Even after these static gates, a first boot is an experimental physical-device test with the original boot image preserved.

## References

- [Pinned target kernel source](https://github.com/pundiramit/linux/tree/8675b51ec28a3feafed4e230dd9f62f11b3d8903)
- [Arrosos13 ROM source release](https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13)
- [BakaSU v4.2.0-rc3](https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3)
- [BakaSU non-GKI integration guide](https://bakasu.org/guide/build)
- [AOSP Android common kernel documentation](https://source.android.com/docs/core/architecture/kernel/android-common)


## Reserved-memory reconciliation — 2026-12-15

Detailed range comparison is recorded in [RESERVED_MEMORY_RECONCILIATION.md](RESERVED_MEMORY_RECONCILIATION.md), using Boot Compatibility Audit #7 (run 49653499413, artifact 16933861045).

- Fourteen ROM/Build #26 reserved-memory regions have exact address+size matches.
- The ROM XBL region is 0x85d00000 + 0x200000; Build #26 reserves 0x85e00000 + 0x100000. The lower 1 MiB of the ROM declaration is not represented in the Build #26 range.
- The ROM removed_region spans 0x85fc0000 through 0x8a900000. Build #26's split reservations span 0x85fc0000 through 0x8ab00000, extending 2 MiB farther.
- ROM-only continuous-splash, ramdump-framebuffer and ramoops regions need ownership review. Build-only RMTFS reservation also needs ROM/firmware consumer reconciliation.
- These are cross-DTB differences, not proof of a runtime collision or proof that either map is correct. Actual board ID and bootloader/firmware memory map remain unknown.
- Decision: reserved-memory gate BLOCKED. No DT reservation was changed.

## Panel / touchscreen source audit — 2026-12-15

Detailed findings are recorded in [TOUCHSCREEN_PANEL_AUDIT.md](TOUCHSCREEN_PANEL_AUDIT.md).

- NVT NT36xxx source is present and CONFIG_TOUCHSCREEN_NT36XXX=y in the pinned Beryllium defconfig. Its chip table includes NT36672A, but its OF match is novatek,nt36525. The pinned Beryllium DTS uses that match with a TODO comment questioning the NT36672A variant. The ROM selected FDT uses novatek,NVT-ts, so exact ROM binding compatibility is not proven.
- The ROM selected FDT also advertises focaltech,focal. The pinned tree contains the generic EDT-FT5x06 FocalTech driver, but it is not enabled in beryllium_defconfig and its binding does not include focaltech,focal. No dedicated vendor FocalTech FTS driver was found in the pinned touchscreen directory.
- STMFTS is a separate STMicroelectronics driver, not FocalTech. Do not count it as FocalTech support.
- Decision: NVT is configured but not runtime verified; FocalTech support remains unproven. Physical panel/touch IC IDs are needed before any DTS or driver changes.


## Board/reserved-memory closure update — 2026-12-15

- Added `docs/BERYLLIUM_BOARD_RESERVED_MEMORY_AUDIT.md`.
- Confirmed static match: supplied Beryllium P2 v2.1 boot-4.9-gua DTB candidate and Build #165 Linux 5.10 DTB both report board ID (69,0) and MSM ID (321,0x20001). Physical handset-selected board/revision is still unknown; another supplied boot.img contains generic SDM845 QRD DTB and must not be assumed correct.
- Reviewed the XBL carveout change: 2 MiB at 0x85d00000 is corroborated by an upstream Beryllium-specific Linux patch describing later XBL firmware needing the extra MiB below the older 1 MiB reservation. The current SynThink patch changes the generic sdm845.dtsi node; upstream uses a Beryllium-specific override. Placement review remains open before changing the DTS.
- This only closes the XBL reference comparison. Full reserved-memory overlap, firmware load spans, TZ/QSEE, remoteproc, CMA and splash/framebuffer ownership remain unaccepted.
- No DTS/source/firmware/partition change was made in this audit update.


## Candidate patch status — 2026-12-15

- Main branch has a CI-only XBL reservation candidate matching the selected ROM MP v2.1 FDT and an NVT NT36672A compatible/schema candidate. These are not accepted until patch-format validation, kernel/DTB build and a new reserved-memory/compatible audit pass.
- Runs #173–#176 failed at the early patch-format step, not during kernel compilation. Corrected validation runs #177–#180 were pending at the latest check.
- Main build workflow now uses manual dispatch and pins the exact Linux source SHA to avoid repeated builds and branch drift.


## Device-specific XBL correction and fast patch gate — 2026-12-15

- Revised the main XBL patch to the upstream Beryllium-specific method: delete the generic xbl_mem node only from sdm845-xiaomi-beryllium.dts and add the 0x85d00000 + 0x200000 node there. The shared sdm845.dtsi remains unchanged.
- Added .github/workflows/beryllium-patch-check.yml on main. It fetches exact Linux 5.10.3 SHA, applies NVT + XBL patches, checks binding/DTS symbols, and asserts the generic SDM845 DTSI has no diff. This is a quick patch-validation gate, not a kernel compile or boot.
- Main kernel build remains manual-only and Image.gz remains deferred. A new full compile using the revised device-specific XBL patch must be manually dispatched after the lightweight patch gate passes.


## Latest source-stage verification — 2026-12-16

- Build #185 (run 49695319280) passed: `vmlinux` and the Beryllium DTB were compiled; the generated configuration includes ext4 and BakaSU Manual Hook. Image.gz was deliberately not generated.
- Source audit #455 (run 49695334474) passed source completeness, BakaSU preparation, GPU/Android ABI audit, AnyKernel3 validation and script/manifest checks.
- Full evidence and artifact digest are recorded in `docs/BUILD_185_SOURCE_STAGE_AUDIT.md`.
- These passes close the immediate source/build-script gate only. They do not close ROM 4.9 ABI, reserved-memory, panel/touch, graphics, firmware, boot-image or physical boot gates.

## Upstream touchscreen reference update — 2026-12-16

The upstream Beryllium touchscreen patch series provides a useful independent resource/panel reference: shared QUPv3/GPI-DMA/pinctrl setup, Tianma/Novatek NT36672A and EBBG/FocalTech FT8719 panel-specific controller nodes, and panel-linked sequencing for EBBG. The pinned target remains Linux 5.10.3, and ROM vendor strings differ. Keep the touchscreen gate PARTIALLY BLOCKED until actual panel/controller identity, exact compatibles, firmware and notifier/power sequencing are closed. See `docs/TOUCHSCREEN_PANEL_AUDIT.md`. No driver or DTS source was imported by this reference-only update.


## Generated DTB evidence from Build #185 — 2026-12-16

The Build #185 diagnostic artifact was downloaded and its actual DTB parsed:

- Board ID `(69,0)` and MSM ID `(321,0x20001)` match the previously identified Arrosos13 Beryllium P2 v2.1 DTB candidate.
- Beryllium-specific XBL reservation is present at `0x85d00000 + 0x200000` in the generated DTB; the build-time patch is no longer merely a source-level candidate.
- All 21 generated reserved-memory intervals with `reg` properties are pairwise non-overlapping in this DTB.
- This does not resolve ROM-vs-kernel range differences, firmware ownership, splash/framebuffer/ramoops, actual bootloader-selected appended FDT, or the physical handset's board revision.
- Full details and checksums: `docs/BERYLLIUM_BOARD_RESERVED_MEMORY_AUDIT.md`.

Updated gate: generated-DTB board identity and XBL output = STATIC PASS. Complete reserved-memory/firmware ownership = BLOCKED. Physical boot = NOT TESTED.


## Build #185 resolved-config gap review — 2026-12-16

The actual `kernel.config` from artifact 16954165149 was inspected; see `docs/BUILD_185_CONFIG_GAP_AUDIT.md`.

Confirmed configured: ext4/F2FS, Android Binder/ashmem, PSI/memcg/swap/zRAM, BakaSU Manual Hook, Qualcomm CPUFreq HW, generic thermal, DRM/MSM DSI, UFS/QCOM, and USB gadget/Type-C framework.

Material blockers or incomplete providers:
- Graphics: DRM/MSM is enabled, but the Arrosos13 vendor KGSL/SDE/legacy ION ABI remains a separate and currently blocked path. Do not assume DRM/MSM replaces KGSL.
- Thermal: generic thermal framework is enabled but `CONFIG_QCOM_TSENS` is unset; sensor and calibration closure remains open.
- USB: DWC3 gadget is enabled, but DWC3 host/dual-role and Qualcomm PMIC Type-C integration are not selected; OTG/host and charging are not closed.
- Charging: generic power_supply is enabled, but the actual Beryllium charger/gauge provider is not yet identified and validated.
- Camera: generic media/V4L2 symbols do not establish Qualcomm ISP/ICP, sensor, firmware or vendor camera ABI support.
- Touch: NVT is selected but not runtime verified; FTS is not selected and its vendor binding/notifier path remains unresolved.
- Root: BakaSU Manual Hook is configured; Magisk ramdisk and manager/root-grant behavior remain untested.

No configuration or driver changes were made from this gap review. Missing symbols must not be enabled blindly; each requires exact DTS, Kconfig/Kbuild, vendor 4.9 ABI, firmware and power/resource review.
