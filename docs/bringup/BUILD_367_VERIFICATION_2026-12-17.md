# Build #367 verification — Linux 5.10.3 / POCO F1

Updated: 2026-12-17
Framework commit: `8b58e621c43e59c833cbb3d8374172b25276fcc0`

## CI results

- Build #367: PASS — https://github.com/synarwars/SynThink-5.10/actions/runs/49951276837
- Patch Validation #134: PASS — https://github.com/synarwars/SynThink-5.10/actions/runs/49951276898
- Patch Validation applied the pinned Linux 5.10.3 patch set, applied the FT5452 gesture port, and passed NVT, FT5452, FT8719, and FT5452 system suspend/resume structural checks.
- Build completed the final `vmlinux` link and emitted ARM64 `Image`, `vmlinux`, and `sdm845-xiaomi-beryllium.dtb`.
- Output checksums and file type checks passed.
- Compiler report: 313 warnings, 0 errors.
- Driver inventory: 707 built-in entries, 0 loadable modules.
- Beryllium DTB identity: MP v2.1 available identity passed; four other board variants remain deferred.

## Artifact identity

- Artifact ID: `17070625808`
- SHA-256: `0a86e3713ebbdd8f269e8a47b66cd6c172a6f808bf3cfad80fbb3a1eaaab2e76`
- URL: https://github.com/synarwars/SynThink-5.10/actions/runs/49951276837/artifacts/17070625808

This is a diagnostics bundle. It is not a boot image or a recovery-flashable ZIP.

## Current scope boundaries

The build compiles the existing Linux 5.10 kernel LZ4 implementation; it does not contain the requested LZ4 v1.10.0 backport. The KGSL/Adreno 630 dependency chain is not integrated or runtime validated. BakaSU/ReSukiSU hooks are statically checked but root manager/runtime behavior is unverified; Magisk ramdisk handling is unverified. Touchscreen gesture checks are source-structural only and do not prove panel firmware, electrical IRQ behavior, suspend current, or actual wake behavior.

ArrowOS 13 uses a Linux 4.9.337 kernel. Its vendor kernel modules cannot be assumed ABI-compatible with Linux 5.10. Exact boot image, ramdisk, vendor modules, firmware, DTB/DTBO and board revision must be reconciled before boot packaging. Camera/ISP, VIDC, charging/fuel gauge/USB-PD, full display, thermal/performance tuning, encryption, and physical device tests remain open.

## Next work order

1. Review and triage the 313 compiler warnings, prioritizing touched subsystems and power/display/USB.
2. Continue the KGSL port as a coherent dependency/DT/API change; keep it disabled until the full graph compiles.
3. Implement LZ4 v1.10.0 as a kernel-adapted port preserving the 5.10 public kernel and PREBOOT contracts; add codec and decompressor regression tests.
4. Identify the exact Beryllium board/panel and reconcile all five ROM DTBs before selecting one touchscreen node.
5. Finish root integration checks and audit the exact ArrowOS 13 boot/vendor stack.
6. Only then generate Image.gz, boot.img and a recovery installer, followed by physical staged boot testing.

A successful CI build establishes compile correctness for this configuration only; it does not establish bootability or ROM compatibility.
