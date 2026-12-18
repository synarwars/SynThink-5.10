# SynThinkV1 build continuation — 2026-12-18

## Build #524 — CI PASS, package validated, NOT device-boot certified

- Workflow: https://github.com/synarwars/SynThink-5.10/actions/runs/50192308950
- Source commit: `48536ccc03f813b35131a666f7220aa1a301fdc6`
- Result: **SUCCESS**; all 17 build/validation steps completed successfully.
- Toolchain: pinned Neutron Clang; source: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`, Linux 5.10.3 target.
- LZ4 v1.10.0 source fetch and kernel consumer audit passed, but the in-tree kernel LZ4 implementation was NOT replaced/backported.
- Stable kernel outputs: ARM64 `vmlinux`, `Image`, deterministic `Image.gz`; six Beryllium DTB candidates; config/checksum/FDT structure checks passed.
- Build inventory: 709 built-in driver objects and 3 loadable SSR/PIL modules (per build-generated inventories).
- Compiler warning audit: 64 warnings (57 unused-code, 7 deprecated API), 0 error lines in stable build.
- AnyKernel3 recovery ZIP was created and passed ZIP integrity, embedded payload byte comparisons for `Image.gz` and all six DTBs, installer syntax and dump/write checks.
- ZIP SHA256: `3b98ac2967be3d32980b3615d2d366ace2633e4890b62deee60fbc8c6f5e807a`.
- Artifact: `SynThink-5.10-beryllium-build-diagnostics`, ID `17181900789`, includes the candidate ZIP and full diagnostics.
- This is a CI/package-validated candidate only. No claim of physical recovery flash or successful boot is made.

## Experimental KGSL — FAIL, isolated from stable package

- Experimental build stopped compiling `drivers/gpu/msm/kgsl_iommu.c`.
- Missing target 5.10 API contracts include `IOMMU_FAULT_TRANSLATION`, `IOMMU_FAULT_PERMISSION`, `IOMMU_FAULT_EXTERNAL`, transaction-stalled fault reasons, downstream `DOMAIN_ATTR_*` attributes and `qcom_scm_kgsl_set_smmu_aperture()`.
- No experimental KGSL ZIP was emitted. Production config correctly remains `CONFIG_QCOM_KGSL=n`; no `msm_kgsl.ko` is shipped.
- Next KGSL work: implement reviewed Linux 5.10 SMMU/IOMMU compatibility and SCM aperture contracts, then compile/link, validate firmware/PIL order, and only then build an experimental package. Do not enable KGSL by config-only changes.

## Touch / panel / gesture

- Static source audit passes for separated NVT NT36xxx, FT8719 and FT5452 gesture paths.
- Generic DTS intentionally enables neither NVT nor FTS wake path until controller/panel match is established.
- Open: ROM legacy compatibles `novatek,NVT-ts` and `focaltech,focal`, firmware-node mapping, active panel selection and exact regulator/reset/IRQ wiring.
- FT8719 is compiled as a capability but not proven selected as active panel. DT2W runtime remains untested. DT2S is an Android display-on policy and is not delivered by kernel DT2W code alone.

## DTB / Linux 4.9 ROM compatibility

- ArrowOS 13 Beryllium Linux 4.9.337 reserved-memory audit: 22 fixed regions and 6 dynamic pools matched; no fixed carveout overlaps.
- Major blocker: normalized profile audit finds all six ordinary DTB source profiles share the same normalized hardware payload. Board identity is differentiated, but the hardware profiles are not proven distinct.
- ROM root compatible chain differs from current source root model/compatible. Panel/touch/peripheral contract remains open.
- A 5.10 kernel on a 4.9-based ROM is not guaranteed by compilation. Vendor boot image, ramdisk, DTB/DTBO, cmdline, module ABI, firmware, SELinux and userspace expectations still require exact-ROM reconciliation and device testing.

## Other subsystem status

- Magisk: boot/ramdisk compatibility not device-tested.
- BakaSU/ReSukiSU: Manual Hook integration staged; manager/su lifecycle, SELinux policy, module install, reboot and OTA survival not tested on device.
- CPU/devfreq/governors, scheduler/stutter, thermal trips/cooling, memory reclaim/ZRAM under load, camera/ISP/VIDC, USB gadget/MTP/host, charging/PMIC, storage encryption, suspend/resume: compile/config coverage is not runtime validation. Must be audited against the exact vendor/ROM interfaces.
- No physical device test is available in CI; do not label the kernel bug-free or boot-safe.

## Release decision

The #524 ZIP is a real, integrity-checked recovery package candidate, but it is **not yet recommended as a safe flash** because the active board DTB profile, ROM boot compatibility, KGSL, panel/controller binding and root integration are unresolved. Keep the stable build KGSL-disabled and fail-closed.

## Next engineering queue

1. Fix KGSL SMMU/IOMMU + SCM API port; build/link and retain KGSL-off production lane.
2. Import/compare exact ArrowOS 13 4.9.337 vendor DTB/DTBO and boot image contracts; generate genuinely differentiated board DTBs from golden FDTs.
3. Resolve legacy NVT/FTS compatible and firmware mapping; bind only the detected panel/controller and validate wake paths.
4. Audit and test Magisk + BakaSU/ReSukiSU init/ramdisk/SELinux integration.
5. Audit vendor ABI and configs for GPU/display, CPU/devfreq, thermal, memory/ZRAM, camera, USB/charging/storage and suspend/resume.
6. Rebuild, package, checksum and publish a new candidate after every integration milestone; physical boot/runtime gates remain mandatory.
