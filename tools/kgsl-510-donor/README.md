# Linux 5.10.246 KGSL donor audit

Pinned donor: `facebookincubator/oculus-linux-kernel@dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`.

Pinned target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`.

This audit compares the donor's KGSL C/header source graph and include dependencies against the SynThink Linux 5.10.3 target. It is intended to determine whether the newer 5.10.246 KGSL tree is a better source base than the currently staged rebaseexp donor.

The workflow uses sparse checkouts of `drivers/gpu/msm` and `include` only. It reports source manifests, Adreno 6xx files, critical vendor header availability, and recursively missing includes.

This is an inventory only. It does not port or compile KGSL, validate Adreno 630 firmware/GMU/SMMU/LLCC/DT, or enable `CONFIG_QCOM_KGSL`. Keep KGSL disabled until a full build and runtime path are verified.
