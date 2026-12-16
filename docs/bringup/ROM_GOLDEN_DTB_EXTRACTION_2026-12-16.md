# ROM working-image DTB goldens — 2026-12-16

## Scope and method

This record is based on the user-supplied `/mnt/data/boot-working.img` (the working Android boot image already supplied in this conversation). The image was scanned for flattened-device-tree magic and each candidate was accepted only when its FDT header and declared total size fit inside the image. The FDT structure/string blocks were then parsed to read the root model and Qualcomm board/MSM identity properties. Each Beryllium FDT was extracted byte-for-byte to the local notes work area under `golden/boot-working/`; no binary was uploaded to GitHub.

The working image contains exactly five Beryllium FDTs. All five are distinct blobs; they are not interchangeable aliases. The offsets below are absolute offsets within `boot-working.img`. SHA-256 values cover each complete FDT blob, including its header and padding.

## Verified golden matrix

| Variant | FDT offset (hex) | Size (bytes) | qcom,board-id | qcom,msm-id | SHA-256 |
|---|---:|---:|---:|---:|---|
| P2 v2.1 | 0x00dd9651 | 446,385 | `<62 0>` | `<321 0x20001>` | `46f091ab0a75423c1f0d776afc1b0f27d06e051dad5ec2c360a6fb3acca44801` |
| P1 v2.1 | 0x00e46602 | 446,385 | `<61 0>` | `<321 0x20001>` | `ed8f893d31c337fd2259cf5964fdca9e67e36d83bdd2a5c30c6f8d37eb06597a` |
| P0 v2 | 0x00eb35b3 | 446,463 | `<60 0>` | `<321 0x20000>` | `3a1a04250ebbefc4e8fd3d596f2d63c960dab18c6f4c3223c46ae11919e32010` |
| MP v2.1 | 0x00f205b2 | 446,385 | `<69 0>` | `<321 0x20001>` | `154b99ff64e0b3ab508f4857cafb03c3abeac5f6b8a8551221ff9d19b67dd41f` |
| P0 v2.1 | 0x00f8d563 | 446,385 | `<60 0>` | `<321 0x20001>` | `092a780ee3903b55bc9ae47b8e53e9dbb80b12a198fe36ab9aa3aed8a463958c` |

The same five model names and identity tuples are present in the other supplied `boot.img` (which contains 17 appended FDTs total). This cross-check supports that the five Beryllium entries are intentional board-selection records, not an accidental scan of unrelated FDT data.

## Directly observed shared touch nodes

Each of the five working-image Beryllium FDTs contains:
- Novatek node at `/soc/i2c@a98000/novatek@62`, `compatible = "novatek,NVT-ts"`, I2C address `0x62`, `status = "ok"`.
- FocalTech node at `/soc/i2c@a98000/focaltech@38`, `compatible = "focaltech,focal"`, I2C address `0x38`, with an interrupt property.

These are observations from the ROM FDTs. They do **not** prove that both controllers are physically populated or should both be enabled for a given handset. Driver binding, reset/IRQ GPIOs, regulators, panel linkage and the active controller must be reconciled against the exact panel/hardware configuration before porting.

## Important source-tree finding

The selected Linux 5.10 source commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903` has one Beryllium DTS target in its Qualcomm DTS Makefile: `sdm845-xiaomi-beryllium.dtb`. That DTS is hard-coded to MP v2.1 identity (`qcom,board-id = <69 0>`, `qcom,msm-id = <321 0x20001>`). It does not contain five ready-made board wrappers.

The downstream Beryllium reference wrappers include different SoC revision files (`sdm845-v2.dtsi` / `sdm845-v2.1.dtsi`), board inheritance, pinctrl, display and audio overlays. The selected 5.10 tree uses upstream-style `sdm845.dtsi` and does not provide those vendor include chains at matching paths. The downstream files therefore cannot be copied into the 5.10 tree unchanged, and changing only root board IDs would create misleading DTBs with unproven hardware content.

## Engineering decision

1. Preserve the five extracted FDTs as read-only ROM goldens.
2. Port the common Beryllium hardware description to the selected 5.10 bindings and SoC nodes first.
3. Port and validate board-specific reserved-memory, PMIC, pinctrl, panel and touch differences from the goldens and the downstream source.
4. Only then add five independently named 5.10 board targets and assert each full identity tuple.
5. Perform semantic property comparisons against these goldens before any boot-image assembly.
6. Do not select an arbitrary board variant for a physical boot test. Determine the device's actual bootloader board/MSM tuple first.

## Current result

- [x] Five Beryllium FDTs extracted from the supplied working boot image.
- [x] Root model and complete board/MSM identity tuple parsed for each.
- [x] Per-FDT SHA-256 recorded.
- [x] Same five variants cross-checked in the original boot image.
- [ ] Full 5.10 common DTS and five board wrappers ported.
- [ ] Reserved-memory, PMIC, pinctrl, display and touch semantic parity validated.
- [ ] Five 5.10 DTBs built and checked.
- [ ] Hardware-specific boot test completed.

No five-variant Linux 5.10 DTB build or device boot success is claimed by this record.
