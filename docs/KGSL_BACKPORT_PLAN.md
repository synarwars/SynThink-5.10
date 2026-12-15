# KGSL / SDE compatibility and backport plan

## Why this is now a blocking gate

The Arrosos13 vendor image contains proprietary Adreno 630 userspace components:
- `libEGL_adreno.so`, `libGLESv1_CM_adreno.so`, `libGLESv2_adreno.so`.
- `vulkan.adreno.so`, `gralloc.sdm845.so`, `hwcomposer.sdm845.so`.
- Adreno 630 firmware such as `a630_gmu.bin`, `a630_sqe.fw` and `a630_zap.*`.

Its stock Beryllium DTB exposes Android Qualcomm KGSL/SDE nodes. Build #26 currently enables upstream DRM MSM/DPU instead. Qualcomm's KGSL project describes KGSL as the Adreno driver required for hardware-accelerated OpenGL, compute and Vulkan, including GPU memory management, command submission and power management: https://github.com/qualcomm-linux/kgsl

A kernel compile and early Linux boot do not prove that the ROM's graphics HAL, SurfaceFlinger or Android UI will work.

## Exact source references

| Role | Repository / ref | Kernel | Use |
|---|---|---:|---|
| Current pinned build | [pundiramit/linux](https://github.com/pundiramit/linux) @ `8675b51ec28a3feafed4e230dd9f62f11b3d8903` | 5.10 | Keep as the target kernel; has DRM MSM, no `drivers/gpu/msm/Kconfig` at the pinned commit. |
| Current ROM baseline | [Kaiyaa77Ar/aozora_kernel_beryllium](https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium/tree/v10) @ `49ad7e7fe816d44bc99f6cacd21c142e79e04e66` | 4.9.337 | Confirms the existing Beryllium Android KGSL ABI and legacy device tree. |
| Closest Beryllium KGSL reference | [umrsrn1318/akedore-neo](https://github.com/umrsrn1318/akedore-neo/tree/akedore-neo) @ `435c610eeec8938f69134a63e7723fdb9c8fe6ed` | 5.4.302 | Contains `CONFIG_QCOM_KGSL`, KGSL A6xx code, UAPI and Beryllium board variants plus SDE display tree. |
| Qualcomm driver reference | [qualcomm-linux/kgsl](https://github.com/qualcomm-linux/kgsl) @ `gfx-kernel.le.0.0` | branch-dependent | Upstream design/reference only; no 5.10 Beryllium compatibility claim. |

The reference kernel's Kconfig symbol is **`CONFIG_QCOM_KGSL`**. It is not `CONFIG_MSM_KGSL`.

## Port strategy

Do not replace the pinned 5.10 source or import the entire 5.4 tree. Keep the current Build #26 baseline immutable and work in isolated patch series.

### Stage A — source dependency audit

Compare the 5.4.302 KGSL implementation against the pinned 5.10 APIs:
- KGSL UAPI/ioctl definitions and userspace ABI.
- A6xx GPU, GMU/HFI, firmware loading and power sequencing.
- IOMMU/SMMU, GPU memory mapping, DMA-BUF and memory allocation.
- Interconnect, GPU/GMU clocks, regulators, OPP/devfreq and bandwidth voting.
- Runtime PM, thermal throttling and GPU fault recovery.
- Required QCOM subsystem services and exported symbols.

Produce a dependency matrix before copying any source. Flag 5.4-only APIs and missing 5.10 helpers. Do not silently stub required operations.

### Stage B — isolated KGSL compile

- Port the minimum KGSL core and Adreno 630/A6xx support.
- Add `CONFIG_QCOM_KGSL` and only the dependencies actually required.
- Keep KGSL built-in for the first boot experiment unless there is a proven reason to use a module.
- Avoid binding both KGSL and DRM Adreno to the same GPU hardware node.
- Build and inspect symbol resolution, firmware requests, config and DTB binding.
- Do not change SDE/display, camera, audio or power tuning in the same patch.

### Stage C — display path decision

The 5.4 Beryllium reference includes `techpack/display/msm` and SDE panel/device-tree descriptions. Compare this with the ROM's HWC/allocator services and the pinned 5.10 DRM DPU path.

Possible choices must be proven, not assumed:
1. Backport the matching Qualcomm SDE display path alongside KGSL; or
2. Prove that the existing DRM DPU path can satisfy this exact ROM's graphics composer/gralloc ABI.

Do not mix SDE and DRM DPU ownership of the same display hardware without a deliberate binding design.

### Stage D — board and DTB variants

The ROM contains Beryllium board IDs 0x3e (P2), 0x3d (P1), 0x3c (P0) and 0x45 (MP). Build #26 currently matches MP v2.1 only. The 5.4 reference contains separate Beryllium DTS variants and can guide a proper 5.10 port. The actual phone board ID must be read before choosing the first test DTB.

### Stage E — device validation

Only after the KGSL/SDE or DRM/HWC path compiles and static checks pass:
- Verify GPU/GMU firmware requests and KGSL device nodes.
- Check GPU clock/regulator/interconnect votes and thermal limits.
- Capture `dmesg`, KGSL fault logs, HWC/SurfaceFlinger logs and boot progress.
- Verify display, touch, suspend/resume and GPU workload.
- Keep original boot image and recovery rollback intact.

## Current status

- Pinned 5.10 source: static path audit indicates no `drivers/gpu/msm/Kconfig`; source-audit CI is validating this.
- Aozora 4.9.337 KGSL reference: located.
- Akedore-neo 5.4.302 KGSL/SDE reference: located and pinned.
- KGSL backport patch: NOT STARTED.
- SDE/DRM decision: PENDING.
- Actual board ID: UNKNOWN.
- Physical boot: NOT TESTED.

No KGSL code has been copied, no kernel feature has been enabled from these references, and no device has been flashed.


## First pinned reference audit result — 2026-12-15

[KGSL/SDE Reference Audit #1](https://github.com/synarwars/SynThink-5.10/actions/runs/49638598947) completed SUCCESS; artifact `16925693759`.

- Target source is Linux 5.10.3; reference source is Linux 5.4.302.
- Reference contains 105 KGSL files (~2.31 MB), 227 SDE display files (~5.11 MB), and `CONFIG_QCOM_KGSL` Kconfig.
- Target has `drivers/gpu/drm/msm`, but no `drivers/gpu/msm` and no `techpack/display/msm`.
- Reference includes seven Beryllium DTS/overlay variants (MP, P0, P1, P2).
- The first dependency scan found 12 absent headers; one (`asm/cacheflush.h`) is a path-resolution false positive because the audit did not yet check `arch/arm64/include/asm`. `msm_kgsl.o` was also incorrectly listed as an unresolved object even though it is a composite target. The audit script has been corrected and a rerun is pending.

This confirms that the KGSL/SDE integration is a real source port, not a one-line config change. The next patch must be limited to the KGSL core and its required dependencies; SDE/display remains a separate stage. No code has been imported yet.


## Newer same-major KGSL donor located

A better donor for the KGSL core has been identified:
- [arter97/android_kernel_nothing_sm8475](https://github.com/arter97/android_kernel_nothing_sm8475) @ `906ca150c6ae88737b629521205fa3c445238c99`.
- Linux 5.10.251, with `CONFIG_QCOM_KGSL`, `drivers/gpu/msm` and `include/uapi/linux/msm_kgsl.h`.
- Its A6xx GPU list explicitly contains Adreno A630 support and uses `a630_sqe.fw`, `a630_gmu.bin` and `a630_zap`, which match the Arrosos13 vendor firmware filenames.
- It is an SM8475 donor, so it is not a Beryllium DTS or SDE donor. It is useful for KGSL's same-major 5.10 APIs and A630 implementation, but must be reconciled with SDM845 GMU/clock/interconnect/OPP/DT requirements.

The donor roles are now separated:
1. Linux 5.10.251 arter97: primary KGSL core/API/A630 reference.
2. Linux 5.4.302 Akedore-neo: Beryllium-specific KGSL, SDE display and board DTS reference.
3. Linux 4.9.337 Aozora: original ROM driver/DT ABI baseline.

A dual-reference sparse CI audit is being added to compare both donors against the pinned Linux 5.10.3 target. No donor source is imported until the dependency report is complete.


## Dual-donor CI comparison and source choice — 2026-12-15

[Dual KGSL/SDE reference audit](https://github.com/synarwars/SynThink-5.10/actions/runs/49639230650) completed SUCCESS; artifact `16925509582`.

| Donor | Kernel | KGSL files | SDE files | Beryllium DTS | Target headers absent |
|---|---:|---:|---:|---:|---:|
| Akedore-neo | 5.4.302 | 105 | 227 | 7 | 11 |
| arter97 / Nothing SM8475 | 5.10.251 | 133 | 0 | 0 | 15 |
| Pinned target | 5.10.3 | 0 | 0 | 0 | — |

Both donors have `CONFIG_QCOM_KGSL`; the target has DRM MSM only. The 5.4 donor is the preferred **device-specific base** because it includes Beryllium A6xx/KGSL, SDE display and all seven Beryllium DTS/overlay variants, and it has fewer missing target headers. The 5.10.251 donor is a **same-major API/A630 reference**: it explicitly supports Adreno A630 and uses the same `a630_sqe.fw`, `a630_gmu.bin` and `a630_zap` filenames found in the ROM vendor image, but it has no Beryllium SDE/DTS tree and more target header gaps.

### Next implementation sequence
1. Compare Aketore 5.4.302 A630 KGSL with arter97 5.10.251 A630 KGSL; isolate only relevant A630 updates.
2. Classify the 11 missing 5.4 headers into mandatory KGSL dependencies versus optional debug/telemetry/security features. Do not blindly copy every header.
3. Port minimal KGSL core + A630 as an isolated patch series, built-in for the first test. Do not bind DRM Adreno and KGSL to the same GPU node.
4. Build and verify KGSL/UAPI/firmware requests before touching SDE.
5. Port SDE/display and Beryllium DTS variants as a separate stage.

No source has been copied or compiled from either donor yet. The next deliverable is a dependency matrix and minimal patch set, not a bulk merge.


## Stage A reference audit #2 — 2026-12-15

[KGSL/SDE Reference Audit #2](https://github.com/synarwars/SynThink-5.10/actions/runs/49638803629) completed SUCCESS; artifact `16926622490`. Target is Linux 5.10.3; reference is Linux 5.4.302. Reference inventory: 105 KGSL files (2,312,306 bytes), 227 SDE files (5,108,844 bytes), seven Beryllium DTS variants. Target has DRM MSM but no KGSL `drivers/gpu/msm` or SDE `techpack/display/msm`. Corrected scan: 11 missing target headers and zero unresolved Makefile objects.

The 11 headers are tracked in [KGSL_API_DEPENDENCY_MATRIX.md](KGSL_API_DEPENDENCY_MATRIX.md). Path absence is not proof that every API is mandatory. Next step is to map include sites, identifiers, 5.10 equivalents and provider Kconfig/Kbuild, then classify each as required, optional, replaceable or shim candidate. Do not blindly copy headers or stub secure memory, clocks, mailbox, IOMMU, thermal or subsystem restart services. No KGSL/SDE source has been copied or compiled; Stage B NOT STARTED.


The generated Build #26 configuration and donor header gaps are tracked in [KGSL_DEPENDENCY_MATRIX.md](KGSL_DEPENDENCY_MATRIX.md).


## Stage A — KGSL call-site classification — 2026-12-15

The dual-donor dependency report #2 and direct source inspection now classify the 11 missing headers. The full call-site matrix is in docs/KGSL_API_DEPENDENCY_MATRIX.md.

- Required core interfaces: Qualcomm clock helpers, QMP packet structure, KGSL internal kernel API, and KGSL userspace ioctl UAPI. The target 5.10.3 clock common.c does not export qcom_clk_set_flags; port the matching provider implementation and clock-regmap support, not only the declaration.
- Required vendor memory ABI: msm_ion.h and its transitive msm_ion_ids.h define ION_FLAG_CACHED / ION_FLAG_CP_PIXEL consumed by KGSL DMA-BUF import. Preserve their exact values and semantics.
- Secure-buffer path: hyp_assign_table is called by KGSL secure shared-memory handling under CONFIG_QCOM_SECURE_BUFFER. If the provider is disabled, the donor header returns an error for secure allocation; do not fake success.
- Optional interfaces with official config-disabled fallback: boot markers, minidump registration and MSM performance telemetry. Keep their configs disabled in the first minimal build if their providers are not ported.
- Optional component: QTEE shared-memory bridge is used only by the optional msm-adreno-tz devfreq governor; the first minimal KGSL build can omit that governor and use its configured fallback.
- Unused dependency: subsystem_restart.h is included by the pinned donor adreno.c but no symbol is referenced at that commit; verify and remove the stale include rather than importing an unused restart stack.

Stage A static classification is complete. Provider/API verification remains open for clocks, QMP transport, ION/DMA-BUF, and secure-buffer assignment. Stage B source import and compile have NOT STARTED. Build #26 remains the immutable baseline; no firmware, system or vendor partitions are changed.


## Kbuild verification correction — 2026-12-15

The detailed dual audit [run 49640721362](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362), artifact `16927802345`, confirms that the 5.4.302 Beryllium donor links 11 A6xx objects in its KGSL composite. The 5.10.251 arter97 donor has 19 A6xx source files and an A630 symbol, but **zero A6xx objects in its active Kbuild**; it builds Gen7. Therefore only the 5.4.302 Beryllium tree is currently a verified active A630/KGSL donor. Keep 5.10.251 as a core/API comparison only.


## Corrected dual-donor Kbuild and A630 audit — 2026-12-15

[Dual-donor audit #6](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362) completed SUCCESS; artifact `16927802345`. The Kbuild checker now reads the pinned Git tree and reports zero unresolved standalone objects for both donors.

| Reference | KGSL files | SDE files | Beryllium DTS variants | A6xx source files | A6xx Kbuild objects | Missing target headers | Unresolved objects |
|---|---:|---:|---:|---:|---|---:|---:|
| Akedore-neo 5.4.302 | 105 | 227 | 7 | 18 | 11, including `adreno_a6xx` | 11 | 0 |
| arter97 5.10.251 | 133 | 0 | 0 | 19 | none detected | 15 | 0 |

Important correction: the 5.10.251 tree contains A630-related source and a `a630v1` GPU-list entry, but the audit finds no `adreno_a6xx` object in its KGSL Makefile. Therefore it is **not** verified as an active A630 A6xx Kbuild donor at this pinned commit. Treat it as an API/source comparison reference only until its actual A630 binding and compiled driver path are proven. The 5.4.302 Beryllium donor does include A6xx objects in Kbuild and is the correct device-specific base.

The generated dependency matrix `docs/KGSL_DEPENDENCY_MATRIX.md` also records the Build #26 config gates and call-site triage. Remaining blockers before Stage B: validate target QCOM clock provider compatibility, identify the actual QMP mailbox controller/binding, compare ION import semantics and secure-buffer provider requirements. No KGSL source has been copied or compiled into the target yet.


## KGSL Reference Audit #26 — A630 Kbuild suitability correction — 2026-12-15

[Audit #26](https://github.com/synarwars/SynThink-5.10/actions/runs/49640721362) passed on commit 4f98305d3a2502677276912a7a98d63adfac9e00; artifact 16927802345.

- Akedore-neo 5.4.302: 105 KGSL files, 227 SDE files, seven Beryllium DTS variants, 18 A6xx source files, A630 GPU device symbol present, and A6xx objects are included in its Kbuild composite. It has 11 target-missing headers and zero unresolved standalone Kbuild objects.
- arter97 5.10.251: 133 KGSL files and A630 core/device definitions, but the audited Makefile includes no A6xx objects; it builds the Gen7 object set instead. It has 15 target-missing headers. Therefore its A630 table/source presence is not proof that its A6xx implementation is compiled or directly reusable for Beryllium.
- Correct donor decision: Akedore-neo 5.4.302 is the actual Beryllium A630 KGSL implementation base and includes SDE/DTS. arter97 5.10.251 is limited to same-major API/header patterns and selected code comparison; do not call it a ready A630 build donor.
- Both reports are static inventories only. Neither donor has been merged or compiled against the target 5.10.3 tree.


## ZAP firmware loading without bulk SSR import

Source inspection confirms the 5.4.302 A6xx path uses `subsystem_get(name)` to load the ZAP shader. The 5.10.251 generic KGSL core has a `kgsl_zap_shader_load` implementation using `qcom_mdt_get_size`, `qcom_mdt_load`, `qcom_scm_pas_auth_and_reset` and PAS shutdown. The pinned 5.10.3 target already provides the MDT loader and SCM PAS auth/shutdown APIs. The ROM vendor partition contains `a630_zap.mdt` and its `.b00/.b01/.b02` segments. Preferred approach: adapt the generic MDT/PAS loader, add a properly sized reserved-memory region to the Beryllium DTS, then remove the SSR/PIL dependency from KGSL only after verifying no other SSR calls remain. The MDT load span is being measured by the ROM audit; do not guess the reserved size.


## Platform provider audit gates

The provider audit [run 49642399799](https://github.com/synarwars/SynThink-5.10/actions/runs/49642399799) passed. The target already supplies MDT load and SCM PAS auth/shutdown APIs, so adapt the ZAP loader rather than importing the full SSR/PIL stack. Still required for A6xx: the donor MSM QMP mailbox controller and packet header, Qualcomm clock helper API, KGSL/ION UAPI, and a correct secure-buffer implementation. The target's AOSS QMP driver is not a substitute for MSM QMP. Do not stub secure-buffer operations.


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


## Arrosos13 vendor GPU/display ABI audit — 2026-12-15

ROM Release Audit [run 49645277855](https://github.com/synarwars/SynThink-5.10/actions/runs/49645277855), artifact `16928739841`, inspected vendor ELF binaries and Adreno firmware. It confirms 32-bit ARM and 64-bit AArch64 `libgsl.so`, GLES/Vulkan, hwcomposer and gralloc. Both libgsl variants export legacy sharedmem phys/virt allocation, bind, GPU command and GPUOBJ import routines; strings include sparse ioctl identifiers. This is a strong warning that the donor's six disabled sparse ioctl paths cannot be assumed unused. Static symbols/strings do not prove runtime calls, so inspect call sites and validate before deciding.

The vendor hwcomposer depends on SDM/SDE user libraries. The current baseline uses upstream DRM/MSM DPU, not the vendor SDE/MDSS ABI. A separate SDE/MDSS dependency audit is required for full display boot. Details: `docs/KGSL_VENDOR_GPU_ABI.md`.

The refreshed audit now parses raw ELF32 MDT program-header flags to identify `QCOM_MDT_RELOCATABLE` and compute the loader's page-aligned size. The resulting ROM audit run is pending; do not size or add the reserved-memory node until that evidence is available.


### ZAP PAS API detail

The pinned target 5.10.3 exports `qcom_scm_pas_auth_and_reset()` and `qcom_scm_pas_shutdown()`, plus `qcom_mdt_get_size()` and `qcom_mdt_load()`. It does not expose the 5.10.251 reference's convenience helper `qcom_scm_pas_shutdown_retry()`. The backport should call the target shutdown API with explicit, bounded retry/error handling if the GPU PAS requires retry; do not import a second SCM implementation or pretend the helper already exists.


## SDM845 SDE/MDSS audit stage opened — 2026-12-15

The Arrosos13 vendor ELF audit confirms the SDM845 HWC/gralloc/SDM user stack, while the ROM DTB advertises the Qualcomm SDE/MDSS binding. The pinned 5.10 baseline has upstream DRM/MSM DPU instead; no drop-in ABI equivalence is assumed. A separate static source/Kbuild/include audit is now wired into the KGSL reference workflow via `tools/audit_sde_reference.py`, with the SDE plan in `docs/SDE_BACKPORT_PLAN.md`. No SDE code has been imported or enabled. The ext4-first boot objective remains unchanged.


## Legacy ION ABI gate before KGSL memory integration

The Arrosos13 Linux 4.9 vendor environment must retain its legacy ION userspace contract. Before importing KGSL memory paths, compile and compare ARM32 and ARM64 UAPI ioctl values, structure sizes and member offsets for the ROM, Beryllium donor and target. Then inventory actual vendor call sites and map heap IDs, cache flags, CP flags, fd import/export and cache maintenance to the target allocator. A passing header probe is necessary but not sufficient; no secure allocation or fake-success provider is allowed.


## ION probe first CI result — 2026-12-15

The first ARM32/ARM64 ION probe run (KGSL/SDE workflow run `49651731157`) correctly failed closed: the ROM and donor cross-compiles returned non-zero, so no ABI comparison is accepted. The prior KGSL UAPI checks in that same run passed (55 common ioctl numbers and 50 common structure sizes). This failure is isolated to the new ION probe and is not a kernel build regression.

The probe's first implementation did not expose compiler diagnostics in the job log. The script now emits captured compiler stderr, and the workflow fetches the full ARM architecture include trees rather than only UAPI subdirectories. Re-run and inspect the exact diagnostics before changing include paths or compiler flags. Do not weaken the ARM32/ARM64 assertions or infer ABI compatibility from a failed compile. The kernel source, defconfig and Build #26 artifact remain unchanged.


## Compiled ION ABI result and integration hold — 2026-12-15

The corrected ARM32/ARM64 probe passed in [KGSL/SDE run 49654887737](https://github.com/synarwars/SynThink-5.10/actions/runs/49654887737). It confirms the 4.9 ROM's legacy ION UAPI is not interchangeable with the 5.4 donor/5.10 target generic ION surface:

- ion_allocation_data: ROM 20/32 bytes (ARM32/ARM64), donor 24/24 bytes.
- ion_prefetch_data: ROM 16/32 bytes, donor 24/24 bytes.
- ION_IOC_ALLOC differs on both architectures.
- ROM-only legacy ioctls include FREE, MAP, SHARE, IMPORT, CUSTOM, SYNC and Qualcomm cache/prefetch/drain operations; donor exposes HEAP_QUERY and ABI_VERSION instead.

This is a hard stop for KGSL memory import until actual libgsl/vendor ioctl call sites are mapped and the old ABI is implemented over a real allocator. Do not import donor ION UAPI as a replacement, do not return success from unsupported ioctls, and keep secure allocations disabled until QTEE/SCM providers are complete. The initial probe failures were audit-tool defects and are superseded by this successful, stricter run.
