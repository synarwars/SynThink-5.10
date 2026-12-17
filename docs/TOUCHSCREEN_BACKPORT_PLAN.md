# Beryllium Touchscreen and Panel Backport Plan

Updated: 2026-12-15

## Goal

Support both POCO F1 panel/touch combinations on the selected Linux 5.10 source:

| Hardware variant | Display panel | Touch controller | Address / compatible |
|---|---|---|---|
| Tianma | Tianma NT36672A | Novatek NT36xxx / NT36672A | I2C14, 0x62, `novatek,nt36672a` |
| EBBG | EBBG FT8719 | FocalTech FTS8719 | I2C14, 0x38, `focaltech,fts8719` |

Do not select a variant from guesswork. The actual device panel must be identified from its original ROM/device tree or the device itself. Keep separate DTBs or a correct bootloader-selected variant.

## Verified selected-branch baseline

Repository: `pundiramit/linux`, branch `beryllium-android-5.10`.

- Root Makefile reports Linux 5.10.3.
- Current device tree is a single `sdm845-xiaomi-beryllium.dts`; it includes the Tianma panel and Novatek node.
- Current DTS already enables `qupv3_id_1` and `gpi_dma1`.
- Current touchscreen Kconfig/Makefile includes `TOUCHSCREEN_NT36XXX`, but no `TOUCHSCREEN_FOCALTECH_FTS` / FTS driver integration.
- Current `edt-ft5x06.c` OF match table supports EDT FT5206/5306/5406/5506, Evervision FT5726 and FocalTech FT6236. It does not match `focaltech,ft8719` in this 5.10 branch.
- Current Novatek driver OF match table only has `novatek,nt36525`, while its internal chip-ID table and memory-map table already include `NT36672A_IC`. The tracked patch adds the NT36672A compatible alias and changes the Beryllium DTS compatible accordingly.

## Tracked Tianma / Novatek change

Patch: `patches/beryllium/0001-nt36xxx-add-nt36672a-compatible.patch`.

Build script: `.github/scripts/build-beryllium.sh` applies it before configuration and checks both the driver alias and DTS compatible. It preserves `novatek,nt36525` in the OF table for old device descriptions.

Validation still required:
1. Confirm the patch applies to the exact source revision cloned by Actions.
2. Compile `nt36xxx.o` and the Beryllium DTB.
3. Run DT binding / DTB checks where available.
4. Confirm actual panel hardware, I2C address, reset/IRQ polarity, regulators and firmware on the target device.
5. Test suspend/resume, repeated touch, multitouch, gesture wake and panel power cycling.

## EBBG / FocalTech port candidates

### Candidate A: dedicated Focaltech FTS driver patch series (2023)

The Linux input mailing-list series provides:
- `drivers/input/touchscreen/focaltech_fts.c` (448-line driver)
- `CONFIG_TOUCHSCREEN_FOCALTECH_FTS` Kconfig entry
- Makefile object entry
- `focaltech,fts.yaml` binding
- Beryllium shared DTS pinctrl/GPI-DMA support
- EBBG DTS node using `focaltech,fts8719`

The driver checks the FocalTech chip ID for `0x8719`. This is a concrete 5.10 backport candidate, but it must be reviewed against the target branch APIs and reviewed for error handling, regulator cleanup, IRQ enable/disable ordering, suspend/resume and input slot handling before integration. Do not copy the old binding unchanged: mailing-list review called out schema issues such as `additionalProperties` vs `unevaluatedProperties`, property naming and schema validation.

References:
- https://lore-kernel.gnuweeb.org/lkml/20230312093249.1846993-4-joelselvaraj.oss@gmail.com/T/
- Driver and Kconfig discussion: same patch series, patches 2/5 and 3/5.

### Candidate B: later upstream EDT FT8719 route (2024–2025)

A later Beryllium patch series adds shared QUPv3/GPI-DMA and pinctrl, then separate Tianma and EBBG DTS variants. For EBBG it uses:
- `focaltech,ft8719` at I2C14 address 0x38
- IRQ GPIO31, reset GPIO32
- `panel = <&display_panel>` to coordinate touch/panel power sequencing
- `iovcc-supply` and `vcc-supply`
- default/sleep pinctrl states

