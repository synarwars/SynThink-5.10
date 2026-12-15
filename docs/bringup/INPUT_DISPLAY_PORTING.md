# POCO F1 touchscreen and display port plan

Updated: 2026-12-15

## Source and ROM evidence

The ArrowOS ROM audit extracted 17 appended FDTs. The five Beryllium FDTs (indices 01, 03, 06, 09 and 14) contain both touchscreen nodes below. The other Qualcomm reference FDTs do not contain these two nodes.

### Novatek NT36672A

ROM DT node:
- Path: `/soc/i2c@a98000/novatek@62`
- I2C address: `0x62`
- Compatible: `novatek,NVT-ts`
- Status: `ok`
- Power rails: `vddio-supply`, `lab-supply`, `ibb-supply`
- Vendor-specific rail names: `novatek,vddio-reg-name = "vddio"`, `novatek,lab-reg-name = "lab"`, `novatek,ibb-reg-name = "ibb"`
- Reset: `novatek,reset-gpio = <&tlmm 32 0>` (GPIO32, active-high)
- IRQ: `novatek,irq-gpio = <&tlmm 31 0x2001>`
- Pinctrl states: `pmx_ts_active`, `pmx_ts_suspend`

Current Linux 5.10 source:
- `drivers/input/touchscreen/nt36xxx.c` includes NT36672A in its chip trim table, so the chip family is already supported by this driver.
- Its base OF table matched `novatek,nt36525`; the build framework now applies `.github/patches/beryllium/0001-nt36xxx-add-nt36672a-compatible.patch`, adding `novatek,nt36672a` and changing the selected 5.10 DTS compatible to that string.
- This is only a minimal chip/OF binding correction. The driver obtains reset through generic gpiod consumer `reset` and requests regulator names `vdd` and `vio`; the ROM node instead uses vendor properties `novatek,reset-gpio`, `novatek,reset-tddi`, `novatek,irq-gpio`, `vddio-supply`, `lab-supply`, `ibb-supply`, and vendor regulator-name strings.
- The ROM also carries two firmware names (`novatek_nt36672_e10_hw01.fw` and `novatek_nt36672_e10_hw02.fw`) selected by hardware/vendor config children. The generic 5.10 driver does not yet implement this Beryllium firmware/config selection.

The compatible patch lets the build bind the intended NT36672A family but is not a completed driver port. Reset polarity, GPIO semantics, rail topology, regulator consumer names, pinctrl transitions, firmware/config selection, chip-ID/wake sequence and suspend/resume must be reconciled before NVT is marked functional. The mainline Novatek NT36672A driver is a separate implementation with its own standard binding (`novatek,nt36672a-ts`, `vcc-supply`, `iovcc-supply`, `reset-gpios`); it is a useful reference but is not a drop-in alias for the existing NT36XXX driver.

## FocalTech FT8719

ROM DT node:
- Path: `/soc/i2c@a98000/focaltech@38`
- I2C address: `0x38`
- Compatible: `focaltech,focal`
- Power rails: `vddio-supply`, `lab-supply`, `ibb-supply`
- Reset: `focaltech,reset-gpio = <&tlmm 32 1>` (GPIO32, active-low)
- IRQ: `focaltech,irq-gpio = <&tlmm 31 2>`
- Max touches: 10
- Display coordinates: 1080 x 2246
- Pinctrl states: `pmx_ts_active`, `pmx_ts_suspend`

Current Linux 5.10 source:
- The generic `edt-ft5x06` driver does not match `focaltech,focal` or `focaltech,ft8719`.
- The 5.10 source does not currently include the Beryllium vendor FT8719 driver or its firmware/feature handling.

A proper port must retain the ROM's active-low reset semantics, regulator sequencing, IRQ trigger, coordinate map, firmware behavior, suspend/resume, gesture/wake behavior (if the ROM uses it), and panel lifecycle. Do not bind the node to the generic EDT driver merely because both families use FocalTech-related protocols.

