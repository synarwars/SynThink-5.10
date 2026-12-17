# Build 422 result and next DTB/KGSL work

Updated: 2026-12-17

## Build result

<not-applicable>

- Workflow run #422: https://github.com/synarwars/SynThink-5.10/actions/runs/50072537638
- Run ID: `50072537638`
- Source/framework commit built: `d9ea04e359f57d13a88c85cf99d0bed3261fb154`
- Job: `Build Linux 5.10 for beryllium`
- Job conclusion: **success**.
- All listed job steps completed successfully, including patch-format validation, pinned Neutron Clang setup, Linux 5.10 source checkout, LZ4 v1.10.0 audit, staging 105 KGSL donor files, kernel/modules/DTB compilation, compiler-warning inventory, kernel config/output/checksum verification, five-variant DTB identity verification, and diagnostic artifact upload.

This establishes a successful CI build and the checks explicitly listed above. It does not establish physical boot on the user's phone, full hardware functionality, complete KGSL integration, or safe recovery flashing.

## DTB gate

- The corrected P2 v2.1 verifier now agrees with the ROM-golden matrix value `0x44`; all five DTB identity checks passed in Build #422.
- A separate user screenshot/source record contains an older P2 v2.1 value `0x3e`. The discrepancy is still open at the binary provenance level; do not silently overwrite the golden value or infer the bootloader's selected board from the screenshot alone.
- The new ROM/firmware/Linux 4.9 reference asset manifest is `ROM_FIRMWARE_BOOT49_REFERENCE_ASSETS_2026-12-17.md`. Release metadata and published SHA-256 digests are recorded there.
- Actual ZIP/IMG binaries have not yet been downloaded and inspected in the current continuation environment. Next action is a dedicated private CI audit of those assets: checksum verification, archive inventory, boot-image unpack, FDT extraction and full tree comparison.

## KGSL gate

- The 105-file rebaseexp donor archive was staged successfully in CI and the donor/header audit steps completed as part of the job.
- Donor staging is not equivalent to integrating or compiling the KGSL driver. Keep KGSL disabled until its SSR/PIL/QMI, firmware, SMMU/IOMMU, ION/DMA-BUF, GMU/HFI, RPMh, clocks/regulators/GDSC, interconnect/LLCC, reserved-memory and userspace ABI dependencies are ported coherently.
- Next: review the uploaded diagnostic artifact and donor/header audit reports, define a dependency-closed port series, and compile-test each group before enabling KGSL.

## Remaining major gates

- [x] Linux 5.10 kernel/modules/DTB CI compile and output/checksum gates.
- [x] Five Beryllium DTB root identity tuples in CI.
- [ ] Full semantic comparison of all five DTBs against exact ROM golden FDTs.
- [ ] Resolve P2 `0x3e` versus `0x44` by exact binary provenance and bootloader selection evidence.
- [ ] Inspect supplied ArrowOS 13 ROM and firmware ZIP contents and supplied Linux 4.9 boot image.
- [ ] Integrate and compile the full KGSL dependency closure.
- [ ] Complete FTS FT5452/FT8719 and NVT DT2W/DT2S validation against actual panel/touch DT variants.
- [ ] Validate Magisk/BakaSU/Resukisu compatibility in the target ROM.
- [ ] Build and inspect a guarded TWRP/OrangeFox recovery ZIP with backup/restore and device/board checks.
- [ ] Physical device boot, touch/display/GPU/camera/USB/charging/thermal/memory and stability testing.

No physical boot or flash-safety claim is made.
