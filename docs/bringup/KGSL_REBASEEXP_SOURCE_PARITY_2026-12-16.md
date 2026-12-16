# KGSL source parity correction — 2026-12-16

A direct byte-for-byte comparison was performed between `source-input/rebaseexp.zip` and the pinned Linux 5.10.3 target tree.

Result:
- 103 donor C/header/assembly source files under `gpu-msm/` are already present in `drivers/gpu/msm/`.
- The following key files are byte-identical: `Kconfig`, `Makefile`, `kgsl.c`, `adreno_a6xx.c`, `adreno_a6xx_gmu.c`.
- Top-level `drivers/gpu/Makefile` already contains `obj-$(CONFIG_QCOM_KGSL) += msm/`.
- The donor KGSL code is therefore not missing and must not be imported a second time.

The actual integration gaps are:
1. The target KGSL Kconfig selects `MSM_SUBSYSTEM_RESTART`, but that symbol and its downstream subsystem-restart implementation are absent from the pinned target.
2. Three KGSL translation units include downstream headers (`subsystem_restart.h`, `boot_stats.h`) not present in the target. A source scan shows no calls to the APIs declared by those headers in the relevant KGSL files; remove only the unused includes and Kconfig select, then compile to verify.
3. Beryllium defconfig currently selects `CONFIG_DRM_MSM=y`, not `CONFIG_QCOM_KGSL`.
4. The target SDM845 DTS currently describes the upstream DRM/MSM GPU, GMU and SMMU nodes. The rebaseexp `sdm845-gpu.dtsi` describes the downstream KGSL node and additional clock, regulator, interconnect and power-level properties. GPU ownership must be switched as a coherent DT + config profile; do not bind both stacks to the same hardware.
5. The rebaseexp archive does not include a Beryllium-specific DTS wrapper. Its SDM845 GPU fragment is a donor, not a complete replacement board DTS.

A new comparison tool is available:

```sh
python3 .github/scripts/compare-rebaseexp-kgsl.py \
  source-input/rebaseexp.zip source-input/target
```

This correction supersedes the earlier wording that KGSL source files needed to be imported into the target. The previously added staging script should not be used to copy a second KGSL tree. Source parity does not imply successful compilation or runtime compatibility.
