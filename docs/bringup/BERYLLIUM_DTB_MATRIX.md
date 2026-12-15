# POCO F1 Beryllium DTB matrix and port plan

Updated: 2026-12-15  
Target: Linux 5.10 on ArrowOS 13 (userspace/vendor environment originally shipped with Linux 4.9)

## Decision

Build **all five Beryllium board-revision DTBs** found in the supplied ArrowOS 13 boot image. Do not ship one generic Beryllium DTB and assume it matches every phone. The five Beryllium entries are board-revision identities, not five different panel SKUs. The panel/controller alternatives are a second dimension and must be preserved in the resulting device tree.

The ROM audit decoded 17 appended FDTs total, five of which identify Beryllium:
1. P0 v2
2. P0 v2.1
3. P1 v2.1
4. P2 v2.1
5. MP v2.1

## Confirmed board identity matrix

The Qualcomm downstream Beryllium DTS references at [Kernel-Sphinx-Pocophone-F1](https://github.com/Matheus-Garbelini/Kernel-Sphinx-Pocophone-F1/tree/master/arch/arm64/boot/dts/qcom) provide these identity values:

| Variant | DTS reference | qcom,board-id | qcom,msm-id | Source SoC include |
|---|---|---:|---:|---|
| P0 v2 | `beryllium-p0-v2.dts` | `<60 0>` | `<321 0x20000>` | `sdm845-v2.dtsi` |
| P0 v2.1 | `beryllium-p0-v2.1.dts` | `<60 0>` | `<321 0x20001>` | `sdm845-v2.1.dtsi` |
| P1 v2.1 | `beryllium-p1-v2.1.dts` | `<61 0>` | `<321 0x20001>` | `sdm845-v2.1.dtsi` |
| P2 v2.1 | `beryllium-p2-v2.1.dts` | `<62 0>` | `<321 0x20001>` | `sdm845-v2.1.dtsi` |
| MP v2.1 | `beryllium-mp-v2.1.dts` | `<69 0>` | `<321 0x20001>` | `sdm845-v2.1.dtsi` |

**Important:** P0 v2 and P0 v2.1 share board-id 60; the MSM ID distinguishes the SDM845 revision. The bootloader selection key is the full Qualcomm identity tuple, not board-id alone. The existing 5.10 DTS currently carries MP v2.1 identity only (`board-id 69`, `msm-id 321/0x20001`), so it cannot be treated as a universal replacement.

These values are cross-checked against the downstream DTS source:
- [P0 v2](https://github.com/Matheus-Garbelini/Kernel-Sphinx-Pocophone-F1/blob/master/arch/arm64/boot/dts/qcom/beryllium-p0-v2.dts)
- [P0 v2.1](https://github.com/Matheus-Garbelini/Kernel-Sphinx-Pocophone-F1/blob/master/arch/arm64/boot/dts/qcom/beryllium-p0-v2.1.dts)
- [P1 v2.1](https://github.com/Matheus-Garbelini/Kernel-Sphinx-Pocophone-F1/blob/master/arch/arm64/boot/dts/qcom/beryllium-p1-v2.1.dts)
- [P2 v2.1](https://github.com/Matheus-Garbelini/Kernel-Sphinx-Pocophone-F1/blob/master/arch/arm64/boot/dts/qcom/beryllium-p2-v2.1.dts)
- [MP v2.1](https://github.com/Matheus-Garbelini/Kernel-Sphinx-Pocophone-F1/blob/master/arch/arm64/boot/dts/qcom/beryllium-mp-v2.1.dts)

## Panel/controller dimension

The ArrowOS 13 ROM audit found four alternative DSI panel definitions across the five Beryllium DTBs:

| Panel family | Controller / mode | Resolution |
|---|---|---:|
| Tianma | RM69299 command mode | 1080 x 2248 |
| Tianma | NT36672A video mode | 1080 x 2246 |
| EBBG | FT8716 video mode | 1080 x 2160 |
| EBBG | FT8719 video mode | 1080 x 2246 |

The ROM DTBs also carry both touchscreen node contracts:
- Novatek `novatek,NVT-ts`, I2C `0x62`, firmware names `novatek_nt36672_e10_hw01.fw` and `novatek_nt36672_e10_hw02.fw`.
- FocalTech `focaltech,focal`, I2C `0x38`, up to 10 touches, 1080 x 2246 coordinate space.

These are alternatives. Do not mark both touch drivers active or enable all four panels simultaneously. Correct panel/controller selection, GPIO/regulator/pinctrl sequencing, DSI timing and suspend/resume must follow the actual hardware and ROM bootloader expectations.

## Proposed 5.10 source layout

Target layout after the compatibility port is reviewed:

- `sdm845-xiaomi-beryllium-common.dtsi`: common upstream 5.10 SDM845/UFS/reserved-memory/SoC nodes.
- Five board wrappers, each with its exact `qcom,board-id` + `qcom,msm-id`:
  - `sdm845-xiaomi-beryllium-p0-v2.dts`
  - `sdm845-xiaomi-beryllium-p0-v2.1.dts`
  - `sdm845-xiaomi-beryllium-p1-v2.1.dts`
  - `sdm845-xiaomi-beryllium-p2-v2.1.dts`
  - `sdm845-xiaomi-beryllium-mp-v2.1.dts`
- Shared panel/touch definitions only where electrical wiring and power rails are proven common; board-specific pinctrl and regulator differences remain in the appropriate variant includes.
- Keep the current `sdm845-xiaomi-beryllium.dts` as a compatibility alias or explicitly map it to MP v2.1 only; never silently use it for every board revision.

### Why not copy the downstream DTS files verbatim?

The downstream files include vendor-only SoC descriptions such as `sdm845-v2.dtsi`, `sdm845-sde-display.dtsi`, PMIC/pinctrl overlays, audio overlays and vendor driver property contracts. The selected 5.10 branch uses upstream-style `sdm845.dtsi` and mainline bindings. Copying those DTS files unchanged would introduce missing includes, unknown properties, incompatible labels and possibly wrong reserved-memory/pinctrl definitions. They are authoritative references for the hardware identity and board-specific deltas, not drop-in source files.

## Build and validation gates

1. Extract all five Beryllium DTBs from the audited ArrowOS boot image and preserve their raw hashes as golden references.
2. Extract and record for each golden FDT: model, `qcom,msm-id`, `qcom,board-id`, reserved-memory ranges, PMIC/pinctrl differences, active touch nodes, panel compatibles, regulator supplies and interrupt/reset GPIOs.
3. Port the common 5.10 DTS plus the five wrappers. Preserve all boot-critical reserved-memory regions, UFS/ICE nodes and board identity.
4. Add all five targets to `arch/arm64/boot/dts/qcom/Makefile`; compile every DTB in CI.
5. Run `dtc` and available schema checks; reject unresolved labels, missing regulators, invalid GPIO phandles, duplicate unit addresses and FDT header/size errors.
6. Parse the five built DTBs and assert exact board/MSM identity tuples. Assert that each has the expected Beryllium model and common boot-critical nodes.
7. Compare panel/touch properties against the five ROM golden DTBs. The comparison must be semantic (node/property allowlist), not a byte-for-byte comparison because upstream node names and phandles can differ.
8. Confirm bootloader selection for each tuple on the actual phone/board revision. Do not flash an arbitrary variant to test selection.

## Current state

- [x] ROM audit identified all five Beryllium board-revision DTBs.
- [x] Qualcomm downstream source confirmed the five identity tuples.
- [x] Identified that P0 v2 vs P0 v2.1 differ by MSM ID even though board-id is shared.
- [x] Identified four panel alternatives and both ROM touch-controller node contracts.
- [ ] Port the five board-specific DTS wrappers to upstream-style Linux 5.10.
- [ ] Port board-specific pinctrl, reserved-memory and PMIC deltas without vendor-only include dependencies.
- [ ] Build all five DTBs in CI.
- [ ] Validate all five FDT identities and semantic hardware properties against the ROM goldens.
- [ ] Boot-test each board-revision selection and both panel families on real hardware.

No all-five-DTB build or hardware boot success is claimed yet.
