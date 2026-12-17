# SynThink 5.10 continuation — Build #340 and LZ4 API guard

Updated: 2026-12-17 00:10 UTC

## Verified build baseline

- Kernel Build #340: [run 49935678282](https://github.com/synarwars/SynThink-5.10/actions/runs/49935678282) — **success**.
- Patch validation #108: [run 49935678255](https://github.com/synarwars/SynThink-5.10/actions/runs/49935678255) — **success**.
- Target source remains pinned Linux 5.10.3 commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- Build artifact: [SynThink-5.10-beryllium-build-diagnostics](https://github.com/synarwars/SynThink-5.10/actions/runs/49935678282) (artifact ID `17063960795`).
- Artifact SHA-256: `634e43085ede4fad60ed2171c4aa51944c5fc6871a0ce5051307aee19f13887c`.
- Artifact includes ARM64 `Image`, `vmlinux`, MP v2.1 DTB, config, built-in/module inventories, compiler warning audit, KGSL dependency audit and LZ4 call-site inventory.
- `modules.count=0`; `modules.builtin.count=707`. This is a valid built-in-heavy build, not proof that every requested hardware subsystem is present.
- Compiler warnings: 313 total, 0 errors; 241 are in the initialization/uninitialized-state review bucket. No blanket suppression was applied.
- DTB matrix: one MP v2.1 identity passes; four board variants remain deferred.
- KGSL remains intentionally disabled; 12 external-header dependencies remain unresolved. No KGSL runtime support is claimed.

## LZ4 v1.10.0 — new CI protection

The requested upstream v1.10.0 release is not a drop-in replacement for the Linux 5.10 kernel API. Production LZ4 sources remain unchanged.

New guard added:
- `.github/scripts/audit-lz4-kernel-api.py` checks the kernel-specific concrete stream layouts, `LZ4_MEM_COMPRESS` / `LZ4HC_MEM_COMPRESS`, safe decompression API, crypto consumers and separate freestanding PREBOOT decompressor path.
- `.github/scripts/build-beryllium.sh` now runs the guard after the call-site inventory and includes its report in artifact checksums.
- Build workflow publishes `lz4-kernel-api-audit.md`.
- Patch validation syntax-checks the new audit script.

Commits:
- `1a06d23ef8925fd7f0de7b4f4053c0141a92919b` — add LZ4 kernel API audit.
- `f78c945a48400c6e2077b6c33db4499f317025fe` — enforce audit during build.
- `b9fa7ddc837e8a5f0ce19983d10c55555b901c45` — publish audit report.
- `3a0124ba300816f38281734b17016f467aa44b2b` — syntax-check audit script.

These new commits trigger fresh build and patch-validation workflows. Their results must be checked before treating the guard as CI-verified.

## Touchscreen safety and remaining work

- Generic NVT DTS no longer gets an automatic `wakeup-source;`; no unverified panel is armed as a wake source.
- NVT and FT8719 wake code pass static lifecycle audit, not physical panel/firmware tests.
- FT5452 match data exists; FT5452 DT2W implementation is still missing.
- DT2S requires Android userspace/display policy integration.
- Do not enable NVT and FTS simultaneously on one physical panel.

## Major open integration gates

1. Obtain/confirm exact active Beryllium panel/controller, board revision and matching ROM FDT; implement the five board DTBs instead of inventing missing variants.
2. Complete and compile the Linux 5.10 KGSL/Adreno 630 port, including UAPI, ION/DMA-BUF, SMMU, GMU, firmware and power dependencies. Keep disabled until complete.
3. Port the legacy Qualcomm camera stack expected by the ROM HAL, or establish a compatible replacement path.
4. Port Beryllium SMB2/SMB1355/fuel-gauge/QNOVO charger and battery-data stack with safe PMIC/thermal integration.
5. Complete FT5452 gesture implementation and hardware-specific NVT/FT8719 gesture validation.
6. Complete BakaSU/ReSukiSU Manual Hook source integration and runtime tests; validate Magisk boot ramdisk preservation separately.
7. Review the 313 compiler warnings, prioritizing the 241 initialization/uninitialized-state warnings.
8. Validate display/panel timing, GPU, thermal, CPU, memory, USB/OTG/data, charging, suspend/resume and Android 13 vendor ABI.
9. Generate boot image and recovery-flashable ZIP only after exact boot image/ramdisk/DTB/DTBO inputs and installer safeguards are verified.

## ROM 4.9 compatibility rule

Target remains Linux 5.10 on ArrowOS 13 whose vendor environment originates from Linux 4.9. A successful compile does not establish compatibility with arbitrary Linux 4.9 vendor modules. Match/rebuild vendor modules and validate the exact ROM boot image, DTB/DTBO and userspace contracts. No physical POCO F1 boot test has been recorded.

## Workspace

Build #340 diagnostics were downloaded and extracted to:
`/mnt/data/SynThink-5.10-build-340-diagnostics`.

This is the diagnostic artifact directory, not a full source checkout. No persistent full local kernel working tree is available in this session.
