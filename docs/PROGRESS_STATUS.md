# KGSL API dependency matrix — Arrosos13 / Beryllium

Stage A inventory from [KGSL/SDE reference audit #2](https://github.com/synarwars/SynThink-5.10/actions/runs/49638803629) passed on pinned Linux 5.10.3 versus Akedore-neo Linux 5.4.302. Artifact: 16926622490.

Reference inventory: 105 KGSL files (2,312,306 bytes), 227 SDE files (5,108,844 bytes), seven Beryllium DTS/overlay variants. Target contains DRM MSM but no KGSL `drivers/gpu/msm` or SDE `techpack/display/msm`. Corrected static scan: 11 missing target headers, zero unresolved Kbuild objects.

## Missing headers requiring call-site classification

| Header | Call-site evidence in Akedore 5.4.302 | Classification for first minimal KGSL build |
|---|---|---|
| `linux/clk/qcom.h` | `adreno_a6xx.c`: `qcom_clk_dump` and `qcom_clk_set_flags` | REQUIRED clock-provider API; target 5.10.3 `drivers/clk/qcom/common.c` lacks these exported helpers. Port provider implementation with matching clock-regmap support, not header alone. |
| `linux/mailbox/qmp.h` | `adreno_a6xx_gmu.c`: `struct qmp_pkt` passed to `mbox_send_message` | REQUIRED A6xx GMU/AOP mailbox packet definition; small header, verify mailbox channel/DT binding. |
| `linux/msm_kgsl.h` | KGSL exports `kgsl_gpu_frame_count`, `kgsl_gpu_num_freqs`, `kgsl_gpu_stat` | REQUIRED internal kernel API declarations; keep signatures and data layout aligned with donor. |
| `linux/qtee_shmbridge.h` | Only `governor_msm_adreno_tz.c` calls `qtee_shmbridge_*` | OPTIONAL governor dependency; omit TZ governor from first minimal build and use the configured fallback governor until the QTEE bridge is integrated. |
| `soc/qcom/boot_stats.h` | `place_marker` in KGSL and A6xx GMU init/ready paths | OPTIONAL boot telemetry; header supplies inline no-op path when `CONFIG_QGKI_MSM_BOOT_TIME_MARKER` is disabled. Preserve correct header or remove only after confirming no other calls. |
| `soc/qcom/minidump.h` | KGSL snapshot add/remove minidump region calls | OPTIONAL crash diagnostics; header provides inline fallback when `CONFIG_QCOM_MINIDUMP` is disabled. |
| `soc/qcom/msm_performance.h` | `msm_perf_events_update` at GPU submit/queue/retire points | OPTIONAL performance telemetry; header supplies inline fallback when `CONFIG_MSM_PERFORMANCE` / QGKI support is disabled. |
| `soc/qcom/secure_buffer.h` | `kgsl_sharedmem.c` calls `hyp_assign_table` under `CONFIG_QCOM_SECURE_BUFFER` | REQUIRED for protected/secure GPU buffers; if disabled, secure allocations must fail explicitly. Do not replace with a fake success stub. |
| `soc/qcom/subsystem_restart.h` | `adreno.c` calls `subsystem_get(name)` to load the A630 ZAP shader | REAL dependency in the donor loader. Preferred adaptation: replace only this ZAP load path with the 5.10.251 `qcom_mdt_get_size` / `qcom_mdt_load` / `qcom_scm_pas_auth_and_reset` flow, then use target `qcom_scm_pas_shutdown` on unload. This avoids importing the full SSR/PIL stack if the MDT/PAS flow is verified. |
| `uapi/linux/msm_ion.h` | KGSL DMA-BUF import checks `ION_FLAG_CACHED` and `ION_FLAG_CP_PIXEL` | REQUIRED legacy vendor DMA-BUF flag ABI; preserve exact bit values and include dependencies. |
| `uapi/linux/msm_kgsl.h` | Included by KGSL core/UAPI wrappers; defines KGSL ioctl numbers and structures | REQUIRED userspace ABI; preserve ioctl numbers, struct sizes, alignment and compat behavior exactly. |

Path absence is not proof that each API is required. For every row, map exact include sites and identifiers, locate 5.10 equivalents/providers, identify Kconfig/Kbuild dependencies, and classify as required, optional, replaceable, or compatibility-shim candidate. Preserve ioctl numbers and struct layouts. Do not stub secure memory, clocks, mailbox, IOMMU, thermal or subsystem restart functions merely to compile.

## Port order

1. Validate KGSL ioctl and ION/DMA-BUF userspace ABI against Arrosos13.
2. Map clocks, QMP, IOMMU/SMMU, DMA-BUF and secure-memory providers.
3. Map A6xx/GMU firmware, HFI, power, OPP/devfreq and thermal dependencies.
4. Add only proven Kconfig/Kbuild dependencies; compile KGSL separately and built-in for first boot.
5. Decide SDE versus DRM-DPU separately; never bind both GPU drivers to the same hardware node.

Keep Build #26 unchanged as baseline. Preserve ext4 first-stage mounts. Do not flash either firmware package or write system/vendor/firmware. Actual board ID and boot partition geometry remain unknown. KGSL source port NOT STARTED; physical POCO F1 boot NOT TESTED.

## Additional verified call-site notes

- The ION UAPI header itself includes `uapi/linux/msm_ion_ids.h`; this is a transitive dependency and must be added to the audit even though it is not directly included by a KGSL .c file. The Arrosos vendor compatibility path depends on the legacy ION heap/flag definitions; replacing them with DMA-BUF heaps is not a drop-in assumption.
- The 5.4.302 and 5.10.251 donor both carry the Qualcomm clock helper API. In the 5.4 donor, `drivers/clk/qcom/common.c` exports `qcom_clk_set_flags`; the pinned 5.10.3 target's `common.c` has no matching helper. The clock provider side must be ported and compiled with the KGSL code.
- `linux/mailbox/qmp.h` is a packet structure used with the standard mailbox API; the A6xx GMU sends an AOP clock-domain state message through the device's mailbox channel.
- `boot_stats.h`, `minidump.h`, and `msm_performance.h` each provide config-disabled inline fallbacks in the donor. Their features can stay disabled for the first minimal build while preserving the declared interface. Do not treat this as permission to stub required clock, mailbox, IOMMU or secure-memory functions.
- The 5.4 donor's `adreno.c` calls `subsystem_get(name)` to load `a630_zap.mdt`; this is a real use of the subsystem-restart/PIL path. The 5.10.251 generic KGSL code provides an alternative ZAP loader using `qcom_mdt_load` and `qcom_scm_pas_auth_and_reset`. The pinned 5.10.3 target already has the MDT loader and SCM auth/shutdown APIs, so port that loader pattern and reserve its required memory region rather than importing all of MSM SSR. This adaptation is not yet implemented.
- The donor's `kgsl_iommu.c` includes `secure_buffer.h` but does not call a symbol from it in the inspected file; the active secure page assignment calls are in `kgsl_sharedmem.c` under `CONFIG_QCOM_SECURE_BUFFER`.

## Stage A classification result

- Required for core A630 power/GMU path: Qualcomm clock helpers, QMP packet structure, KGSL internal API, KGSL UAPI.
- Required for legacy ROM memory/secure-content compatibility: ION flags/IDs and secure-buffer provider when secure allocation is enabled.
- Optional first-build integrations with official config-disabled fallback: boot markers, minidump, MSM performance events.
- Can be excluded from first minimal build: QTEE TZ governor (Kconfig/Makefile optional). The subsystem-restart dependency is removable only after the `subsystem_get()` ZAP path is replaced with the verified MDT/PAS loader; do not simply drop the include or Kconfig dependency before that adaptation.
- Remaining work before Stage B: inspect the target clock-regmap provider API, identify the exact QMP mailbox controller implementation/binding, audit ION import semantics and secure-buffer provider dependencies, then implement a narrow patch series. No KGSL source is imported yet.


## KGSL Reference Audit #26 — A630 Kbuild suitability correction — 2026-12-15

[Audit #26](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362) passed on commit 4f98305d3a2502677276912a7a98d63adfac9e00; artifact 16927802345.

- Akedore-neo 5.4.302: 105 KGSL files, 227 SDE files, seven Beryllium DTS variants, 18 A6xx source files, A630 GPU device symbol present, and A6xx objects are included in its Kbuild composite. It has 11 target-missing headers and zero unresolved standalone Kbuild objects.
- arter97 5.10.251: 133 KGSL files and A630 core/device definitions, but the audited Makefile includes no A6xx objects; it builds the Gen7 object set instead. It has 15 target-missing headers. Therefore its A630 table/source presence is not proof that its A6xx implementation is compiled or directly reusable for Beryllium.
- Correct donor decision: Akedore-neo 5.4.302 is the actual Beryllium A630 KGSL implementation base and includes SDE/DTS. arter97 5.10.251 is limited to same-major API/header patterns and selected code comparison; do not call it a ready A630 build donor.
- Both reports are static inventories only. Neither donor has been merged or compiled against the target 5.10.3 tree.


## ZAP loader adaptation opportunity

The Arrosos13 vendor image contains `a630_zap.mdt` and its `.b00`, `.b01`, `.b02` segments. The pinned 5.10.3 target exposes `qcom_mdt_get_size`, `qcom_mdt_load`, `qcom_scm_pas_auth_and_reset` and `qcom_scm_pas_shutdown`. The 5.10.251 KGSL reference's generic `kgsl_zap_shader_load` demonstrates the MDT/PAS path and can replace the 5.4 donor's `subsystem_get` call. A reserved-memory region must be added to the Beryllium DTB; its size must be derived from the audited MDT program headers, not guessed. This avoids a blind import of `MSM_SUBSYSTEM_RESTART` / `subsys-pil-tz` solely for ZAP loading.


## Platform provider audit result — 2026-12-15

The pinned provider audit [run 49642399799](https://github.com/synarwars/SynThink-5.10/actions/runs/49642399799), artifact `16928282591`, confirms the target 5.10.3 tree already has the MDT loader and SCM PAS APIs (`qcom_mdt_get_size`, `qcom_mdt_load`, `qcom_scm_pas_auth_and_reset`, `qcom_scm_pas_shutdown`). This supports replacing the donor's `subsystem_get()` ZAP loader without importing the full SSR/PIL framework, subject to reserved-memory validation.

The target does **not** have the A6xx GMU's MSM QMP mailbox controller (`drivers/mailbox/msm_qmp.c`, `include/linux/mailbox/qmp.h`) or Qualcomm clock helper API (`include/linux/clk/qcom.h`, `qcom_clk_set_flags`, `qcom_clk_get_voltage`, `qcom_clk_dump`, `qcom_clk_bulk_dump`). It also lacks the donor secure-buffer provider (`hyp_assign_table`, `msm_secure_vmid_to_string`). Existing `qcom_aoss.c` is a separate AOSS QMP path and is not a substitute for the MSM QMP mailbox controller.


## Compiled Arrosos13 Linux 4.9 KGSL UAPI layout audit — 2026-12-15

The corrected compiled-layout audit [run 49643989278](https://github.com/synarwars/SynThink-5.10/actions/runs/49643989278), artifact `16927633569`, successfully compiled all three UAPI probes (ROM Linux 4.9.337, Beryllium donor 5.4.302, same-major reference 5.10.251).

- ROM 4.9 → donor 5.4: all 55 common KGSL ioctl numeric values are unchanged; all 50 common ioctl-referenced structure sizes match.
- ROM 4.9 → 5.10.251: same 55/55 ioctl values and 50/50 common structure sizes match.
- Donor 5.4 → 5.10.251: 62/62 common ioctl values and 56/56 common structure sizes match.
- This is a compiled 64-bit size/value check only, not a 32-bit compat or semantic-field-layout proof. The 4.9 legacy ION UAPI differs materially and must be preserved/audited separately.
- The target 5.10.3 still lacks the vendor-facing KGSL and MSM ION UAPI headers. No driver or UAPI code has been imported yet.

Detailed report: `docs/KGSL_ROM_4.9_UAPI_COMPATIBILITY.md`. CI gate added to require all three probes to compile and the ROM common ioctl/structure checks to remain unchanged before KGSL backport proceeds.


## MSM QMP mailbox provider audit — 2026-12-15

The A6xx GMU needs the donor's `qcom,qmp-mbox` mailbox controller, not merely the target's existing AOSS QMP support. Akedore 5.4 provides `drivers/mailbox/msm_qmp.c`, `include/linux/mailbox/qmp.h`, `CONFIG_MSM_QMP`, and `msm_qmp.o` wiring. Target 5.10.3 has `CONFIG_MAILBOX=y` and `CONFIG_QCOM_AOSS_QMP=y`, but lacks the MSM QMP controller and packet header. The donor SDM845 DTS QMP AOP node uses shared memory at 0x0c300000, IRQ register 0x1799000c, GIC SPI 389, IRQ mask 1 and descriptor offset 0; target DTS lacks this node. Its APSS shared mailbox node is not proof of AOP QMP support.

The donor QMP controller's IPC logging calls are diagnostic-only. The minimal port can replace them with standard kernel logging instead of importing IPC logging, while preserving QMP protocol behavior. Exact DTS register/IRQ mapping still requires board-level confirmation. See `docs/KGSL_QMP_MAILBOX_AUDIT.md`. No source or DT changes have been applied yet.


## 32-bit KGSL compat dispatch gap found — 2026-12-15

The ROM 4.9.337 and Akedore 5.4.302 Beryllium trees both enable `CONFIG_COMPAT=y`, and the pinned 5.10.3 target defconfig also enables it. Their KGSL compat dispatch tables are not functionally interchangeable without review.

The ROM 4.9 KGSL compat table maps handlers for seven sparse/GPU-object ioctl IDs that the 5.4 donor table lists with `NULL` handlers:
- `IOCTL_KGSL_GPUOBJ_SET_INFO`
- `IOCTL_KGSL_SPARSE_PHYS_ALLOC`
- `IOCTL_KGSL_SPARSE_PHYS_FREE`
- `IOCTL_KGSL_SPARSE_VIRT_ALLOC`
- `IOCTL_KGSL_SPARSE_VIRT_FREE`
- `IOCTL_KGSL_SPARSE_BIND`
- `IOCTL_KGSL_GPU_SPARSE_COMMAND`

This is a known 32-bit compatibility gap, even though the compiled 64-bit ioctl numbers and common structure sizes match. Do not silently map these to native 64-bit handlers. Inspect the compat structure definitions, pointer/size conversion and native ioctl implementations; either port correct compat wrappers or prove the ROM's 32-bit userspace never uses the affected calls. An automated dispatch-table audit has been added to the KGSL workflow. KGSL import remains blocked until this gap is explicitly resolved.


## Refined 32-bit/native KGSL ioctl gap — 2026-12-15

The automated compat dispatch report [run 49644712865](https://github.com/synarwars/SynThink-5.10/actions/runs/49644712865), artifact `16928778759`, confirms `CONFIG_COMPAT=y` in the target. The ROM 4.9 table has 36 entries; the 5.4 donor has 43. All 36 ROM command IDs are present in the donor table, but seven entries are NULL in the donor compat table.

The seven are not one uniform issue:
- `IOCTL_KGSL_GPUOBJ_SET_INFO`: donor has a native 64-bit handler, but its compat table is NULL; the 4.9 ROM maps a compat call. A correct 32-bit structure/pointer translation is still needed.
- Six sparse commands (`SPARSE_PHYS_ALLOC/FREE`, `SPARSE_VIRT_ALLOC/FREE`, `SPARSE_BIND`, `GPU_SPARSE_COMMAND`) are NULL in both donor native and compat tables. The 4.9 ROM has native and compat handlers. This is missing functionality, not just a compat wrapper omission.

All four Adreno-specific compat handlers match between ROM and donor. The KGSL workflow now asserts the exact known seven-entry delta so it cannot be silently overlooked. Do not claim full 32-bit or sparse ioctl compatibility until the missing behavior is ported or vendor usage is proven absent. See `docs/KGSL_ROM_4.9_UAPI_COMPATIBILITY.md` and generated `KGSL_COMPAT_DISPATCH.md`.


### ZAP PAS API detail

The pinned target 5.10.3 exports `qcom_scm_pas_auth_and_reset()` and `qcom_scm_pas_shutdown()`, plus `qcom_mdt_get_size()` and `qcom_mdt_load()`. It does not expose the 5.10.251 reference's convenience helper `qcom_scm_pas_shutdown_retry()`. The backport should call the target shutdown API with explicit, bounded retry/error handling if the GPU PAS requires retry; do not import a second SCM implementation or pretend the helper already exists.


## Stage B provider audit — 2026-12-16

The pinned Linux 5.10.3 target was checked directly against the Akedore-neo Beryllium donor. Target SDM845 clock, AOSS QMP, MDT/PAS, SMMU, generic ION and DMA-BUF/fence infrastructure exists, but several KGSL-facing vendor interfaces are absent:

- `qcom_clk_set_flags` / `qcom_clk_dump` and `include/linux/clk/qcom.h` are absent from target; donor exports them.
- Donor `struct qmp_pkt` header is absent. Target AOSS QMP uses a distinct shared-memory/mailbox implementation; compatibility is not assumed.
- Donor secure-buffer `hyp_assign_table` API and `soc/qcom/secure_buffer.h` are absent. Target `qcom_scm_assign_mem` is not a drop-in substitute.
- Target MDT loader and SCM PAS auth/shutdown APIs exist and may support a verified ZAP loader adaptation.
- Target generic ION and DMA-BUF exist, but legacy `msm_ion.h`, CP_PIXEL and vendor heap semantics remain absent.
- Target arm-smmu-qcom provider exists; KGSL context-bank/domain semantics still need a detailed call-site comparison.

Detailed evidence and next gates: `docs/KGSL_STAGE_B_PROVIDER_AUDIT.md`. **Stage B remains PARTIAL; no provider or KGSL code has been imported.**


## Stage C provider ownership closure — 2026-12-16

The QMP dependency is now classified as a shared-resource/provider-ownership blocker, not a missing-header-only task. Target `qcom_aoss.c` owns the AOP message RAM and SPI 389 and also supplies QDSS clock, power-domain and cooling services. Donor `msm_qmp.c` uses the same resources with a separate packet/channel protocol and requests the IRQ with `IRQF_SHARED`; target AOSS does not. Do not add the donor controller as a second driver or alter IRQ flags in isolation. A single-owner migration/multiplexer design must preserve all current AOSS clients before the GMU packet API can be integrated. See `docs/KGSL_STAGE_C_QMP_TRANSPORT_AUDIT.md`.


## Stage E — ION ABI / heap IDs / legacy compat (2026-12-16)

The pinned target and Beryllium 5.4 donor share the same generic `include/uapi/linux/ion.h` blob (`371e44662755322ca39e74c47e8882c6099d241f`). This only establishes generic UAPI identity. The target lacks the donor's Qualcomm extensions: `include/uapi/linux/msm_ion.h`, `include/uapi/linux/msm_ion_ids.h`, the Beryllium legacy heap-ID map, CP_PIXEL and other content-protection flags, MSM prefetch/drain ioctls, and the `CONFIG_ION_LEGACY` old handle-based ABI/compat translation. Donor blobs and exact findings are recorded in `docs/KGSL_STAGE_E_ION_UAPI_AUDIT.md`.

**Classification:** generic ION = present; Qualcomm MSM ION ABI = missing; pre-4.12 legacy ioctl/32-bit compat = missing; MSM heap provider = missing; secure CP_PIXEL allocation = blocked by Stage D SCM/HYP ownership. Do not add headers alone or enable a partial heap driver. Verify Beryllium heap IDs against the exact ROM DT/userspace before porting. Stage E source audit complete; implementation and runtime tests pending.


## Stage F — SMMU/IOMMU ownership audit (2026-12-16)

The pinned target includes ARM SMMU v1/v2, Qualcomm SDM845 SMMU500 integration, and an Adreno-specific private callback interface. The Beryllium 5.4 KGSL IOMMU implementation uses generic IOMMU allocation/attach/map/unmap/fault APIs but additionally depends on Qualcomm extended domain attributes such as `DOMAIN_ATTR_CONTEXT_BANK`, `DOMAIN_ATTR_TTBR0`, `DOMAIN_ATTR_SPLIT_TABLES` and `DOMAIN_ATTR_PT_BASE_ADDR`. These extended attributes exist in the donor `include/linux/iommu.h` but are absent from the pinned target header. Target Adreno SMMU reserves GPU SID 0/context bank 0 and manages split TTBR0/TTBR1 through `adreno_smmu_priv`; donor KGSL expects a different provider contract and directly manages GPU context/page-table state.

**Decision:** preserve the target SMMU provider as sole hardware owner. Do not import donor KGSL IOMMU code unchanged, add duplicate context-bank ownership, or create compatibility attributes that only compile. Exact ROM-selected DTB stream IDs/context-bank layout and a reviewed KGSL-to-target-provider adapter remain blockers. Full details: `docs/KGSL_STAGE_F_SMMU_IOMMU_AUDIT.md`. No kernel source, Kconfig/Kbuild or DTS was modified; no SMMU runtime test was performed.


## KGSL Stage F — SMMU/IOMMU contract audit (2026-12-16)

- [x] Rechecked latest full-source audit #520 (`49715527219`): SUCCESS; all job steps completed, including Linux 5.10 source completeness, BakaSU Manual Hook, GPU/Android ABI audit, AnyKernel3 and source manifest validation.
- [x] Inspected pinned target ARM SMMU v1/v2 provider, Qualcomm SDM845 SMMU500 integration, and Adreno SMMU private callback API.
- [x] Inspected Beryllium 5.4 donor KGSL IOMMU implementation and Qualcomm extended `DOMAIN_ATTR_*` requirements.
- [x] Identified API mismatch: donor KGSL needs `DOMAIN_ATTR_CONTEXT_BANK`, `TTBR0`, `SPLIT_TABLES`, `PT_BASE_ADDR` and related Qualcomm attributes absent from target `include/linux/iommu.h`.
- [x] Recorded single-owner decision: keep target SMMU provider as hardware owner; do not import donor direct context-bank register management or introduce duplicate SMMU ownership.
- [ ] Reconcile exact ROM-selected DTB GPU/SMMU stream IDs, SID 0, context-bank count/reservations and IOVA apertures.
- [ ] Map every required donor domain attribute to target provider semantics and design the KGSL adapter.
- [ ] Implement and compile reviewed KGSL MMU/SMMU integration; validate map/unmap rollback, TLB sync, fault handling, suspend/resume and teardown.
- [ ] Physical POCO F1 boot and GPU runtime tests remain outstanding.

Detailed report: `docs/KGSL_STAGE_F_SMMU_IOMMU_AUDIT.md`.

**Stage F status: source audit PARTIAL/PASS for inventory; implementation BLOCKED pending DT and API mapping.** No kernel source, Kconfig/Kbuild or DTS changes were made. Build #205 remains the latest verified kernel compile; Audit #520 is source-audit-only. `Image.gz` remains deferred.


## Stage F — SMMU/IOMMU source mapping (2026-12-16)

- [x] Inspected target ARM SMMU v1/v2 core and Qualcomm SDM845 provider.
- [x] Confirmed target Beryllium DTS inherits the SDM845 Adreno SMMU node at `0x05040000`, GPU SID 0, GMU stream, and separate Apps SMMU.
- [x] Compared donor 5.4 KGSL SMMU DTS: it describes the same physical GPU SMMU with a different `kgsl_smmu` parent/child context-bank topology.
- [x] Identified target Adreno private callback API (`get_ttbr1_cfg`, `set_ttbr0_cfg`) and target DRM/MSM usage as a reference.
- [x] Mapped donor KGSL's Qualcomm-specific domain attributes and named user/secure/LPAC/GMU contexts as an integration gap.
- [x] Extended `docs/KGSL_STAGE_F_SMMU_IOMMU_AUDIT.md` and updated `docs/KGSL_API_DEPENDENCY_MATRIX.md`.
- [ ] Reconcile exact ROM-selected DTB stream IDs/context topology.
- [ ] Map each donor domain attribute to a target provider callback or a reviewed replacement.
- [ ] Implement and compile KGSL SMMU adapter; test page faults, TLB, context switching, DMA-BUF lifecycle and suspend/resume.

Stage F is currently **source mapping only / PARTIAL**. No SMMU or KGSL code/DTS was changed. Do not import the donor SMMU node, duplicate physical ownership, or directly program context-bank registers from KGSL.

## Documentation commit ledger

- Stage E ION audit report: `f7bd1c35bde790fe3490ff93cf0960353c93d415`.
- Stage E API matrix: `cf2730cdb5ca21b04a98d8d70a5b9e138605dd5d`.
- Stage F SMMU report update: `29e660a9122fd602bf0166c0a26cc11079899ffc`.
- Stage F API matrix: `00753da98e1c0784a0aa045a81baa8b9714861e8`.
- Progress ledger update: this commit.

## Current validation note

- Latest completed full-source audit before Stage E/F documentation: run `49715527219`, SUCCESS on `5793246b2b0883f95bdcd78bb137182091b7ef79`.
- A new full-source audit was triggered by Stage E progress commit `e1c5ec54d8da871c153e0c5f8fb4bab8a4b2e126`: run `49716295250` (#523), status IN_PROGRESS at last poll. This audit must be polled before calling the latest docs checkpoint CI-verified.
- Build #205 remains the last confirmed kernel build. No kernel build was triggered by these documentation-only changes.


## Stage G — GPUCC / regulator / GMU power audit — 2026-12-16

- Report: `docs/KGSL_STAGE_G_GPU_GMU_POWER_AUDIT.md`.
- Target SDM845 GPUCC is substantially smaller than the Beryllium donor GPUCC: target lacks donor-equivalent VDD voltage-corner tables, full PLL/GFX3D clock path, additional clocks and reset map. Clock-retention helper/provider gap also remains.
- Donor A6xx GMU requires QMP AOP packet channel, PDC/RSCC, HFI, IOMMU contexts, firmware/ZAP loader, CX/GX power and regulator sequencing. Target MDT loader and SCM PAS APIs exist, but exact ZAP PAS ID, segment layout, reserved memory and ownership are not yet proven.
- Stage G source audit PARTIAL; no source/Kconfig/Kbuild/DTS changes and no new kernel build. Do not import donor GPUCC/GMU wholesale or claim KGSL ready.
- Next framework Stage H: SDE/DSI/display ownership and HWC/DRM ABI; KGSL remains blocked by Stages C-F and G.


## Stage H — display / DPU / DSI / HWC audit — 2026-12-16

- Report: `docs/KGSL_STAGE_H_DISPLAY_DPU_DSI_HWC_AUDIT.md`.
- Target uses DRM/MSM DPU KMS and DRM DSI; donor uses vendor SDE KMS and techpack DSI. Do not enable both stacks as competing owners of the same display hardware.
- Target Beryllium DTS includes a Novatek `nt36525` compatible with a TODO to change to `nt36672a`, and a Tianma `nt36672a` endpoint. Actual physical panel revision remains unverified.
- Arrosos13 vendor HWC/gralloc libraries exist, but their expected DRM/SDE private ioctl, ION/DMA-BUF, fences, UBWC and secure-display contracts have not been audited against target. HWC compatibility NOT PROVEN.
- Stage H inventory PARTIAL; no source/DTS/Kconfig/Kbuild changes and no new kernel build. Next Stage I board peripheral matrix.


## Stage G — A630 GMU firmware, ZAP/PAS and clock/power mapping (2026-12-16)

- [x] Confirmed donor A630 firmware names: `a630_sqe.fw`, `a630_gmu.bin`, ZAP base `a630_zap`.
- [x] Confirmed target DRM/MSM declares matching SQE and GMU firmware names and has a reusable ZAP MDT/PAS loader.
- [x] Confirmed target Beryllium DTS ZAP path `qcom/sdm845/a630_zap.mbn`, PAS ID 13, and GPU reserved memory `0x8c415000/0x2000`; donor's Beryllium reservation matches the same physical range/size.
- [x] Confirmed target `qcom_mdt_load`, SCM PAS init/mem-setup/auth/shutdown APIs, and GPUCC provider are present.
- [x] Confirmed donor GMU binary is block-formatted (not MDT); target and donor GMU SMMU contexts and clock names differ.
- [x] Confirmed donor `qcom_clk_set_flags` retention support is absent from target clock common/regmap provider.
- [x] Added `docs/KGSL_STAGE_G_GMU_FIRMWARE_POWER_AUDIT.md` and updated the KGSL API dependency matrix.
- [ ] Adapt ZAP loader into KGSL with PAS lifecycle/cleanup and exact firmware hash validation.
- [ ] Port GMU firmware parser, memory layout, SQE, HFI, PDC/RSC and power sequencing.
- [ ] Close QMP/AOP (Stage C), secure buffer/ION (Stages D/E), GMU SMMU (Stage F), and clock retention API.
- [ ] Test physical A630 boot, rendering, sustained thermal load, suspend/resume and fault recovery.

Stage G is **source mapping / PARTIAL**, not a working GPU driver. No kernel source or DTS was modified.

## Documentation commit ledger — Stage G

- Stage G GMU firmware/power report: `e2e16c4c4e91c2baae74a820a7012545532da729`.
- Stage G KGSL API matrix: `a3c67850ecfd6ceb72f22bc6de25429b4626c3e1`.
- Progress ledger update: this commit.

## CI run cancellation clarification

- Full-source audit run `49715527219` (#520) on `5793246b2b0883f95bdcd78bb137182091b7ef79`: SUCCESS.
- Run `49716295250` (#523) for an intermediate documentation commit was CANCELLED by later branch updates before source validation; this is not a test failure.
- Run `49716648227` (#529) for the subsequent intermediate commit was also CANCELLED. The next audit should be allowed to finish after the documentation batch is complete.
- Build #205 remains the last confirmed kernel build; these documentation-only commits did not modify kernel source and did not trigger a new kernel compile.


## Stage H — SDM845 DPU / DSI / panel compatibility (2026-12-16)

- [x] Audited target upstream DPU, DSI host, 10nm PHY and Tianma NT36672A panel driver.
- [x] Confirmed Beryllium DTS panel compatible, supplies, reset GPIO, pinctrl and DSI endpoint.
- [x] Compared target Tianma 1080x2246@60 timing with donor Beryllium Tianma DTS; values match.
- [x] Downloaded and inspected Build #205 artifact `16960217286`: `CONFIG_DRM_MSM_DSI=y`, `CONFIG_DRM_MSM_DSI_10NM_PHY=y`, `CONFIG_DRM_PANEL_TIANMA_FHD_NT36672A=y`; DPU, DSI host, 10nm PHY and Tianma panel objects are present in build log.
- [x] Confirmed target build has `CONFIG_DRM_FBDEV_EMULATION` unset.
- [x] Compared donor downstream SDE/DSI custom-client, backlight and display-parameter paths with target upstream DPU/DSI.
- [x] Added `docs/KGSL_STAGE_H_DISPLAY_DSI_DPU_AUDIT.md` and updated the KGSL API dependency matrix.
- [ ] Confirm actual device panel vendor and test panel probe/reset/ESD.
- [ ] Verify backlight/WLED linkage; target Tianma panel node lacks a backlight phandle in pinned DTS.
- [ ] Verify actual Arrosos13/Android 13 HWC/display HAL expects DRM or fbdev and identify required ioctls/sysfs.
- [ ] Decide upstream DPU vs any required downstream compatibility layer without double-owning display hardware.
- [ ] Physical display, brightness, suspend/resume and long-run validation.

Stage H is **basic display compile PASS only**. The target source is configured for DPU + DSI + 10nm PHY + Tianma panel, but no physical panel probe or Android 4.9 vendor-HAL compatibility has been demonstrated. EBBG FT8719 display-panel variant remains unsupported in the target panel driver tree; this is separate from FocalTech FT8719 touch.

## Documentation commit ledger — Stage H

- Stage H display audit report: `01a5bf1082a6497d4fc71c0e7d227cc2c468a2b6`.
- Stage H KGSL API matrix: `09af3d60e183030d65e89d4c3b01fce0ea14c8ff`.
- Progress ledger update: this commit.

## Build #205 display evidence

The Build #205 diagnostics archive was retrieved and unpacked for source/config verification:
- Artifact ID: `16960217286`.
- Build run: `49711439953` (Build #205).
- Source commit: `b0676710058051cf1836f528e0b72b927e29ef05`.
- Archived config confirms DPU/DSI/10nm PHY/Tianma panel are enabled and compiled.
- `CONFIG_DRM_FBDEV_EMULATION` is not set.
- This remains a compile result; no physical display or HWC test was performed.


## Stage I — Beryllium hardware and Android feature inventory — 2026-12-16

- Report: `docs/STAGE_I_BERYLLIUM_HARDWARE_FEATURE_AUDIT.md`.
- Touchscreen: pinned Beryllium DTS currently declares NVT `novatek,nt36525` with TODO for NT36672A; no EBBG FT8719 variant in this monolithic DTS. Pinned EDT source lacks FT5452/FT8719 OF matches; upstream patch exists. NVT `nt36xxx` recognizes NT36672A in chip map but OF match is NT36525 and suspend enters sleep, not wake gesture. DT2W/DT2S NOT proven.
- USB: DWC3 is explicitly `dr_mode = peripheral`; gadget mode may support ADB/MTP with Android setup, but OTG host/role-switch not proven. Charger/gauge driver path still not located.
- Camera: generic CAMSS presence does not prove SDM845 Android vendor camera HAL support. Vendor camera firmware/ION-DMA-BUF/SMMU ABI remains open.
- CPU/thermal: cpufreq-hw, CPU OPP tables, TSENS, CPU cooling maps and multi-zone thermal DT are present; calibration, power corners and runtime safety not tested.
- Memory: reserved-memory regions identified; zRAM/LMK/PSI/CMA/reclaim and memory pressure tests remain open.
- Audio/Q6, TAS2559, WCN3990 Wi-Fi/BT, UFS and SD nodes inventoried; firmware/userspace tests remain open.
- Stage I inventory PARTIAL. No kernel source, DTS, Kconfig/Kbuild change and no new kernel build. See detailed report.
- Next Stage J: root/security, module behavior, SELinux, suspend/resume and runtime stability. Stage I gates remain open.


## Stage J — root/security/suspend/runtime audit — 2026-12-16

- Report: `docs/STAGE_J_ROOT_SECURITY_RUNTIME_AUDIT.md`.
- Build #205 compiled `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y` and BakaSU built-in objects. This is compile-only evidence; manager handshake, root grant, modules, SELinux transitions and runtime behavior remain untested.
- Magisk is a separate boot/ramdisk integration and has not been tested. Final boot packaging remains deferred with `Image.gz`.
- SELinux enforcing, module mount namespaces, post-fs-data/services, hook ABI, AVB/ramdisk layout and suspend/resume are open.
- Stage J initial audit PARTIAL; no source/config/ramdisk/SELinux change and no new kernel build.
- Next Stage K: reproducibility, ROM 4.9 ABI/DTB/boot image closure and final packaging. Physical boot remains mandatory proof.


## Stage I — Touchscreen FTS/NVT and DT2W/DT2S (2026-12-16)

- [x] Verified Build #205 config compiles `nt36xxx.o` and `edt-ft5x06.o`.
- [x] Inspected generated Build #205 Beryllium DTB: active touch node is `novatek,nt36525`; no FTS node.
- [x] Verified generic NVT target OF match and its suspend path; wake-gesture command constant is unused.
- [x] Verified FTS patch only adds EDT match-data IDs for `focaltech,ft5452` and `focaltech,ft8719`; it does not port the vendor FT8719 driver or gestures.
- [x] Compared ROM FDT compatible names and vendor Beryllium NVT/FTS power rails with target generic drivers.
- [x] Added `docs/TOUCHSCREEN_STAGE_I_FTS_NVT_AUDIT.md`; updated touchscreen panel, gesture and backport reports.
- [ ] Confirm physical panel/touch IC and exact ROM-selected FDT.
- [ ] Reconcile NVT/FTS supply rails, reset, IRQ and compatible strings.
- [ ] Implement and test NVT/FTS DT2W; implement DT2S through Android input/display policy.
- [ ] Physical probe, multitouch, gesture wake, suspend/resume and battery-drain testing.

Stage I is **generic driver compile PASS only**. Full FTS/NVT vendor support and DT2W/DT2S remain NOT IMPLEMENTED.

## Stage J — CPU, memory, GPU devfreq and thermal policy (2026-12-16)

- [x] Build #205 confirms `ARM_QCOM_CPUFREQ_HW`, schedutil, CPU thermal, devfreq thermal, TSENS, PSI, memcg, swap, ZRAM, zsmalloc and CMA.
- [x] Confirmed two SDM845 CPU frequency domains, OPP tables and `qcom-cpufreq-hw` DT binding.
- [x] Confirmed upstream DRM/MSM Adreno devfreq uses simple_ondemand and target GPU OPP table spans 257–710 MHz; this is not KGSL ABI.
- [x] Compared donor Beryllium 4.9 defconfig: CMA size 16 MiB matches; donor adds ZRAM writeback/dedup/entropy; target defaults schedutil vs donor performance.
- [x] Identified downstream QTI thermal stack absent from target: BCL PMIC5, LMH DCVS, virtual sensors, low-limits governor and associated AOP/QMI/regulator cooling.
- [x] Updated `docs/CPU_MEMORY_THERMAL_PERFORMANCE_AUDIT.md`, `docs/THERMAL_TSENS_AUDIT.md`, and `docs/RESERVED_MEMORY_RECONCILIATION.md`.
- [ ] Map thermal-engine/HAL zone names, governors, BCL/LMH thresholds and SCM behavior.
- [ ] Verify ZRAM init size/algorithm/writeback and CMA/ION/camera allocation requirements.
- [ ] Physical CPU/GPU stress, frame-time, thermal throttling, suspend/resume and PSI/lmkd tests.

Stage J is **compile/config baseline PASS; vendor thermal HAL and runtime performance remain unverified**. Do not claim stutter-free behavior or thermal safety before device testing.

## Stage I/J documentation ledger

- Touchscreen Stage I report: `238a14a32318deb6ca036749fb2fbc322d9da8d7`.
- Touchscreen panel audit update: `d15596a0dfd70a1291ac6a0e536f3ea56120ac12`.
- Touchscreen DT2W audit update: `e3ce2451770c0ba6a994678290113e5161d19687`.
- Touchscreen backport plan update: `52c4e9fa350c42faa06c05b5493094a01b25d950`.
- CPU/memory/thermal report: `e9a1ef13c17cb230894351d91b0f6b631f427e38`.
- TSENS/QTI thermal audit update: `9d05db893a4298fe9a43f8cd36c84ea2d76e2532`.
- CMA/reserved-memory checkpoint: `829fc93e3abea3b4f8f3c6d41a3981ff9e330db7`.
- Progress ledger update: this commit.

## Current build and validation boundary

- Latest confirmed kernel build remains Build #205, run `49711439953`, SUCCESS; built `vmlinux` and Beryllium DTB. `Image.gz` intentionally deferred.
- Build #205 artifact `16960217286` was retrieved and inspected for actual config/object evidence.
- No kernel C source, Kconfig, Kbuild or DTS was modified in Stages E–J; these were source/config audits and documentation updates.
- The final docs batch triggers a new full-source audit. Build #205 is not a new build of these documentation commits.
- No physical POCO F1 boot, root-manager runtime, touch gesture, camera, USB/charging, thermal or sustained performance test has yet been performed.


## Touchscreen priority correction and source reconciliation — 2026-12-16

The user-defined implementation priority is NVT 100% (mandatory baseline), FT8719 60% (first FTS alternative), FT5452 40% (second FTS alternative). These are engineering priority weights, not population statistics.

New source audit findings:
- ROM/vendor NVT FDT uses `novatek,NVT-ts`, but target generic NT36xxx OF matching currently accepts only `novatek,nt36525`.
- Target generic NVT driver requests `reset-gpios`, while target board DTS currently uses `reset-gpio`; its `vdd/vio` regulator contract differs from the vendor NVT `vddio/LAB/IBB` path. NVT is therefore not closed by the current generic driver build.
- Aozora 4.9.337 FTS flash Kbuild includes FT8719 and FT5452 upgrade objects and selects FT8719 in its config. Akedore-neo 5.4.302 selects FT3518 upgrade code despite the inspected FT8719 config; do not treat that donor flash selection as correct FT8719 support.
- Existing Build #205 compiled generic EDT FT5452/FT8719 match data, but did not add the ROM `focaltech,focal` binding or the full Xiaomi vendor FTS driver/power/gesture path.

Next: close NVT DT/power/probe contract first; then port and compile FT8719 as an independent optional path; then FT5452. Keep all panel variants mutually exclusive and leave gesture/firmware auto-upgrade disabled until their dependencies and physical behavior are verified. No source, config or DTS changes were made in this documentation-only checkpoint.


## Stage K — Camera/media, USB gadget and PMIC charging (2026-12-16)

- [x] Confirmed target Build #205 has `VIDEO_QCOM_CAMSS` and `VIDEO_QCOM_VENUS` disabled.
- [x] Confirmed pinned target CAMSS OF table supports only MSM8916/MSM8996, not SDM845; target Beryllium DTB has no VFE170/CSID/CSIPHY camera graph.
- [x] Compared donor SDM845 downstream camera_v2 and `sdm845-camera.dtsi` VFE170 graph.
- [x] Confirmed target DWC3-QCOM gadget peripheral and FunctionFS compile path; target Beryllium sets `dr_mode=peripheral`, DWC3 dual-role/host disabled.
- [x] Confirmed target has configfs FunctionFS but no dedicated MTP function; donor has `f_mtp.c` and `USB_CONFIGFS_F_MTP`.
- [x] Confirmed target PM8998/PMI8998 DTS lacks SMB2/FG Gen3/QPNP PD-PHY; target source lacks the corresponding drivers. Donor has SMB2, FG Gen3 and PD-PHY.
- [x] Added `docs/DEVICE_IO_CAMERA_USB_CHARGING_AUDIT.md`.
- [ ] Port SDM845 camera_v2/VFE170 with sensor, ION, SMMU and secure-memory dependencies.
- [ ] Verify Android 13 USB HAL FunctionFS/MTP/ADB/RNDIS and OTG requirements.
- [ ] Port PMI8998 SMB2 + FG Gen3 + PD-PHY + batterydata and thermal limits as a reviewed set.
- [ ] Physical camera, USB data/host, charging, PD negotiation, battery SOC and thermal safety tests.

Stage K is **camera/charging BLOCKED; USB peripheral compile PASS only**. Current kernel is not daily-driver ready for camera/charging.

## Stage K documentation ledger

- Stage K camera/USB/charging report: `73738479bfb734ff80a7405cdb61aeecab486a9b`.
- Progress ledger update: this commit.

## Overall subsystem status

- [x] Kernel compile baseline Build #205: SUCCESS (vmlinux + Beryllium DTB); `Image.gz` deferred.
- [x] Generic BakaSU Manual Hook source/Kbuild compile path.
- [x] Generic NVT + EDT FTS driver objects compile.
- [x] Basic upstream DPU/DSI/10nm PHY/Tianma panel objects compile.
- [x] CPUFreq hardware driver, upstream GPU devfreq, PSI/memcg/ZRAM/CMA and generic TSENS config compile.
- [x] DWC3-QCOM gadget peripheral + FunctionFS config compile.
- [ ] KGSL/Adreno 630 Android userspace ABI (ION/UAPI, SMMU, GMU/QMP, secure buffers).
- [ ] FTS/NVT full vendor driver bindings and DT2W/DT2S.
- [ ] Android 4.9 vendor display/HWC compatibility and fbdev expectations.
- [ ] SDM845 camera_v2/VFE170 and sensor pipeline.
- [ ] PMI8998 SMB2/FG/PD-PHY charging stack.
- [ ] QTI thermal BCL/LMH/virtual sensors and ROM thermal HAL compatibility.
- [ ] Runtime Magisk/BakaSU root and module tests.
- [ ] Physical boot, suspend/resume, stutter/frame-time, thermal, touch, camera, USB and charging validation.

**Bootability remains unproven.** Build #205 is an older source commit and does not cover all docs-only checkpoints. No claim of bug-free boot, root-manager compatibility, camera, charging or stutter-free behavior is made until the missing stacks are implemented and physical tests pass.


## Stage L — BakaSU/ReSukiSU, Magisk, SELinux and AnyKernel3 (2026-12-16)

- [x] Verified BakaSU v4.2.0-rc3 exact pin `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.
- [x] Build #205 confirms BakaSU Manual Hook objects compile into `drivers/kernelsu/built-in.a` and final `vmlinux` links successfully.
- [x] Verified SELinux, KALLSYMS_ALL, ARM32 compat, OverlayFS, tmpfs, FUSE and BinderFS config.
- [x] Identified `CONFIG_MODULES` is not set; external `.ko` loading is unavailable. Root-manager filesystem modules remain distinct from kernel modules.
- [x] Inspected pinned AnyKernel3 core: dump/repack boot ramdisk, Magisk state detection via magiskboot, preserve Magisk backup metadata.
- [x] Confirmed current AnyKernel3 overlay is reference-only, not a flashable ZIP; candidate boot partition path/A-only assumption requires device verification.
- [x] Added `docs/ROOT_BAKASU_MAGISK_INSTALLER_AUDIT.md` and updated `docs/BAKASU_INTEGRATION_AUDIT.md`.
- [ ] BakaSU manager APK handshake, root grant, policy persistence, module install/uninstall and reboot tests.
- [ ] Magisk patched boot install, ramdisk preservation and SELinux tests.
- [ ] Test BakaSU and Magisk separately; do not assume coexistence.
- [ ] Confirm actual recovery boot block, A-only layout, boot header, DTB placement and AVB behavior.
- [ ] Physical POCO F1 boot, recovery/uninstall and root operation.

Stage L is **BakaSU kernel compile PASS; Magisk ramdisk path source-audited; runtime root/install NOT TESTED**.

## Stage L documentation ledger

- Root/BakaSU/Magisk installer report: `0f39f00587dd0660dd3a610793bdb2b223ff91f4`.
- BakaSU integration audit update: `61e0db3001618a232ce1e2b527206397d29f1780`.
- Progress ledger update: this commit.

## Latest source-audit validation before Stage L

- Full-source audit run `49719200179` (#564) on commit `b4b624f33a3520b736b7da50b2169136b01a560c`: SUCCESS (the Stage I/J/K documentation and touchscreen reconciliation checkpoint passed).
- Stage L documentation commits are newer than run #564; the next full-source audit must complete before declaring the latest HEAD audit-verified.
- Build #205 remains the last kernel compile. Stage L contains documentation/source inspection only; no kernel source or DTS changes.
