# DTB/KGSL continuation — 2026-12-17 (Build 421 failure triage)

## Verified from GitHub Actions run 421
- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/50069851715
- The Linux 5.10 kernel link completed successfully and `arch/arm64/boot/Image` was emitted.
- The build generated all five Beryllium DTBs. The matrix verifier passed all five ROM identity tuples, including P2 v2.1 = board-id 0x44 and MSM-id 141/20001.
- The P0 v2-only SPMI/SMMU/GCC delta isolation check passed.
- The job failed in the *second/legacy per-DTB identity verifier*, not in kernel compilation: `.github/scripts/verify-beryllium-dtb.sh` still expected P2 v2.1 board-id decimal 62 (0x3e), while the ROM-golden value and generated DTB are decimal 68 (0x44).
- The build's later output/config/checksum verification steps were skipped because that stale assertion returned exit code 1.

## Corrective change
- Updated `.github/scripts/verify-beryllium-dtb.sh` P2 v2.1 expected board ID from `62 0` to `68 0`.
- Commit: `d9ea04e359f57d13a88c85cf99d0bed3261fb154`.
- This script path is included in the build workflow's push trigger, so the correction starts a new build.

## DTB status
- Five DTB identity tuples and the known P0-v2-only revision deltas pass the matrix gate.
- This is not full semantic equivalence of every DT node, panel/touch selection, or proof of physical boot on a Linux 4.9 ROM. Continue full golden-FDT comparisons (reserved memory, PMIC, pinctrl, regulators, clocks, GPIO/IRQ, camera, DSI panel, touch and firmware handoff).

## KGSL status / next gate
- Rebaseexp donor staging copied 105 files byte-for-byte.
- Donor source has not yet been integrated as an enabled/compiled driver. Preserve the existing SSR/PIL/QMI, firmware, SMMU/IOMMU, ION/DMA-BUF, GMU/HFI, RPMh, regulator/clock/GDSC, interconnect/LLCC and userspace ABI dependency closure; do not add dummy stubs to force a link.
- Next work: get the corrected full build through output/config/checksum checks, then port KGSL dependency groups incrementally and compile-test each coherent group before enabling it.
- A successful kernel link or DTB identity check is not a physical boot certification. No recovery ZIP should be advertised as safe until packaging and image/DTB/module checks pass, and actual device boot remains a separate validation.
