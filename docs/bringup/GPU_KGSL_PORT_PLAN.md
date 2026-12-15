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

## Pinned 5.4.302 source manifest and Kconfig dependency map

Reference commit: `435c610eeec8938f69134a63e7723fdb9c8fe6ed` in `umrsrn1318/akedore-neo`.

The reference builds one composite `msm_kgsl.o` from the following core objects:

- Core: `kgsl`, `kgsl_bus`, `kgsl_drawobj`, `kgsl_events`, `kgsl_gmu_core`, `kgsl_ioctl`, `kgsl_mmu`, `kgsl_pool`, `kgsl_pwrctrl`, `kgsl_pwrscale`, `kgsl_sharedmem`, `kgsl_snapshot`, `kgsl_timeline`, `kgsl_trace`, `kgsl_util`.
- Adreno: `adreno`, A3xx/A5xx support, `adreno_a6xx`, `adreno_a6xx_gmu`, `adreno_a6xx_gmu_snapshot`, `adreno_a6xx_hfi`, `adreno_a6xx_hwsched`, `adreno_a6xx_hwsched_hfi`, `adreno_a6xx_perfcounter`, `adreno_a6xx_preempt`, `adreno_a6xx_rgmu`, `adreno_a6xx_rpmh`, `adreno_a6xx_snapshot`, dispatch/draw-context/ringbuffer/ioctl/sysfs/trace components.
- Optional objects are gated by `CONFIG_COMPAT`, `CONFIG_DEBUG_FS`, `CONFIG_ARM_SMMU`, `CONFIG_SYNC_FILE` and `CONFIG_QCOM_KGSL_CORESIGHT`.

The reference Kconfig requires `ARCH_QCOM` and `QCOM_QFPROM`, selects `MSM_SUBSYSTEM_RESTART` and `TRACE_GPU_MEM`, and adds the Adreno devfreq governors (`DEVFREQ_GOV_QCOM_ADRENO_TZ`, `DEVFREQ_GOV_QCOM_GPUBW_MON`). Before copying objects, inventory each of these symbols in the 5.10 source. Missing tracepoints/governors must be ported or cleanly made optional; do not satisfy dependencies with dummy symbols.

### 5.10 integration boundaries

- Keep the DRM MSM DSI/KMS display pipeline only if it is not binding the same GPU resources as KGSL. The Adreno GPU execution/power/memory path must be owned by one driver.
- Do not disable the display panel/DSI path merely to enable KGSL; split the GPU core and display controller boundaries carefully.
- Port KGSL in a dedicated patch series, beginning with Kconfig/Makefile and core build, then A6xx/GMU, then Beryllium DT/firmware/power. Keep each stage independently buildable.
- Require CI checks for `CONFIG_QCOM_KGSL=y`, `/dev/kgsl-3d0` driver registration symbols, A6xx/GMU objects and firmware declarations. A green compile still does not prove the vendor ioctl ABI works.


## Required port scope

1. Port the Qualcomm KGSL core and Adreno A6xx/630 support as a coherent driver set, including Kconfig, Makefile and tracepoints.
2. Reconcile Linux 5.10 APIs for dma-buf, dma-fence/sync_file, IOMMU/SMMU, interconnect, devfreq, regulator, clocks, runtime PM and memory allocation.
3. Match Beryllium GPU DT nodes and power domains: GX/CX clocks, GMU, GDSC, regulators, LLCC, bus/interconnect votes, IOMMU and firmware names.
4. Preserve the KGSL character device and ioctl ABI required by the shipped vendor graphics stack; do not fake /dev/kgsl-3d0 with a compatibility node.
5. Build with KGSL enabled and DRM_MSM kept separate/disabled where resources conflict. Avoid two drivers binding the same Adreno hardware simultaneously.
6. Validate probe, GPU firmware, GMU boot, memory allocation, GPU reset/recovery, thermal throttling, suspend/resume and power collapse.
7. On device, confirm /dev/kgsl-3d0 and expected sysfs nodes, then test SurfaceFlinger, hardware composer, OpenGL ES, Vulkan and sustained GPU load.

Until these checks pass, mark GPU acceleration as unverified even if the panel and DRM DTB compile successfully.


## Additional exact ArrowOS-era source reference — Aozora 4.9.337

A second reference was inspected: [Kaiyaa77Ar/aozora_kernel_beryllium](https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium), branch `v10`, pinned commit `49ad7e7fe816d44bc99f6cacd21c142e79e04e66`. Its top-level Makefile identifies Linux 4.9.337, matching the kernel version embedded in the supplied ArrowOS 13 boot image. The tree contains the Qualcomm `drivers/gpu/msm` KGSL driver and Adreno A6xx/GMU implementation.

Use this source for the exact legacy Beryllium KGSL userspace ABI, firmware names, power/clock/regulator/bus-vote behavior and vendor DT expectations. Use the pinned Linux 5.4.302 Akedore reference (`435c610eeec8938f69134a63e7723fdb9c8fe6ed`) to understand intermediate API evolution toward 5.10. Neither source is a drop-in 5.10 port. Before moving any KGSL file, compare its API use against 5.10 dma-buf/fence, IOMMU, devfreq, interconnect, runtime-PM, regulator, clock and thermal interfaces, then compile the driver in isolated stages.
