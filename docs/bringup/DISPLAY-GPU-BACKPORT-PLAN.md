# Beryllium display / GPU compatibility plan

Status: ROM and source inventory complete; vendor HAL kernel ABI scan is queued. No Android display/HWC runtime test has passed.

## ROM-side requirements

The ArrowOS vendor VINTF declares:
- android.hardware.graphics.allocator@2.0
- android.hardware.graphics.composer@2.3
- android.hardware.graphics.mapper@2.1
- vendor.display.color@1.2
- vendor.display.config@2.0
- vendor.display.postproc@1.0

Vendor build.prop selects Adreno EGL and Vulkan userspace (ro.hardware.egl=adreno, ro.hardware.vulkan=adreno). The vendor image contains a Qualcomm composer service and QTI display allocator/color services.

The five ROM Beryllium FDTs describe four display panel variants:
- Tianma NT36672A video mode, 1080x2246
- Tianma RM69299 command mode, 1080x2248
- EBBG FT8716 video mode, 1080x2160
- EBBG FT8719 video mode, 1080x2246

The current Linux 5.10 DTS selects only Tianma NT36672A and board ID MP v2.1. That is not a universal panel/board solution.

## Selected 5.10 source limitations

- DRM_MSM and the Tianma NT36672A panel driver exist in the selected source.
- The selected tree has no drivers/gpu/msm KGSL implementation.
- DRM_MSM alone is not proof that the ArrowOS Qualcomm composer/Adreno userspace can operate. The vendor HAL may expect KGSL device/ioctl ABI, DRM render nodes, or a particular downstream msm_drm ABI.
- Vendor init/VINTF service names prove the HALs are expected by the ROM, not that the kernel driver interface matches.

Audit run #29 is extended to extract vendor init/VINTF/SELinux files and scan graphics HAL binaries for /dev/kgsl-3d0, /dev/dri, KGSL_IOC and DRM ioctl strings. Use that result before choosing a kernel GPU path.

## Port and validation order

1. Identify the exact vendor HWC, allocator, EGL, GLES and Vulkan binaries and their required kernel device nodes/ioctls from the audit artifact.
2. Match the selected GPU path to the 5.10 tree. If KGSL ABI is required, evaluate a reviewed SDM845 KGSL backport from the Beryllium 4.9 reference; do not assume DRM_MSM is a drop-in replacement.
3. Keep GPUCC, GMU, SMMU/IOMMU, interconnect, RPMh, power domains, thermal cooling and firmware-loader dependencies intact.
4. Add separate DTS variants for each verified panel, preserving DSI mode, timing, reset GPIO, LAB/IBB and IO regulator sequencing. Do not enable all panel variants simultaneously.
5. Validate the exact physical panel/board revision before selecting the DTB. The ROM FDT inventory alone does not identify which panel is fitted to the user's handset.
6. Test boot splash, SurfaceFlinger/HWC startup, EGL and Vulkan renderer, 2D/3D workloads, brightness, color modes, display suspend/resume and thermal throttling on hardware.

## Acceptance gates

- FDT and panel nodes compile with valid phandles and regulator/pinctrl references.
- GPU and panel drivers probe without deferred-probe loops or missing firmware.
- Vendor composer, allocator, mapper and Adreno userspace start successfully.
- Android UI remains stable through screen off/on, rotation, sustained GPU load and thermal throttling.

Until these gates pass, display and GPU compatibility remains unverified even if vmlinux and DTB compile successfully.
