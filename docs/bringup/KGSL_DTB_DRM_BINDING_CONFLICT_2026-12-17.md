# KGSL and DRM device-tree split — 2026-12-17

## Confirmed hardware description difference

The pinned Linux 5.10.3 Beryllium DTS currently describes the Adreno 630 through the upstream DRM/MSM binding:

- `gpu: gpu@5000000` compatible `qcom,adreno-630.2`, `qcom,adreno`.
- `gmu: gmu@506a000` compatible `qcom,adreno-gmu-630.2`, `qcom,adreno-gmu`.
- `adreno_smmu: iommu@5040000` compatible `qcom,sdm845-smmu-v2`, `qcom,smmu-v2`.
- The GPU node links to the GMU and Adreno SMMU, has OPP/interconnect data, and a `zap-shader` child using the `gpu_mem` reserved region at `0x8c415000` size `0x2000`.

The supplied Linux 4.9 GUA FDT uses the downstream KGSL binding instead:

- `qcom,kgsl-3d0@5000000` plus `qcom,kgsl-iommu`.
- `arm,smmu-kgsl@5040000`.
- `qcom,kgsl-hyp` with `qcom,pil-tz-generic` and firmware `a630_zap`.
- `qcom,kgsl-busmon`, KGSL power-level/mempool child nodes, and a separate legacy GMU description.

These are two different driver/device-tree contracts for the same physical Adreno 630. The current Linux 5.10 generic DTB must not be populated with a second active KGSL GPU/SMMU device at the same MMIO addresses while the DRM/MSM GPU/GMU nodes remain active.

## Integration rule

Keep the current DRM/MSM DTB profile intact as the safe baseline. Build downstream KGSL as a separate explicit DTB profile only after inspecting the exact rebaseexp driver expectations. That profile must:

1. Disable the conflicting DRM/MSM GPU/GMU binding for that profile.
2. Reuse the existing SDM845 SMMU hardware description where the KGSL source supports it; never create a duplicate SMMU device at `0x5040000`.
3. Port KGSL IOMMU context-bank mapping and GMU/HFI resources from the GUA golden FDT using labels/phandles resolved against the pinned 5.10.3 tree, not copied numeric phandles.
4. Preserve the exact reserved-memory contract for ZAP and KGSL/GMU firmware.
5. Compile and validate the separate DTB before enabling KGSL. Do not claim the driver works until runtime and physical boot tests pass.

## Current status

- Build #422 compiled the DRM/MSM DTB and kernel successfully; it did not build KGSL.
- Commit `000c86de6aaa8158d0179f033980d9ecfc9671f9` stages pinned Linux 5.10.246 SSR/PIL support and adds module compile gates.
- The rebaseexp KGSL driver source remains staged without being enabled. Remaining KGSL dependency closure and the KGSL-specific DTB profile are open.
- A source-inspection workflow exports the exact donor KGSL files for review before changing the DTB binding.

## References

- Pinned target Linux 5.10.3: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
- Pinned Qualcomm SSR/PIL donor Linux 5.10.246: `facebookincubator/oculus-linux-kernel@dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`.
- Supplied GUA Linux 4.9 golden FDTs: extracted board identities and SHA-256 values are recorded in `DTB_KGSL_CONTINUATION_2026-12-17.md`.


## SSR/PIL compile result — Build #424

Build #424 compiled the three required framework objects successfully: `peripheral-loader.o`, the `subsystem_restart.o` composite (SSR, notifier, ramdump and sysmon-QMI), and `subsys-pil-tz.o`. The build then stopped at `secure_buffer.o`: the 5.10.246 donor implementation requires newer SCM types/functions (`qcom_scm_mem_map_info`, `qcom_scm_current_perm_info`, `qcom_scm_populate_vmperm_info`, `qcom_scm_populate_mem_map_info`) that are not present in the pinned 5.10.3 target SCM API.

The secure-buffer implementation is therefore removed from this first compile gate. Its public header remains, so non-secure SSR/PIL and the generic TrustZone PIL path can be compiled. Protected GPU/IOMMU contexts remain unsupported until the SCM API extension is backported and tested; do not enable secure KGSL contexts in the first DTB profile.
