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
| P2 v2.1 | `beryllium-p2-v2.1.dts` | `<68 0>` (`0x44`) | `<321 0x20001>` | `sdm845-v2.1.dtsi` |
| MP v2.1 | `beryllium-mp-v2.1.dts` | `<69 0>` | `<321 0x20001>` | `sdm845-v2.1.dtsi` |

**Important:** P0 v2 and P0 v2.1 share board-id 60; the MSM ID distinguishes the SDM845 revision. The bootloader selection key is the full Qualcomm identity tuple, not board-id alone.

**ROM-golden correction (2026-12-17):** the P2 v2.1 board ID used by this project is `0x44` (decimal 68), as read from the supplied ArrowOS 4.9 golden FDT. The older downstream source table/link above reports `0x3e` (decimal 62); that value is not used by the SynThink generator or CI verifier. The ROM-extracted FDT is the authority for this target. The generator and matrix verifier now both require `0x44`. The existing 5.10 DTS currently carries MP v2.1 identity only (`board-id 69`, `msm-id 321/0x20001`), so it cannot be treated as a universal replacement.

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


## Downstream DTS layering audit — 2026-12-15

The five downstream wrapper files were inspected directly, along with their include chains. Their board IDs are only the top-level selection layer; they pull in SoC-revision, board, pinctrl, display, PMIC, audio and camera descriptions.

| Variant | SoC include | Board include | Pinctrl include | Additional wrapper include |
|---|---|---|---|---|
| P0 v2 | `sdm845-v2.dtsi` | `beryllium-p0.dtsi` | `beryllium-p0-pinctrl.dtsi` | `sdm845-sde-display.dtsi`, `beryllium-audio-overlay.dtsi` |
| P0 v2.1 | `sdm845-v2.1.dtsi` | `beryllium-p0.dtsi` | `beryllium-p0-pinctrl.dtsi` | same display/audio overlays |
| P1 v2.1 | `sdm845-v2.1.dtsi` | `beryllium-p1.dtsi` → P0 | `beryllium-p1-pinctrl.dtsi` → P0 | same display/audio overlays |
| P2 v2.1 | `sdm845-v2.1.dtsi` | `beryllium-p2.dtsi` → P1 → P0 | `beryllium-p2-pinctrl.dtsi` → P1 → P0 | same display/audio overlays |
| MP v2.1 | `sdm845-v2.1.dtsi` | `beryllium-mp.dtsi` → P2 → P1 → P0 | `beryllium-mp-pinctrl.dtsi` → P2 → P1 → P0 | same display/audio overlays |

The common downstream P0 board include is substantial (939 lines in the inspected reference) and itself includes vendor PMIC/pinctrl overlays, Xiaomi common definitions and camera sensor data; it also defines board peripherals and memory adjustments. The downstream P1/P2/MP board includes are short inheritance wrappers, but their pinctrl inheritance chain must be preserved and reviewed rather than assumed identical.

### Selected Linux 5.10 branch compatibility finding

The selected `pundiramit/linux:beryllium-android-5.10` tree has `sdm845.dtsi` and the current `sdm845-xiaomi-beryllium.dts`, but the directly requested downstream include files `sdm845-v2.dtsi` and `sdm845-v2.1.dtsi` are absent at the corresponding paths. The vendor overlay files referenced by the downstream wrappers are also not drop-in equivalents of upstream-style 5.10 bindings.

Consequences:
- Do not create five wrappers that merely change `qcom,board-id` / `qcom,msm-id` while reusing the current MP v2.1 hardware description. That would satisfy a superficial identity check but would not port SoC-revision or pinctrl differences.
- First map the downstream v2/v2.1 SoC and board deltas onto the selected 5.10 `sdm845.dtsi` model. Preserve the existing device-specific reserved-memory layout, UFS/ICE, PMIC regulators, pinctrl, display, touch, audio and camera nodes.
- Port the P0 board baseline and pinctrl states as reviewed upstream-compatible nodes; then layer P1, P2 and MP deltas through explicit includes only where each delta is proven.
- Add per-variant DTB compilation only after those includes exist and the identity/property checks can test the actual content.

This is a source-structure audit, not a completed five-DTB port. Reference wrapper/include files:
- https://github.com/Matheus-Garbelini/Kernel-Sphinx-Pocophone-F1/tree/master/arch/arm64/boot/dts/qcom
- https://github.com/pundiramit/linux/tree/beryllium-android-5.10/arch/arm64/boot/dts/qcom