The panel property was added to the EDT FT5x06 binding because the touchscreen is physically integrated with the EBBG panel and must be power-sequenced with it. The 2025 v4 DTS series was accepted for upstream; however, this selected 5.10.3 branch's `edt-ft5x06.c` does not yet have the FT8719 OF match, so cherry-picking only the DTS/binding is insufficient. A complete driver-side backport is required if this route is selected.

References:
- https://lore-kernel.gnuweeb.org/lkml/20241208-pocof1-touchscreen-support-v2-0-5a6e7739ef45%40joelselvaraj.com/
- https://lore-kernel.gnuweeb.org/lkml/lrgjgfupvtceac54tag7rn2hgglgaogic2n33q6vshbvv5exgq%40eqefsbvvdkdz/T/
- https://lists.openwall.net/linux-kernel/2025/05/06/3183

## Recommended implementation order

1. Keep the already tracked NT36672A alias patch as the Tianma/Novatek path.
2. Choose one EBBG driver strategy after reviewing the target 5.10 APIs: backport the dedicated Focaltech FTS driver, or backport the EDT FT8719 support plus panel association.
3. Add the EBBG panel driver and matching DTS as a coherent series; a touchscreen driver alone is not enough for a working display.
4. Create separate Tianma and EBBG DTB targets and ensure the boot image chooses the correct DTB for the actual panel.
5. Run `dt_binding_check`, `dtbs_check`, compile both DTBs and touchscreen drivers.
6. Inspect the final DTBs for regulators, panel phandle, I2C, GPIO, IRQ, pinctrl and GPI-DMA.
7. Runtime test touch and display on both physical panel variants if both are to be claimed supported.

## Status

- [x] Inspect selected 5.10 branch and identify current Tianma/Novatek nodes.
- [x] Confirm NT36xxx driver contains NT36672A chip-ID and memory-map entries.
- [x] Track NT36672A OF-compatible alias patch and apply/verify it in the build script.
- [x] Confirm selected 5.10 branch does not currently include Focaltech FTS driver or FT8719 support in edt-ft5x06.
- [ ] Execute the NT36672A patch in GitHub Actions and compile the driver + DTB.
- [ ] Backport and review EBBG FT8719 driver support.
- [ ] Add EBBG panel driver and separate EBBG DTS/DTB.
- [ ] Validate both variants on hardware.

No runtime or build success is claimed by this plan.


## Build #155 evidence update — 2026-12-15

The pinned Linux 5.10.3 build path applied the tracked NT36672A OF-compatible patch and completed compilation of the kernel core plus the current MP v2.1 DTB. The Actions log confirms the resulting driver/DTS compatible strings passed the build-script assertions and the DTB passed FDT header/size verification.

This closes the compile-path gate for the alias patch only. It does not prove a successful touchscreen probe, firmware load, IRQ operation, panel sequencing, gesture wake or suspend/resume on hardware. It also does not mean the full NT36672A vendor driver behavior has been ported.

Corrected status:
- [x] Execute the NT36672A OF alias patch in GitHub Actions and compile the current driver/kernel + MP v2.1 DTB.
- [ ] Validate NVT I2C probe, reset/IRQ polarity, regulator sequencing, firmware load and suspend/resume on device.
- [ ] Backport and review EBBG FT8719 FocalTech driver support.
- [ ] Add matching EBBG panel driver and separate EBBG DTS/DTB.
- [ ] Add board-revision-specific DTS targets and compare all five ROM golden FDTs.
- [ ] Validate both panel families on physical hardware.


## FT5452 / FT8719 incremental backport — 2026-12-16

Patch tracked: `.github/patches/beryllium/0003-edt-ft5452-ft8719-compatible.patch`.

- Adds `edt_i2c_chip_data` entries (FT5452: 5 contacts; FT8719: 10 contacts), I2C IDs and OF matches `focaltech,ft5452` / `focaltech,ft8719` to the pinned 5.10.3 EDT driver.
- Adds both compatibles to the EDT binding schema.
- Enables `CONFIG_TOUCHSCREEN_EDT_FT5X06=y` in the build configuration and asserts it in CI.
- The patch intentionally does **not** add or select an EBBG DTS node. The actual FTS8719 dedicated-driver route (`focaltech,fts8719`) and the EDT-compatible route (`focaltech,ft8719`) are distinct driver/binding choices; do not mix their properties.
- The new patch-application and full-build Actions runs are in progress. No compile success for this incremental patch is claimed until those runs finish.

