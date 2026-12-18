# SynThinkV1 continuation status — 2026-12-18

## Verified repository and CI state

- Repository: https://github.com/synarwars/SynThink-5.10
- Target: POCO F1 / beryllium, Snapdragon 845, Adreno 630.
- Kernel source pin used by the build workflow: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10).
- Intended ROM/vendor baseline: Linux 4.9.337. This is a compatibility target, not a verified boot result.
- Latest kernel build visible in Actions: #522, run `50182169510`, failed.
- Latest KGSL donor audit: #8, run `50185939485`, passed; artifact `17175513823`.
- Latest build failure is in `drivers/gpu/msm/kgsl_iommu.c` before Image/DTB packaging. The job log reports undeclared Qualcomm IOMMU fault reasons, missing domain attributes, and missing KGSL SCM aperture declaration. Clang stops after 20 errors.
- Latest audit is inventory/diff evidence only. It is not a provider implementation or kernel build.
- The workflow's push path filter excludes documentation-only changes. A docs commit does not trigger another kernel build; no new build is claimed here.

## Current KGSL/IOMMU blocker

The target provider does not currently satisfy the KGSL caller's compile contract:

1. Missing fault reasons: `IOMMU_FAULT_TRANSLATION`, `IOMMU_FAULT_PERMISSION`, `IOMMU_FAULT_EXTERNAL`, `IOMMU_FAULT_TRANSACTION_STALLED`.
2. Missing domain attributes: `DOMAIN_ATTR_CONTEXT_BANK`, `DOMAIN_ATTR_USE_LLC_NWA`, `DOMAIN_ATTR_USE_UPSTREAM_HINT`, `DOMAIN_ATTR_SPLIT_TABLES`, `DOMAIN_ATTR_PROCID`, `DOMAIN_ATTR_TTBR0`, `DOMAIN_ATTR_CONTEXTIDR`.
3. Missing SCM aperture API: `qcom_scm_kgsl_set_smmu_aperture` and its secure-monitor availability/command contract.
4. Target lacks the Qualcomm ARM-LPAE io-pgtable implementation needed for the cache-allocation quirks.
5. The donor audit found the pinned Linux 5.10 donor supplies only 12 of the 16 symbols required by the current KGSL source; four domain attributes are absent even there. They require a real provider implementation, not enum aliases or no-op stubs.

A safe next implementation must port ARM-SMMU core, Qualcomm SMMU glue, Qualcomm io-pgtable, SCM aperture support, Kconfig/Makefile and headers as one reviewed unit. Split-table support must include TTBR0/TTBR1 programming and geometry; process ID/CONTEXTIDR/TTBR0 must reflect actual attached-domain state.

## Other feature gates

| Area | Current evidence | Still required |
|---|---|---|
| LZ4 v1.10.0 | Build workflow pins upstream commit `ebb370ca83af193212df4dcbadcc5d87bc0de2f0` and runs API/call-site audit | Successful full build and runtime compression/decompression tests |
| BakaSU/ReSukiSU | Earlier build #452 passed compile/config with Manual Hook enabled | Re-run after current source integration; manager handshake, su grant/revoke, SELinux, suspend/resume and reboot on device |
| Magisk | Separate boot-image/ramdisk path documented | Verify installer preserves target ROM boot header, ramdisk and AVB layout |
| NVT / FT5452 / FT8719 | Source/patch and gesture audit paths exist | Verify actual panel compatibles, firmware, regulators, reset/IRQ GPIO and panel pairing on Beryllium |
| DT2W / DT2S | DT2W controller/kernel wake path staged; DT2S is Android display policy | Validate wake gestures, suspend/resume and ROM display policy on device |
| DTB | Multiple Beryllium DTB profiles and identity checks staged | Verify real board identity and correct panel/PMIC wiring on handset |
| Display/backlight | WLED assertions and DTB checks staged | Physical panel/backlight validation |
| GPU/KGSL | Donor audit passes; build #522 fails at IOMMU provider API | Provider port, compile/link, GPU runtime and suspend tests |
| CPU/devfreq, thermal, memory/reclaim/ZRAM | Build/config audits exist | Full compile, thermal/load tests and device measurements |
| Camera/ISP/VIDC | Source closure is part of broader bring-up scope | Verify camera stack against the target ROM/vendor blobs |
| USB/MTP/host/charging | Not certified by current CI evidence | Test data, host, charging, suspend and reconnect on device |
| Recovery package | AnyKernel3 packaging and ZIP assertions are in workflow | Requires successful kernel build; no verified flashable ZIP currently exists |

## Release gate

**Not release-ready.** No current `Image.gz`, complete DTB payload, or recovery ZIP is verified from build #522. No physical boot on the Linux 4.9.337 ROM has been performed. Do not flash a guessed or unverified artifact.

The next real engineering milestone is a coordinated Qualcomm SMMU/io-pgtable/SCM provider port, followed by a full KGSL-enabled compile and package validation. A green CI build is still not proof of physical boot.