Additional upstream touchscreen/board reference: the Beryllium upstream series splits common, Tianma and EBBG descriptions and separately adds QUPv3/GPI-DMA/pinctrl dependencies. This supports keeping board-revision identity and panel/touch selection as separate but coordinated dimensions.


## Build #155 baseline and DTB port gate — 2026-12-15

Build #155 (run ID `49668538969`, commit `ba29b254d5b2db6b46fd90877315add32498e33c`) completed successfully. It generated only the existing `sdm845-xiaomi-beryllium.dtb`, which identifies MP v2.1, and validated the FDT header/size (87,818 bytes). The build produced zero loadable modules (`modules.count=0`); this means selected drivers were built-in, not that modular vendor-driver support has been validated.

The source review confirms the current target DTS is a single combined MP v2.1 description with explicit reserved-memory regions and the existing upstream-style SDM845/PMIC include model. The downstream P0 board include is not merely a board-ID file: it pulls in vendor PMIC/pinctrl overlays, common board peripherals, camera sensor data, display supplies/panel wiring, fingerprint, WCN3990 Bluetooth and other board-level nodes. P1, P2 and MP inherit progressively from P0, but the selected 5.10 branch does not have the downstream SoC v2/v2.1 and vendor overlay include set.

**Port decision:** do not synthesize five DTS files by changing only board/MSM IDs. First recover each revision's SoC and pinctrl delta, map those properties to the selected 5.10 bindings, and preserve the current device-specific reserved-memory/UFS/ICE definitions. Then add five targets to the qcom DTS Makefile and CI assertions for the exact board/MSM tuple plus critical properties. Keep the current MP v2.1 DTS as the reference baseline until each new variant is independently validated.

| Variant | board-id | msm-id | Build status |
|---|---:|---:|---|
| P0 v2 | 60 | 0x20000 | Not ported / not built |
| P0 v2.1 | 60 | 0x20001 | Not ported / not built |
| P1 v2.1 | 61 | 0x20001 | Not ported / not built |
| P2 v2.1 | 62 | 0x20001 | Not ported / not built |
| MP v2.1 | 69 | 0x20001 | Current baseline built |

Build #155 is a compile gate only; no variant has been boot-tested on hardware. The current DTB must not be treated as universal for all Beryllium revisions.


## CI identity guard update — 2026-12-15

The SynThink build workflow now parses the flattened device-tree structure and verifies the current MP v2.1 root identity properties, not only the FDT header:
- `qcom,board-id = <69 0>`
- `qcom,msm-id = <321 0x20001>`

The parser validates FDT structure/string bounds and exact two-cell property values. This is an identity sanity gate for the current MP v2.1 DTB. It is not a substitute for the five-variant port, ROM-golden semantic comparison or hardware boot testing. The workflow change is commit `fc20c59f6d31c8f3d2042e38808ce7c95b4d78cc`; its Actions result is pending at the time of this note.

## Newly verified SoC revision delta — downstream reference source

Directly inspected the five downstream board wrappers and the SoC revision includes in Matheus-Garbelini/Kernel-Sphinx-Pocophone-F1:

- sdm845-v2.dtsi is a 685-line SoC revision layer over sdm845.dtsi, not just an ID file. It changes the SDHC2 SDR104 workaround property, removes/redefines the PDC node and TLMM compatible, adds v2-specific memshare and GPU GX syscon nodes, changes the CPU clock compatible, and contains a large PCIe PHY sequence plus modem offset adjustments.
- sdm845-v2.1.dtsi includes the v2 layer and adds v2.1 deltas: removes the SPMI AHB workaround property, changes GCC compatible to qcom,gcc-sdm845-v2.1, and removes qcom,no-asid-retention from apps SMMU.
- P0 v2 and P0 v2.1 wrappers share the same P0 board and P0 pinctrl includes, but differ in the SoC include and MSM ID.
- P1, P2 and MP wrappers use their corresponding board and pinctrl layers; board includes inherit P0→P1→P2→MP, and pinctrl layers also have a separate inheritance chain.
- The P0 board DTSI includes a large set of downstream PMIC, pinctrl, Xiaomi common, camera sensor, Bluetooth, fingerprint, fixed regulator, display power and board-peripheral overlays. It is not safe to replace with a wrapper-only DTS.

