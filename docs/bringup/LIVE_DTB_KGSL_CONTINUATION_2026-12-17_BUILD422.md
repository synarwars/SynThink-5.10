# Live continuation — Build 422 and ROM audit run

Updated: 2026-12-17

## Confirmed CI state

- Linux 5.10 Build #422: PASS — https://github.com/synarwars/SynThink-5.10/actions/runs/50072537638
- Beryllium patch validation run #180: PASS — https://github.com/synarwars/SynThink-5.10/actions/runs/50072537709
- ArrowOS ROM / firmware / Linux 4.9 reference audit run #50: queued — https://github.com/synarwars/SynThink-5.10/actions/runs/50075288383
- Build #422 diagnostic artifact: `SynThink-5.10-beryllium-build-diagnostics`, artifact id `17125946665`, SHA-256 `e49aadd8fd66429e7b50196ef94f7d0255357e4d4ff8e842dfb5fc5ca876a286`.

## DTB evidence from Build #422 log

All five Beryllium board identity tuples passed:
- P0 v2: board `0x3c`, MSM `141/20000`
- P0 v2.1: board `0x3c`, MSM `141/20001`
- P1 v2.1: board `0x3d`, MSM `141/20001`
- P2 v2.1: board `0x44`, MSM `141/20001`
- MP v2.1: board `0x45`, MSM `141/20001`

P0 v2-only SPMI/SMMU/GCC revision deltas were confirmed isolated. The matrix gate reports all five tuples match the currently registered ArrowOS 4.9 reference values. This is identity verification, not a complete node-by-node FDT semantic equivalence or physical boot test. The older screenshot's P2 `0x3e` remains a provenance discrepancy to resolve against exact boot/FDT bytes.

## KGSL hard blocker from Build #422

The staged rebaseexp KGSL closure report is concrete:
- 8 donor Kconfig symbols referenced; 1 missing target declaration: `CONFIG_MSM_SUBSYSTEM_RESTART`.
- 56 object references inspected; 1 composite target recognized; 0 unresolved donor object source files.
- One real SSR API call site: `drivers/gpu/msm/adreno.c:143` calls `subsystem_get(name)`.
- Target 5.10.3 lacks `MSM_SUBSYSTEM_RESTART`, `MSM_PIL`, the SSR public header, SSR implementation and PIL implementation.

This confirms the first dependency group to port is the complete Qualcomm SSR/PIL subsystem framework, not a dummy symbol or stub. Port the public headers, implementation objects, Kconfig/Makefile graph, tracepoints and transitive QMI/SMEM/firmware/memory dependencies from the pinned 5.10.246 reference, reconcile them with the exact 5.10.3 target, compile SSR/PIL independently, then integrate KGSL. Keep KGSL disabled until this is complete.

Other KGSL prerequisites remain: ION/DMA-BUF UAPI, SMMU/IOMMU, GMU/HFI, RPMh, regulators/clocks/GDSC, interconnect/LLCC, reserved memory, firmware names and vendor userspace ABI.

## Kernel build quality

- Compiler warning inventory: 63 warnings, 0 errors. Warnings are recorded, not suppressed.
- BakaSU v4.2.0-rc3 sources were part of the successful kernel build (build log shows `KSU_VERSION_FULL="BakaSU-v4.2.0-rc3-239e1e88"`). This proves compilation of the configured in-kernel BakaSU implementation, not runtime root-manager compatibility.
- LZ4 v1.10.0 upstream API/call-site audit passed. This is not a wholesale replacement of every in-kernel LZ4 implementation.

## New ROM audit extension

Commit `e0f5047f3c6e4a83f1de94661f69110ea5e7e4be` extends the ArrowOS audit workflow to:
- download the supplied MIUI Beryllium firmware ZIP and verify its published SHA-256;
- inventory its archive members without flashing it;
- download the supplied `boot-4.9-gua.img` and verify its published SHA-256;
- compare that Linux 4.9 boot image against boot images extracted from ArrowOS, including embedded kernel config, kernel version, ramdisk/fstab and appended FDT metadata;
- upload the reference inventory and comparison report.

The workflow is now queued. Binary contents remain unverified until that run completes and its artifacts are inspected.

## Release / safety gates still open

- Full semantic DTB comparison against exact ROM-selected FDTs and proof of the bootloader's selected board tuple.
- Complete SSR/PIL and KGSL dependency port, compile, and runtime Adreno 630 validation.
- Recovery ZIP payload must be built only after the ArrowOS audit determines the actual boot payload layout and AVB/DTB handling. Validate installer device guard, boot-only write scope, backup/restore and zip integrity.
- Physical POCO F1 boot and tests for panel/touch, GPU, camera, USB/transfer/charging, thermal, suspend/resume, memory pressure and stutter.
- Runtime Magisk/BakaSU/Resukisu manager checks.

Build #422 is a successful CI kernel build, not a certified bootable recovery package.