## Shared prerequisites

The current Beryllium DTS already enables QUPv3 instance 1 and GPI DMA1. The 5.10 config baseline now checks:
- `CONFIG_I2C=y`, `CONFIG_I2C_QUP=y`
- `CONFIG_QCOM_GPI_DMA=y`
- `CONFIG_PINCTRL_SDM845=y`
- `CONFIG_REGULATOR_QCOM_LABIBB=y`
- `CONFIG_TOUCHSCREEN_NT36XXX=y`
- `CONFIG_DRM_PANEL_TIANMA_FHD_NT36672A=y`

These are build prerequisites, not proof that the touch devices probe or that the panel is correct.

## Panel variant handling

Upstream POCO F1 DTS work separates:
- Tianma panel + Novatek NT36672A touchscreen.
- EBBG panel + FocalTech FT8719 touchscreen.

The upstream patch series also adds shared QUPv3/GPI-DMA/pinctrl setup and a panel link for the EBBG FT8719 path, because the touch controller needs panel-coordinated power sequencing.

References:
- POCO F1 touchscreen DTS series v2: https://lkml.iu.edu/hypermail/linux/kernel/2412.1/00169.html
- Shared QUPv3/GPI-DMA/pinctrl patch: https://lkml.iu.edu/hypermail/linux/kernel/2412.1/00171.html
- Tianma + Novatek DTS patch: https://lkml.iu.edu/hypermail/linux/kernel/2412.1/00172.html
- EBBG + FocalTech DTS patch: https://lkml.iu.edu/hypermail/linux/kernel/2412.1/00174.html
- Novatek NT36672A I2C driver and regulator binding: https://lists.openwall.net/linux-kernel/2024/05/27/85

The ROM's five Beryllium FDTs contain four panel descriptors, not just two:
- Tianma NT36672A video, 1080x2246.
- Tianma RM69299 command mode, 1080x2248.
- EBBG FT8716 video, 1080x2160.
- EBBG FT8719 video, 1080x2246.

The ROM also carries a Qualcomm MDSS multi-panel descriptor database. The fact that all four descriptors are present does not prove which panel is selected at runtime. The boot command line does not expose an obvious panel override. Resolve the panel selection from the MDSS driver path or physical panel ID before selecting the final DTS. EBBG FT8719 has a distinct panel-supply entry and reset GPIO reference; preserve its power sequencing.

The current build DTS selects Tianma NT36672A only and a single board ID (MP v2.1). Do not claim support for RM69299, FT8716 or EBBG FT8719 until each panel/touch pair is represented in a tested DTS variant and its driver is built. Do not enable all controller/panel combinations blindly; use a correct board/panel selection mechanism.

## Port order

1. Preserve the ROM's exact per-board FDT properties and map each to the actual 5.10 driver's expected consumer names and polarity.
2. Complete Novatek binding/probe/power/PM compatibility using either a reviewed port of the existing NT36XXX driver or the mainline Novatek driver. Do not mix their binding contracts.
3. Port the Beryllium FocalTech FT8719 driver with firmware and PM support; wire its panel follower/power sequence.
4. Add separate Tianma and EBBG DTS targets or a verified board-specific selection mechanism; run dtc and schema checks.
5. Build both variants and verify each DTB has exactly the matching panel and touchscreen path.
6. Test actual hardware: probe logs, IRQ, reset, multitouch, suspend/resume, gesture wake, display modes, brightness, and cold boot.

## Current status

- ROM node inventory and property extraction: verified from the five Beryllium FDTs.
- Novatek silicon family support: NT36672A chip family and OF alias are present in the build; ROM vendor binding/power/firmware compatibility remains unresolved.
- FocalTech FT8719: not ported to the 5.10 tree.
- Tianma panel path: configured in the current 5.10 DTS, not yet hardware-tested.
- EBBG panel path: not yet integrated.
