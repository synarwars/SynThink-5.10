# Arrosos13 Linux 4.9 boot-chain compatibility audit

Status: OPEN — no boot-image generation until source and ROM metadata are reconciled.

## Goal

Boot the new Linux 5.10 kernel on the existing POCO F1 Arrosos13 ROM whose vendor/kernel baseline is Linux 4.9. This is a cross-major kernel/vendor port, not a normal same-KMI GKI replacement. A successful vmlinux link and generated Beryllium DTB do not prove that old 4.9 vendor userspace/kernel modules or firmware interfaces will work on 5.10.

## Current evidence

- Build #214 successfully linked vmlinux and generated sdm845-xiaomi-beryllium.dtb.
- Generated DTB includes Beryllium/SDM845, reserved-memory entries, Adreno 630.2, Novatek novatek,nt36672a, and DSI panel tianma,nt36672a.
- Generated touch compatible does not match the known Arrosos13 vendor FDT candidate (novatek,NVT-ts). The installed ROM's exact FDT/DTBO remains unverified.
- KGSL, camera ISP and dedicated charging stack are incomplete as detailed in BUILD_214_RESOLVED_CONFIG_DTB_AUDIT.md.
- No actual Arrosos13 boot.img, recovery.img, DTB/DTBO, vendor ramdisk, fstab, modules or firmware archive has been analyzed in this session.

## Required ROM artifacts before declaring boot compatibility

1. Exact ROM package build and device variant, including whether the boot image is legacy header v0/v1/v2 or uses vendor_boot/init_boot. Do not infer the image format from Android 13 alone: upgraded legacy devices can retain older boot layouts, while GKI-era devices use different partition arrangements.
2. Original boot.img, recovery.img and any vendor_boot.img, init_boot.img, dtbo.img/standalone DTB actually present in the ROM package. Preserve hashes and metadata.
3. Original boot command line, bootconfig if present, kernel load/ramdisk/DTB addresses, page size, header version, compression, OS version fields and AVB/vbmeta chain.
4. Exact selected Beryllium FDT/DTBO, board revision/panel variant, regulator supplies, GPIO/IRQ routing, clocks/resets, interconnect paths, reserved-memory ranges, firmware memory regions and remoteproc ownership.
5. Vendor modules and exported symbol dependencies from the ROM. Linux 4.9 vendor .ko modules are not assumed ABI-compatible with a 5.10 kernel; inventory required built-in drivers, module loading order, symbol dependencies and firmware requests.
6. First-stage init/fstab and storage path: UFS/eMMC controller/PHY, partition naming, dynamic partitions if applicable, encryption/metadata, dm-verity/AVB, and recovery mount behavior.
7. Qualcomm userspace interfaces: KGSL/GMU, SDE/HWC/gralloc, ION/dma-buf, SMMU, QMP/AOP/RPMh, SCM/secure buffers, camera, audio, USB/charging and thermal APIs.

## AOSP boot-format reference

AOSP documents that Android 11-era GKI moves vendor-specific DTB and ramdisk content into vendor_boot, and Android 12 adds a vendor ramdisk table. AOSP also documents that Android 13 launches using GKI place the generic ramdisk in init_boot; this is not a rule that every Android 13 upgrade device must have init_boot. The exact partition format must be read from the ROM artifacts, not guessed from Android release naming.

- https://source.android.com/docs/core/architecture/partitions/vendor-boot-partitions
- https://source.android.com/docs/core/architecture/partitions/generic-boot
- https://source.android.com/docs/core/architecture/bootloader/dtb-images

## Acceptance gates

- G0: obtain and hash the exact ROM boot/recovery/DTB/DTBO/vendor firmware artifacts.
- G1: decode boot header and partition layout; establish the actual kernel/ramdisk/DTB placement and command line.
- G2: compare ROM FDT with generated DTB at node/property level, especially reserved-memory, touch, panel, regulators, USB/PHY, GPU, camera, remoteproc and storage.
- G3: close 5.10 vendor ABI gaps and make required vendor drivers built-in or ported; do not rely on 4.9 binary modules without proven ABI compatibility.
- G4: static boot-chain/init/fstab/firmware checks and boot-image packaging dry-run (no flash).
- G5: only after G0–G4 pass, create Image.gz/boot image and perform reversible controlled boot testing with original images backed up.

## Current result

Build source stage: PASS. ROM boot compatibility: NOT PROVEN. Image.gz/repack/flash: DEFERRED. Physical boot: NOT TESTED.

## Beryllium-specific external boot references (candidate evidence, not ROM proof)

- A Beryllium-specific boot-chain project documents the POCO F1 stock boot image as Android boot header v1 and describes 21 appended DTBs selected by bootloader identity data (MSM ID/board ID). This is a useful candidate model for Beryllium, but the exact Arrosos13 package must be unpacked before applying it. If Arrosos13 retains this layout, a single standalone DTB may not be sufficient; the selected DTB or appended DTB table must match the device's bootloader IDs.
  - https://github.com/ry-diffusion/bergamota
