# SynThinkV1 continuation — Build #525 queued (2026-12-18)

## Last verified candidate
- Build #524: PASS, 17/17 CI steps; package SHA256 `3b98ac2967be3d32980b3615d2d366ace2633e4890b62deee60fbc8c6f5e807a`.
- Candidate is ZIP/package-validated only, not physically flashed or boot-tested.
- Stable production config retains `CONFIG_QCOM_KGSL=n`; the isolated RebaseExp KGSL experiment fails on unresolved SMMU/IOMMU + SCM contracts.
- Touch driver source audits pass for separate NVT, FT8719 and FT5452 gesture paths; generic DTS deliberately enables no unverified wake controller.

## New work committed
- `.github/scripts/audit-anykernel-dtb-selector.py` checks the recovery installer selector against all six known board/MSM identity tuples, verifies six distinct expected DTB filenames, confirms unknown IDs fail closed, and optionally checks every selected payload exists.
- `.github/workflows/build-5.10.yml` now runs that audit inside recovery ZIP assembly before the ZIP can pass.
- Commits:
  - `77996c03382ffe5da81a555066d7a9db4e6c0a8a` — selector audit script.
  - `255f0558a0317852621f3cd304c3ed44477c6b57` — CI gate integration.

## Build #525
- Kernel workflow: https://github.com/synarwars/SynThink-5.10/actions/runs/50196154329
- Patch validation: https://github.com/synarwars/SynThink-5.10/actions/runs/50196154203
- Both runs were queued from the workflow update at checkpoint time. Do not mark this validation as passed until completed.

## Confirmed open engineering gates
1. **DTB hardware correctness:** the six profiles pass identity mapping, but the source-normalization audit found identity-only payload groups. The selector now proves correct filename dispatch only; it cannot prove board hardware node differences. Need compare full FDTs against each extracted ArrowOS/GUA 4.9 golden DTB and build genuinely panel/revision-specific profiles.
2. **Touch:** ROM legacy nodes are `novatek,NVT-ts` and `focaltech,focal`; target EDT matches are `focaltech,ft5452` / `focaltech,ft8719`. The latter cannot be silently treated as the same contract. NVT/Tianma and FTS/EBBG share GPIOs and must remain mutually exclusive. FT5452 gesture support is optional capability, not evidence that FT5452 is the Poco F1 panel. DT2S remains Android display policy.
3. **GPU:** KGSL experimental compile requires semantic Linux 5.10 SMMU/IOMMU and SCM aperture integration. No empty stubs or config-only enablement. Stable build remains KGSL-off and cannot satisfy original Adreno 630 KGSL HAL yet.
4. **Root:** BakaSU Manual Hook compiles and its checker passed in earlier build; exact manager/su/SELinux/module lifecycle and Magisk ramdisk preservation still need device testing.
5. **Linux 4.9 ROM boot:** ArrowOS boot header v1, 4096 page, gzip kernel/ramdisk, appended DTB layout and 4.9.337 vendor contracts must be preserved. A 5.10 kernel build does not establish compatibility with 4.9 vendor modules or userspace expectations.
6. **Other subsystems:** camera/ISP/VIDC, QPNP fuel gauge/SMB2/QNovo/USB-PD, UFS/ICE/encryption, CPU/devfreq/scheduler, thermal, ZRAM/reclaim, USB/MTP/OTG and suspend/resume require vendor-interface closure and runtime testing.

## Release policy
No bug-free, boot-safe, universal-board or working-root claim from static checks. Stable package can only be promoted after golden DTB/boot-image reconciliation and physical Beryllium recovery boot, then camera, graphics, charging, data, thermal and suspend stress tests. Keep experimental KGSL ZIP separate from stable.

## Follow-up CI correction

- Build #526 failed before kernel checkout because the selector-audit command was accidentally inserted into the early patch-validation step, where `PKG_DIR` is not defined. No kernel compile occurred.
- The workflow was corrected in commit `5bb41f4d7b220c1f91fc61ae5a3500cb191ac7ba`: syntax-check the Python script early, execute it only after the AnyKernel payload directory exists.
- Patch Validation #244 passed: https://github.com/synarwars/SynThink-5.10/actions/runs/50196154203
- Build #527 is compiling from the corrected workflow: https://github.com/synarwars/SynThink-5.10/actions/runs/50196258405. Final result and package audit remain pending.

