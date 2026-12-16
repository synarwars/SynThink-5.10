# Build #214 source-stage audit — Beryllium Linux 5.10

Date: 2026-12-16  
Branch: `work/full-source-bootstrap`  
Build commit: `bfdeb8818e43c33cd0dc0017e62d0251d33899e1`  
Source audit commit: `0e8bf72f70996bcacb09ed7378cfbe69d5188041`

## Results

- Build #214: [GitHub Actions run](https://github.com/synarwars/SynThink-5.10/actions/runs/49721318188) — SUCCESS.
- Source Audit #580: [GitHub Actions run](https://github.com/synarwars/SynThink-5.10/actions/runs/49721271179) — SUCCESS.
- All build job steps passed, including recursive pinned submodules, toolchain setup, vmlinux link, Beryllium DTB generation, output checks and artifact upload.
- Outputs: `vmlinux` 324 MiB; `sdm845-xiaomi-beryllium.dtb` 86 KiB; resolved `kernel.config` and diagnostic metadata.
- Artifact ID `16964043440`; 150,218,338 bytes; ZIP SHA-256 `78b968286d85c3209fb194f26061367b42f981af2a212ed6cbe6fe4f2c51bc51`.

## Verified integration evidence

- Resolved build log contains `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, and automatic setuid/initrc/input hook options.
- BakaSU v4.2.0-rc3 pinned source objects were compiled and archived into `drivers/kernelsu/built-in.a`; final `vmlinux` link succeeded.
- `nt36xxx.o` and `edt-ft5x06.o` were compiled.
- Source audit validated NVT applicator source context, BakaSU preparation and release Kbuild checks, source-tree structure and GPU/Android ABI report.

## Warnings and unresolved issues

- Non-fatal compiler warnings remain, including IPv6 default-initialization warnings and unused-variable warnings in touchscreen and other drivers. Build passed; warning cleanup must be triaged separately and must not mask semantic bugs.
- GPU audit reports no `CONFIG_QCOM_KGSL`, no KGSL Kconfig symbol and no KGSL Makefile/source entries in the pinned target. DRM/MSM is not equivalent to the Android vendor KGSL ABI. A630/GMU/SMMU/QMP/secure-memory/ION/SDE closure is still blocked.
- NVT and EDT object compilation does not prove hardware probe, exact ROM-compatible matching, firmware, power sequencing or gestures. DT2W and DT2S remain not verified.
- Arrosos13 Linux 4.9 boot compatibility remains open: exact selected FDT, board revision, reserved-memory ownership, firmware, storage/mount path and vendor ABI must be reconciled.
- Magisk ramdisk integration and BakaSU runtime manager/root-grant/module behavior are not tested on device.
- Camera, USB host/dual-role, Type-C, charging/gauge, thermal/TSENS, memory pressure and CPU/devfreq behavior still require dedicated source/DTS/firmware and runtime audits.

## Scope boundary

This is a successful source-stage kernel build (`vmlinux` + DTB), not a boot image. `Image.gz`, boot-image repacking, flashable ZIP, flashing and physical boot tests remain intentionally deferred. No claim of safe boot or working hardware features is made.

## Next gates

1. Exact Arrosos13 FDT/reserved-memory/firmware reconciliation and boot-chain audit.
2. KGSL A630/GMU, SMMU context banks, QMP/AOP mailbox, secure VMID, ION UAPI and SDE dependency closure.
3. NVT vendor path and FT8719/FT5452 selection with exact controller identity, firmware, rails, notifier and DT2W/DT2S implementation.
4. USB/charging/thermal/camera/memory/CPU audits.
5. Independent Magisk and BakaSU runtime integration tests.
6. Only after these gates: Image.gz and controlled boot-image/physical validation.
