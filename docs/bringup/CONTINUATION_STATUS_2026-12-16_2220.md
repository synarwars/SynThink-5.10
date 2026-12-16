# SynThink 5.10 continuation checkpoint — 2026-12-16 22:20 UTC

## Latest verified CI

- Build #334: **SUCCESS** — https://github.com/synarwars/SynThink-5.10/actions/runs/49916336760
- Patch validation #103: **SUCCESS** — https://github.com/synarwars/SynThink-5.10/actions/runs/49916336424
- Build #332 previously failed because the donor KGSL source included missing `uapi/linux/msm_ion.h`.
- Build #334 succeeded only after the incomplete KGSL stack was explicitly kept disabled. This proves the pinned Linux 5.10 kernel core, current configuration, currently-built modules and the one available Beryllium DTB compile. It does **not** prove KGSL, boot compatibility, all board variants or runtime hardware.

## User-supplied rebaseexp.zip: inspected and confirmed as the KGSL donor

The archive in the repository root is the actual source selected for KGSL work:
- SHA-256: `551dc9770b09728628478fc9cb016bb4a4d622dd82652a99b87d327140faf26d`
- ZIP contains 1,131 entries.
- `gpu-msm/` contains the KGSL Kconfig, Makefile and 105 donor files staged byte-for-byte by the build workflow (103 C/header sources plus build metadata).
- It includes the Adreno A6xx and GMU/HFI source and SDM845 fragments including `qcom/sdm845-gpu.dtsi` and `qcom/sdm845-ion.dtsi`.
- The archive does **not** contain `include/uapi/linux/msm_ion.h` or the Linux ION core/header implementation. `gpu-msm/kgsl.c` directly includes both `<uapi/linux/msm_ion.h>` and `<linux/ion.h>`. The first missing header was the exact Build #332 compiler stop.
- The donor Kconfig selects `MSM_SUBSYSTEM_RESTART` and `TRACE_GPU_MEM`; its Makefile conditionally requires COMPAT, DEBUG_FS, ARM_SMMU and SYNC_FILE paths and uses many Qualcomm-specific clock, regulator, interconnect, LLCC, RPMh and firmware interfaces. Header presence alone is not sufficient to establish API compatibility.

## New audit automation committed

- `31d604e65bdcff30999457596452684650bcd5fa` — add a source-tree scanner for external headers referenced by the staged rebaseexp KGSL donor.
- `efe423d84dea07356fb3e97fa601ba2a597656dd` — run the dependency audit after staging donor sources and publish it in the Actions summary.
- `74fbc490f82e497bcb19979e09055ddfda8b92e9` — syntax-check the audit script and retain its report in build diagnostics.
- The commits trigger a new build and patch-validation run. Inspect the generated `kgsl-header-dependency-audit.md` before deciding the next header/API port.

## Confirmed and outstanding

- [x] Pinned Linux 5.10.3 source compiles in CI with KGSL intentionally disabled.
- [x] rebaseexp.zip checksum and donor layout verified.
- [x] Full donor KGSL directory staged byte-for-byte; donor source files are not rewritten.
- [x] CI now inventories external KGSL header dependencies and preserves the report.
- [ ] Port the required ION UAPI and allocator contract to this exact 5.10 target, or perform a reviewed dma-buf migration of all KGSL consumers. Do not create a fake header with placeholder structs.
- [ ] Resolve the donor's Kconfig, trace, subsystem restart, SMMU/IOMMU, GMU, clocks, regulators, interconnect, LLCC, firmware and memory dependencies.
- [ ] Reconcile the rebaseexp KGSL GPU/GMU DT nodes with upstream DRM/MSM so only one driver owns the overlapping GPU hardware resources.
- [ ] Compile KGSL and its A630/GMU objects in the pinned target and validate vendor ioctl ABI against the actual ArrowOS 13 userspace.
- [ ] Build/validate all five ROM DTB variants; current source builds only the main Beryllium DTB, four variants are explicitly deferred.
- [ ] FTS FT5452/FT8719 and NVT DT2W/DT2S require exact active-panel matching, firmware/power/IRQ wiring and physical testing.
- [ ] Camera/ISP/VIDC, complete USB-PD/charging, root runtime (BakaSU/KernelSU and Magisk boot image preservation), suspend/resume, thermal and stutter/performance tests remain open.
- [ ] Integrate exact ArrowOS 13 boot image/ramdisk/DTB/DTBO and produce a single recovery ZIP after all compile and packaging gates pass.
- [ ] Physical POCO F1 boot, touch, GPU, camera, charging, thermal and recovery validation remain mandatory.

## Compatibility and release statement

The target is Linux 5.10 on the POCO F1 while retaining the required Android 13 ArrowOS userspace/vendor environment from a Linux 4.9 ROM. This is a kernel replacement, not ABI compatibility for arbitrary Linux 4.9 modules. Every required vendor module must be rebuilt/replaced or otherwise proven compatible.

**Current release state: NOT FLASH-READY.** Build #334 is a green kernel-core build with KGSL gated off, not a complete device kernel and not a flashable ZIP.
