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


## Stage F — SMMU/IOMMU contract (2026-12-16)

Target already contains the SDM845 Adreno SMMU provider and a GPU-specific `adreno_smmu_priv` interface. Target DTS binds GPU SID 0 and GMU to the SMMU at `0x05040000`; Apps SMMU is a separate existing owner. Donor 5.4 KGSL DTS describes the same physical GPU SMMU using a separate `kgsl_smmu` parent and child context devices (user, secure, GMU user/kernel). Do not import that node alongside the target node.

Donor KGSL uses generic IOMMU map/attach/fault APIs plus Qualcomm domain attributes (dynamic, process ID, context bank, TTBR0, context ID, split tables, LLC and secure VMID). Target's Adreno private interface exposes only TTBR1 config retrieval and TTBR0 config switching callbacks; target DRM/MSM shows one consumer pattern but is not a KGSL port. Context-bank 0 is reserved for GPU SID 0 in target provider. **Classification:** SMMU provider present; GPU SMMU DT present; donor KGSL domain contract incompatible/unmapped; secure domain blocked by Stage D; KGSL IOMMU adapter not implemented. Details: `docs/KGSL_STAGE_F_SMMU_IOMMU_AUDIT.md`.


## Stage G — GPU clocks / regulators / GMU power — 2026-12-16

Target SDM845 GPUCC (229 lines) is materially smaller than the Beryllium donor (846 lines): donor includes VDD voltage-corner classes, PLL/GFX3D and additional CX/GX clocks, and reset-controller wiring absent from the target provider. Donor A6xx GMU requires QMP AOP packet transport, PDC/RSCC, HFI, GMU IOMMU contexts, firmware/ZAP, regulator/clock sequencing and robust timeout/recovery. Target MDT loader and SCM PAS auth/shutdown APIs exist, but exact firmware PAS ID, segment layout, reserved-memory sizing and ownership are not yet established.

Decision: no donor GPUCC/GMU wholesale copy, no guessed ZAP carveout and no fake clock/firmware stubs. Stage G remains source-audit PARTIAL. Close Stage C QMP, Stage D secure ownership and Stage F SMMU before enabling KGSL. Full report: `docs/KGSL_STAGE_G_GPU_GMU_POWER_AUDIT.md`.


## Stage H — display stack ownership / HWC ABI — 2026-12-16

Target Linux 5.10.3 uses DRM/MSM DPU KMS and DRM DSI. The Beryllium 5.4 donor carries a separate vendor SDE KMS and techpack DSI stack with additional secure-display and vendor dependencies. Do not bind both stacks to the same DPU/MDSS/DSI resources. Target Beryllium DTS has a Novatek `nt36525` panel compatible with an explicit TODO for `nt36672a`, plus a Tianma `nt36672a` endpoint; physical panel revision is not established. Arrosos13 HWC/gralloc binaries are present in vendor inventory but their expected DRM/SDE ioctl, fence, ION/DMA-BUF, UBWC and secure-display ABI has not been checked. Stage H remains partial; see `docs/KGSL_STAGE_H_DISPLAY_DPU_DSI_HWC_AUDIT.md`.


## Stage G — A630 GMU firmware / ZAP / PAS / clock retention (2026-12-16)

Target has an existing DRM/MSM A630 ZAP loader using `qcom_mdt_get_size()`, `qcom_mdt_load()` and `qcom_scm_pas_auth_and_reset()`. Target Beryllium DTS already declares ZAP firmware `qcom/sdm845/a630_zap.mbn`, PAS ID 13 is confirmed by target A6xx DRM, and target SDM845 DTS reserves `gpu_mem` at `0x8c415000` / `0x2000`, matching donor's `pil_gpu_mem`. Preferred ZAP adaptation is to reuse this target loader sequence, not copy donor `subsystem_get()` unchanged.