### Gesture scope (kept separate)

- **NVT DT2W:** still requires the correct NT36672A firmware gesture command/ID, IRQ wake path and Android wake event; the current NT36xxx compatible patch does not implement it.
- **FTS/EDT DT2W:** requires controller-specific low-power gesture support and wake IRQ handling. The FT5452 upstream RFC is not evidence of FT8719 support.
- **DT2S:** treat as a display-on Android framework/launcher gesture unless a specific controller requirement is proven. It is not equivalent to kernel suspend wake and must not be implemented as an unconditional power-key loop.
- Neither NVT nor FTS DT2W/DT2S is currently runtime-verified.

Status:
- [x] Add FT5452 / FT8719 match data and DT binding compatibles as an isolated patch.
- [x] Add CI application/configuration assertions for the EDT driver.
- [x] Confirm the new patch applies cleanly to the exact pinned 5.10.3 source (Actions #18 passed: https://github.com/synarwars/SynThink-5.10/actions/runs/49740094444).
- [ ] Compile the EDT driver and pass the full output verification (Build #227 is running: https://github.com/synarwars/SynThink-5.10/actions/runs/49740094409).
- [ ] Identify the exact physical panel/controller variant and reconcile regulator, reset, IRQ, pinctrl and firmware properties.
- [ ] Implement and test controller-specific DT2W for the actual NVT/FTS hardware.
- [ ] Keep DT2S in the Android UI/framework layer unless device evidence requires a kernel hook.


### Additional EBBG integration blocker found in upstream comparison

A direct comparison with current upstream Linux confirms that the pinned 5.10.3 EDT driver has only a single `vcc` regulator handle, while the EBBG FT8719 device description supplies both `iovcc-supply` and `vcc-supply`. Current upstream EDT probe explicitly acquires/enables IOVCC first, waits, then enables VCC and registers cleanup. Therefore the newly added FT8719 match entry alone is **not sufficient** to bring up the EBBG panel. The next driver patch must backport the regulator lifecycle safely (including error unwinding and suspend/resume) and update the binding for `iovcc-supply` before an EBBG node is added.

The current upstream EBBG board DTS uses a separate `sdm845-xiaomi-beryllium-ebbg.dts` and `ebbg,ft8719` panel compatible, with FTS at I2C14 address 0x38, IRQ GPIO31 and reset GPIO32. Keep this as a separate DTB target; do not modify the Tianma/NVT board DTS in-place. Verify the generic `panel` property against the exact 5.10 binding before carrying it over.

References:
- Upstream EBBG DTS: https://github.com/torvalds/linux/blob/d74658b96e25068f71203c4be3d2c2c827f8b10c/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-ebbg.dts
- Upstream EDT driver: https://github.com/torvalds/linux/blob/d74658b96e25068f71203c4be3d2c2c827f8b10c/drivers/input/touchscreen/edt-ft5x06.c
- Upstream EDT binding: https://github.com/torvalds/linux/blob/d74658b96e25068f71203c4be3d2c2c827f8b10c/Documentation/devicetree/bindings/input/touchscreen/edt-ft5x06.yaml


### EBBG display-driver API porting note

The upstream `panel-ebbg-ft8719.c` is a distinct MIPI-DSI DRM panel driver. It requires three panel supplies (`vddio`, `vddpos`, `vddneg`), reset sequencing, a WLED backlight, four DSI lanes and 1080x2246 timing. Its current upstream source uses newer DRM/MIPI helpers (`devm_drm_panel_alloc`, `mipi_dsi_multi_context`, and newer sleep helpers) that must not be copied verbatim into Linux 5.10. The EBBG port needs to use the 5.10 `drm_panel_init/add/remove` and DSI write APIs available in the pinned branch, with explicit cleanup/error unwinding.

This makes EBBG support a coordinated set, not a touchscreen-only patch:
1. Backport the EBBG panel driver against Linux 5.10 DRM APIs.
2. Add its Kconfig/Makefile and panel binding.
3. Backport EDT IOVCC sequencing and binding support.
4. Add a separate EBBG DTS/DTB and keep Tianma/NVT as a separate target.
5. Build both DTBs and run schema checks before device tests.


## IOVCC/VCC sequencing backport — 2026-12-16

Patch: `.github/patches/beryllium/0004-edt-ft5x06-iovcc-regulator.patch`.

- Adds an optional `iovcc` regulator handle to the pinned Linux 5.10.3 EDT driver.
- Preserves old devices that only declare `vcc-supply`: `devm_regulator_get_optional()` treats only `-ENODEV` as absent and propagates `-EPROBE_DEFER`/other errors.
- When IOVCC exists, the probe/resume sequence is IOVCC → 10–100 µs delay → VCC; power-off suspend/remove reverses the supply order.
- If VCC enable fails, IOVCC is disabled to unwind. Both supplies are acquired before either is enabled.
- Adds `iovcc-supply` to the 5.10 binding schema with the existing binding style.
- The exact pinned-source patch context and hunk counts were independently checked; GitHub patch validation #27 passed: https://github.com/synarwars/SynThink-5.10/actions/runs/49783195865.
- Full Build #234 includes the patch and corrected config assertions; it was still compiling at the latest check: https://github.com/synarwars/SynThink-5.10/actions/runs/49783181936.

This is regulator lifecycle groundwork only. It does not add an EBBG DTS node, verify physical rails, implement the EBBG DRM panel driver, or prove FT8719 touch operation.

### CI corrections during this backport

- Patch validation #25 failed because the workflow still asserted the previous binding form `iovcc-supply: true`, while the pinned 5.10 schema uses a `maxItems` supply property. The assertion was corrected to check the property name.
- Patch validation #27 passed with the corrected schema assertion and all patch applications.
- Builds #232/#233 are earlier intermediate revisions and must not be used as the final IOVCC build result.


## NVT DT2W implementation candidate — 2026-12-16

Patch: `.github/patches/beryllium/0005-nt36xxx-double-tap-wake.patch`.

Source evidence from the pinned Beryllium Linux 4.9 vendor driver:
- Host command `0x13` enters Novatek wake-gesture mode; `0x11` enters deep sleep.
- Double tap is gesture ID `15`; the vendor driver also accepts custom data protocol ID `30`, gesture page `1`, function ID `15`.
- The vendor driver's gesture key map reports double tap as `KEY_WAKEUP`.

The 5.10 backport:
- Opts in only when the NVT DT node has `wakeup-source;` and userspace has not disabled device wakeup.
- Serializes controller mode changes against the threaded IRQ, enables IRQ wake, sends command 0x13 and parses only the double-tap ID.
- Reports `KEY_WAKEUP` and a PM wakeup event; it does not synthesize `KEY_POWER`.
- Retains command 0x11 deep sleep when wakeup is disabled and fixes the error path to re-enable IRQ if the sleep command fails.
- Adds `wakeup-source: true` to the NT36xxx binding and the build-script transformation for the Beryllium NVT node.

Patch validation #37 passed for the driver/binding patch application before the CI workflow was extended to assert the DTS opt-in. The current workflow validation #40 and full build #246 include the complete updated DTS transformation and assertions:
- Validation #40: https://github.com/synarwars/SynThink-5.10/actions/runs/49784623976
- Build #246: https://github.com/synarwars/SynThink-5.10/actions/runs/49784545998

This is still a compile/contract candidate, not runtime proof. The 4.9 source confirms the firmware protocol, but actual wake behavior must be tested on the physical NT36672A panel and exact firmware. DT2S remains an Android display-on gesture, not implemented by this kernel patch. FTS/FT8719 DT2W is separate and remains open.


## FT8719 DT2W port — 2026-12-16

Patch: `.github/patches/beryllium/0006-edt-ft8719-double-tap-wake.patch`.

The Beryllium vendor FocalTech driver provides concrete FT8719 gesture protocol evidence:
- Gesture setup registers: `0xD1`, `0xD2`, `0xD5`–`0xD8` are programmed to `0xFF`.
- Gesture enable: register `0xD0 = 0x01`; resume disables it with `0xD0 = 0x00`.
- Gesture report header: read from `0xD3`; double tap is gesture ID `0x24`.
- Vendor gesture mapping reports double tap as `KEY_WAKEUP`.

The 5.10 patch adds this only to the FT8719 chip data, not FT5452. It uses `wakeup-source` opt-in, synchronizes IRQ disable/enable around mode changes, enables IRQ wake, reports `KEY_WAKEUP`, and restores normal controller mode on resume. It does not alter the Tianma/NVT DTB or select an EBBG panel node.

- Patch `0006` has been added to the build script and isolated patch-validation workflow.
- Full build #260 and validation #54 are running on the first integrated revision; newer build #261 / validation #55 include the final loop-index warning cleanup.
- Build #260: https://github.com/synarwars/SynThink-5.10/actions/runs/49786439440
- Validation #54: https://github.com/synarwars/SynThink-5.10/actions/runs/49786439537

This is not runtime proof. The EBBG DTS still needs a separate target, and the FT8719 firmware on the actual panel must match the vendor protocol. DT2S remains a separate Android display-on gesture. FT5452 gesture support is intentionally not inferred from FT8719.


## Low-power wake and battery acceptance — 2026-12-16

Upstream review adds an important caution for the gesture path. A 2025 touchscreen DTS correction for the SDM845 Shift6mq/FT5452 removed `wakeup-source` because it prevented the touchscreen regulators and IRQ from being disabled during suspend and could cause unexpected battery drain. The author explicitly deferred re-adding it until low-power and tap-to-wake behavior were implemented and tested:
- https://lkml.iu.edu/hypermail/linux/kernel/2510.2/10683.html

This is not a reason to remove wake support from the POCO F1 EBBG FT8719 or Tianma NVT path blindly; the electrical design and firmware are different. It is a requirement to treat wake mode as a power-state transition, not just an input event.

Acceptance rules:
1. Do not set `wakeup-source` on the FT5452 path without confirming its firmware gesture protocol, regulator policy and IRQ wake behavior. FT5452 currently has match data only.
2. Keep FT8719 DT2W opt-in and limited to the confirmed EBBG controller/panel variant. Validate whether IOVCC/VCC must remain enabled in gesture mode or whether the controller supports a lower-power state.
3. For NVT, measure suspend current with gesture mode disabled and enabled; confirm reset, regulator and IRQ state transitions and that resume reliably exits gesture mode.
4. Test repeated suspend/resume, false wakes, pocket/proximity conditions, missed wake events and overnight battery drain.
5. Do not treat a successful compile or `wakeup-source` property as proof of working DT2W.
6. DT2S is a separate screen-on gesture/policy feature; specify the tap interval, spatial threshold, active area, enable control and false-trigger safeguards before implementing it.

The upstream FT5452/FT8719 support patch adds controller match data and documents FT5452 as up to five touch points and FT8719 as up to ten; it identifies FT8719 as used by the POCO F1 EBBG variant. This validates the match-data approach, not the custom gesture or power-state patches:
- https://lkml.iu.edu/hypermail/linux/kernel/2405.2/04443.html

## Integrated gesture-source audit — 2026-12-17

Build #452 compiled the NVT and EDT touchscreen drivers and the separate EBBG FT8719 panel capability. The build script also applies the FT5452 gesture transformer and runs the static gesture audit before compilation. FT5452 is therefore no longer merely match-data support: the distinct firmware-mask implementation (D1 mask, D0 mode, D3 report, separate gesture input and event-tap-double child mapping) is present in the source build.

None of these gesture paths is enabled in the generic Beryllium DTS. The generic profile rejects wakeup-source and event-tap-double until the actual panel/controller, firmware and low-power rail behavior are identified. The EBBG FT8719 panel driver is compiled as a capability, while the generic DTS still selects Tianma. ROM DTBs use legacy novatek,NVT-ts and focaltech,focal compatibles; direct consumption by the current 5.10 drivers remains unresolved. DT2S remains an Android-side display-on policy, not a kernel DT2W feature.

The next build now archives a dedicated touch-wake-audit.md report alongside kernel diagnostics. This records static source separation and fail-closed policy without claiming hardware gesture behavior.
