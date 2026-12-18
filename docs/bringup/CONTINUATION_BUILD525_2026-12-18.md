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
