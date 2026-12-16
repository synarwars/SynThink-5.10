# ArrowOS 13 source ROM — release Arrosos13

Status: **ZIP DOWNLOAD + SHA-256 + CRC AUDIT PASS; BOOT/PARTITION AUDIT IN PROGRESS**

## Release asset identity

- Repository: https://github.com/synarwars/SynThink-5.10
- Release: https://github.com/synarwars/SynThink-5.10/releases/tag/Arrosos13
- Tag: `Arrosos13`
- Release title: `rom arrow os`
- Asset: `source-romarrow13.zip`
- Asset ID: `886683222`
- Asset size: `1,166,800,305` bytes
- GitHub SHA-256: `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`
- Direct asset: https://github.com/synarwars/SynThink-5.10/releases/download/Arrosos13/source-romarrow13.zip
- Release published: 2026-12-15 19:18:35 UTC (metadata)
- Current kernel version, exact ROM fingerprint/build identity and active device installation: **NOT CONFIRMED**.

The release metadata proves that GitHub has an uploaded ZIP asset with this name, size and digest. It does not reveal the ZIP directory entries or prove that the file is a complete flashable ROM. Do not infer that it contains boot.img, vendor, fstab or partition metadata until the archive itself is read.

## Project objective

Use this source ROM as the first concrete evidence bundle for the SynThink 5.10 bring-up on POCO F1 / beryllium, while preserving the user's central requirement: boot Linux 5.10 in a ROM environment that currently uses Linux 4.9. The first filesystem target remains **system ext4**.

Do not mark this ROM as the user's active installed build until its build identity and current `uname -a` are verified.

## Required archive inspection

Once the ZIP bytes are available to the inspection environment, first run a non-extracting archive listing and integrity test. Record:
- ZIP central-directory listing, compression methods, file sizes and CRCs.
- `boot.img`, `dtbo.img`, `vbmeta.img`, `vendor_boot.img` if present.
- ROM updater scripts, payload metadata and partition image names.
- Vendor/system image or extracted trees, `fstab*`, first-stage init rc files.
- `modules.load*`, kernel modules, firmware and SELinux policy.
- Logical-partition metadata / super image and actual system filesystem type.

Then extract only required evidence into a controlled audit directory. Hash every extracted input and keep the original archive unchanged.

## Current inspection limitation

The full 1.166 GB asset was downloaded by GitHub Actions, SHA-256 matched the release digest, and ZIP CRC validation passed. The ZIP contains nine entries, including two boot images and system/system_ext/vendor Brotli-compressed block payloads plus transfer lists. The initial audit does not yet reconstruct partition images or verify the live partition map, vendor modules, or runtime mount state. Boot ramdisk extraction and transfer-list command inspection have been added as the next automated audit stage.

If direct asset retrieval remains unavailable, provide the ZIP as a conversation attachment or provide a smaller evidence bundle containing the archive listing plus extracted boot image, DTBO, vendor fstab/init, partition metadata and modules inventory. Do not re-upload or replace the release asset solely to work around this limitation.

## Boot and filesystem acceptance gates

1. Verify ZIP integrity and archive manifest.
2. Identify exact ROM build and confirm it is the intended Linux 4.9 target.
3. Inspect boot header, ramdisk, cmdline/bootconfig, DTB/DTBO and vendor boot integration.
4. Establish actual system partition mapping and filesystem type from image/fstab/device evidence; ext4 is the first target.
5. Check first-stage mount dependencies and Linux 4.9 vendor module ABI requirements against Linux 5.10.
6. Prepare packaging only after static audit and define a tested rollback path.
7. Physical POCO F1 boot, Android userspace startup and proof of system mounted as ext4 are required for BOOT PASS.

## Current status