## Direct golden-DTB binary comparison — new blocker

The ROM audit artifact was downloaded and its Beryllium FDTs decoded. Build #524 candidate DTBs are ~93 KB / 838 nodes / ~3,088 properties; ArrowOS golden FDTs are ~478 KB / 3,273 nodes / ~15,466 properties. The unique compatible inventory is 158 versus 319, with 278 golden compatibles absent from the candidate. Examples include legacy NVT/FTS, camera/ISP/CSID/CSIPHY/CCI, ADSP/CDSP and peripheral contracts.

Both ArrowOS 13 `boot.img` and alternate `boot-4.9-gua.img` P2 v2.1 golden FDTs decode to board-id 0x3e (62), MSM ID 321/0x20001. The existing source generator's claim that ArrowOS P2 uses 0x44 (68) is contradicted by both inspected binaries. The 0x44 profile has no matching P2 golden in either inspected image. Correct the generator, matrix, selector and package to use the exact target identity before promoting a new package.

Pinned Linux 4.9 DTS donor source for the port is `Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66`; its Beryllium board files and include chain are recorded in [the golden-DTB diff report](ARROWOS13_GOLDEN_DTB_BINARY_DIFF_2026-12-18.md).

## Resolved config cross-check

Build #524 resolved config has DRM MSM enabled but KGSL off; QCOM VENUS/VIDC off; QPNP FG Gen3, SMB2, QNovo and Qualcomm PMIC Type-C charger drivers absent/off. UFS QCOM, inline encryption, fs encryption, ZRAM/writeback, PSI, memcg, BFQ, UCLAMP, schedutil, thermal core and QCOM TSENS are enabled at config level. BakaSU KSU/manual hooks are enabled, but runtime root is not tested. This means graphics HAL, camera/video and charging are still incomplete even though the stable kernel compiles.


## P2 correction merged and Build #528 queued

- PR #1 merged: https://github.com/synarwars/SynThink-5.10/pull/1
- Merge commit: `9ac933dce8cade04ba9f2128e0629d7ab44d5db1`
- Production AnyKernel selector now uses five ArrowOS golden board identities; P2 v2.1 maps board-id 0x3e / decimal 62. Unsupported 0x44 mapping removed.
- KGSL-only P2 test DTB is separate from the five-profile stable recovery ZIP.
- Build #528: https://github.com/synarwars/SynThink-5.10/actions/runs/50199033837 (queued at checkpoint).
- Patch Validation #245: https://github.com/synarwars/SynThink-5.10/actions/runs/50199033736 (queued at checkpoint).
- Build #527's stable kernel compile and AnyKernel packaging/selector validation passed; its isolated KGSL experiment had not completed when the P2 fix was merged. The run may be superseded by #528; do not claim KGSL success.


## Touch firmware gap confirmed

The ROM golden P2 tree contains both legacy `novatek,NVT-ts` and `focaltech,focal` nodes, sharing reset/IRQ resources and PMIC rails. The Build #524 candidate only has upstream-style `novatek,nt36672a` and Tianma panel nodes. FT5452/FT8719 EDT match data and gesture logic are not the same as the Xiaomi vendor FocalTech driver. The pinned 4.9 donor's `focaltech_upgrade_ft5452.c`, `focaltech_upgrade_ft8719.c`, FT8719 PRAM boot and E10 firmware assets remain unported. This is a separate release blocker.


## Latest checkpoint

- Patch Validation #245: **PASS**.
- Build #528: **IN PROGRESS**. Checkout, toolchain, source, LZ4 audit, SSR/PIL donor staging and KGSL donor staging passed; kernel core/modules/DTB compilation is running.
- Build #527 was cancelled after the P2 correction merged. Its stable compile and AnyKernel ZIP/selector checks had passed; its KGSL experiment was cancelled before result. The diagnostics upload completed.
