# Stage H — SDM845 DPU/DSI, panel and Android display-stack compatibility audit

Date: 2026-12-16  
Target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`  
Beryllium donor: `umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed`.

## Verdict

**Basic upstream DPU/DSI/Tianma source and compile path: PASS. Android 4.9 vendor display ABI compatibility: NOT PROVEN / PARTIAL.** The exact Build #205 artifact confirms that DPU, DSI host, SDM845 10nm DSI PHY and Tianma NT36672A panel objects were compiled. This is stronger than DT-only evidence, but does not prove panel probe, backlight, SurfaceFlinger/HWC operation, or compatibility with the downstream 4.9 display HAL. No source or DTS changes were made in this audit.

## Target upstream display stack

Pinned target contains:
- DRM/MSM DPU: `drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c`, blob `d93c44f6996dbcde9a13eee58b43c36158052efb`.
- DRM/MSM DSI host: `drivers/gpu/drm/msm/dsi/dsi_host.c`, blob `b17ac6c2755490cc5f73a7bc875dfe42040a6e6f`.
- SDM845 10nm DSI PHY implementation.
- Tianma panel driver: `drivers/gpu/drm/panel/panel-tianma-nt36672a.c`, blob `681b89086827b15c1e09a80219197827c44f1b70`.
- Panel Kconfig and Makefile entries are present; the board's `compatible = "tianma,nt36672a"` matches the driver's OF table.

Target Beryllium DTS (`sdm845-xiaomi-beryllium.dts`, blob `711b0696eea3e6488e9f865f55fb20cb1ef0dc62`) enables DSI0 and connects it to the Tianma panel endpoint. It defines panel supplies `vddi0`, `vddpos`, `vddneg`, reset GPIO 6, and panel active/suspend pinctrl states. The panel's DSI PHY is enabled and supplied.

## Build #205 artifact verification

Downloaded and inspected the actual Build #205 diagnostics artifact (artifact ID `16960217286`; build run `49711439953`; source commit `b0676710058051cf1836f528e0b72b927e29ef05`). The archived `kernel.config` and `build.log` confirm:
- `CONFIG_DRM_MSM=y`
- `CONFIG_DRM_MSM_DSI=y`
- `CONFIG_DRM_MSM_DSI_10NM_PHY=y`
- `CONFIG_DRM_PANEL_TIANMA_FHD_NT36672A=y`
- `CONFIG_BACKLIGHT_CLASS_DEVICE=y`
- Compiled objects: `dpu_kms.o`, `dsi_host.o`, `dsi_phy_10nm.o`, `panel-tianma-nt36672a.o`.

Thus the target's basic DPU + DSI + Tianma driver path is in the successful build, not just present in source. The same artifact has `CONFIG_DRM_FBDEV_EMULATION` unset. The current build therefore does not provide DRM fbdev emulation/`/dev/fb0` through that option.

## Tianma panel comparison

Target panel driver default mode:
- 1080 x 2246 at 60 Hz
- horizontal front/back/pulse: 40 / 44 / 20
- vertical front/back/pulse: 15 / 8 / 2
- four DSI lanes, RGB888, video burst mode.

Donor Beryllium Tianma DSI panel DTS (`dsi-panel-tianma-fhd-nt36672a-video.dtsi`, blob `b3c90e6bcb6b2d44b70a1f43d9289d4871a36ca9`) specifies the same 1080 x 2246 @ 60 Hz mode and the same porch/pulse values. The target driver's mode/timing therefore matches the donor's known Beryllium Tianma panel configuration.

Power/reset sequence differs: donor downstream DT lists a 10 ms reset sequence, while target upstream panel driver intentionally uses 200 ms stages and documents that shorter timing caused intermittent white screens in AOSP. Keep the target sequence until physical panel validation demonstrates a safe alternative.

## Downstream SDE vs upstream DPU differences

Donor uses Qualcomm downstream `techpack/display/msm/sde` and `techpack/display/msm/dsi`:
- Donor `sde_kms.c`, blob `f60b42054fd659b2565e9de1e14ca6b574271029`, includes `sdecustom` behavior and downstream client handling.
- Donor `dsi_display.c`, blob `71496df83739924506d5f91fc7fb9b516885eb4c`, includes panel backlight scaling and downstream panel/display-control paths.
- Donor Beryllium display overlay (`beryllium-p0.dtsi`, blob `063581ac4fb22e887950b168d1330c0d8a7fafd7`) enables Tianma and EBBG FT8719 panel definitions and sets Tianma as the default. It configures WLED backlight control and additional CABC/dimming/display-parameter commands.

Target uses upstream DRM/MSM DPU + generic MIPI DSI + a panel-specific DRM panel driver. The Tianma driver implements panel power/reset, initialization DCS commands, display on/off and mode reporting. It does not reproduce the donor's complete downstream SDE custom-client behavior, display-parameter interface or `dsi_display_set_backlight()` scaling path. The target Beryllium Tianma panel node has no `backlight = <...>` phandle in the pinned source, so the target's backlight integration must be checked separately.

Do not import downstream SDE on top of the target DPU as a second display-controller owner. Choose one display stack. The upstream DPU stack is currently the compile-tested target; downstream SDE remains a potential ROM-HAL compatibility reference, not an imported implementation.

## Android 4.9 ROM compatibility gate

The target build has `CONFIG_DRM_FBDEV_EMULATION` disabled. If the ROM's HWC/display HAL expects `/dev/graphics/fb0`, this configuration is insufficient. Enabling fbdev emulation alone would still not reproduce downstream MDSS/SDE private ioctl, sysfs, panel control and display property semantics. The actual ROM's HWC/display HAL and expected kernel device nodes/ioctls must be inventoried before claiming compatibility.

The donor has an EBBG FT8719 panel DT configuration, but no matching EBBG FT8719 DRM panel driver was found in the pinned target panel tree. The target Beryllium DTS currently selects Tianma NT36672A. This is distinct from the FocalTech FT8719 touchscreen controller.

## Required closure

- [x] Confirm DPU, DSI host and 10nm PHY source paths.
- [x] Confirm Tianma panel driver OF compatible matches target Beryllium DTS.
- [x] Verify Build #205 config and object compilation for DPU, DSI host, 10nm PHY and Tianma panel.
- [x] Compare target and donor Tianma display timings.
- [ ] Confirm actual POCO F1 panel vendor on the target unit (Tianma vs EBBG/other).
- [ ] Add/verify target backlight/WLED linkage and brightness control.
- [ ] Inspect Arrosos13/Android 13 HWC and display HAL expectations: DRM nodes, fbdev node, ioctls, sysfs and panel properties.
- [ ] Decide whether upstream DRM DPU is acceptable for the ROM or whether a reviewed downstream display compatibility layer is required.
- [ ] Test panel probe, splash, brightness, 60 Hz stability, suspend/resume, ESD recovery and touch/display synchronization on hardware.

**Stage H status: BASIC UPSTREAM DISPLAY COMPILE PASS; PANEL PROBE/BACKLIGHT/ROM-HAL/PHYSICAL DISPLAY NOT TESTED.** This does not establish Android 4.9 vendor display compatibility.
