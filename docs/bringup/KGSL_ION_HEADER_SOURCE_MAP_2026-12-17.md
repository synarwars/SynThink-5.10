# KGSL / ION source map — 2026-12-17

The rebaseexp KGSL dependency audit identified 12 missing headers in the pinned Linux 5.10.3 target tree. Comparing the same paths against the extracted Aozora Beryllium Linux 4.9.337 donor shows 6 available header sources and 6 still absent.

## Available in Aozora 4.9 donor

- `include/linux/msm_kgsl.h`
- `include/uapi/linux/msm_kgsl.h`
- `include/soc/qcom/boot_stats.h`
- `include/soc/qcom/minidump.h`
- `include/soc/qcom/secure_buffer.h`
- `include/soc/qcom/subsystem_restart.h`

## Still absent in both the pinned 5.10 target and this donor

- `include/dt-bindings/regulator/qcom,rpmh-regulator-levels.h`
- `include/linux/clk/qcom.h`
- `include/linux/mailbox/qmp.h`
- `include/linux/qtee_shmbridge.h`
- `include/soc/qcom/msm_performance.h`
- `include/uapi/linux/msm_ion.h`

## Compatibility constraints

- Aozora's `include/uapi/linux/msm_ion.h` is a broken symlink to `drivers/staging/android/uapi/msm_ion.h`; the target file is absent from the archive. It is not a usable donor header.
- Linux 5.10.3 already has generic ION core code under `drivers/staging/android/ion`, but its DMA-BUF API differs from the older vendor 4.9 client/handle API. Do not overlay the entire 4.9 ION tree.
- The rebaseexp KGSL code uses DMA-BUF and consumes only `ION_FLAG_CACHED` and `ION_FLAG_CP_PIXEL` from `uapi/linux/msm_ion.h`; this is narrower than restoring the legacy ION client API, but ABI definitions must be sourced exactly.
- Header presence alone does not establish implementation or link compatibility. Any `secure_buffer`, `minidump`, `boot_stats` or subsystem-restart declarations need compatible target implementations and runtime validation.

Reference UAPI source for further ABI verification: https://android.googlesource.com/kernel/msm.git/%2B/c584d6401f3ffeb16eabe28959dd2f8b0a184388/drivers/staging/android/uapi/msm_ion.h

**Status:** research/source map only. KGSL remains disabled until dependency, API, SMMU/GMU, clock, regulator, interconnect, LLCC, firmware, reserved-memory and device-tree contracts are reconciled and the complete driver builds.
