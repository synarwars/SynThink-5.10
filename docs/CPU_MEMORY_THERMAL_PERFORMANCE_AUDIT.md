# Stage J — CPU frequency, GPU devfreq, memory, ZRAM and thermal-policy audit

Date: 2026-12-16  
Target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`  
Beryllium 4.9 donor: `Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66`.

## Verdict

**Core compile/config baseline: PASS. Vendor thermal-policy compatibility and runtime performance: PARTIAL / BLOCKED.** Build #205 includes the expected SDM845 CPUFreq hardware driver, CPU OPP tables, upstream Adreno DRM devfreq, PSI/memcg/swap/ZRAM and generic TSENS. The downstream 4.9 vendor thermal stack includes additional QTI BCL/LMH/virtual-sensor and low-limits components absent from the target. CPU governor defaults and ZRAM features also differ. No source or DTS changes were made.

## Build #205 verified configuration

Artifact `16960217286`, run `49711439953`, source commit `b0676710058051cf1836f528e0b72b927e29ef05`:
- CPU: `CONFIG_CPU_FREQ=y`, `CONFIG_ARM_QCOM_CPUFREQ_HW=y`, `CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y`, `CONFIG_CPU_FREQ_GOV_SCHEDUTIL=y`, `CONFIG_CPU_THERMAL=y`.
- CPU idle/timers/scheduling: `CONFIG_ARM_CPUIDLE=y`, PSCI cpuidle, `CONFIG_PREEMPT=y`, `CONFIG_NO_HZ_IDLE=y`, `CONFIG_HIGH_RES_TIMERS=y`, `CONFIG_HZ=250`.
- Memory: `CONFIG_SWAP=y`, `CONFIG_PSI=y`, `CONFIG_MEMCG=y`, `CONFIG_MEMCG_SWAP=y`, `CONFIG_ZRAM=y`, `CONFIG_ZSMALLOC=y`, `CONFIG_CMA=y`, `CONFIG_DMA_CMA=y`, `CONFIG_CMA_SIZE_MBYTES=16`.
- Thermal: `CONFIG_THERMAL=y`, `CONFIG_THERMAL_GOV_STEP_WISE=y`, `CONFIG_THERMAL_GOV_USER_SPACE=y`, `CONFIG_DEVFREQ_THERMAL=y`, `CONFIG_QCOM_TSENS=y`.
- I/O schedulers: `CONFIG_MQ_IOSCHED_DEADLINE=y`, `CONFIG_MQ_IOSCHED_KYBER=y`.
- Build log compiles `qcom-cpufreq-hw.o`, TSENS `tsens.o/tsens-v2.o`, devfreq core/governors and thermal cooling objects.

## CPUFreq and OPP mapping

Target SDM845 DTS (`sdm845.dtsi`, blob `38486cd3b5b4a4c7670d70de4d9e5e981ba8041f`) defines:
- `cpufreq_hw` at `0x17d43000`, two hardware frequency domains.
- CPU0–CPU3 attached to frequency domain 0 and shared `cpu0_opp_table`.
- CPU4–CPU7 attached to frequency domain 1 and shared `cpu4_opp_table`.
- The target `qcom-cpufreq-hw.c` (blob `9ed5341dc515bf44e84b90560e7fd5045f893f86`) matches `qcom,cpufreq-hw`, reads the hardware LUT and supports fast switching.

The donor Beryllium 4.9 defconfig (blob `0dd0e0a1e1ade4226b44c0bca6ec75dae9543713`) defaults CPUFreq to `performance`; target Build #205 defaults to `schedutil`. Do not copy the vendor performance default blindly. The ROM's init scripts may set policy after boot; verify the actual governor, frequency table, voltage corners, thermal caps and suspend/resume behavior on device.

## GPU frequency

The target upstream DRM/MSM stack has a GPU devfreq implementation in `drivers/gpu/drm/msm/msm_gpu.c` (blob `55d16489d0f3fb05e770243adeb5362e952370fa`):
- uses OPP table lookup and `devm_devfreq_add_device()`;
- default governor `simple_ondemand`, 10 ms polling;
- delegates GPU frequency setting to the Adreno backend.

Target `adreno_gpu.c` (blob `458b5b26d3c26c970e9203f477ad5d2b07d4851b`) reads `operating-points-v2`; SDM845 DTS has an A630 GPU OPP table from 257 MHz to 710 MHz. This is a valid upstream DRM devfreq path, but it is **not** the Android KGSL ABI expected by downstream vendor Adreno blobs. KGSL/ION/SMMU/GMU stages remain blockers.

## Memory and ZRAM

Target Build #205 has the modern Android memory primitives:
- PSI, memory cgroups and memcg swap.
- Swap, ZRAM and zsmalloc built in.
- CMA/DMA-CMA with 16 MiB configured.
- BinderFS enabled; kernel Android low-memory-killer remains disabled (matching the donor's `ANDROID_LOW_MEMORY_KILLER` disabled state). Android 13 lmkd should use PSI/memcg, but userspace init and PSI availability must be tested.

Donor Beryllium defconfig also uses 16 MiB CMA, PSI, memcg and ZRAM. It additionally enables `ZRAM_WRITEBACK`, `ZRAM_DEDUP` and vendor entropy features; these are not enabled in target Build #205. Do not enable writeback/dedup simply for feature parity: first validate the selected backing device, writeback policy, memory pressure, wear and latency. ZRAM size/algorithm/writeback policy is configured by Android init, not guaranteed by `CONFIG_ZRAM=y`.

CMA's 16 MiB default must be reconciled with the final ION/secure/camera/media heap plan and bootargs. It matches the donor defconfig but is not proof that every camera/display allocation fits. Stage E secure/ION and camera DMA dependencies remain open.

## Thermal stack differences

Target Build #205 confirms generic TSENS support and compilation. Target thermal DTS has per-CPU thermal zones, including passive trips at 90°C and 95°C and critical trip at 110°C, with CPU cooling maps. Target TSENS provider is the upstream `drivers/thermal/qcom/tsens*` implementation.

The donor 4.9 kernel carries additional downstream Qualcomm thermal components:
- `drivers/thermal/gov_low_limits.c` (blob `d02ea2614895bcf3ba3c9c966de792899d0fef24`): `low_limits_floor` and `low_limits_cap` governors.
- `drivers/thermal/qcom/msm_lmh_dcvs.c` (blob `15c2e6c967abdded4eff8e54ac583ce1e28a1106`): LMH hardware DCVS, SCM calls, CPU floor/cap limits and virtual thermal sensors.
- `drivers/thermal/qcom/bcl_pmic5.c` (blob `146d09d2278501167acd64296f5188c8126d9603`): PMIC BCL current/voltage sensors and threshold IRQs.
- Donor Kconfig additionally defines QTI BCL peripheral, QTI thermal limits DCVS, QTI virtual sensor, AOP/QMI cooling and regulator cooling options.

Target pinned thermal Kconfig exposes only generic TSENS and QCOM SPMI temp alarm. It does not contain the donor's `QTI_THERMAL_LIMITS_DCVS`, `QTI_VIRTUAL_SENSOR`, `QTI_BCL_PMIC5`, `MSM_BCL_PERIPHERAL_CTL` or `THERMAL_GOV_LOW_LIMITS` options/files. Target Build #205 defaults to step-wise thermal governor; donor Beryllium defconfig defaults to user-space thermal governor and enables low-limits. Donor DT has numerous named user-space thermal zones; target base DTS uses CPU-specific zones and generic thermal framework. These are material ROM thermal-engine/HAL differences.

Do not copy donor trip temperatures, governor names or SCM calls blindly. First inventory the exact ROM thermal-engine/HAL sysfs expectations and compare every sensor name, trip, cooling device, BCL threshold and LMH control. Any LMH port must preserve SCM firmware interface and fail-safe limits.

## Stutter/performance conclusion

The current build has a sensible compile-time baseline (schedutil, preemptible kernel, 250 Hz, high-resolution timers, PSI/memcg, ZRAM, CPU/GPU OPP and devfreq governors). This does not prove low stutter. Runtime latency also depends on KGSL vs DRM ABI, ION/secure buffers, GMU, SMMU, interconnect/clock votes, thermal throttling, storage and userspace policy. No scheduler/IRQ/CPU overclock tweaks should be made until the full hardware stack is booted and measured.

## Required closure

- [x] Verify CPUFreq hardware driver, two CPU frequency domains and OPP tables in target DTS.
- [x] Verify Build #205 CPUFreq, schedutil, PSI/memcg/swap/ZRAM/CMA and thermal config.
- [x] Verify upstream Adreno DRM devfreq + GPU OPP table.
- [x] Confirm target/donor CMA both 16 MiB.
- [x] Identify missing downstream QTI thermal BCL/LMH/virtual-sensor/low-limits stack.
- [ ] Reconcile Android thermal-engine/HAL zone names, governors, trips and cooling controls.
- [ ] Decide whether selected ROM needs reviewed QTI BCL/LMH compatibility port.
- [ ] Validate ZRAM size/algorithm/writeback via actual init scripts and memory-pressure tests.
- [ ] Validate CMA and heap requirements with ION, camera, display and secure buffers.
- [ ] Physical CPU/GPU stress, thermal throttling, suspend/resume, PSI/lmkd and frame-time tests.

**Stage J status: BASELINE CONFIG/COMPILE PASS; THERMAL HAL/LMH/BCL AND RUNTIME PERFORMANCE NOT VERIFIED.** No claim of stutter-free operation or thermal safety can be made before device tests.
