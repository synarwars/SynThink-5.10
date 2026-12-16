# Rebaseexp KGSL staging — 2026-12-16

## Executed locally

The supplied `source-input/rebaseexp.zip` was verified against SHA-256 `551dc9770b09728628478fc9cb016bb4a4d622dd82652a99b87d327140faf26d`. The audit found 103 C/header files under `gpu-msm/`, KGSL core, Adreno A630, GMU/HFI sources, KGSL Kconfig/Makefile, SDM845 GPU DTSI, and the Beryllium config fragment.

The donor was staged into the local pinned Linux 5.10.3 tree at `drivers/gpu/msm/`. Local `drivers/Kconfig` now sources `drivers/gpu/msm/Kconfig`, and `drivers/gpu/Makefile` has a `CONFIG_QCOM_KGSL`-gated entry. KGSL remains disabled in Beryllium defconfig; unverified code is not enabled by default.

Reproduction:

```sh
KERNEL_DIR=/path/to/linux-5.10 REBASEEXP_ARCHIVE=/path/to/rebaseexp.zip \
  .github/scripts/prepare-rebaseexp-kgsl-port.sh
```

## Integration blockers found

- The pinned 5.10 tree already has DRM/MSM Adreno A6xx and GMU drivers bound to the same SDM845 GPU, GMU and SMMU resources. Rebaseexp KGSL describes overlapping physical resources. Both drivers must not be enabled/bound concurrently.
- Donor Kconfig selects `MSM_SUBSYSTEM_RESTART`; that symbol is absent from the pinned target. Its dependency/API must be ported or deliberately replaced, not hidden with a dummy symbol.
- Donor KGSL uses downstream Qualcomm platform bindings. Existing upstream DRM/MSM DT nodes are not a drop-in match. The donor GPU DTSI was not overlaid onto Beryllium without full resource/power/IOMMU review.
- The donor Beryllium config identifies `CONFIG_MACH_XIAOMI_E10=y`, but the archive does not include the five ROM-specific Beryllium wrapper DTS files. Board IDs alone cannot synthesize those DTBs.
- No compile was run after staging. Source import and Kconfig/Makefile wiring were verified locally; API compatibility, linking, DTB semantics and runtime remain unverified.

## Next sequence

1. Resolve subsystem-restart dependency and compile KGSL as a separate module against pinned 5.10.3.
2. Port A630/GMU, IOMMU, clocks, regulators, interconnect and firmware binding as one coherent DT configuration.
3. Make DRM/MSM and KGSL mutually exclusive build/DT profiles; preserve DRM fallback until KGSL compiles and is reviewed.
4. Add five board wrappers from the validated Beryllium 4.9 reference and semantically compare hardware-critical nodes with ROM golden DTBs.
5. Build diagnostic kernel and publish logs/artifacts. User performs physical boot and graphics HAL/GLES/Vulkan tests.

No KGSL build success, vendor HAL compatibility, GLES/Vulkan operation, or bootability is claimed.
