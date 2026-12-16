# Arrosos13 vendor GPU/display ABI evidence

## Source and audit

The Arrosos13 vendor ext4 payload was reconstructed and inspected read-only by [ROM Release Audit run 49645277855](https://github.com/synarwars/SynThink-5.10/actions/runs/49645277855), artifact `16928739841`. The audit did not execute or modify vendor binaries or firmware.

## ELF inventory

The vendor image contains both 32-bit and 64-bit Adreno stacks:

- `/lib/libgsl.so`: ELF32 ARM.
- `/lib64/libgsl.so`: ELF64 AArch64.
- `/lib/egl/libGLESv2_adreno.so` and `/lib64/egl/libGLESv2_adreno.so`.
- `/lib/vulkan.adreno.so` and `/lib64/hw/vulkan.adreno.so`.
- `/libadreno_utils.so` in both ABI paths.
- `/lib/hw/hwcomposer.sdm845.so` and `/lib/hw/gralloc.sdm845.so`.

Both 32-bit and 64-bit `libgsl.so` export legacy functions including:
- `ioctl_kgsl_sharedmem_phys_alloc`
- `ioctl_kgsl_sharedmem_virt_alloc`
- `ioctl_kgsl_sharedmem_bind`
- `ioctl_kgsl_sharedmem_bind_sync`
- `ioctl_kgsl_gpu_command`
- `ioctl_kgsl_gpuobj_import`

The 32-bit library's strings include legacy KGSL sparse ioctl identifiers such as `IOCTL_KGSL_SPARSE_PHYS_FREE`, `IOCTL_KGSL_SPARSE_VIRT_ALLOC/FREE`, and `IOCTL_KGSL_SPARSE_BIND`. These symbols/strings are strong compatibility signals, but static ELF inspection alone does not prove a given function is called during normal boot or rendering.

## Implications for the donor gap

The 5.4.302 Beryllium KGSL donor disables six sparse ioctl operations in both native and compat dispatch. The Arrosos13 vendor's 32-bit and 64-bit GSL libraries contain corresponding phys/virt allocation and bind interfaces. Therefore **do not drop sparse KGSL support as unused**. Before using this donor unchanged, either:
1. port and validate the 4.9 sparse implementation against the 5.4/5.10 KGSL memory model, or
2. prove through call-site/disassembly and runtime testing that the relevant vendor paths are not used.

The donor's `GPUOBJ_SET_INFO` native handler exists but has no 32-bit compat wrapper; this remains a separate compat task.

## Display ABI

The vendor `hwcomposer.sdm845.so` depends on Qualcomm SDM/SDE libraries including `libsdmcore.so`, `libqservice.so`, `libqdutils.so`, `libsdmutils.so`, and `libdisplayconfig.qti.so`. The gralloc and Vulkan/GLES libraries also depend on the Adreno GSL stack.

The pinned 5.10 baseline currently builds upstream DRM/MSM DPU (`CONFIG_DRM_MSM`) rather than the donor's Android SDE/MDSS kernel interface. These are not assumed to be drop-in ABI replacements. Full Android display compatibility therefore requires a separate SDE/MDSS dependency and port audit in addition to KGSL.

## Firmware

The vendor image includes:
- `a630_zap.mdt`, SHA-256 `e1e11d7f124b53efe73c2b03fab613fc1075d4caa5f41f6a19dc2ac56ea736dd`
- `a630_gmu.bin`, SHA-256 `b07f90299ff2ae33948fcfd6ed67f53fbd287b5bf85ff2d43db11d4d32c1621f`
- `a630_sqe.fw`, SHA-256 `34edacb6fdedfbfc07ed5cd1d29b0b57a3543ef5be6ab34a43bd64686826fa1e`
- Split ZAP segments `.b00/.b01/.b02`.

The raw MDT program-header flags are being re-audited because Qualcomm's `QCOM_MDT_RELOCATABLE` flag is not reliably represented by readelf's abbreviated flag text. Reserved-memory sizing and the exact PAS load path remain blocked until the raw flag and loader-size calculation are verified.

## Limits

- ELF class, machine, SONAME, DT_NEEDED, symbol tables and strings are static evidence.
- No binary was executed, no ioctl was issued, and no firmware was loaded or flashed.
- The vendor module inventory did not find a standard `.ko` set in the inspected locations; this does not rule out modules elsewhere or built-in drivers.
- The current 5.10 kernel has not been tested on the physical POCO F1.


## Target DRM/MSM A6xx path versus donor KGSL path — 2026-12-16

Pinned target source inspection confirms that the target does contain an upstream DRM/MSM Adreno 6xx implementation under drivers/gpu/drm/msm/adreno (a6xx_gpu.c and a6xx_gmu.c). This is distinct from the downstream Android KGSL driver expected by the Arrosos13 vendor userspace.

Target DRM/MSM A6xx evidence:
- a6xx_gpu.c uses GPU PAS ID 13 for ZAP shader secure loading, performs SMMU page-table updates, controls GMU OOB states, and exposes GPU devfreq/OPP frequency callbacks.
- a6xx_gmu.c uses the DRM/MSM GMU firmware/HFI path and local GMU interrupt handlers. It does not use the donor KGSL mailbox client / struct qmp_pkt interface identified in the Beryllium 5.4 KGSL GMU.
- The target DRM/MSM Kconfig selects QCOM_MDT_LOADER for ARCH_QCOM and the platform's DRM dependencies. The target also has generic ARM SMMU, DMA-BUF and QCOM SCM framework sources.

Compatibility consequence:
- The existence of target DRM/MSM A6xx does not satisfy the vendor KGSL ioctl/UAPI contract identified in the Arrosos13 32-bit and 64-bit libgsl.so files.
- The donor 5.4 KGSL GMU's AOP packet transport is not required by the target DRM/MSM GMU code path; it is a separate downstream KGSL integration requirement.
- A working DRM/MSM A6xx driver with Mesa-style userspace would be a different graphics stack. Do not assume the ROM's proprietary KGSL/SDE userspace can use DRM/MSM as a drop-in replacement.

Decision: keep the target DRM/MSM A6xx path intact as a source reference and possible fallback stack, but do not claim it satisfies the ROM vendor graphics ABI. Continue the KGSL/SDE compatibility plan only after selecting the intended userspace ABI and closing PAS/ZAP, SMMU, DMA-BUF/ION, OPP/interconnect, thermal and QMP dependencies. No GPU source/config/DTS change was made by this audit.
