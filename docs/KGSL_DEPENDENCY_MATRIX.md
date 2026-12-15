# KGSL dependency matrix — Build #26 versus Beryllium donor

This matrix is based on the Build #26 generated `kernel.config`, the pinned Linux 5.10.3 target, and the dual KGSL/SDE donor audit. It is a porting plan, not proof that the donor compiles.

## Build #26 config already enabled

| Symbol | Build #26 | Why it matters |
|---|---:|---|
| `CONFIG_ARCH_QCOM` | y | Qualcomm platform gate |
| `CONFIG_QCOM_QFPROM` | y | Required by both donor KGSL Kconfigs |
| `CONFIG_QCOM_MDT_LOADER` | y | Required by 5.10.251 donor |
| `CONFIG_INTERVAL_TREE` | y | Required by 5.10.251 donor |
| `CONFIG_TRACE_GPU_MEM` | y | Selected by 5.4.302 Beryllium donor |
| `CONFIG_ARM_SMMU` | y | GPU IOMMU/SMMU dependency |
| `CONFIG_SYNC_FILE` | y | KGSL sync integration |
| `CONFIG_ION` | y | Existing Android memory allocator framework |
| `CONFIG_PM_DEVFREQ` | y | GPU frequency scaling framework |
| `CONFIG_QCOM_RPROC_COMMON` | y | Existing Qualcomm remoteproc common support |
| `CONFIG_DRM_MSM` | y | Current upstream Adreno/DPU path |
| `CONFIG_QCOM_KGSL` | not present | Donor driver is not in the pinned target |

These values were read from the generated Build #26 `kernel.config`, not inferred from the defconfig alone.

## Donor Kconfig differences

| Requirement | Akedore-neo 5.4.302 | arter97 5.10.251 | Target state |
|---|---|---|---|
| `ARCH_QCOM` | depends on | depends on | y |
| `QCOM_QFPROM` | depends on | depends on | y |
| `MSM_SUBSYSTEM_RESTART` | selected | not selected | absent |
| `TRACE_GPU_MEM` | selected | not selected | y |
| `QCOM_MDT_LOADER` | not selected by this Kconfig | selected | y |
| `INTERVAL_TREE` | not selected by this Kconfig | selected | y |

The 5.4 donor uses `subsystem_get(name)` only for A630 ZAP shader loading in the inspected KGSL path. Do not treat `QCOM_RPROC_COMMON` as a drop-in replacement. Prefer the target's existing `qcom_mdt_load` + `qcom_scm_pas_auth_and_reset` + `qcom_scm_pas_shutdown` path, based on the 5.10.251 KGSL helper, and remove the SSR dependency only after the replacement is compiled and verified.

## Missing headers in the 5.4.302 Beryllium donor

The static audit found 11 headers not present in the target's sparse include paths:

| Header | Source users | Initial port classification |
|---|---|---|
| `linux/clk/qcom.h` | Adreno A3xx/A5xx/A6xx | Required clock-control API; map to target clock framework or port compatible helper |
| `linux/mailbox/qmp.h` | A6xx GMU | Required GMU QMP communication; must provide a working mailbox path |
| `linux/msm_kgsl.h` | KGSL core/power control | Required KGSL userspace/kernel interface |
| `uapi/linux/msm_kgsl.h` | KGSL headers/compat | Required Android KGSL ioctl UAPI; preserve vendor ABI |
| `uapi/linux/msm_ion.h` | KGSL core | Donor ION UAPI; target has `CONFIG_ION=y`, but this does not provide the Qualcomm UAPI header |
| `soc/qcom/secure_buffer.h` | KGSL IOMMU/shared memory | Secure/protected memory path; do not stub until secure-buffer use is understood |
| `soc/qcom/subsystem_restart.h` | `adreno.c` uses `subsystem_get()` for ZAP loading | Can be removed only after replacing ZAP loading with the target's MDT/PAS APIs; do not bulk-port SSR solely for this call |
| `linux/qtee_shmbridge.h` | Adreno TZ governor | Can be deferred only if the matching governor is disabled and no runtime path requires it |
| `soc/qcom/boot_stats.h` | Adreno/GMU/KGSL | Boot statistics instrumentation; likely separable from initial GPU operation |
| `soc/qcom/minidump.h` | KGSL snapshot | Diagnostic/minidump integration; can be isolated from initial probe |
| `soc/qcom/msm_performance.h` | Adreno dispatch | Performance hint integration; isolate before deciding to port |

