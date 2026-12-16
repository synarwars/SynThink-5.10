# Touchscreen donor source audit — 2026-12-16

## Inputs inspected

- Primary hardware/ROM reference: user-provided `rebaseexp.zip`, retrieved from the repository's existing `sourceksl` release and checksum-verified in the source-intake workflow.
- Secondary implementation reference: user-provided `hydra5.4.zip`.
- Additional POCO F1 donor: Akedore NEO Linux 5.4.302, pinned in `SOURCE_MANIFEST.md`.
- Target: pinned Linux 5.10.3 Beryllium tree.

Selected donor source was extracted locally under:
- `donor-extract/rebaseexp/focaltech_touch_mi/`
- `donor-extract/hydra54/touchscreen/focaltech_touch_mi/`
- `donor-extract/hydra54/touchscreen/nt36xxx/`
- Full Akedore snapshot remains under `source-input/akedore/`.

## FocalTech source findings

The rebaseexp `focaltech_touch_mi` directory has 20 files and approximately 8,762 lines of C/header source. It includes:
- `focaltech_upgrade_ft5452.c`
- `focaltech_upgrade_ft8719.c`
- `focaltech_gesture.c` with double-click gesture ID `0x24` and other gesture IDs.
- Firmware/pramboot includes for FT8719.
- Xiaomi touch common interface and display notifier/panel integration.
- Legacy `early_suspend` callbacks and Xiaomi-specific touch-mode operations.

The Akedore NEO 5.4 FTS MI tree is a related vendor implementation. It uses a Xiaomi DRM notifier Kconfig dependency and its own panel integration. Neither vendor tree is safe to copy wholesale into Linux 5.10.

## Current target integration versus donor

The production build script currently uses the generic EDT driver and applies:
- FT5452/FT8719 chip data and compatible entries.
- Optional IOVCC supply sequencing.
- An FT8719-only double-tap wake implementation guarded by the controller match data and `wakeup-source`.

This does **not** implement the complete Xiaomi FTS MI feature/firmware contract. The user's ROM FDT uses `focaltech,focal`, while the generic EDT table uses `focaltech,ft5452` / `focaltech,ft8719`. The FTS node is therefore not yet bound to the new generic EDT path. Do not change the ROM compatible string until the active physical controller and exact regulator/reset/IRQ contract are confirmed.

The current patch set also does not implement FT5452 double-tap wake. A November 2026 upstream FT5452 wake gesture proposal is RFC-only and uses a separate gesture input device plus DT event child nodes. It is a design reference, not a stable patch to cherry-pick.

## Novatek source findings

The Akedore NEO NT36xxx source contains a larger gesture/reporting implementation and firmware-specific wake handling. It is a Linux 5.4 vendor reference, not a direct 5.10 port.

The current Linux 5.10 generic NT36xxx driver requests regulator consumers named `vdd` and `vio` and a generic `reset` GPIO. The user's ROM FDT exposes vendor properties and rails including `vddio`, `lab`, `ibb`, `novatek,reset-gpio`, `novatek,irq-gpio`, and pinctrl states. The current NT36672A compatible and gesture patches do not reconcile this full power/reset/firmware contract.

## Safe port requirements

1. Identify the actual panel and controller from the handset/ROM; don't enable both FTS and NVT blindly.
2. Port the rebaseexp FTS MI driver into a separate Linux 5.10 driver directory, retaining FT5452/FT8719 firmware update logic only after license/source provenance review.
3. Replace legacy early-suspend with Linux 5.10 `dev_pm_ops`; remove or reimplement Xiaomi display/touch notifier dependencies behind a small, explicit adapter.
4. Map the actual ROM LAB/IBB/VDDIO rails, reset polarity, IRQ trigger and panel power sequence. Do not guess regulator aliases.
5. Separate FT5452 and FT8719 capabilities and gesture protocol. FT5452 gesture support must use a reviewed port of the RFC or the exact vendor firmware protocol; FT8719 must retain its own register sequence.
6. Port NVT firmware/config selection and wake protocol against the exact Beryllium NT36672A firmware.
7. Compile each driver against the pinned 5.10 tree, run DT schema/DTB checks, then test I2C probe, IRQ, multitouch, suspend/resume, ESD recovery and screen-off wake on physical hardware.

## Result

The donor code contains useful FTS/NVT implementation material, including FT5452/FT8719 firmware upgrade units and gesture code. The target currently has compile-level generic EDT/NVT support but not a complete ROM-matched FTS/NVT driver integration. No new driver code was copied into the production build by this audit; that would be unsafe without completing the Linux 5.10 API and device-tree port.