Reference files and pinned blob SHAs:
- sdm845-v2.dtsi: fc82b147d9059b4e66975d34a84ac4578a2315a5
- sdm845-v2.1.dtsi: b29827270c268f3400664e4672ecca0716334484
- beryllium-p0.dtsi: 189fffcee3f41d694bbae7071abe452af498c18a
- beryllium-p0-pinctrl.dtsi: 000a7868aa86afcb7d20dac9fd8d7c458d0079d0
- P1/P2/MP board wrappers are inheritance includes, not independent full hardware descriptions.

Porting consequence: the next DTB stage must first map the SoC v2/v2.1 semantics to the target 5.10 SDM845 bindings, then port board/pinctrl deltas. Do not copy the 685-line downstream SoC file verbatim: its vendor-only nodes, old binding shapes and address conventions need review against this target's upstream-style 5.10 DTSI. No new board DTS has been marked compiled by this source inspection.

## CI verifier integration snapshot — 2026-12-15

The active single-board build path now calls `.github/scripts/verify-beryllium-dtb.sh mp-v2.1` after compiling the existing MP v2.1 DTB. The verifier checks the model, root compatible string, board ID and MSM ID using `fdtget`; the workflow installs `device-tree-compiler` to provide that utility.

This closes a gap between having a validator in the repository and actually running it for the baseline DTB. It does **not** close the five-board port: `.github/scripts/verify-beryllium-dtb-matrix.sh` is still reserved for the stage when all five independently ported DTBs exist. The current build must not be described as a five-DTB build.

The identity check is only one layer. The later five-DTB gate must also verify board-specific reserved-memory, PMIC/thermal supplies, pinctrl, UFS/ICE, USB PHY, display panel, touchscreen regulator/GPIO/IRQ/firmware properties and selected peripheral nodes against the ArrowOS golden FDTs. A successful identity check alone cannot prove safe boot.


## DTB identity validator added — 2026-12-15

- Added `.github/scripts/verify-beryllium-dtb.sh`, a reusable FDT identity gate for all five board/MSM tuples.
- The script checks root model, root compatible, `qcom,board-id` and `qcom,msm-id` using `fdtget`. Expected MSM IDs are expressed as decimal cells for the host utility.
- The current build script invokes the validator for `mp-v2.1` only, because the other four target DTBs have not yet been ported. The other variant cases are prepared for later use but are not yet executed by CI.
- The build workflow now installs `device-tree-compiler` to provide `fdtget`.
- Latest full build including the validator and the additional TSENS/CPUFreq hardware gates: [Build #164](https://github.com/synarwars/SynThink-5.10/actions/runs/49671857413). At the time of this update, host dependencies passed and pinned toolchain installation was in progress; no validator pass is claimed yet.
- This identity check complements the FDT structure/size check. It does not compare reserved-memory, PMIC/pinctrl, panel/touch properties to the ROM goldens and does not establish hardware boot compatibility.


## CI verifier integration snapshot — 2026-12-15

The active single-board build path now calls `.github/scripts/verify-beryllium-dtb.sh mp-v2.1` after compiling the existing MP v2.1 DTB. The verifier checks the model, root compatible string, board ID and MSM ID using `fdtget`; the workflow installs `device-tree-compiler` to provide that utility.

This closes a gap between having a validator in the repository and actually running it for the baseline DTB. It does **not** close the five-board port: `.github/scripts/verify-beryllium-dtb-matrix.sh` remains reserved for the stage when all five independently ported DTBs exist. The current build must not be described as a five-DTB build.

The identity check is only one layer. The later five-DTB gate must also verify board-specific reserved-memory, PMIC/thermal supplies, pinctrl, UFS/ICE, USB PHY, display panel, touchscreen regulator/GPIO/IRQ/firmware properties and selected peripheral nodes against the ArrowOS golden FDTs. A successful identity check alone cannot prove safe boot.


## Build #165 result

Build #165 ([run 49673989226](https://github.com/synarwars/SynThink-5.10/actions/runs/49673989226)) successfully rebuilt and validated the MP v2.1 DTB identity:
- board ID `69`, MSM ID `0x20001`;
- FDT header, size and root identity accepted;
- current Linux 5.10.3 source compile and resolved config checks passed.

The matrix remains one-of-five. This does not resolve the reserved-memory semantic differences or root compatible/model differences recorded in `ROM_GOLDEN_DTB_COMPARISON.md`, and it does not prove the actual device is MP v2.1. Keep the other four variants marked unported/unbuilt. No physical boot is claimed.