Donor A630 GMU firmware names (`a630_sqe.fw`, `a630_gmu.bin`) match target DRM's firmware table. GMU binary is block-formatted and parsed by donor KGSL; it is not an MDT/PAS payload. Target GPUCC supplies GMU clocks, but donor's `qcom_clk_set_flags()` retention API and regmap clock registry are missing in target. Target GMU DTS uses GMU SID 5 and target clock names `gmu/cxo/axi/memnoc`; donor has separate GMU user/kernel contexts (SIDs 4/5) and different names. **Classification:** ZAP/PAS adaptation path present; GMU firmware/HFI port pending; clock retention blocked; GMU SMMU/QMP dependencies blocked by Stages C/F. See `docs/KGSL_STAGE_G_GMU_FIRMWARE_POWER_AUDIT.md`.


## Stage H — DPU / DSI / panel / Android display (2026-12-16)

Build #205 artifact 16960217286 confirms the pinned target compiled `dpu_kms.o`, `dsi_host.o`, `dsi_phy_10nm.o` and `panel-tianma-nt36672a.o`; archived config has `CONFIG_DRM_MSM_DSI=y`, `CONFIG_DRM_MSM_DSI_10NM_PHY=y`, `CONFIG_DRM_PANEL_TIANMA_FHD_NT36672A=y`. Target Beryllium DT panel compatible matches the driver and the 1080x2246@60 timings match donor Tianma DTS. Basic upstream display compile path = PASS.

Donor uses downstream techpack SDE/DSI with custom-client behavior, panel/backlight scaling and CABC/display controls; target uses upstream DRM DPU/DSI and its Tianma DRM panel driver. Build #205 has `CONFIG_DRM_FBDEV_EMULATION` disabled; target Beryllium Tianma node has no backlight phandle. ROM HWC/display HAL ABI, backlight linkage, panel probe and physical display remain untested. Donor EBBG FT8719 display-panel DTS exists, but no matching target DRM panel driver was found. Do not import downstream SDE as a second owner. Details: `docs/KGSL_STAGE_H_DISPLAY_DSI_DPU_AUDIT.md`.


## Stage I — Beryllium platform dependency matrix — 2026-12-16

- Touch: Beryllium target DTS currently declares NVT `novatek,nt36525` with a TODO to use `novatek,nt36672A`. Upstream board split defines Tianma/NT36672A and EBBG/FT8719 separately. Pinned `edt-ft5x06.c` source lacks FT5452/FT8719 OF matches; upstream compatible patch is available. Pinned `nt36xxx.c` contains NT36672A chip ID map but OF match is NT36525; suspend enters sleep, no wake gesture. DT2W/DT2S remain unproven.
- USB: Qualcomm DWC3 + HS/SS PHY are present, but Beryllium DTS sets DWC3 to peripheral-only. OTG host/role switching and charger/gauge support are unverified.
- CPU/thermal: qcom-cpufreq-hw, OPP/interconnect data, TSENS and CPU/multi-zone thermal trips exist; calibration and sustained thermal testing remain open.
- Camera: generic CAMSS is not proof of Android SDM845 vendor camera ABI; vendor camera/firmware, memory and SMMU contract remain open.
- Memory: board carveouts inventoried; LMK/LMKD, PSI, zRAM, CMA, reclaim and allocator compatibility remain open.
- Audio/WCN3990/UFS/SD device tree nodes exist; vendor firmware and userspace integration not proven. See `docs/STAGE_I_BERYLLIUM_HARDWARE_FEATURE_AUDIT.md`.


## Stage J — root/security/runtime compatibility — 2026-12-16

Build #205 compiled `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y` and BakaSU built-in objects; this does not prove manager handshake, root grant, modules, SELinux policy or runtime stability. Magisk remains a separate ramdisk/boot-image path and is not tested. SELinux enforcing, hook ABI, namespace/overlay behavior, module services, AVB/fstab and suspend/resume remain open. See `docs/STAGE_J_ROOT_SECURITY_RUNTIME_AUDIT.md`.
