# ArrowOS 13 golden DTB vs Linux 5.10 baseline comparison

Updated: 2026-12-15  
Target: POCO F1 / Beryllium, ArrowOS 13, vendor ABI baseline Linux 4.9.337.

## Evidence and artifacts

This report compares the actual extracted ArrowOS 13 ROM DTBs against the compiled Linux 5.10 MP v2.1 DTB. It is based on:
- ROM audit #48 artifact ID 16940603745, which contains the extracted boot image, all appended FDTs and decompiled DTS files.
- Build #157 artifact ID 16940648694, which contains the generated 5.10 DTB and build diagnostics.
- ROM boot image SHA-256: `40aa0fc9aa015793eddc6153b32794bdc88004ea3b2507cfe40971d68c7c8682`.
- ROM boot kernel reports Linux 4.9.337; header v1, page size 4096, gzip kernel and gzip ramdisk.
- ROM audit archive SHA-256: `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`.

Golden Beryllium FDTs in the appended DTB array:

| Board | Appended FDT index | SHA-256 | board-id | msm-id |
|---|---:|---|---:|---:|
| P2 v2.1 | 1 | `8c6a18aae079ac3f0e0bb86535dc4240de966d759d627cde6cd3044f88002447` | 62 | 0x20001 |
| P1 v2.1 | 3 | `85052c271a0301e722e6f770fd60b5f7dd7aa825495d4c89abf61a95d3a2af86` | 61 | 0x20001 |
| MP v2.1 | 6 | `7d853043ee22378b83309be1037ae99002f0a8784d86974fd4c8e061f203c0e3` | 69 | 0x20001 |
| P0 v2 | 9 | `a31c4bc5ba28569f4778fc77fa6a8ed3a3a51c3c2ca8e1de55a13aac91d18e45` | 60 | 0x20000 |
| P0 v2.1 | 14 | `bdc9eec886cadc1c16ba687c7d280a3466ad33ed734805e62ee70f6f6e3ca4e3` | 60 | 0x20001 |

## Important correction to the initial board-variant assumption

A full decompiled-DTS diff of the five golden ROM FDTs shows:

- P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1 are identical in hardware-node/property content. Their differences are only the root `model` and `qcom,board-id` values.
- P0 v2 differs from P0 v2.1 by root model/identity plus three SoC-specific properties:
  1. `qcom,enable-ahb-bus-workaround` is present on the SPMI arbiter for P0 v2.
  2. GCC compatible is `qcom,gcc-sdm845-v2` instead of `qcom,gcc-sdm845-v2.1`.
  3. `qcom,no-asid-retention` is present on the Apps SMMU for P0 v2 and absent on v2.1.
- The downstream P1/P2/MP DTS wrappers inherit earlier pinctrl/board includes, but the final ROM-built FDTs confirm no additional effective hardware-property differences among the four v2.1 identities.

**Port decision based on golden evidence:** use one reviewed v2.1 hardware base for P0 v2.1/P1/P2/MP and generate four distinct root identities. Add a separate P0 v2 SoC delta for the three properties above, but only after verifying the exact Linux 5.10 driver/binding behavior for SPMI, GCC and Apps SMMU. Do not duplicate four independent hardware descriptions when the ROM goldens prove their effective hardware content is the same.

## Comparison: Build #157 MP v2.1 DTB vs ROM MP v2.1 golden

### What passed

- `qcom,board-id`: exact match, `<69 0>`.
- `qcom,msm-id`: exact match, `<321 0x20001>`.
- Both are valid FDTs and the build CI validates header size/checksum.

### Root identity differences

- ROM model: `Xiaomi Technologies, Inc. Beryllium MP v2.1`.
- Build model: `Xiaomi Pocophone F1`.
- ROM compatible chain: `qcom,sdm845-mtp`, `qcom,sdm845`, `qcom,mtp`.
- Build compatible chain: `xiaomi,beryllium`, `qcom,sdm845`.

The root compatible/model differences need a vendor userspace and bootloader contract review. Do not change them blindly; determine which vendor services or init scripts consume `/proc/device-tree/compatible` before finalizing the order.

