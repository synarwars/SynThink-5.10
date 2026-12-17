# SynThink 5.10 continuation — FT5452 wake gesture port staged

Updated: 2026-12-17 01:12 UTC

## New engineering work

- Added `.github/scripts/apply-ft5452-gestures.py` to adapt the 2026-11-04 upstream FT5452 wake-gesture RFC to the pinned Linux 5.10 I2C driver.
- FT5452 uses the RFC's distinct D1 gesture mask, D0 enable, D3 output and double-tap ID 0x24. It reports through a separate `edt-ft5x06 gestures` input device and only activates when FT5452 match data, `wakeup-source`, and `event-tap-double` DT child are all present.
- FT8719 keeps its separate Beryllium vendor D1/D2/D5-D8 protocol. The FT5452 port does not overwrite or reuse that path.
- The transform is wired into both `.github/scripts/build-beryllium.sh` and patch-validation workflow. The build script now runs the combined NVT/FT8719/FT5452 static wake audit before configuration/compile.
- FT5452 is not enabled in generic Beryllium DTS; no active panel node is selected until actual panel identity and wiring are verified.
- DT2S remains an Android display/userspace policy, not a kernel-only gesture register function.

## CI

- Build #343 remains last fully completed successful kernel build baseline.
- Build #360: queued — https://github.com/synarwars/SynThink-5.10/actions/runs/49946524589
- Patch Validation #127: in progress — https://github.com/synarwars/SynThink-5.10/actions/runs/49946524134
- Earlier Build #346 reached and passed upstream LZ4 v1.10.0 fetch/contract-audit step, but was cancelled by a later commit before final compile completion.
- Do not mark FT5452 port as compiled or runtime-validated until #360 completes successfully.

## Other audit results

- BakaSU compare `1bb23a222b05...8b98ae9133db` changes only Telegram bot formatting; Manager workflow run `47363854843` builds manager/userspace artifacts, not kernel or handset root runtime.
- The Linux 4.9.337 Aozora donor uses FT8719 and corroborates FT8719 gesture protocol; FT5452 gesture evidence comes from the independent upstream RFC, not the donor.
- Upstream LZ4 v1.10.0 is pinned and compared; production kernel LZ4 remains unchanged.

## Still blocked

KGSL/ION-DMA-BUF/GMU dependencies; four missing board DTB variants and exact active panel; FT5452 firmware updater; panel hardware tests; Android DT2S policy; camera/ISP and VIDC; charger/fuel-gauge/QNOVO/USB-PD; Magisk ramdisk and BakaSU runtime; Linux 4.9 vendor module ABI reconciliation; physical boot and subsystem validation. No boot.img or recovery ZIP is approved.
