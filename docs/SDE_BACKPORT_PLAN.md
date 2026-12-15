# SDM845 SDE/MDSS display backport plan

## Why this stage exists

The Arrosos13 vendor partition includes `hwcomposer.sdm845.so`, `gralloc.sdm845.so`, SDM/SDE userspace libraries and Adreno GSL. Its boot DTB advertises the Qualcomm SDE/MDSS display interface (`qcom,sde-kms`). The pinned 5.10.3 target currently builds upstream DRM/MSM DPU and advertises `qcom,sdm845-dpu`; these bindings and userspace interfaces are not assumed to be interchangeable.

The device-specific 5.4.302 Beryllium donor has a 227-file `techpack/display/msm` tree plus display include/config/rotator/HDCP dependencies. This is a separate driver stack from the upstream `drivers/gpu/drm/msm` tree.

## Stage A — static dependency audit

The new `tools/audit_sde_reference.py` audits:
- SDE source inventory and Makefile object resolution.
- SDE core object list gated by `CONFIG_DRM_MSM_SDE`.
- External kernel header dependencies missing from target 5.10.3.
- Local techpack display include resolution.
- Donor SDM845 display config exports.
- Whether target has the vendor techpack display tree or only upstream DRM/MSM.

CI: KGSL/SDE reference audit workflow. Do not start source copying until this report passes and every missing header/config/object is classified.

## Stage B — narrow source port

After Stage A:
1. Port only the SDM845 SDE core and its required DSI/panel path from the Beryllium 5.4 donor.
2. Keep upstream DPU sources separate; resolve Kbuild symbol/object-name collisions deliberately.
3. Preserve the ROM DTB's `qcom,sde-kms` and panel bindings only after matching each node/property to the ported driver's probe path.
4. Audit SDE's clock, regulator, interconnect, IOMMU/SMMU, IRQ, DSI PHY, MDSS, power and memory dependencies against target 5.10.3.
5. Compile with the exact Arrosos13-compatible Beryllium defconfig and `W=1`; no blind stubs for required hardware operations.
6. Validate panel probe, modeset, framebuffer, HWC and SurfaceFlinger on the physical POCO F1.

## Gates and restrictions

- No SDE source has been imported yet.
- No SDE config is enabled in the target baseline by this plan.
- Do not remove upstream DRM/DPU until the SDE replacement is compiled and tested.
- Do not claim display compatibility from a successful kernel build or static DTB match.
- KGSL remains a separate required GPU compute/rendering ABI task; SDE alone does not replace KGSL.
- The first device goal remains safe boot on Arrosos13 with the existing ext4 system/system_ext/vendor mounts. No firmware or system/vendor partition writes.