The classifications above are engineering triage, not permission to remove code. Each API call must be checked in the donor source before it is disabled or replaced.

## Missing headers in the same-major 5.10.251 donor

The 5.10.251 reference has 15 missing headers, including:
- `linux/mem-buf.h`, `linux/qcom_dma_heap.h`.
- `linux/qcom-io-pgtable.h`, `linux/qcom-iommu-util.h`.
- `linux/mailbox/qmp.h`, `linux/clk/qcom.h`.
- `linux/soc/qcom/msm_hw_fence.h`, `soc/qcom/dcvs.h`, `soc/qcom/of_common.h`.
- `linux/msm_kgsl.h`, `uapi/linux/msm_kgsl.h`.
- `linux/qtee_shmbridge.h`, `soc/qcom/minidump.h`, `soc/qcom/msm_performance.h`, `soc/qcom/secure_buffer.h`.

It avoids the 5.4 donor's explicit MSM subsystem-restart Kconfig dependency, but introduces newer DMA-heap/mem-buf, hardware-fence and Qualcomm IOMMU APIs absent from the target. The 5.10.251 code is therefore a reference for newer A630 implementation details, not automatically the easier donor.

## Chosen integration sequence

1. Use Akedore-neo 5.4.302 as the Beryllium-specific KGSL/SDE/DTS base.
2. Cross-check only the A630/GMU updates against arter97 5.10.251.
3. First import only the KGSL core, A630 path and required UAPI/clock/QMP/IOMMU dependencies.
4. Resolve SSR explicitly; do not replace it with QCOM_RPROC_COMMON by name alone.
5. Keep optional boot statistics, minidump and performance hint features out of the first patch unless the core source proves they are required.
6. Keep secure-buffer handling correct; no unsafe stubs for protected memory.
7. Build KGSL with `CONFIG_QCOM_KGSL=y`, then inspect firmware requests and device-node creation.
8. Port SDE display and Beryllium DT variants separately. Do not bind DRM Adreno and KGSL to the same GPU node.

## Acceptance gates

- [ ] Header/source dependency matrix reviewed against the exact KGSL file/line users.
- [ ] SSR design selected and implemented.
- [ ] KGSL source imports as an isolated patch series.
- [ ] Build #26 config updated only for required symbols.
- [ ] KGSL + A630 compiles and links.
- [ ] A630 firmware request names match the vendor image.
- [ ] Device-tree binding matches the actual board ID.
- [ ] SDE/display path separately compiles and binds.
- [ ] Physical Android boot and GPU/HWC logs verified.

No KGSL or SDE source has been merged yet. The target remains Linux 5.10.3 and the goal remains booting the Arrosos13 Linux 4.9 ROM with ext4 first.


## Active A6xx Kbuild verification

The detailed CI audit `49640721362` shows the 5.4.302 Beryllium donor has 11 A6xx objects linked into KGSL and an A630 device symbol. The 5.10.251 arter97 tree has A6xx source files and an A630 symbol but no A6xx objects in the active Kbuild; it builds Gen7. Do not select the 5.10.251 tree as the Adreno 630 driver donor.

Build #26 has `CONFIG_ION=y`, `CONFIG_QCOM_QFPROM=y`, `CONFIG_QCOM_MDT_LOADER=y`, `CONFIG_INTERVAL_TREE=y`, `CONFIG_TRACE_GPU_MEM=y`, `CONFIG_ARM_SMMU=y`, `CONFIG_SYNC_FILE=y`, and `CONFIG_PM_DEVFREQ=y`. It lacks `CONFIG_MSM_SUBSYSTEM_RESTART` and `CONFIG_QCOM_KGSL`. The 5.4.302 donor's Kconfig selects `MSM_SUBSYSTEM_RESTART`; that recovery interface must be ported or deliberately adapted. `QCOM_RPROC_COMMON` is enabled but is not automatically ABI-equivalent.


