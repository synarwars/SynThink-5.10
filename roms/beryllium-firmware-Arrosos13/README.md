# POCO F1 firmware candidates — Arrosos13

Release: https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13

## Download and integrity result

Dedicated workflow run [#7](https://github.com/synarwars/SynThink-5.10/actions/runs/49636705971) completed successfully on 2026-12-15. Both original ZIP assets were downloaded from the release, checked against GitHub asset size and SHA-256 metadata, CRC-tested, inventoried, and published as artifacts.

| Asset | GitHub asset ID | Size | SHA-256 | ZIP CRC |
|---|---:|---:|---|---|
| `fw_beryllium_miui_POCOF1Global_V12_0_3_0_QEJMIXM_cf3fccffce_10_0.zip` | `886835664` | `97,947,845` | `f54534b4c8f5672dbfea0d63d8a01a3ee344952d7fb2bed0adc1f4ff326302cf` | PASS |
| `moded.mi.8.firmware.zip` | `886847989` | `99,133,925` | `e9f161e3523af52dedb28a091a29f9a848f26973042fdc9bcbe911867a72eec6` | PASS |

Artifacts from run #3:
- Original ZIPs: artifact `16926505412`, name `POCO-F1-firmware-original-zips`, 14-day retention.
- Audit reports: artifact `16926115473`, name `POCO-F1-firmware-audit-reports`, 90-day retention.

## Read-only installer and payload findings

Both packages have an explicit updater-script device guard for `beryllium`. The scripts were read as text only; neither `update-binary` nor the installer was executed.

### MIUI Global V12.0.3.0 QEJMIXM package

- Metadata target: `Xiaomi/beryllium/beryllium:10/.../V12.0.3.0.QEJMIXM:user/release-keys`.
- Pre-device: `beryllium`; post SDK 29; security patch 2020-12-01.
- Declared write operations: 16, covering 15 unique image payloads.
- Writes `abl_a` and `abl_b`; other declared targets include A-only names such as `xbl_a`, `tz_a`, `hyp_a`, plus non-suffixed `modem`, `dsp`, `bluetooth`.
- No `logo.img`, `vbmeta.img`, or `dtbo.img` payload is present in the inventory.

### moded.mi.8.firmware package

- Updater-script target text: `Xiaomi/beryllium/beryllium:10/.../V12.0.1.0.QEJMIXM:user/release-keys`.
- Device guard: `beryllium`.
- Declared write operations: 17, covering 16 unique image payloads.
- Includes `logo.img` and writes it to `/dev/block/bootdevice/by-name/logo`.
- Also writes `abl_a` and `abl_b`; other targets include A-only and non-suffixed partitions.

### Cross-package comparison

All 15 payload image names shared by both packages have different SHA-256 hashes. The second package additionally contains `logo.img`. These are distinct firmware sets, not interchangeable copies. Do not combine their images or flash both packages.

The V12.0.3.0 metadata is a newer declared MIUI build than V12.0.1.0, but this does **not** prove which firmware is currently installed on the user's device, nor that either update is needed for the kernel bring-up.

## Relevance to Linux 5.10 bring-up

Firmware partitions can affect early Qualcomm subsystem initialization (for example AOP, modem, DSP, TZ, XBL and related services), but the package names alone do not prove a kernel dependency or a boot failure cause. The firmware ZIP audit does not validate the currently installed partition contents, bootloader state, active slot, anti-rollback state, or compatibility with this exact ROM.

Before any firmware change:
1. Record the device's current firmware/build and partition state from the running POCO F1.
2. Compare that baseline to the exact ROM release requirements and updater-script targets.
3. Check A/B slot behavior and recovery/rollback availability.
4. Only change firmware if a specific incompatibility is demonstrated.

No firmware has been flashed. No device firmware state has been inferred.

## Automated workflow

Workflow: [Download and audit POCO F1 firmware](../../.github/workflows/beryllium-firmware-audit.yml)

It downloads both named assets, verifies size/SHA-256/ZIP CRC, inventories entries, parses device guards and build metadata, checks every declared payload path exists, records every partition write and computes payload hashes. It publishes original ZIPs and reports separately.

Current status:
- Release metadata: VERIFIED.
- Both downloads, SHA-256 and ZIP CRC: PASS.
- Installer text/partition target audit: PASS (read-only).
- Shared payload comparison: all shared images DIFFER.
- Firmware flash or device validation: NOT PERFORMED.


## Match against the Arrosos13 vendor image

The reconstructed Arrosos13 vendor image's `/build.prop` reports `ro.vendor.build.fingerprint=Xiaomi/beryllium/beryllium:10/QKQ1.190828.002/V12.0.3.0.QEJMIXM:user/release-keys`. This exactly matches the MIUI Global V12.0.3.0 package's declared post-build fingerprint and is newer than the V12.0.1.0 target in `moded.mi.8.firmware.zip`.

For this ROM release, V12.0.3.0 is therefore the **release-matched firmware candidate**. This is not permission to flash it: the device's currently installed firmware and anti-rollback/slot state are still unknown. Do not downgrade a device that is already on a newer or different compatible firmware, and do not flash the V12.0.1.0 package just because it is present in the release.


## Re-verified artifact review — 2026-12-15

Firmware audit #7 [run 49636705971](https://github.com/synarwars/SynThink-5.10/actions/runs/49636705971) completed SUCCESS. Original ZIP artifact `16926505412` and report artifact `16926115473` were downloaded and inspected. The V12.0.3.0 package declares 16 writes across 15 unique payloads; V12.0.1.0 declares 17 writes across 16 payloads and additionally writes logo. Both packages write low-level boot-chain/subsystem partitions including ABL, XBL, TZ, AOP, modem and DSP. All 15 shared payload hashes differ. Arrosos13 vendor fingerprint matches V12.0.3.0. No firmware was flashed; actual device firmware, active slot and anti-rollback state remain unknown.


## Match against the Arrosos13 vendor image

ROM payload audit [run 49641779825](https://github.com/synarwars/SynThink-5.10/actions/runs/49641779825) found this vendor fingerprint:

`Xiaomi/beryllium/beryllium:10/QKQ1.190828.002/V12.0.3.0.QEJMIXM:user/release-keys`

The vendor image also reports Android 13 / SDK 33. Therefore the `fw_beryllium_miui_POCOF1Global_V12_0_3_0_QEJMIXM_...zip` package's declared target build matches the ROM vendor base exactly. `moded.mi.8.firmware.zip` declares V12.0.1.0.QEJMIXM and is an older, different firmware baseline; do not treat it as interchangeable or combine the two packages.

The V12.0.3.0 installer statically declares writes to A/B bootloader-related partitions plus AOP, QUPFW, TZ, storsec, keymaster, Bluetooth, XBL, modem, DSP, CMNLib and HYP. The audit did not execute the installer or flash anything. This firmware is the compatibility reference for the kernel project; it is not an instruction to flash it again. Confirm actual device partition versions/state before any firmware operation.
