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
