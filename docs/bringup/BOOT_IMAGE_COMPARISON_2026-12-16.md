# Boot image structural comparison — 2026-12-16

Scope: user-supplied `boot.img` (stock/original ROM image) and `boot-working.img` (current working image). The originals were read-only inputs; neither was modified or copied into the public repository.

## Verified Android boot header

Both images use Android boot header v1 and 4096-byte pages. Both expose the same kernel command line, including `androidboot.hardware=qcom`, `androidboot.usbcontroller=a600000.dwc3`, and `androidboot.boot_devices=soc/1d84000.ufshc`.

| Field | `boot.img` (stock) | `boot-working.img` |
|---|---:|---:|
| File size | 67,092,480 | 67,108,864 |
| SHA-256 | `40aa0fc9aa015793eddc6153b32794bdc88004ea3b2507cfe40971d68c7c8682` | `bd84ae7f6386f6cfc18e47e00372d9398cfd71b9227c536a950e04ebfcddc2df` |
| Header version / page | v1 / 4096 | v1 / 4096 |
| Kernel payload size (compressed region incl. appended FDTs) | 22,779,258 | 16,749,844 |
| Ramdisk payload size | 1,364,576 | 1,362,322 |
| Decompressed ARM64 Image size | 39,462,936 | 39,421,976 |
| Decompressed Image SHA-256 | `e7cbbd53aab8b5ff19badfb3be2f6f1db6959b522d351bda9bf4a24d987f451a` | `65c2e58b9b1048a79e679f0a88fa7f5e39ba98f13171f80947204bca3b91c88b` |
| Appended FDT count | 17 | 5 |

The kernel region is a gzip-compressed ARM64 `Image` followed by appended flattened device trees. The DTBs are not described by the legacy boot header's `dtb_size` field, so a zero header `dtb_size` must not be interpreted as “no DTB”.

## Beryllium board DTB inventory

The stock image contains the following five Beryllium variants among its 17 FDTs. The working image contains exactly these five Beryllium variants and no additional Qualcomm QRD/CDP/MTP/RUMI/SIM DTBs.

| Board model | MSM ID (hex) | Board ID (hex) | Stock | Working |
|---|---|---|---|---|
| Beryllium P0 v2 | `0x141:0x20000` | `0x3c:0x0` | yes | yes |
| Beryllium P0 v2.1 | `0x141:0x20001` | `0x3c:0x0` | yes | yes |
| Beryllium P1 v2.1 | `0x141:0x20001` | `0x3d:0x0` | yes | yes |
| Beryllium P2 v2.1 | `0x141:0x20001` | `0x3e:0x0` | yes | yes |
| Beryllium MP v2.1 | `0x141:0x20001` | `0x45:0x0` | yes | yes |

All five Beryllium DTBs in both images expose Novatek `novatek,NVT-ts` at `/soc/i2c@a98000/novatek@62` and FocalTech `focaltech,focal` at `/soc/i2c@a98000/focaltech@38`. This proves the nodes are present in the FDTs; it does not identify which controller/panel is physically fitted or prove either driver probes correctly.

**Build consequence:** the previously inspected successful build #311 exported only the MP v2.1 DTB (board ID `0x45:0`, MSM ID `0x141:0x20001`). That artifact is not a complete replacement for the five-board DTB set in the user's working boot image. Before a flashable image, the build must generate and validate all five board variants with correct per-board semantics, not merely duplicate one DTB under different names. The active hardware board revision is not established by the supplied boot images alone; the bootloader selects a matching appended FDT.

## Ramdisk comparison

Both ramdisks decompress to `newc` CPIO. The `init` executable is byte-identical in both images (SHA-256 `cfbe127812bfe4f6cb1bbff4a7ce87dde3ea932a068ac01f755f6f92c1afcd7d`), and `fstab.qcom` is byte-identical (SHA-256 `46fc2690d26ea0a74c79047a8185fd5bda11f046d8c94f460e4e6b9f5af70823`).

The working ramdisk has additional small entries `init.tuna.rc`, `init.tuna.rc~`, `fstab.tuna`, and `fstab.tuna~` that are not in the stock ramdisk. These entries are recorded as differences only; their purpose and runtime effect have not been established. Preserve the current working image as a reference and do not transplant these entries into the 5.10 ramdisk without understanding their init/fstab context.

## Linux 5.10 stable audit result reviewed

The downloaded audit artifact for run `49838240412` was inspected. It reports:

- Downstream source commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- Linux stable target commit: `07cb8213d114e4f92a680fdc0c8466a7f4cb23e7`.
- Merge base: `02164534cb86a559915089e09a560b672b8b1ddb`.
- 2,109 downstream commits and 40,864 stable commits in the compared histories.
- `merge-tree` exit code 1 and 63 reported conflicts (62 content conflicts plus one modify/delete conflict).
- Conflicts include Beryllium DTS, arm64 process/thread info, Binder, power management, clocks, IOMMU, UFS, Qualcomm GENI, ION, USB Type-C, ext4/overlayfs, scheduler, memory management, SELinux and objtool.

**Decision:** do not merge the entire stable target or apply a bulk stable update. The report is a high-risk conflict signal, not a reviewed backport. Create a subsystem-by-subsystem backport queue, prioritize security and boot-critical fixes, inspect each patch's dependencies and downstream modifications, and run patch validation plus full build after each coherent batch. No stable merge was applied by this audit.

## Remaining checks before boot-image repackaging

- Inspect AVB/footer/signature and partition padding/trailing data with a verified boot-image tool; this pass has not established AVB acceptance behavior.
- Confirm the actual Beryllium board ID and panel/touch controller from the running device or reliable device-side inventory; the images contain multiple selectable board FDTs.
- Compare all five generated 5.10 DTBs semantically against their matching ROM FDTs, especially reserved memory, XBL/QSEE/modem/ADSP/camera/GPU, splash, ramoops, CMA, touch rails/reset/IRQ and panel selection.
- Verify Linux 5.10 UFS/ICE, FBE, dm-verity/AVB, init/ramdisk, SELinux, Binder, USB, charging, thermal, GPU, camera and root paths on the actual ROM.
- Do not produce or label a flashable All-in-One ZIP as ready until the current-head build, five-DTB checks, ramdisk preservation and physical-device boot/regression tests pass. `Image.gz` remains deferred.
