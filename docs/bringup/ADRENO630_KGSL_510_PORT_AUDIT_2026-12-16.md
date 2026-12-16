# Adreno 630 / KGSL source audit — 2026-12-16

## Decision summary

The selected Linux 5.10.3 source branch does **not** provide the Qualcomm KGSL driver expected by the Beryllium Linux 4.9 vendor stack. It provides the upstream-style DRM/MSM Adreno A6xx/GMU driver instead. DRM/MSM and KGSL are different kernel interfaces; the presence of A6xx and GMU code in DRM does not establish compatibility with a vendor userspace stack that opens KGSL devices and issues KGSL ioctls.

This is a release-blocking compatibility item. Do not mark Adreno 630 acceleration, Vulkan, or the 4.9 vendor graphics HAL as supported until the KGSL ABI path is implemented and validated.

## Source evidence

### Selected Linux 5.10.3 build source

- Repository: [pundiramit/linux](https://github.com/pundiramit/linux)
- Pinned commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`
- GPU implementation found: `drivers/gpu/drm/msm/adreno/`, including `a6xx_gpu.c`, `a6xx_gmu.c`, HFI and DRM/MSM integration.
- The recursive source-tree inventory did not contain `drivers/gpu/msm/Kconfig`, `drivers/gpu/msm/Makefile`, or KGSL core sources such as `kgsl.c`.
- The selected Beryllium DTS has an Adreno GPU node and Zap firmware reservation, but that is not a KGSL ABI implementation.

### Linux 4.9.337 Beryllium reference

- Repository: [Kaiyaa77Ar/aozora_kernel_beryllium](https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium)
- Pinned reference commit: `49ad7e7fe816d44bc99f6cacd21c142e79e04e66`
- Makefile identifies Linux `4.9.337`.
- Contains `drivers/gpu/msm/Kconfig`, `Makefile`, `kgsl.c`, `kgsl_device.h`, `kgsl_gmu.c`, `adreno.h`, `adreno_a6xx.c`, and Adreno 6xx register/firmware code.
- The KGSL Kconfig selects the Qualcomm Adreno devfreq governors and the driver Makefile builds the KGSL core and Adreno objects.
- This is the most directly relevant 4.9 ABI/device reference, but its sources are Linux 4.9 code and cannot be copied into 5.10 without a compatibility port.

### Independent 5.10 vendor KGSL donor found

- Repository: [facebookincubator/oculus-linux-kernel](https://github.com/facebookincubator/oculus-linux-kernel)
- Pinned commit: `dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`
- Makefile identifies Linux `5.10.246`.
- Contains a separate `drivers/gpu/msm/` KGSL implementation with A6xx, GMU/HFI, power, MMU, memory, ioctl and tracing components (137 files in that directory at the inspected commit).
- Its Kconfig has additional dependencies such as `QCOM_QFPROM`, `QCOM_MDT_LOADER`, `INTERVAL_TREE` and `TRACE_GPU_MEM`; the Makefile also references vendor-specific support options and components.
- It is a useful 5.10 API-porting donor, not a drop-in Beryllium driver: it targets a different Qualcomm device/platform and its DT, firmware, clocks, regulators, interconnect and power sequencing need a device-specific audit.

## Required implementation path

1. **Freeze the ABI baseline:** inspect the actual ArrowOS 13 userspace graphics libraries, device nodes, service configuration, firmware files and any vendor KGSL modules. Record the required KGSL ioctl numbers, structures, memory flags, sync/fence behavior and expected sysfs/debugfs interfaces. Do not assume all 4.9 ABI is consumed.
2. **Compare driver generations:** diff the Beryllium 4.9.337 KGSL source against the 5.10.246 KGSL donor. Identify ABI changes and kernel API dependencies. Keep the Beryllium A630-specific platform data, GMU firmware contract, IOMMU/SMMU setup, clocks, regulators, bus votes and power domains as explicit review items.
3. **Port KGSL as a coherent subsystem:** core device lifecycle, ioctl ABI, memory/shared-memory handling, MMU/IOMMU, draw objects, sync/fences, Adreno A6xx, GMU/HFI, devfreq/bandwidth governors, firmware loading, crash recovery and tracing must be treated as a dependency graph. Do not add only a device node or a thin ioctl shim.
4. **Integrate SDM845/Beryllium:** reconcile the KGSL driver's device-tree binding and platform data with the five ROM golden DTBs, reserved-memory, GPU/Zap firmware, SMMU streams, GMU resources and the exact Beryllium power topology.
5. **Build gates:** compile KGSL and the required dependencies in the pinned 5.10 tree; run static ABI/header checks and kernel/userspace ioctl structure checks; verify firmware names and DT binding references. The build must not silently fall back to DRM while claiming KGSL support.
6. **Runtime gates:** verify `/dev/kgsl-3d0`, vendor HAL initialization, EGL/OpenGL ES, Vulkan, memory allocation, sync/fences, suspend/resume, thermal throttling and GPU reset recovery on the phone. Compare dmesg and userspace logs with the 4.9 baseline.

## What must not be claimed yet

- DRM/MSM A6xx support is not proof of KGSL compatibility.
- Finding KGSL in a 5.10.246 donor is not proof that it compiles in 5.10.3.
- A successful kernel build is not proof that the 4.9 vendor graphics HAL starts.
- No KGSL port, vendor HAL runtime test, Vulkan test or physical GPU validation is claimed by this audit.

## Status

- [x] Selected 5.10.3 source inventory checked.
- [x] Beryllium 4.9.337 KGSL reference inventory checked.
- [x] Independent 5.10.246 KGSL donor identified and its Kconfig/Makefile inspected.
- [ ] Exact ROM userspace KGSL ABI requirements extracted.
- [ ] Donor-to-target API/dependency comparison completed.
- [ ] Beryllium KGSL/GMU/A630 port implemented.
- [ ] 5.10 build and static ABI gates passed.
- [ ] Vendor graphics HAL, GLES and Vulkan runtime tests passed.
