# Continuation checkpoint — Build #338 and KGSL dependency audit

Date: 2026-12-16 22:35 UTC  
Branch: `main`  
Framework commit: `9d3be35e655f3174d57ebf154d57a9ef093fa163`

## Verified CI

- Kernel build #338: **success** — https://github.com/synarwars/SynThink-5.10/actions/runs/49920880017
- Patch validation #105: **success** — https://github.com/synarwars/SynThink-5.10/actions/runs/49920886795
- Build job completed all steps: source/toolchain setup, donor staging, kernel compile, compiler warning inventory, config/output/checksum checks, and available Beryllium DTB identity check.
- Diagnostics artifact: `SynThink-5.10-beryllium-build-diagnostics`, artifact ID `17057365233`, 175,731,947 bytes; expires 2026-12-30.
- Build output is still a diagnostics bundle with uncompressed ARM64 Image, vmlinux, config, modules inventory and one MP v2.1 DTB. `Image.gz`, boot.img assembly and recovery ZIP are not produced.

## New KGSL donor dependency audit

The CI scan stages all 105 donor files byte-for-byte and scans 103 C/header sources. It finds 94 distinct kernel-style includes, of which 12 are absent from the pinned Linux 5.10 tree:

- `dt-bindings/regulator/qcom,rpmh-regulator-levels.h`
- `linux/clk/qcom.h`
- `linux/mailbox/qmp.h`
- `linux/msm_kgsl.h`
- `linux/qtee_shmbridge.h`
- `soc/qcom/boot_stats.h`
- `soc/qcom/minidump.h`
- `soc/qcom/msm_performance.h`
- `soc/qcom/secure_buffer.h`
- `soc/qcom/subsystem_restart.h`
- `uapi/linux/msm_ion.h`
- `uapi/linux/msm_kgsl.h`

This inventory is a source-tree existence scan, not API compatibility proof. KGSL remains intentionally disabled. Next GPU stage is to map each missing API to the pinned 5.10 tree or a reviewed SDM845 5.10 implementation, then port ION/DMA-BUF ownership, SMMU, GMU/HFI, clocks/regulators/interconnect/LLCC, secure buffers and subsystem restart coherently. No placeholder headers and no false KGSL enablement.

## Existing subsystem gates remain open

- FTS FT5452/FT8719 and NVT: driver match/DT contracts are checked, but this is not a verified complete panel/controller binding or runtime test. FT5452 DT2W, separate gesture protocol handling, NVT power/reset/firmware contract, suspend/resume and DT2W/DT2S remain open.
- BakaSU v4.2.0-rc3 manual-hook source integration is staged and build prerequisites pass; runtime grant/revoke, manager install, Magisk coexistence, ramdisk preservation and ReSukiSU testing remain open.
- LZ4 v1.11.1 is still a call-site audit/backport-planning item; do not replace kernel `lib/lz4` with the standalone userspace project.
- Display/panel variants, all five ROM DTB variants, KGSL/GMU, camera/ISP, VIDC, complete USB/charging/PD/fuel-gauge, thermal/suspend, scheduler/stutter measurements and vendor-module ABI remain unverified.
- Linux 5.10 boot on the ArrowOS 13 Linux 4.9 ROM is not established by compilation. Audit/rebuild incompatible 4.9 vendor modules and verify exact boot image, ramdisk, cmdline, DTB/DTBO and firmware before device testing.

## Release gate

No flashable recovery ZIP is available yet. Do not package or label the current diagnostic Image as flash-ready. Required gates: complete board DTB matrix and boot image integration, module/firmware closure, packaging/install/uninstall/backup validation, successful CI on the release commit, and physical POCO F1 boot plus touch/display/GPU/camera/USB/charging/thermal/root/suspend-resume tests.

## Local directory

GitHub repository and Actions diagnostics were updated. No persistent local project checkout is mounted in this session, so a separate user-side/local directory has not been synchronized.