# SynThink-5.10 CI checkpoint — 2026-12-17

## Verified in CI

- Commit: 8b58e621c43e59c833cbb3d8374172b25276fcc0
- Build workflow: #367 — success
  - https://github.com/synarwars/SynThink-5.10/actions/runs/49951276837
- Patch validation: #134 — success
  - https://github.com/synarwars/SynThink-5.10/actions/runs/49951276898
- Artifact: SynThink-5.10-beryllium-build-diagnostics (ID 17070625808; SHA-256 0a86e3713ebbdd8f269e8a47b66cd6c172a6f808bf3cfad80fbb3a1eaaab2e76)
- Kernel vmlinux and uncompressed ARM64 Image built; Beryllium DTB built; SHA256 checks passed.
- Built-in inventory: 707 entries; loadable modules: 0.
- LZ4 v1.10.0 upstream/kernel API contract audit passed, but production kernel LZ4 source has NOT been upgraded/backported.
- FT5452/NVT/FT8719 structural patch/audit pipeline passed; this is not physical panel validation.

## Important limits / not yet deliverables

- Image.gz is intentionally deferred.
- No boot.img or recovery-flashable ZIP has been produced.
- No physical POCO F1 boot, recovery flash, suspend/resume, touch, camera, GPU, charging, USB/data, thermal or stability test has been performed.
- Only one available Beryllium DTB identity passed; four board variants remain deferred.
- Kernel config/build checks do not prove Linux 5.10 will boot with the target Linux 4.9 ROM/vendor stack.
- Magisk and BakaSU/ReSukiSU runtime root behavior remains unverified.
- FT5452/FT8719 panel identity and firmware compatibility remain unverified; do not enable conflicting NVT and FTS nodes on one physical panel.
- KGSL/Adreno 630 integration remains gated pending complete 5.10 dependency/API/DT/firmware reconciliation; donor source staging is not a working GPU driver.
- Camera/ISP, VIDC, charging/USB-PD/fuel-gauge and vendor 4.9 module ABI compatibility require separate porting/validation.
- Stuttering/performance tuning requires device measurements; no performance claim is made.

## Next engineering sequence

1. Preserve the successful build as a baseline and export compiler-warning, config, DTB, module, KGSL and checksum audits.
2. Resolve warning classes from actual compiler diagnostics; do not suppress warnings blindly.
3. Complete KGSL/ION dependency and API port with SMMU/GMU, clocks, regulators, interconnect, LLCC, firmware, reserved memory and DT validation before enabling it.
4. Port LZ4 v1.10.0 only through kernel-compatible APIs, preserving the separate freestanding PREBOOT decompressor path; run clean builds and boot-image decompression tests.
5. Identify exact Beryllium panel/board revision and validate FTS FT5452, FT8719 and NVT independently, including DT2W/DT2S userspace policy and suspend/resume.
6. Reconcile vendor interface/ABI for camera, display, memory, thermal, USB, storage and charging.
7. Validate Magisk ramdisk preservation and BakaSU/ReSukiSU hooks/runtime behavior.
8. Add boot image packaging only after correct boot header, cmdline, DTB/DTBO, ramdisk and vendor expectations are known; then create recovery ZIP and perform device testing.

This checkpoint records CI evidence only. A green build is not equivalent to a boot-tested or flash-ready kernel.
