# Beryllium DTB and Adreno 630 KGSL port audit

## Verified baseline

- Build #425 completed against the pinned Linux 5.10.3 target.
- Kernel core, ARM64 Image, and six normal Beryllium DTB identity variants passed CI checks.
- SSR/PIL compiled as loadable modules: peripheral-loader, subsystem_restart, and subsys-pil-tz.
- The 4.9 GUA reference memory map matched the target audit: 22 fixed and 6 dynamic carveouts; no overlap was reported.
- The normal DRM/MSM DTB remains the default profile.

## KGSL integration added

- Stage rebaseexp KGSL source and copy required ABI/header dependencies from the pinned 5.10.246 donor tree.
- Apply a narrow SDM845 adaptation: optional GMU regulator supplies and GMU-owned GPU clock handling, avoiding legacy core/rbbmtimer clock dereferences when GPUCC/GMU owns scaling.
- Enable CONFIG_QCOM_KGSL=m as a compile gate and require drivers/gpu/msm/msm_kgsl.ko.
- Add a separate p2-v2.1-gua-kgsl DTB test profile. It rebinds the existing GPU node in place to qcom,kgsl-3d0, rebinds GMU to qcom,gpu-gmu, retains the SDM845 SMMU provider, and adds KGSL IOMMU/PIL nodes.
- GPU frequency/voltage/bus levels use the target 5.10 SDM845 OPP subset; initial level is the lowest 257 MHz point, and GUA no-nap behavior is preserved. L3 and GPU mempool topology follow the GUA 4.9 reference.
- KGSL IOMMU register parsing uses OF resource translation so the 64-bit address/size cells in the 5.10 SoC node are decoded correctly; the raw 32-bit legacy parser is not used.
- The KGSL test profile is not selected as the default boot DTB.

## Explicitly not certified yet

- A successful module compile and static DTB audit do not prove runtime GPU operation.
- A630 firmware availability must be verified on the target vendor image: a630_gmu.bin, a630_sqe.fw, and the a630_zap TrustZone firmware.
- Secure GPU contexts remain disabled: the 5.10.246 secure-buffer implementation requires newer qcom_scm APIs not present in the 5.10.3 target. The GMU OPP reference is removed from the KGSL test node because KGSL uses its own pwrlevel table.
- Physical boot, display/rendering, GPU frequency scaling, suspend/resume, thermal behavior, and battery behavior still require device testing.
- Recovery-flashable ZIP is not ready until the KGSL module/firmware path and device boot tests pass.

## Remaining DTB work after KGSL

- The six normal board profiles still need meaningful board-specific hardware deltas; the current profile audit flags identity-only variants.
- Root compatible-chain, panel, and touch-controller contracts still need semantic comparison against the 4.9 ROM.
- FTS FT5452/FT8719 and NVT panel/touch selection, including DT2W/DT2S, remain separate follow-up work.