- Kernel source audit: PASS (run 49621562109, commit 83474f08d4be83e2e25c2aae902a27b1de7f89bc).
- Baseline kernel build: PASS (Build #26, run 49617678203).
- ROM release metadata: VERIFIED.
- ZIP integrity and contents: NOT INSPECTED.
- System ext4 / partition map: NOT VERIFIED.
- Physical boot: NOT TESTED.

No EROFS, dynamic-partition expansion, thermal tuning, CPU/GPU tuning or flashable ROM-specific package is authorized by release metadata alone. Keep the boot objective first.


## Follow-up: user-uploaded `arrowos.zip` inspected

The user supplied `arrowos.zip` directly in chat. Its SHA-256 is `679d3f6f860628d770bc15411174af0baebaf7922aa0c9a2f3a02ce7848da77d`, size 34,681,579 bytes, and ZIP integrity test passed. It contains six entries: two boot images, three transfer lists and vbmeta. It is not the 1.16 GB `source-romarrow13.zip` release asset; it matches the previously identified 34.68 MB `arrowos.zip` release asset by digest.

The full findings are in [UPLOAD_AUDIT.md](UPLOAD_AUDIT.md). Key result: `boot.img` ramdisk `fstab.qcom` declares system, system_ext and vendor as ext4 first-stage mounts. Both boot images contain Linux 4.9.337. `boot-4.9-gua.img` carries a Beryllium P2 v2.1 DTB; `boot.img` carries a generic SDM845 QRD DTB. The archive does not include system/vendor block data, images, vendor modules or firmware. Therefore actual partition contents, module ABI and runtime ext4 are still unverified.


## Automated download and audit workflow

The repository now contains a manual workflow: [Download and audit ArrowOS ROM release](../../.github/workflows/rom-release-audit.yml).

To run it:
1. Open the SynThink-5.10 repository on GitHub.
2. Select **Actions** → **Download and audit ArrowOS ROM release**.
3. Select **Run workflow** on branch `work/full-source-bootstrap`.
4. Keep the default tag `Arrosos13` and asset `source-romarrow13.zip`, unless auditing another asset.
5. Wait for the workflow to finish. Download the original ZIP from artifact `Arrosos13-ROM-source-Arrosos13` (7-day retention) and the audit report from `Arrosos13-ROM-audit-Arrosos13` (30-day retention).

The audit script is `tools/audit_rom_release.py`. It verifies release asset size and SHA-256 (when GitHub provides the digest), tests ZIP CRC integrity, lists all members and reads the first boot-header page from boot-image candidates without extracting or modifying the ROM. The original release asset remains unchanged.

The first Actions execution has not yet been validated. Do not mark the 1.16 GB release ZIP inspected until the workflow run completes successfully and its audit report is reviewed. This workflow is separate from the earlier 34.68 MB `arrowos.zip` that the user attached in chat.


## Automated audit attempt #1 — root cause and correction

The first automatic push-triggered run (49627652350) failed before download. Its job log showed that `inputs.release_tag` and `inputs.asset_name` are empty for a `push` event; workflow_dispatch defaults do not populate those fields on push. The resulting release API URL had an empty tag and returned HTTP 404. This was a workflow input-context bug, not a ZIP integrity failure.

The workflow now applies explicit expression fallbacks for both event types and downloads the selected asset through the GitHub Release Asset API using its resolved asset ID and the octet-stream response. This avoids relying on the browser-download URL. The correction is awaiting a fresh Actions run; archive contents remain uninspected until that run succeeds.


## Full release archive audit — PASS (2026-12-15)

ROM Release Audit #4: run [49628484810](https://github.com/synarwars/SynThink-5.10/actions/runs/49628484810), commit `8a2ab79a2cf86eee66fe8791c0a89d947a8638f6` — SUCCESS. The workflow downloaded the complete release asset and published both the source ZIP and audit report artifacts.

Verified archive facts:
- Asset `source-romarrow13.zip`, 1,166,800,305 bytes.
- SHA-256 `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`, exactly matching GitHub release metadata.
- ZIP CRC test PASS; 9 entries.
- Members: `boot.img`, `boot-4.9-gua.img`, `system.new.dat.br`, `system.transfer.list`, `system_ext.new.dat.br`, `system_ext.transfer.list`, `vendor.new.dat.br`, `vendor.transfer.list`, `vbmeta.img`.
- Both boot candidates have Android boot magic and 4096-byte page size. `boot.img`: kernel 22,779,258 bytes, ramdisk 1,364,576 bytes. `boot-4.9-gua.img`: kernel 16,749,844 bytes, ramdisk 1,362,149 bytes.
- No standalone `dtbo.img`, raw `system.img` or raw `vendor.img` in the ZIP. The three `.new.dat.br` payloads are present; transfer lists are metadata and need reconstruction to inspect filesystem contents.

Artifacts from run #4:
- Original ZIP: artifact ID `16922351438`, expires 2026-12-22.
- Initial audit report: artifact ID `16922421435`, expires 2027-01-14.

The new payload audit stage extracts Android boot ramdisks and inventories transfer-list commands. It does not yet reconstruct .new.dat.br payloads into ext4 images; therefore actual filesystem type, partition size/layout, fstab content and vendor module ABI remain pending. Do not mark system-ext4 compatibility as passed from ZIP contents alone.

Source Audit #49: run [49628484982](https://github.com/synarwars/SynThink-5.10/actions/runs/49628484982) — SUCCESS. This verifies pinned source and scripts, not ROM boot compatibility.

Current gates: BASELINE KERNEL BUILD PASS; FULL ROM ZIP HASH/CRC PASS; BOOT RAMDISK + TRANSFER METADATA AUDIT IN PROGRESS; EXT4 IMAGE/PARTITION AUDIT PENDING; PHYSICAL POCO F1 BOOT NOT TESTED.


## Boot ramdisk inspection — findings

The boot/payload audit run `49629207909` completed successfully and produced artifact `16921812325`. Both boot images were parsed as Android boot header v1 with 4096-byte pages and gzip-compressed CPIO ramdisks. The extracted ramdisk files were reviewed directly.

Both `boot.img` and `boot-4.9-gua.img` contain the same `fstab.qcom` declarations for first-stage ext4 mounts:
- `/dev/block/by-name/system` mounted at `/system` as ext4, `ro,barrier=1,discard`, `wait,first_stage_mount`.
- `/dev/block/by-name/cust` mounted at `/system_ext` as ext4, `ro,barrier=1,discard`, `wait,first_stage_mount`.
- `/dev/block/by-name/vendor` mounted at `/vendor` as ext4, `ro,barrier=1,discard`, `wait,first_stage_mount`.

The `boot-4.9-gua.img` ramdisk also contains an `init.tuna.rc` file with an unrelated legacy OMAP userdata mount line; do not use that line as a Beryllium partition mapping. The `fstab.qcom` block-device paths above are the relevant SDM845 entries. The fstab declares the expected mount configuration, but does not prove actual on-device partition identity, size or runtime mount success.

Transfer lists are version 4. Headers report total block counts: system 393,672; system_ext 102,716; vendor 173,278. The first reconstruction attempt failed closed because one transfer-list range exceeded the declared total block count. The failure is being diagnosed with the exact offending command before any reconstructed image or filesystem claim is accepted. No raw partition image has been accepted yet.

Current gates: release ZIP hash/CRC PASS; boot header and ramdisk extraction PASS; declared system/system_ext/vendor ext4 fstab PASS; partition payload reconstruction NOT YET PASS; filesystem superblock / vendor content / module ABI PENDING; physical boot NOT TESTED.


### Transfer-list reconstruction diagnosis — 2026-12-15

The first partition reconstruction attempt failed on an `erase` command: `erase 4,379706,753152,754177,773491` while the new system image declares 393,672 blocks. This is an old-layout erase range and can legitimately refer to blocks beyond the new image geometry. Since the reconstruction output is pre-zeroed and erase commands carry no new payload bytes, the auditor now ignores erase ranges while strictly validating all `new` and `zero` ranges against the new image block count. This correction is being re-tested; no partition image is marked reconstructed until the exact byte count and filesystem probes pass.


## GPU userspace and vendor ABI follow-up — 2026-12-15

The ROM's Linux 4.9 KGSL UAPI has been compared against the Beryllium 5.4 donor: 55 common ioctl numbers and 50 common 64-bit structure sizes match. The donor nevertheless has six sparse GPU ioctl operations disabled in both native and compat dispatch, and one additional compat-only gap for GPUOBJ_SET_INFO. This must be reconciled against the ROM's actual vendor GPU libraries before deciding whether sparse support is needed.

A refreshed release audit is being used to inventory vendor GPU/display ELF libraries, DT_NEEDED dependencies, device-interface strings, Adreno firmware hashes and MDT program headers. The audit is read-only; it does not execute or flash vendor binaries/firmware. It should help distinguish required KGSL/GMU paths from optional features, but strings alone do not prove runtime usage.

No KGSL driver source has been imported into Linux 5.10.3 yet. The ext4 first-stage mount path remains unchanged, and physical POCO F1 boot remains NOT TESTED.


## ZAP MDT loader verification gate

The refreshed vendor audit now also records raw ELF32 program-header flags from `a630_zap.mdt`, including Qualcomm's `QCOM_MDT_RELOCATABLE` bit, and calculates the exact `qcom_mdt_get_size()` result (4 KiB-aligned span). This is required before adapting the 5.10 MDT/PAS ZAP loader or adding any reserved-memory node. Do not infer the required reserved region from `p_memsz` alone or from the ELF `p_align` field.

## Transfer-list strict reconstruction check — 2026-12-16

The payload auditor now treats transfer-list header line 2 as the target image block count, ignores `erase` ranges as old-layout metadata, and strictly validates every `new`/`zero` range against that count. It rejects overlapping ranges, incomplete coverage, out-of-bounds ranges, unsupported commands, and mismatched `.new.dat` byte counts. The output image is sized to the exact header block count, not inferred from the last range. The audit also records the `blkid` filesystem type for each reconstructed partition.

The ROM release audit workflow is triggered by this script update. Until that run completes, system/system_ext/vendor image reconstruction and actual ext4 superblock results remain pending. The boot ramdisk's ext4 fstab declarations are not treated as proof of the partition payload filesystem.
## Transfer-list header semantics correction — 2026-12-16

The first strict-bounds rerun exposed an incorrect assumption in the auditor: Android block-OTA header line 2 is the **total number of blocks expected to be written**, not the maximum destination block index or full partition geometry. AOSP's recovery implementation states this explicitly ([`blockimg.cpp`](https://android.googlesource.com/platform/bootable/recovery/+/2f6ed0524eabdad3daaa1c4ff08a4f7889696f1f/updater/blockimg.cpp)). The observed `new` command legitimately addressed destination blocks beyond the header write count.

The auditor now validates that the sum of `new` and `zero` destination ranges equals the header write count, rejects overlapping ranges and malformed commands, and sizes the reconstructed sparse image to the highest destination block end. It continues to ignore old-layout `erase` ranges. The resulting image must still pass filesystem-superblock and `debugfs` inspection before being accepted as a complete filesystem image. This correction is being re-run against the full release asset.
## Payload reconstruction and filesystem audit — PASS (2026-12-16)

- Run [49690696261](https://github.com/synarwars/SynThink-5.10/actions/runs/49690696261) completed SUCCESS. The transfer-list parser now correctly treats header line 2 as expected write-block count, ignores old-layout `erase` ranges, checks new/zero coverage and rejects overlaps.
- Reconstructed `system`, `system_ext` and `vendor` images all report `TYPE=ext4` from `blkid` and were inspected with `debugfs`.
- Reconstructed image sizes: system 3 GiB (786432 blocks), system_ext 832 MiB (212992 blocks), vendor 1 GiB (262144 blocks). Header write-block counts: 393672 / 102716 / 173278.
- No conventional kernel module trees were found at `/lib/modules`, `/vendor_dlkm/lib/modules`, `/odm_dlkm/lib/modules` or equivalent audited paths. This suggests the ROM relies on built-in drivers for these paths; it is not proof that no vendor-loadable modules exist anywhere.
- Vendor GPU userspace includes 32-bit and 64-bit `vulkan.adreno.so`, `libEGL_adreno.so`, `libGLESv1_CM_adreno.so`, `libGLESv2_adreno.so`, `libgsl.so`, `libadreno_utils.so`, `gralloc.sdm845.so` and `hwcomposer.sdm845.so`.
- Vendor A630 firmware found: `a630_zap.mdt/.elf/.b00/.b01/.b02`, `a630_gmu.bin`, `a630_sqe.fw`; hashes and ELF/load-segment metadata are stored in `payloads/partition-audit.json` within the artifact.
- The ROM payload audit verifies filesystem and vendor ABI evidence; it does not prove the target kernel can mount/boot the ROM.