# KGSL A630 / SDE / ION vendor graphics ABI audit

Updated: 2026-12-16  
Target: POCO F1 (beryllium), Linux 5.10.3 pinned source, Arrosos13 Android 13 vendor environment based on Linux 4.9.

## Scope and decision

This is a source-presence and dependency-closure audit, not a driver port. The target kernel currently has DRM/MSM selected, but the pinned source does not contain the legacy Qualcomm KGSL driver directory. The Android 4.9 donor does contain a KGSL implementation. These are different driver/userspace interfaces and DRM/MSM must not be described as a drop-in replacement for KGSL/SDE/ION.

**Decision: KGSL compatibility is BLOCKED. No KGSL, SDE, ION or GPU source was copied or enabled in this audit.**

## Pinned target source evidence

Pinned target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`.

- `drivers/gpu/msm/Kconfig`: absent (GitHub Contents API returned 404 at the pinned commit).
- `drivers/gpu/msm/Makefile`: absent.
- `drivers/gpu/msm/kgsl.h`: absent.
- `drivers/gpu/Makefile` contains the DRM/VGA directories and no legacy `msm/` object directory.
- `drivers/gpu/drm/msm/Kconfig` defines `DRM_MSM`, its DRM/KMS and IOMMU/SCM dependencies, and DSI options. This is the DRM/KMS stack, not the legacy KGSL character-device ABI.
- The generated Build #185 config enabled DRM/MSM + DSI but did not select `CONFIG_MSM_KGSL` / `CONFIG_QCOM_KGSL`.

Target SDM845 DT source describes an Adreno 630-class GPU with:
- `compatible = "qcom,adreno-630.2", "qcom,adreno"`;
- GPU register and CX memory regions;
- Adreno SMMU reference;
- GMU reference;
- OPP table and memory interconnect;
- Beryllium GPU ZAP firmware node `qcom/sdm845/a630_zap.mbn`.

This is a hardware description, not proof that the vendor KGSL driver or userspace ABI exists in the target kernel.

## Linux 4.9.337 Beryllium donor evidence

Donor: `Kaiyaa77Ar/aozora_kernel_beryllium` (the supplied Beryllium Android 4.9 source).

The donor `drivers/gpu/msm/Kconfig` defines `QCOM_KGSL` and selects:
- `GENERIC_ALLOCATOR`;
- `FW_LOADER`;
- `PM_DEVFREQ`;
- `DEVFREQ_GOV_SIMPLE_ONDEMAND`;
- `DEVFREQ_GOV_PERFORMANCE`;
- `DEVFREQ_GOV_QCOM_ADRENO_TZ`;
- `DEVFREQ_GOV_QCOM_GPUBW_MON`.

Its `QCOM_KGSL_IOMMU` option depends on `QCOM_KGSL` and either `MSM_IOMMU` or `ARM_SMMU`.

The donor Makefile is a multi-file driver, not a single switch. Its core object list includes KGSL core, draw-object, ioctl, shared-memory, power-control, power-scaling, MMU, events, pool, GMU and HFI code. Its Adreno object list includes A6xx, ring-buffer, dispatch, draw-context, preemption, sysfs and performance-counter code, plus optional IOMMU/debugfs/compat objects.

The donor header includes `linux/msm_kgsl.h`; the userspace ABI headers and ioctl structures therefore need a separate compatibility audit. Enabling a similarly named Kconfig symbol without the complete source and ABI headers would be unsafe.

## Independent upstream reference

Qualcomm's public KGSL repository describes KGSL as the Adreno driver responsible for GPU memory management, command submission, GPU power management, and debug/profiling interfaces. Its source inventory includes A6xx/GMU, MMU, power-control, shared-memory and ioctl components. This corroborates the dependency breadth, but the current public branch is not automatically a compatible backport for this Android 13 / Linux 4.9 vendor userspace.

References:
- Target pinned source: https://github.com/pundiramit/linux/tree/8675b51ec28a3feafed4e230dd9f62f11b3d8903
- Beryllium 4.9 donor: https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium
- Qualcomm KGSL project: https://github.com/qualcomm-linux/kgsl
- Qualcomm KGSL overview: https://github.com/qualcomm-linux/kgsl/blob/9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473/README.md
- SDM845 Adreno 630 DT reference: https://android.1.googlesource.com/kernel/common/+/e0344f9564f5847dc20e245fbea67a4b262ee659/arch/arm64/boot/dts/qcom/sdm845.dtsi

## Required closure before any port

1. Capture the exact Arrosos13 vendor graphics stack: `/vendor/lib[64]/egl`, Vulkan libraries, gralloc, composer, display HAL, KGSL userspace libraries, SDE/MDSS services, ION heaps and relevant init/property files. Record hashes and ABI expectations.
2. Compare donor `include/linux/msm_kgsl.h`, UAPI `msm_kgsl.h`, ioctl numbers/structures, compat ioctls and expected `/dev/kgsl-3d0` behavior with the ROM binaries.
3. Inventory all donor KGSL source files and Kconfig dependencies; compare each required API with Linux 5.10.3 (clocks, regulators, interconnect, RPMh, QMP/AOP, GMU/HFI, SMMU/IOMMU, devfreq, thermal, memory allocation and debugfs).
4. Reconcile GPU ZAP firmware, GMU firmware, secure VMID/SCM calls, SMMU stream IDs, GPU memory/reserved-memory ownership, OPPs and bandwidth tables against the exact selected Beryllium FDT and firmware.
5. Decide whether the ROM expects legacy ION heaps, DMA-BUF heaps, or a vendor hybrid. Do not reintroduce ION blindly; map allocator ABI and heap IDs to the exact userspace.
6. Select one coherent graphics path. Do not enable DRM/MSM and KGSL simultaneously against overlapping GPU/DSI resources without a documented ownership split.
7. Port in small, dependency-ordered commits with compile checks and ABI tests. No placeholder stubs, fake success paths or unverified API shims.
8. Keep the original ROM boot image and recovery path untouched until static checks, build, boot and graphics tests pass.

## Acceptance gates

- [x] Confirmed the pinned target lacks `drivers/gpu/msm/`.
- [x] Confirmed DRM/MSM is a separate driver path.
- [x] Inspected the 4.9 donor KGSL Kconfig and Makefile dependency/object lists.
- [ ] Exact ROM graphics libraries and ABI inventory captured.
- [ ] KGSL ioctl/UAPI compatibility matrix completed.
- [ ] GPU firmware, GMU, secure SCM/VMID, SMMU and memory ownership closed.
- [ ] SDE/ION/gralloc/display ownership and ABI decision approved.
- [ ] A complete 5.10 KGSL port compiles without stubs.
- [ ] GPU initialization, rendering, suspend/resume and thermal interaction tested on device.

**Current status: SOURCE AUDIT PASS; DRIVER PORT NOT STARTED; GRAPHICS RUNTIME NOT TESTED; PHYSICAL BOOT NOT TESTED.**
