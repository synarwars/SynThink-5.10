# POCO F1 firmware candidates — Arrosos13

Release: https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13

Two firmware ZIP assets were added to this release after the ROM-source audit was created. They are now tracked separately from the ROM payload:

| Asset | GitHub asset ID | Size | SHA-256 |
|---|---:|---:|---|
| `fw_beryllium_miui_POCOF1Global_V12_0_3_0_QEJMIXM_cf3fccffce_10_0.zip` | `886835664` | `97,947,845` | `f54534b4c8f5672dbfea0d63d8a01a3ee344952d7fb2bed0adc1f4ff326302cf` |
| `moded.mi.8.firmware.zip` | `886847989` | `99,133,925` | `e9f161e3523af52dedb28a091a29f9a848f26973042fdc9bcbe911867a72eec6` |

These values come from the GitHub release metadata. They are expected digests, not yet a successful local download/hash/CRC result. The dedicated workflow must complete before either archive is marked audited.

## Automated workflow

Workflow: [Download and audit POCO F1 firmware](../../.github/workflows/beryllium-firmware-audit.yml)

It downloads both named assets from the selected release tag, verifies the exact byte size and GitHub SHA-256 digest, tests ZIP CRC integrity, inventories every archive member, and flags firmware-related filenames plus installer scripts. It publishes:
- `POCO-F1-firmware-original-zips`: original ZIP files, 14-day retention.
- `POCO-F1-firmware-audit-reports`: Markdown and JSON audit reports, 90-day retention.

Run manually from GitHub Actions → **Download and audit POCO F1 firmware**. Default tag: `Arrosos13`.

## Bring-up relevance and safety boundary

The audit is read-only: it does not extract and execute installer scripts, flash partitions, replace firmware, or alter the user's device. Filename matches are only triage clues. The actual package contents, partition targets, firmware component versions, board compatibility and install-script behavior must be reviewed before deciding whether either package is needed.

Do not flash both packages or combine their contents. First compare the exact Beryllium firmware baseline expected by the ROM, current device firmware and bootloader/baseband requirements. Firmware ZIP integrity alone does not establish compatibility with Linux 5.10 or prove that updating firmware is necessary.

Current status:
- GitHub release metadata for both assets: VERIFIED.
- Download, SHA-256 and ZIP CRC by dedicated workflow: PENDING CI.
- Firmware payload and install-script review: PENDING audit artifact.
- Firmware flash or device validation: NOT PERFORMED.
