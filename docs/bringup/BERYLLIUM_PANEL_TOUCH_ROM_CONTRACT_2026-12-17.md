# Beryllium panel and touchscreen ROM contract audit — 2026-12-17

## Golden FDT findings

The five extracted ArrowOS 13 Beryllium golden FDTs (P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1) contain the same effective panel/touch hardware nodes. Their differences are root model/board identity and the already documented P0 v2 SoC deltas.

### Touch controllers

Every golden FDT contains both:
- Novatek node \`novatek@62\`, compatible \`novatek,NVT-ts\`, I2C address \`0x62\`, firmware variants \`novatek_nt36672_e10_hw01.fw\` and \`novatek_nt36672_e10_hw02.fw\`, reset/IRQ and LDO supplies.
- FocalTech node \`focaltech@38\`, compatible \`focaltech,focal\`, I2C address \`0x38\`, 10-touch coordinate range 1080x2246, reset/IRQ, \`vddio\`/LAB/IBB supplies, project \`e10\`, lockdown address \`0x1fa0\` and register-read timeout \`1000 ms\`.

The current upstream-style 5.10 DTS only has the Novatek NT36672A node. It does not yet reproduce the golden \`focaltech,focal\` node contract. Adding FT5452/FT8719 IDs to the generic EDT FT5x06 driver does not by itself reproduce the ROM's FocalTech vendor driver or its firmware-upgrade protocol.

### Correct FTS driver reference

The pinned Aozora Beryllium Linux 4.9.337 source contains the actual Xiaomi/FocalTech vendor driver at \`drivers/input/touchscreen/focaltech_touch/\`:
- \`focaltech_core.c\`, \`focaltech_i2c.c\`, \`focaltech_flash.c\`, \`focaltech_gesture.c\`, ESD and report-check modules;
- separate firmware upgrade implementations \`focaltech_upgrade_ft5452.c\` and \`focaltech_upgrade_ft8719.c\`;
- FT8719 PRAM boot code and the E10 firmware image;
- Kconfig symbol \`TOUCHSCREEN_FTS\`.

The vendor core maps both upgrade implementations in its firmware-upgrade function list. It also depends on downstream interfaces such as \`linux/hwinfo.h\`, Xiaomi display-name integration and legacy DRM/fb notifier behavior. These must be adapted to the exact 5.10 target; do not simply copy the whole 4.9 directory and enable it without a build/API audit.

### DSI panel alternatives

All five ROM goldens contain the panel/display alternatives, including:
- Tianma NT36672A video;
- EBBG FT8716 video;
- EBBG FT8719 video;
- Tianma RM69299 command mode;
- additional Samsung EA8076 and Visionox R66455 command/video alternatives.

The golden FDT marks the Tianma NT36672A display as \`qcom,dsi-display-active\`. The other alternatives remain present but are not marked active in that golden. The current 5.10 source only provides the Tianma NT36672A panel path plus the newly staged EBBG FT8719 driver; remaining panel drivers and full vendor display-selection behavior are not complete.

## Next port sequence

1. Add the exact FocalTech \`focaltech@38\` node contract to a separate reviewed DTS overlay, with the golden GPIO/pinctrl/supply properties.
2. Stage the Aozora FocalTech vendor driver as a separate CI port candidate; audit every include, external symbol, sysfs interface and notifier before adding it to Kbuild.
3. Port FT5452 and FT8719 firmware upgrade paths and PRAM boot data together; preserve firmware version checks and ECC validation.
4. Port FocalTech double-tap wake only behind a verified wakeup-source/panel opt-in. Keep NVT gesture protocol independent.
5. Keep Tianma NT36672A active as the ROM golden default; add other panel alternatives only after their driver, power supply, reset/TE GPIO and DSI timing are mapped to the 5.10 DRM panel framework.
6. Compare the compiled FDT's I2C and DSI nodes against the golden FDTs, then test both touch controllers and each physically present panel on hardware.

## Status

- [x] Five ROM golden FDTs contain NVT and FocalTech touch nodes.
- [x] Exact NVT/FTS node addresses, compatible strings and key properties identified.
- [x] Pinned 4.9.337 vendor driver contains FT5452 and FT8719 upgrade implementations.
- [x] Golden active DSI display identified as Tianma NT36672A.
- [ ] Port the vendor FocalTech driver and dependencies to 5.10.
- [ ] Add and validate the FocalTech DTS node.
- [ ] Port all required panel alternatives.
- [ ] Hardware test touch, gestures, panel power sequencing and suspend/resume.

Reference: https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium/tree/49ad7e7fe816d44bc99f6cacd21c142e79e04e66/drivers/input/touchscreen/focaltech_touch
