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
