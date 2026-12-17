# External ROM / firmware / Linux 4.9 reference assets

Updated: 2026-12-17

These release assets were supplied by the project owner as additional references for the SynThink 5.10 Beryllium bring-up. They are reference inputs, not authorization to flash firmware or overwrite a boot partition. Keep downloaded binaries out of the public Git repository; record hashes and derived audit reports only.

## Registered assets

| Role | Asset | Repository release | Size | Published SHA-256 |
|---|---|---|---:|---|
| ArrowOS 13 ROM source package | `source-romarrow13.zip` | `synarwars/SynThink-5.10`, tag `Arrosos13` | 1,166,800,305 bytes | `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1` |
| POCO F1 Global MIUI firmware | `fw_beryllium_miui_POCOF1Global_V12_0_3_0_QEJMIXM_cf3fccffce_10_0.zip` | `synarwars/SynThink-5.10`, tag `Arrosos13` | 97,947,845 bytes | `f54534b4c8f5672dbfea0d63d8a01a3ee344952d7fb2bed0adc1f4ff326302cf` |
| Linux 4.9 boot reference | `boot-4.9-gua.img` | `synarwars/SynThink-5.4`, tag `source-5.4.302` | 67,108,864 bytes | `7ee552be8c2351a096c908ea99bf55dcf75a2b75fbf5509343a980aff5b68f5e` |

## What these references are for

1. Inspect the ArrowOS 13 ROM package for exact device-tree sources/blobs, vendor and boot image metadata, panel/touch variants, firmware expectations, and the ROM's actual kernel/userspace compatibility assumptions.
2. Inspect the MIUI firmware package as a versioned firmware reference only. Do not flash it as part of kernel testing or mix partitions into the kernel installer. Extract only the metadata and firmware interfaces needed to validate the selected ROM.
3. Inspect `boot-4.9-gua.img` as an additional Linux 4.9 boot-chain/kernel reference. Compare its header, ramdisk, kernel release/build identity, appended FDT inventory, command line and AVB state against the already-recorded stock and working boot images.

## Required binary audit before changing DTB decisions

- [ ] Download each release asset into a private CI/work area and verify the SHA-256 against the GitHub release asset digest recorded above.
- [ ] List and classify the ROM archive contents before extracting large trees; identify exact boot/vendor_boot/dtbo/vbmeta images, device-tree sources and proprietary firmware payloads.
- [ ] Extract all Beryllium FDTs from the ROM's actual boot chain and compare full node/property trees, not just root IDs.
- [ ] Resolve the P2 v2.1 board-ID discrepancy: older screenshot/table records `0x3e`; the later extracted golden-FDT record in `BOOT_IMAGE_INPUTS_2026-12-16.md` records `0x44`. Do not choose either value until the exact FDT bytes and bootloader selection evidence are tied to their source image.
- [ ] Parse `boot-4.9-gua.img` using a verified boot-image tool; compare ramdisk, cmdline, AVB footer/vbmeta, kernel stream and appended DTBs.
- [ ] Cross-check the firmware version against the ROM's expected firmware baseline. Never infer compatibility from the ZIP filename alone.

## Access limitation at registration time

GitHub release metadata was readable and supplied the asset sizes and SHA-256 digests. The current GitHub content connector cannot download binary release assets, and direct binary download was unavailable in this session. Therefore the ZIP contents and `boot-4.9-gua.img` internals have **not** been inspected here. No claims about their DTBs, panel, firmware payloads or kernel identity are made in this record.

## Source links

- ROM: https://github.com/synarwars/SynThink-5.10/releases/download/Arrosos13/source-romarrow13.zip
- Firmware: https://github.com/synarwars/SynThink-5.10/releases/download/Arrosos13/fw_beryllium_miui_POCOF1Global_V12_0_3_0_QEJMIXM_cf3fccffce_10_0.zip
- Linux 4.9 boot: https://github.com/synarwars/SynThink-5.4/releases/download/source-5.4.302/boot-4.9-gua.img