### Reserved-memory differences — boot-critical blocker

The ROM MP v2.1 FDT has explicit named regions and pool contracts. The build #157 FDT has many corresponding fixed address/size ranges but several are represented only as generic `memory@` nodes, and multiple ROM dynamic pools and diagnostic regions are absent.

Examples:
- ROM XBL: `0x85d00000 + 0x200000`. Build #157 has a generic `memory@85e00000` region of only `0x100000`; there is no exact XBL reservation match in the built FDT.
- ROM `removed_region`: `0x85fc0000 + 0x4b40000`. Build #157 splits this contiguous span into `0x85fc0000 + 0x20000`, cmd-db `0x85fe0000 + 0x20000`, `0x86000000 + 0x200000` and `0x86200000 + 0x4900000`. The combined span matches, but each subregion's purpose and references must be checked.
- ROM has `shared-dma-pool` for QSEE at `0x8ab00000 + 0x1400000`; build #157 has the same fixed range but lacks that compatible.
- ROM marks camera, IPS firmware, IPA GSI, GPU, ADSP, WLAN firmware, modem, video, CDSP, MBA, SLPI and SPSS regions as `removed-dma-pool`; the build uses generic memory nodes for those ranges.
- ROM has dynamic shared pools for ADSP (16 MiB), QSEE TA (16 MiB), secure SP (8 MiB), secure display (92 MiB), mem-dump (36 MiB) and default CMA (32 MiB). These dynamic pool definitions are absent from the build #157 FDT.
- ROM has a 36 MiB continuous splash reservation, 4 MiB ramoops and 16 MiB ramdump framebuffer reservation. These are absent from the build #157 FDT.
- Build #157 has an RMTFS memory region at `0xf6301000 + 0x200000` that is not represented in the same way in the ROM FDT.

Do not treat the current reserved-memory layout as boot-safe just because it compiles. Map every region to the matching Linux 5.10 consumer, preserve required fixed ranges and compatible/shared-pool semantics, and verify there are no overlaps with bootloader-owned memory. In particular, validate XBL, QSEE, modem/ADSP, camera, GPU, secure display, splash, ramoops and CMA before attempting a device boot.

## Other structural gaps seen in the generated DTB

- ROM tree: 3,273 nodes; build #157 tree: 808 nodes. Different upstream/vendor binding models explain some count difference, but this magnitude reinforces that a simple successful compile is not equivalent to vendor ABI coverage.
- ROM display tree exposes Tianma RM69299, Tianma NT36672A, EBBG FT8716 and EBBG FT8719 panel alternatives. Build #157 has only the Tianma NT36672A upstream panel node.
- ROM contains both the Novatek NVT I2C `0x62` and FocalTech I2C `0x38` touch-controller contracts. Build #157 contains only the Novatek NT36672A node.
- ROM carries vendor KGSL/GMU, camera SMMU and Qualcomm camera/media nodes. Build #157 has an Adreno 630 DRM-style GPU node and generic SMMU, but this is not the legacy KGSL/GMU + camera_v2 vendor stack required by the ArrowOS HAL.
- UFS controller/PHY base addresses are consistent, but compatible strings and binding layout differ between vendor 4.9 and upstream-style 5.10. Confirm the actual UFS/ICE initialization, crypto key programming and userdata decryption on hardware.
- The ROM carries a broader thermal-zone inventory (CPU, cluster, GPU, modem, memory, WLAN, camera/video and PMIC). The 5.10 thermal graph must be checked against the actual sensors and cooling consumers rather than accepted from `CONFIG_THERMAL=y`.

## Required next work

1. Add the five golden DTB identities to CI using the extracted ROM evidence.
2. Create four v2.1 DTB outputs from the same validated v2.1 hardware base, changing only root model/board identity.
3. Create P0 v2 from that base with the three audited SoC deltas, after verifying driver compatibles and property semantics.
4. Port and validate the complete ROM reserved-memory map, including named fixed regions, shared/removed DMA pool semantics, dynamic pools, ramoops, splash and CMA.
5. Compare the generated DTBs against all five golden FDTs semantically by node function/address and critical properties. Allow upstream path/phandle differences only when the equivalent consumer contract is proven.
6. Reconcile root compatible chain, UFS/ICE, display, touch, KGSL/GMU, camera, thermal and secure-world nodes.
7. Only then begin physical boot testing with recovery/fastboot rollback available.

