# SynThink 5.4.302 reference for SynThink 5.10

Date: 2026-12-16

## Release and immutable asset pins

- Repository: https://github.com/synarwars/SynThink-5.4
- Release: https://github.com/synarwars/SynThink-5.4/releases/tag/source-5.4.302
- Release tag: `source-5.4.302`
- Release description identifies Linux 5.4.302 source for POCO F1 (Beryllium).
- Source archive: `SynThink-5.4-source.zip`, asset ID `875679405`, size `260863837` bytes, SHA-256 `38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9`.
- Known-working boot reference asset: `boot-working.img`, asset ID `874854676`, SHA-256 `b706c230efba7702c24122888465b1300c7c9f4daa6c8ca6842e3862c49ec2a9`.
- Same-ROM Linux 4.9 boot reference asset: `boot-4.9-gua.img`, asset ID `874821079`, SHA-256 `7ee552be8c2351a096c908ea99bf55dcf75a2b75fbf5509343a980aff5b68f5e`.

## User-reported limitations — do not inherit

The user explicitly clarifies that this 5.4.302 kernel is a **reference only**, not a quality baseline to reproduce. Known issues in the 5.4 kernel include:
- Persistent stuttering/performance instability.
- FTS touchscreen does not respond to touch.
- Other unresolved bugs and regressions.

Therefore:
- Do not copy its complete defconfig, tuning, scheduler/memory policy, touch configuration or driver behavior wholesale.
- Do not label any donor component "known-good" merely because the kernel boots.
- Use it to identify hardware interfaces, vendor ABI/UAPI, DTS resources, dependency wiring, build integration and candidate driver implementations.
- For every imported subsystem, compare against Linux 4.9 ROM expectations and independently review correctness, race/lifetime handling, IRQ/power sequencing, suspend/resume, error paths and performance.
- For stuttering, establish a separate measurable baseline and profile scheduler, CPUFreq/idle, memory reclaim/LMK, zRAM, storage I/O, GPU/display fences and thermal throttling. Avoid applying opaque "performance tweaks" without measurements.
- For FTS, identify the exact physical panel/controller and verify its firmware, reset/IRQ GPIO, regulators, pinctrl, display notifier and suspend/resume integration. A driver compiling or probing is not proof that touch events reach Android input.

## Existing build evidence

The 5.4 repository build workflow is `.github/workflows/build.yml`. It downloads the pinned source archive and checks for the source root `beryllium_kernel_sdm845-rebase-exp` and `arch/arm64/configs/vendor/hydra_defconfig`. It also downloads both boot image assets and verifies their SHA-256 before extracting the known-working config from the embedded kernel config.

Successful historical CI runs:
- Build #124: [run 49400630604](https://github.com/synarwars/SynThink-5.4/actions/runs/49400630604), commit `0dd2ee53cd8d7c23c25af19fbccf86ff34f5e8d2`.
- Build #123: [run 49393269641](https://github.com/synarwars/SynThink-5.4/actions/runs/49393269641), commit `c5f1fd80903fadd06de8b236bf39c88a524f7648`.
- Recent runs #198–#202 failed during build-script/toolchain/archive-recipe maintenance; the latest #202 is not a passing build.
- CI success means compilation/package checks passed for those commits; it does not prove physical boot or freedom from stutter/touch bugs.
- User reports the 5.4 kernel boots on the same Arrosos13 ROM, but with the defects above.

## New workflow in SynThink-5.10

Added `.github/workflows/synthink-54-reference-audit.yml` on branch `work/full-source-bootstrap`.

It:
1. Fetches release metadata and checks exact tag, asset IDs, sizes and SHA-256 digests.
2. Downloads the complete source archive and both boot images.
3. Verifies SHA-256 and ZIP CRC, validates safe extraction paths and extracts the source tree.
4. Checks kernel version 5.4.302 and inventories Beryllium DTS, KGSL, SDE, ION UAPI, UFS, DWC3, touch, thermal, camera, audio and remoteproc source.
5. Records `hydra_defconfig` selections and boot image headers.
6. Publishes source ZIP as a downloadable Actions artifact (7-day retention) and audit report (30-day retention).

Workflow URL:
https://github.com/synarwars/SynThink-5.10/actions/workflows/synthink-54-reference-audit.yml

## How to use this donor for 5.10

- Use 5.4.302 as a **code and integration reference**, not a finished kernel template.
- Use Arrosos13 Linux 4.9 vendor source/FDT/boot image as the compatibility contract.
- Compare the 5.4 boot image and DTB against the exact ROM 4.9 FDT; distinguish board-specific reservations from driver source.
- Port coherent subsystems with their Kconfig/Makefile/UAPI/DTS/provider dependencies, not isolated driver files.
- Preserve ROM-visible UAPI and compat_ioctl behavior, but independently validate the implementation.
- Prioritize the boot-critical chain first, then touch/display/USB/camera/audio; separately profile stutter before tuning.
- Every candidate must compile against the exact 5.10.3 target, pass static/config/DTB checks, and eventually be validated on the device. No donor feature is presumed correct just because it exists in 5.4.

## Current verification state

- Release metadata and asset hashes: verified via GitHub release API.
- Existing 5.4 workflow and archive wiring: inspected.
- Historical successful 5.4 CI runs #123 and #124: verified.
- Full source extraction/inventory in the new 5.10 workflow: pending run.
- Physical boot of 5.10: not yet tested.
- 5.10 Image.gz generation: still deferred.