- The upstream Beryllium mainline-DTS bring-up notes report that the device can reach ADB over USB-C, but SMMU initialization can clear the bootloader splash framebuffer and hang display handoff on some bootloader versions. The documented workaround is bootloader-specific and is not a general-purpose fix. This makes early SMMU/display handoff a high-priority boot test: do not disable SMMU or change its mapping blindly, and do not assume successful DTB compilation proves display handoff.
  - https://lore.kernel.org/linux-arm-msm/20220203090218.179862-1-caleb.connolly@linaro.org/
- Build #214 root DTB properties inspected locally: model/compatible identify Xiaomi Beryllium and Qualcomm SDM845; qcom,msm-id is 0x141 / platform variant 0x20001; qcom,board-id is 0x45. These identifiers must be compared with the bootloader's actual appended-DTB selection rules and original ROM DTB set.

Implications:
1. Preserve the original bootloader-selected FDT and boot image metadata until the exact Arrosos13 boot package is decoded.
2. Compare all 21 candidate DTBs if present; do not simply substitute the generated standalone DTB.
3. Audit SMMU probe order, display splash framebuffer ownership, GPU/IOMMU mappings and secure memory before changing SMMU or KGSL.
4. The current single-DTB build artifact is a source-stage diagnostic, not yet the correct final boot payload.

## Vendor kernel source baseline discovered

A Beryllium vendor source tree was located and version-verified: Kaiyaa77Ar/aozora_kernel_beryllium at commit 49ad7e7fe816d44bc99f6cacd21c142e79e04e66 is Linux 4.9.337. A closer intermediate donor was also located: umrsrn1318/akedore-neo at commit 435c610eeec8938f69134a63e7723fdb9c8fe6ed is Linux 5.4.302. The target pinned source is Linux 5.10.3. The donor inventory and source paths are documented in VENDOR_DONOR_4.9_5.4_AUDIT.md.

This narrows the boot compatibility work substantially: use 4.9.337 for exact ROM-era DTS/vendor ABI reference, and 5.4.302 for the closest portable vendor implementation. It does not replace the need to inspect the exact Arrosos13 boot.img and selected FDT/DTBO; the saved device logs are from 5.4.302-SynThink.

The 4.9/5.4 vendor DTS identifies NVT as novatek,NVT-ts with vddio/LAB/IBB, GPIO31 IRQ, GPIO32 reset, TP vendor 0x46 and hardware revisions 1/2. The target generated DTB still differs. The same vendor DTS carries an alternate FocalTech node sharing GPIO/reset/rail resources. Only one panel variant may be enabled.

The 5.4.302 donor has KGSL A6xx/GMU, techpack/display, camera-sdm845, techpack/audio, QPNP SMB2, FG Gen3 and SMB1355. The 5.10.3 target lacks those vendor stacks; this is now the explicit porting backlog, not an assumed working feature set.

## Build #215 evidence and exact next requirement

Build #215 completed source compile/link and DTB structural audit. Artifact hashes and findings are recorded in BUILD_215_VERIFIED_SOURCE_DTB_AUDIT.md. The generated DTB root IDs match the Beryllium MP v2.1 identity described by an external Beryllium boot-chain project, but this is not a substitute for the actual Arrosos13 boot image or live FDT.

External Beryllium reference:
- The Bergamota project describes stock POCO F1 boot.img as header v1 with 21 DTBs appended to the gzipped kernel, and identifies a Beryllium MP v2.1 candidate using msm-id 0x141/0x20001 and board-id 0x45/0. This is a useful hypothesis for the stock device, not proof that the user's installed Arrosos13 ROM has an identical boot image.
- AOSP documents distinct boot-image and DTB placement rules by header/GKI generation. Android 13 version naming alone cannot establish whether a device uses boot, vendor_boot, init_boot or appended DTBs.
- The upstream Beryllium bring-up notes a bootloader-specific SMMU/splash framebuffer handoff hazard and later reserved-memory changes. Treat SMMU, display splash ownership and reserved memory as a mandatory compatibility gate.

References:
- https://github.com/goose-archives/Bergamota
- https://source.android.com/docs/core/architecture/bootloader/boot-image-header
- https://source.android.com/docs/core/architecture/bootloader/dtb-images
- https://lkml.iu.edu/hypermail/linux/kernel/2008.2/09583.html
- https://fossies.org/linux/kernel/v5.10/linux-5.10.276.tar.xz/linux-5.10.276/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts

Do not generate the final boot payload until the original Arrosos13 boot.img and running FDT (/sys/firmware/fdt) have been captured and decoded. The 21-DTB appended-kernel layout remains a candidate, not a confirmed property of this ROM.
