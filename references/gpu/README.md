# GPU / KGSL reference source pins

These are comparison references only. They are not added as build submodules and are not copied into the pinned Linux 5.10 source automatically.

## Current build source

- Repository: https://github.com/pundiramit/linux
- Pinned commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`
- Build target: Linux 5.10 / SDM845 Beryllium.
- The pinned tree has the upstream `drivers/gpu/drm/msm` path. The corresponding `drivers/gpu/msm/Kconfig` path is absent at the pinned revision; the source audit workflow checks this directly.
- Build #26 config enables `CONFIG_DRM_MSM=y`; KGSL is not assumed to be provided by DRM.

## Beryllium Linux 4.9 reference

- Repository: https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium
- Branch: `v10`
- Commit: `49ad7e7fe816d44bc99f6cacd21c142e79e04e66`
- Kernel Makefile: Linux 4.9.337.
- Has `drivers/gpu/msm/Kconfig` with `CONFIG_QCOM_KGSL` and matching Makefile objects.
- Use as the existing ROM/vendor ABI baseline, not as a direct 5.10 source drop.

## Closer Linux 5.x Beryllium reference

- Repository: https://github.com/umrsrn1318/akedore-neo
- Branch: `akedore-neo`
- Commit: `435c610eeec8938f69134a63e7723fdb9c8fe6ed`
- Kernel Makefile: Linux 5.4.302.
- Has `drivers/gpu/msm/Kconfig` with `CONFIG_QCOM_KGSL`, `drivers/gpu/msm/Makefile`, and `include/uapi/linux/msm_kgsl.h`.
- KGSL source reference file blobs at this commit:
  - Kconfig: `fc01862f56413b358c18b1af7dfb1e212b0fe63c`.
  - Makefile: `d989de99a6fb307e69128e040e0bf552117d8c86`.
  - UAPI header: `88de6b324991558a2044b71e50d35d0246c6b17b`.
  - `kgsl.c`: `ff7e3e5468ea41ac23d0005c733e90951154451f`.
  - `kgsl_pwrctrl.c`: `2117d69c5e7d13755d9616b16371456816589e88`.
- Includes Beryllium DTS variants for P0, P1, P2 and MP board revisions, plus SDE display DTS includes.
- This is the best current local reference for a Linux 5.x KGSL/SDE implementation, but it is still Linux 5.4.302. API compatibility with the pinned 5.10 tree must be audited and compiled; no direct copy is approved.

## Qualcomm KGSL upstream reference

- Repository: https://github.com/qualcomm-linux/kgsl
- Primary branch: `gfx-kernel.le.0.0`.
- Its README describes KGSL as the Adreno GPU driver providing userspace OpenGL/compute/Vulkan support and GPU memory, command submission and power management. This source is useful for current design comparison, but its branch is not pinned as a Linux 5.10 Beryllium-compatible source.

## Porting rules

1. Keep the current pinned 5.10 source and Build #26 baseline unchanged.
2. Do not replace DRM with KGSL or copy the complete 5.4 GPU/display tree in one patch.
3. First compare Kconfig dependencies, UAPI, GMU/HFI, IOMMU/SMMU, interconnect, clocks, regulators, OPP/devfreq, firmware loading, thermal hooks and Android ioctl expectations.
4. Port KGSL as a separate isolated patch set; build it before changing SDE/display or other peripherals.
5. Verify the KGSL node and board-specific DTB against the actual device board ID.
6. Keep a DRM-only build as a reference baseline; do not enable both drivers against the same GPU node unless the binding/ownership is explicitly designed.
7. Do not proceed to LMK/MGLRU/NTSYNC/LZ4 performance work until the base Android boot and GPU/display path are understood.

No reference kernel is merged, no firmware is flashed, and no physical boot has been performed.


Pinned-tree path verification at `8675b51ec28a3feafed4e230dd9f62f11b3d8903`:
- `drivers/gpu/msm/Kconfig`: NOT_FOUND (no KGSL Kconfig at this revision).
- `drivers/gpu/drm/msm/Kconfig`: present, blob `e5816b4984942dfacb3ff4e7700d6f111306ea1c`.
- `drivers/gpu/drm/msm/Makefile`: present, blob `340682cd0f320d83921799eaff3f716c7e08fc1a`.

The relevant Android KGSL symbol in the reference kernels is `CONFIG_QCOM_KGSL` (not `CONFIG_MSM_KGSL`). The audit scripts and reports now use the correct symbol.


## CI reference inventory

[KGSL/SDE Reference Audit #1](https://github.com/synarwars/SynThink-5.10/actions/runs/49638598947) passed. It inventories 105 KGSL source files and 227 SDE display source files in the pinned 5.4.302 reference, plus seven Beryllium board DTS/overlay variants. The pinned target is Linux 5.10.3 and has DRM MSM but no KGSL or techpack SDE directories. The dependency audit is being refined to account for ARM64-specific include paths and composite Kbuild objects before the final missing-header count is recorded.


## Same-major Linux 5.10 Adreno 630 KGSL reference

- Repository: https://github.com/arter97/android_kernel_nothing_sm8475
- Pinned commit: `906ca150c6ae88737b629521205fa3c445238c99`.
- Kernel version: Linux 5.10.251.
- Contains `drivers/gpu/msm/Kconfig`, `Makefile` and `include/uapi/linux/msm_kgsl.h`.
- The source tree contains A6xx files and an A630 symbol, but its active Kbuild lists Gen7 objects and **does not include the A6xx objects**. It is therefore not an active A630 driver donor for this target.
- It is a newer SM8475 donor, not a Beryllium board tree; use it only as a same-major KGSL core/API comparison. It does not include the Beryllium SDE display tree.

The working strategy is now split: use this Linux 5.10.251 source as the primary KGSL core/API donor, and Akedore-neo Linux 5.4.302 as the Beryllium-specific KGSL/SDE/DT reference. Both require dependency and API checks before import.


## Dual-donor CI result

[Run 49639230650](https://github.com/synarwars/SynThink-5.10/actions/runs/49639230650) passed. The pinned Linux 5.10.3 target has no KGSL or techpack SDE directories. Akedore-neo 5.4.302 contributes 105 KGSL files, 227 SDE files and seven Beryllium DTS variants (11 missing target headers). arter97 5.10.251 contributes 133 KGSL files with Adreno A630 support and no SDE/Beryllium DTS (15 missing target headers). Use Akedore as the device-specific base and arter97 as the same-major API/A630 reference.


## Corrected donor interpretation — CI run 49640721362

The detailed Kbuild audit confirms that Akedore-neo 5.4.302 actually includes 11 A6xx objects in its KGSL build, including `adreno_a6xx`, GMU, HFI, hwsched and related components. arter97 5.10.251 contains A6xx source files and an A630 device symbol, but no A6xx objects are linked by its active Makefile; it builds Gen7 instead. Do not use arter97 as an A630 donor.


## KGSL Reference Audit #26 — A630 Kbuild suitability correction — 2026-12-15

[Audit #26](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362) passed on commit 4f98305d3a2502677276912a7a98d63adfac9e00; artifact 16927802345.

- Akedore-neo 5.4.302: 105 KGSL files, 227 SDE files, seven Beryllium DTS variants, 18 A6xx source files, A630 GPU device symbol present, and A6xx objects are included in its Kbuild composite. It has 11 target-missing headers and zero unresolved standalone Kbuild objects.
- arter97 5.10.251: 133 KGSL files and A630 core/device definitions, but the audited Makefile includes no A6xx objects; it builds the Gen7 object set instead. It has 15 target-missing headers. Therefore its A630 table/source presence is not proof that its A6xx implementation is compiled or directly reusable for Beryllium.
- Correct donor decision: Akedore-neo 5.4.302 is the actual Beryllium A630 KGSL implementation base and includes SDE/DTS. arter97 5.10.251 is limited to same-major API/header patterns and selected code comparison; do not call it a ready A630 build donor.
- Both reports are static inventories only. Neither donor has been merged or compiled against the target 5.10.3 tree.


## Corrected active A630 Kbuild evidence — 2026-12-15

The latest dual-donor audit [run 49640721362](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362), artifact `16927802345`, confirms that the Akedore-neo 5.4.302 Beryllium donor includes 11 A6xx-related Kbuild objects, including `adreno_a6xx`, and its A630 GPU device symbol is present. The arter97 5.10.251 donor contains A6xx-named files and an A630-related GPU-list entry, but the audit found no A6xx objects included by its KGSL Makefile. Do not treat the latter as a verified active A630 implementation at this pinned commit. It remains useful only as an API/source comparison reference until the compiled path is proven.

Both donor Kbuild object inventories now report zero unresolved source objects. The 5.4.302 donor remains the selected Beryllium base; its 11 missing 5.10 headers must be classified and resolved individually before any import.