## Corrected donor Kbuild validation — audit #6

[Run 49640721362](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362) completed SUCCESS; artifact `16927802345`. The Git-tree-backed object inventory reports zero unresolved standalone Kbuild objects for both references.

- Akedore-neo 5.4.302: 18 A6xx source files; 11 A6xx-related Kbuild objects including `adreno_a6xx`; A630 GPU device symbol present; 11 missing target headers.
- arter97 5.10.251: 19 A6xx-named source files and an A630-related GPU-list entry, but zero A6xx Kbuild objects; 15 missing target headers. Its source presence alone does not prove that the A6xx code is built or is the active A630 path at this commit.

This corrects the earlier shorthand that described the 5.10.251 repository as an active A630 donor. Use Akedore 5.4.302 as the Beryllium A6xx/KGSL source base; use arter97 5.10.251 only to compare APIs or implementation details after tracing the actual build path. The Stage A classifications above remain triage; provider compatibility and secure-buffer semantics still require source-level verification. No target KGSL code has been imported or compiled.


## ZAP loading and SSR dependency

The donor's `subsystem_get(name)` call loads the A630 ZAP firmware; it is not an arbitrary recovery call. The target 5.10.3 source has the MDT loader and SCM PAS auth/shutdown APIs, and the vendor image contains `a630_zap.mdt` plus its segments. The proposed adaptation is to port the 5.10.251 generic KGSL MDT/PAS loader pattern, add a reserved-memory region to the Beryllium DTS using the measured MDT load span, and then remove `MSM_SUBSYSTEM_RESTART` from KGSL Kconfig if no other SSR call remains. Do not disable the ZAP load or silently return success.


## Platform provider audit — run 49642399799

[KGSL source/UAPI/provider audit](https://github.com/synarwars/SynThink-5.10/actions/runs/49642399799) passed; artifact `16928282591`.

- Target already contains `qcom_mdt_get_size`, `qcom_mdt_load`, `qcom_scm_pas_auth_and_reset` and `qcom_scm_pas_shutdown`. These can replace the donor's `subsystem_get()` ZAP load path after reserved-memory and firmware checks.
- Target lacks the donor's `drivers/mailbox/msm_qmp.c` and `include/linux/mailbox/qmp.h`. The existing `qcom_aoss.c` QMP interface is not the same MSM QMP mailbox controller required by A6xx GMU.
- Target lacks `include/linux/clk/qcom.h` and donor helper implementations `qcom_clk_set_flags`, `qcom_clk_get_voltage`, `qcom_clk_dump` and `qcom_clk_bulk_dump`.
- Target lacks the donor secure-buffer provider/header (`hyp_assign_table`, `msm_secure_vmid_to_string`). The target has `qcom_scm_assign_mem`, but not the donor's `qcom_scm_assign_mem_regions`; secure-buffer support needs a deliberate API adaptation, not a stub.
- `qtee_shmbridge` is used by the Adreno TZ devfreq governor; keep that governor out of the first KGSL compile only if the generic governor path is explicitly selected and tested.


## ROM GPU firmware confirmed

The Arrosos13 vendor image contains `a630_gmu.bin` (32,768 bytes), `a630_sqe.fw` (31,980 bytes), `a630_zap.mdt` (6,684 bytes), `a630_zap.elf` (14,256 bytes), and ZAP segment files `.b00` (148 bytes), `.b01` (6,536 bytes), `.b02` (1,968 bytes). The separate V12.0.3.0 firmware ZIP matches the vendor build fingerprint; it is not the source of these KGSL firmware files. The MDT/ELF load span is being rechecked from full program headers before reserving memory.
