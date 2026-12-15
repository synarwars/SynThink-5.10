# POCO F1 Adreno 630 / KGSL compatibility plan

Status: vendor ABI gap identified; no KGSL driver has been integrated into the current 5.10 source.

## ArrowOS vendor evidence

The ArrowOS vendor ueventd rules expect:
- character device /dev/kgsl-3d0 with graphics/system ownership and GPU access groups;
- sysfs nodes under /sys/class/kgsl/kgsl-3d0, including pwrctrl, max/min frequency, idle timeout, bus and thermal controls;
- GPU power/clock controls consumed by the Qualcomm display, graphics and power HAL stack.

These paths are the Qualcomm KGSL userspace ABI. They are not provided by the mainline DRM MSM driver merely because both drivers target Adreno hardware.

## Current 5.10 source gap

- The checked-out pundiramit/linux beryllium-android-5.10 source has DRM_MSM and the Tianma panel driver, but no drivers/gpu/msm KGSL subtree, no CONFIG_QCOM_KGSL Kconfig symbol and no /dev/kgsl-3d0 driver.
- A DRM_MSM build can produce DRM/KMS nodes, but it does not automatically satisfy vendor KGSL ioctl, memory, sync, power-control or sysfs ABI expectations.
- Therefore panel/DRM compile success is not proof that the Android 13 vendor GPU stack or hardware acceleration will work. KGSL is a major graphics compatibility gate before a usable launcher/SurfaceFlinger session can be claimed.

## Reference trees

### Linux 5.4 Qualcomm KGSL reference

https://github.com/umrsrn1318/akedore-neo/tree/435c610eeec8938f69134a63e7723fdb9c8fe6ed/drivers/gpu/msm

The pinned reference is Linux 5.4.302, not 5.10. It contains CONFIG_QCOM_KGSL, a Qualcomm KGSL Kbuild target and Adreno A6xx/GMU, MMU, bus, power-control, ioctl, shared-memory, sync and devfreq components. This is a closer API reference than a 4.9-only port, but it still needs a deliberate 5.10 compatibility port.

### Linux 4.9 Beryllium/vendor reference

https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/drivers/gpu/msm

Use this for Beryllium-specific DT bindings, clocks, regulators, bus votes, firmware and vendor behavior. Do not transplant the full 4.9 subtree without adapting the 5.10 APIs.

## Required port scope

1. Port the Qualcomm KGSL core and Adreno A6xx/630 support as a coherent driver set, including Kconfig, Makefile and tracepoints.
2. Reconcile Linux 5.10 APIs for dma-buf, dma-fence/sync_file, IOMMU/SMMU, interconnect, devfreq, regulator, clocks, runtime PM and memory allocation.
3. Match Beryllium GPU DT nodes and power domains: GX/CX clocks, GMU, GDSC, regulators, LLCC, bus/interconnect votes, IOMMU and firmware names.
4. Preserve the KGSL character device and ioctl ABI required by the shipped vendor graphics stack; do not fake /dev/kgsl-3d0 with a compatibility node.
5. Build with KGSL enabled and DRM_MSM kept separate/disabled where resources conflict. Avoid two drivers binding the same Adreno hardware simultaneously.
6. Validate probe, GPU firmware, GMU boot, memory allocation, GPU reset/recovery, thermal throttling, suspend/resume and power collapse.
7. On device, confirm /dev/kgsl-3d0 and expected sysfs nodes, then test SurfaceFlinger, hardware composer, OpenGL ES, Vulkan and sustained GPU load.

Until these checks pass, mark GPU acceleration as unverified even if the panel and DRM DTB compile successfully.