## Acceptance status

- [x] Five golden ROM FDTs extracted and identified.
- [x] Full five-FDT decompiled diff performed.
- [x] P0 v2 SoC-specific three-property delta identified.
- [x] Build #157 board-id and msm-id match ROM MP v2.1.
- [ ] Port/build five DTBs in Linux 5.10.
- [ ] Reconcile reserved-memory layout and pool semantics.
- [ ] Reconcile root compatible chain and vendor ABI.
- [ ] Complete semantic comparison for boot-critical nodes.
- [ ] Physical boot and subsystem validation.

No claim of safe boot is made until the reserved-memory and vendor-facing driver gaps are resolved and the kernel boots on the actual POCO F1.


## Build #165 recheck — 2026-12-15

The current generated MP v2.1 DTB still passes only the root identity/FDT integrity gate: board ID `<69 0>`, MSM ID `<321 0x20001>`. The reserved-memory differences listed above remain unchanged and are still a hard boot blocker. The successful Build #165 compile does not change this status.

Next action is not to declare the DTB safe or package it. Build a semantic reserved-memory comparison gate from the five extracted ROM golden FDTs and the generated 5.10 DTB, with explicit checks for fixed ranges, region names, compatible strings, no-map/reusable flags, dynamic shared pools, ramoops, splash and CMA. Any differences must be resolved against the actual 5.10 consumers (QSEE/SCM, modem/ADSP, camera, GPU/GMU, secure display, video and diagnostics), not normalized away to make a script pass.

The current one-DTB target is still MP v2.1 only. P0 v2 and the remaining board identities require their own SoC/board driver-match work before CI can accept them.


## Reserved-memory arithmetic correction and XBL patch — 2026-12-15

A source-to-source recheck against the pinned Aozora Beryllium Linux 4.9.337 `sdm845.dtsi` corrected two details in the earlier prose:

- The ROM golden FDTs show `removed_region` at `0x85fc0000 + 0x4940000`, ending at `0x8a900000`. The earlier 5.10 layout summed AOP `0x20000` + CMD-DB `0x20000` + SMEM `0x200000` + TZ `0x4900000` = `0x4b40000`, ending at `0x8ab00000` and over-reserving 2 MiB compared with the ROM. The correct TZ size is `0x4700000`; then the split ranges sum to the golden `0x4940000`, leaving the ROM's 2 MiB gap before QSEE at `0x8ab00000`. The new build hook applies this correction and audits the full fixed/dynamic memory map. This does **not** prove all pool semantics/consumers are equivalent; keep checking `no-map`, shared/removed pool compatible strings and runtime consumers.
- The actual remaining fixed-range mismatch found in the pinned 5.10 base DTSI is XBL. Vendor 4.9 reserves `0x85d00000 + 0x200000`; unpatched 5.10 reserved only `0x85e00000 + 0x100000`. The hyp region ends at `0x85d00000`, so the correct vendor XBL range follows it without overlap.

A focused patch has been added: `patches/beryllium/0002-match-xbl-reservation-to-vendor-dtb.patch`. The build script now applies it idempotently and asserts the exact resulting node/range. A synthetic `git apply --check` fixture passed. The next main Actions build must still prove it applies to the complete pinned source and the resulting DTB contains the exact XBL range. Until that build passes, the source correction is **pending CI**, not verified.

Pinned references:
- 4.9.337 Aozora source: https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium/blob/49ad7e7fe816d44bc99f6cacd21c142e79e04e66/arch/arm64/boot/dts/qcom/sdm845.dtsi
- 5.10.3 source: https://github.com/pundiramit/linux/blob/8675b51ec28a3feafed4e230dd9f62f11b3d8903/arch/arm64/boot/dts/qcom/sdm845.dtsi
