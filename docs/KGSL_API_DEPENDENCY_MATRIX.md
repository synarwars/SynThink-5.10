# KGSL API dependency matrix — Arrosos13 / Beryllium

Stage A inventory from [KGSL/SDE reference audit #2](https://github.com/synarwars/SynThink-5.10/actions/runs/49638803629) passed on pinned Linux 5.10.3 versus Akedore-neo Linux 5.4.302. Artifact: 16926622490.

Reference inventory: 105 KGSL files (2,312,306 bytes), 227 SDE files (5,108,844 bytes), seven Beryllium DTS/overlay variants. Target contains DRM MSM but no KGSL `drivers/gpu/msm` or SDE `techpack/display/msm`. Corrected static scan: 11 missing target headers, zero unresolved Kbuild objects.

## Missing headers requiring call-site classification

| Header | Likely subsystem | Status |
|---|---|---|
| `linux/clk/qcom.h` | Qualcomm clocks | PENDING |
| `linux/mailbox/qmp.h` | QMP mailbox | PENDING |
| `linux/msm_kgsl.h` | KGSL kernel interface | PENDING |
| `linux/qtee_shmbridge.h` | Secure shared-memory bridge | PENDING |
| `soc/qcom/boot_stats.h` | Boot statistics | PENDING |
| `soc/qcom/minidump.h` | Minidump/crash dump | PENDING |
| `soc/qcom/msm_performance.h` | Performance services | PENDING |
| `soc/qcom/secure_buffer.h` | Secure buffer allocation | PENDING |
| `soc/qcom/subsystem_restart.h` | Subsystem restart | PENDING |
| `uapi/linux/msm_ion.h` | Android ION ABI | PENDING |
| `uapi/linux/msm_kgsl.h` | Android KGSL ioctl ABI | PENDING |

Path absence is not proof that each API is required. For every row, map exact include sites and identifiers, locate 5.10 equivalents/providers, identify Kconfig/Kbuild dependencies, and classify as required, optional, replaceable, or compatibility-shim candidate. Preserve ioctl numbers and struct layouts. Do not stub secure memory, clocks, mailbox, IOMMU, thermal or subsystem restart functions merely to compile.

## Port order

1. Validate KGSL ioctl and ION/DMA-BUF userspace ABI against Arrosos13.
2. Map clocks, QMP, IOMMU/SMMU, DMA-BUF and secure-memory providers.
3. Map A6xx/GMU firmware, HFI, power, OPP/devfreq and thermal dependencies.
4. Add only proven Kconfig/Kbuild dependencies; compile KGSL separately and built-in for first boot.
5. Decide SDE versus DRM-DPU separately; never bind both GPU drivers to the same hardware node.

Keep Build #26 unchanged as baseline. Preserve ext4 first-stage mounts. Do not flash either firmware package or write system/vendor/firmware. Actual board ID and boot partition geometry remain unknown. KGSL source port NOT STARTED; physical POCO F1 boot NOT TESTED.