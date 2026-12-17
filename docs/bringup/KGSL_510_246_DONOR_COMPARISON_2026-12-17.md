# KGSL donor comparison — 2026-12-17

## Audit evidence

- Workflow #4: **success** — https://github.com/synarwars/SynThink-5.10/actions/runs/49960665189
- Artifact ID: `17073812013`
- Artifact SHA-256: `df19e5e6d8820f5aad86c6f5fd43b50241e239aebce9103fa671e56501a80bbf`
- Donor: `facebookincubator/oculus-linux-kernel@dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f` (Linux 5.10.246)
- Target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3)

## Findings

- 135 KGSL source files, 75 Makefile object references, 19 A6xx-named source files.
- 62 internal KGSL headers are part of the donor subtree.
- 22 donor-supplied external headers are absent from target; 0 includes unresolved in the donor sparse checkout.
- Critical missing target headers include `linux/msm_kgsl.h`, `uapi/linux/msm_kgsl.h`, `uapi/linux/msm_ion.h`, `linux/qtee_shmbridge.h`, `soc/qcom/secure_buffer.h`, `soc/qcom/minidump.h`, `soc/qcom/subsystem_restart.h`, `soc/qcom/msm_performance.h`, `linux/clk/qcom.h`, `linux/mailbox/qmp.h` and RPMh regulator levels.
- Additional 5.10.246 dependencies include mem-buf, qcom DMA heap, qcom IOMMU helpers, DCVS, OF common, hardware fence and Oculus GPU error logging.

## Donor decision

The 5.10.246 donor is closer in kernel API vintage than rebaseexp 5.4, but its full driver also carries A3xx/A5xx/Gen7/hwsched and optional Oculus features. For Beryllium Adreno 630, compare a deliberately pruned A6xx/core build against the currently staged rebaseexp donor. Do not import all objects or enable KGSL until ION/DMA-BUF, SMMU, GMU, clocks, regulators, interconnect, LLCC, firmware and DT are reconciled.

The existing rebaseexp donor has 12 identified missing headers, several of which are available in Aozora 4.9 source. The 5.10.246 donor is not automatically better solely because its kernel version is newer.

This is a source/include inventory, not a successful KGSL build or GPU runtime validation.
