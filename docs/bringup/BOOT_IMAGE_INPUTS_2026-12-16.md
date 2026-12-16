## Runtime custody note — 2026-12-16 18:05 UTC

The input hashes, sizes and prior inspection results above remain the canonical record for the two user-supplied images. The original binary files are not mounted in the current continuation runtime (the only currently mounted conversation attachment is the Build #311 diagnostic ZIP). Do not claim that the original boot images or extracted golden FDT binaries are present in the current local directory. Do not fabricate replacements from hashes. Their original private copies must be restored to the private working area and re-hashed before any further binary-level extraction, repackaging or AVB validation. The binaries must remain out of the public repository.
# Boot image inputs supplied for SynThink 5.10 bring-up

Updated: 2026-12-16

## User-provided files

The user supplied two Android boot images in this conversation. They are recorded as local analysis inputs only; **do not commit or publish the binary boot images to the public repository**.

| Conversation filename | User's stated role | Size | SHA-256 |
|---|---|---:|---|
| `boot.img` | Original / stock boot image from the ROM | 67,092,480 bytes | `40aa0fc9aa015793eddc6153b32794bdc88004ea3b2507cfe40971d68c7c8682` |
| `boot-working.img` | Boot image currently working / currently used by the user | 67,108,864 bytes | `bd84ae7f6386f6cfc18e47e00372d9398cfd71b9227c536a950e04ebfcddc2df` |

## Header facts inspected

Both files have Android boot magic `ANDROID!`, legacy Android boot header version 1, and 4096-byte page size.

| Header field | Stock `boot.img` | Current working `boot-working.img` |
|---|---:|---:|
| Kernel size | 22,779,258 bytes | 16,749,844 bytes |
| Ramdisk size | 1,364,576 bytes | 1,362,322 bytes |
| Page size | 4096 | 4096 |
| Header version | 1 | 1 |
| Header size | 1648 | 1648 |
| Embedded recovery DTBO size | 0 | 0 |
| Embedded DTB size in v1 header | 0 | 0 |

These are initial header-level observations only. They do not identify the board revision, panel/touch variant, kernel build identity, ramdisk contents, AVB/vbmeta state, boot partition layout, or whether the two images share compatible vendor boot assumptions. Header DTB size zero also does not prove there is no appended/externally supplied DTB elsewhere in the boot flow.

## Required handling and comparison plan

1. Preserve both files unchanged as reference inputs. Never overwrite either one.
2. Treat stock `boot.img` as the ROM baseline and `boot-working.img` as the known-working user baseline. Do not assume either is the exact ArrowOS build/source revision until ramdisk properties and embedded metadata are inspected.
3. Unpack both with a verified Android boot image tool (for example, a pinned `magiskboot`/AOSP unpack implementation) and record kernel, ramdisk, cmdline, board/header fields, DTB/DTBO locations, AVB footer/hashtree/signature state and component hashes.
4. Compare ramdisk and boot metadata before integrating SynThink's `Image`. Preserve the selected baseline's ramdisk and boot header values. Identify whether the ROM expects a separate vendor_boot or appended DTB and establish the exact Beryllium board variant.
5. Compare the working kernel against the stock kernel and SynThink build outputs. Do not assume the working image's kernel is the original ROM kernel.
6. Build only one All-in-One recovery ZIP for TWRP and OrangeFox after board/DTB and boot-layout checks are complete. Installer must abort on unknown device/board/DTB mismatch and must preserve a restorable backup.
7. Do not flash either uploaded reference image directly as a SynThink test artifact. Do not write to modem, vendor, firmware or unrelated partitions.

## Current status

- [x] Both user-supplied files received and readable in the current session.
- [x] File sizes, SHA-256 hashes and Android header v1/page-size fields recorded.
- [ ] Full unpack and ramdisk/metadata inspection.
- [ ] Board revision and panel/touch identity confirmed.
- [ ] Compare stock and working kernels/ramdisks/boot metadata.
- [ ] Match SynThink Image and DTB to the actual device/ROM.
- [ ] Produce and validate the single TWRP/OrangeFox All-in-One test ZIP.
- [ ] Physical backup/flash/boot/restore test.

The presence of these two inputs removes the previous blocker of having no boot-image references available. It does **not** yet establish a safe flashable ZIP; the next task is to unpack and compare both images, not to ask the user to upload them again.


## Unpack-level inspection (2026-12-16)

Both ramdisks were decompressed from their gzip streams and parsed as Android `newc` CPIO archives without modifying the uploaded inputs.

| Component | Stock `boot.img` | Working `boot-working.img` |
|---|---:|---:|
| Kernel stream | gzip, 22,779,258 bytes | gzip, 16,749,844 bytes |
| Ramdisk stream | gzip, 1,364,576 bytes | gzip, 1,362,322 bytes |
| Ramdisk decompressed size | 3,029,760 bytes | 3,030,432 bytes |
| CPIO entries (including trailer) | 14 | 19 |
| `init` file | 3,023,224 bytes | 3,023,224 bytes |
| `fstab.qcom` | 3,607 bytes | 3,607 bytes |
| `system/etc/ramdisk/build.prop` | 1,119 bytes | 1,119 bytes |

Shared `init`, `fstab.qcom`, and ramdisk `build.prop` payloads have identical SHA-256 hashes in both images. The working ramdisk additionally contains `init.tuna.rc` (129 bytes), `fstab.tuna` (6 bytes), and two tiny backup-like entries (`init.tuna.rc~`, `fstab.tuna~`). The stock archive does not contain those tuna-named entries. The zero-byte directory entries are not meaningful payload differences.

The boot header is v1 with 4096-byte pages and `second_size=0`. Android header v1 does not define the v2 appended-DTB-size field; the bytes at the v2 field offset must not be interpreted as a valid DTB size for these v1 images. No separate second-stage image is declared. The kernel streams begin with gzip magic. A verified `magiskboot`/AOSP unpacker is not installed in the current local runtime, so cmdline, AVB footer, full kernel decompression, embedded FDT table and component signing/footer metadata are **not yet fully unpacked or validated**.

### What this establishes / does not establish

- [x] The ramdisk archives are readable and structurally valid newc CPIO after gzip decompression.
- [x] The key shared ramdisk payloads (`init`, `fstab.qcom`, `build.prop`) are byte-identical.
- [x] The working image carries extra tuna-named ramdisk files absent from the stock image; their purpose must be traced before choosing a ramdisk baseline.
- [ ] Kernel payload identity/source/build string comparison.
- [ ] Kernel-embedded FDT inventory and exact board/panel selection.
- [ ] AVB/vbmeta/footer and boot cmdline verification.
- [ ] Verified-tool full unpack and repack round-trip test.

**Integration rule:** do not simply replace the kernel in either image yet. First identify why the working image has the tuna-named additions, determine the actual bootloader-selected DTB/board revision, and validate the original boot-chain metadata. Preserve the working ramdisk only if its extra files are understood and required by this ROM/device.


## Kernel stream and appended DTB inspection

The gzip kernel streams were decompressed with a streaming zlib reader. Both contain a valid gzip member followed by concatenated FDT blobs (the trailing bytes are not part of the gzip member). The kernel release strings are:

- Stock `boot.img`: `4.9.337-Etude-Op.13-No.2-g7c7048d2` (clang 17.0.2 build string).
- Working `boot-working.img`: `4.9.337-SynThink` (Ubuntu clang 18.1.3 build string; build timestamp in the embedded banner is 2026-12-13).

Thus the currently working image is **not a Linux 5.10 kernel**; it is a customized Linux 4.9.337 kernel. The two kernels decompress to approximately 39.46 MB and 39.42 MB respectively, with different compressed sizes and build identities.

The stock kernel has **17 valid appended FDTs**, including the five Beryllium variants below, plus generic Qualcomm SDM845 QRD/CDP/MTP/RUMI/SIM trees. The working kernel has **5 valid appended FDTs**, all Beryllium variants:

| Beryllium DTB model | MSM ID | Board ID |
|---|---|---|
| P2 v2.1 | `(0x141, 0x20001)` | `(0x44, 0)` |
| P1 v2.1 | `(0x141, 0x20001)` | `(0x3d, 0)` |
| P0 v2 | `(0x141, 0x20000)` | `(0x3c, 0)` |
| MP v2.1 | `(0x141, 0x20001)` | `(0x45, 0)` |
| P0 v2.1 | `(0x141, 0x20001)` | `(0x3c, 0)` |

This is a major compatibility finding: the working image contains all five named Beryllium DTB identities, whereas the current SynThink 5.10 CI checkpoint previously built only MP v2.1. That single MP v2.1 DTB must not be used as a substitute for the complete working-image board matrix. The user-confirmed board matrix is P0 v2 `(0x3C, 0x20000)`, P0 v2.1 `(0x3C, 0x20001)`, P1 v2.1 `(0x3D, 0x20001)`, P2 v2.1 `(0x44, 0x20001)`, and MP v2.1 `(0x45, 0x20001)`. The bootloader's actual board ID still must be read from the device/boot logs before selecting a test DTB.

The FDTs were parsed from their validated FDT headers and structure blocks, and their root `model`, `compatible`, `qcom,msm-id`, and `qcom,board-id` properties were decoded. This establishes appended DTB identity and inventory, not full semantic equivalence of their nodes or panel/touch variants. AVB/footer and cmdline inspection remains pending.


## Boot command line and AVB footer inspection — 2026-12-16 follow-up

- Both images have the same Android boot v1 command line: `console=ttyMSM0,115200n8 earlycon=msm_geni_serial,0xA84000 androidboot.hardware=qcom androidboot.console=ttyMSM0 msm_rtb.filter=0x237 ehci-hcd.park=3 lpm_levels.sleep_disabled=1 service_locator.enable=1 swiotlb=2048 androidboot.configfs=true loop.max_part=7 androidboot.usbcontroller=a600000.dwc3 androidboot.boot_devices=soc/1d84000.ufshc androidboot.init_fatal_reboot_target=recovery buildvariant=user`.
- Stock `boot.img` has an AVB footer at offset 67,092,416 (64 bytes before EOF): magic `AVBf`, version 1.0, original image size 24,154,112, vbmeta offset 24,154,112, vbmeta size 704 bytes. The vbmeta descriptor begins with `AVB0`. This proves the stock image carries an AVB footer/vbmeta blob; signature/rollback/hashtree policy still needs full avbtool verification against the ROM's top-level vbmeta and boot chain.
- Working `boot-working.img` has no `AVBf` or `AVB0` magic at the scanned offsets/end. It appears to be an unsigned/unfootered repack relative to the stock image, but do not treat that as proof the device bootloader has verification disabled; check device vbmeta state and bootloader policy.
- Both boot command lines are byte-identical. The storage path explicitly names UFS: `androidboot.boot_devices=soc/1d84000.ufshc`.
- Patch validator #87 passed: run [49852915511](https://github.com/synarwars/SynThink-5.10/actions/runs/49852915511), commit `8795db9604e949369c2cf3c62aa662a3c1f5ae05`; all six reported steps completed successfully. This is patch-application validation, not a full kernel build.

### Updated checklist

- [x] Compare boot command lines.
- [x] Scan stock image AVB footer and vbmeta magic; record exact footer fields.
- [x] Confirm working image does not contain AVB footer/vbmeta magic at the scanned offsets.
- [ ] Run pinned `avbtool info_image` / verify against ROM `vbmeta.img` and device lock/verification state.
- [ ] Complete verified-tool unpack/repack round-trip and verify boot header/AVB metadata preservation.
- [ ] Confirm device board ID and selected DTB before assembling any test image.
