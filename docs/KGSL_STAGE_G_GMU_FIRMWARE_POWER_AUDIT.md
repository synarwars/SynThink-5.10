# KGSL Stage G — A630 GMU firmware, ZAP/PAS, clock retention and power sequencing

Date: 2026-12-16  
Target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3)  
Beryllium donor: `umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed` (Linux 5.4.302).

## Verdict

**Stage G source mapping: PASS for ZAP/PAS reuse path; PARTIAL for GMU/clock/power integration.** Target 5.10 already has Qualcomm MDT/PAS services, a DRM/MSM Adreno ZAP loader example, the A630 firmware-name table, and the SDM845 GPU clock provider. This substantially reduces the ZAP port risk. It does not provide the missing KGSL driver, GMU HFI/AOP integration, Qualcomm clock-retention callbacks, or runtime proof. No kernel source, Kconfig, Kbuild or DTS was changed.

## A630 firmware split

The donor A630 core table (`drivers/gpu/msm/adreno-gpulist.h`, blob `590326f4aa33d163046ec8a7e226691045e88f42`) names:
- SQE microcode: `a630_sqe.fw`
- GMU firmware: `a630_gmu.bin`
- CP ZAP firmware base name: `a630_zap`

The donor GMU driver (`adreno_a6xx_gmu.c`, blob `f0ff690c00ebd9608cdcb22a29a9627849d46c77`) requests `a630_gmu.bin` with `request_firmware()`, parses its GMU block-header format, processes preallocation requests and uses the parsed firmware to initialize GMU memory. This is a GMU-specific binary format, not an MDT image; do not feed `a630_gmu.bin` into `qcom_mdt_load()`.

Target DRM/MSM's A630 table (`drivers/gpu/drm/msm/adreno/adreno_device.c`, blob `58e03b20e1c7a7fdcf4d9a4a55d2d7e022450e64`) declares the same `a630_sqe.fw` and `a630_gmu.bin` firmware names, plus `a630_zap.mdt` as the upstream fallback ZAP name. The firmware declarations are metadata only; the actual firmware blobs are not included in this kernel repository and must be obtained from the exact supported ROM/vendor firmware package and hash-verified.

## ZAP shader: use target MDT/PAS implementation

The donor KGSL path calls `subsystem_get("a630_zap")` from `adreno_zap_shader_load()` (`drivers/gpu/msm/adreno.c`, blob `3a898033c178d347568f18f062d0d65f12f75890`). Its SDM845 GPU DT identifies PAS ID 13 and the `a630_zap` firmware base name.

The target already has a more direct implementation in DRM/MSM:
- `drivers/gpu/drm/msm/adreno/adreno_gpu.c`, blob `458b5b26d3c26c970e9203f477ad5d2b07d4851b`, implements `zap_shader_load_mdt()`.
- It obtains the `zap-shader` child node and `memory-region`, reads the firmware name, calls `qcom_mdt_get_size()`, checks the reserved region size, maps it, calls `qcom_mdt_load()`, then `qcom_scm_pas_auth_and_reset(pasid)`.
- Target A6xx DRM code passes `GPU_PAS_ID = 13` to the loader.
- Target Beryllium overlay `sdm845-xiaomi-beryllium.dts` (blob `711b0696eea3e6488e9f865f55fb20cb1ef0dc62`) already declares `&gpu/zap-shader` with `memory-region = <&gpu_mem>` and firmware path `qcom/sdm845/a630_zap.mbn`.
- Target SDM845 base DTS `sdm845.dtsi` (blob `38486cd3b5b4a4c7670d70de4d9e5e981ba8041f`) defines `gpu_mem` at `0x8c415000`, size `0x2000`, `no-map`. The Beryllium 5.4 donor reserves the same physical range and size for `pil_gpu_mem` (donor `sdm845.dtsi`, blob `ce6d3bb7b8515afbc50bf5cefc96778ab62cbc1c`).

This is a strong board-specific match: the target DT already contains the ZAP firmware path and the same reserved-memory aperture as the donor. Preferred KGSL port: adapt the target DRM/MSM MDT/PAS loading sequence rather than importing the older `subsystem_get()` path or inventing a new PIL loader. Preserve exact firmware path selection, PAS ID 13, memory-region bounds checking, SCM availability/defer behavior, and fail-closed error handling. The ZAP loader still needs an explicit unload/shutdown and retry lifecycle review for KGSL.

## MDT/PAS provider availability

Target `drivers/soc/qcom/mdt_loader.c` (blob `24cd193dec55053ef3cf30e5136690dd0500bfa7`) provides:
- `qcom_mdt_get_size()`
- `qcom_mdt_load()` and `qcom_mdt_load_no_init()`
- MDT ELF program-header validation, segment loading, metadata handling and PAS initialization.
- The normal `qcom_mdt_load()` path calls `qcom_scm_pas_init_image()` and `qcom_scm_pas_mem_setup()` as appropriate.

Target `drivers/firmware/qcom_scm.c` (blob `6f431b73e617d8a6446b94af7dc77f1bc8082790`) and `include/linux/qcom_scm.h` (blob `0165824c5128bb53d59d56ac10e6b77f350b9b75`) expose PAS init, memory setup, auth/reset, shutdown and supported-query APIs. PAS ID 13 is used by the target DRM A6xx driver. These are provider APIs, not proof that every ROM's TZ firmware accepts the same ZAP binary or lifecycle.

## GMU DTS and context/clock differences

Target SDM845 DTS GMU node uses:
- Compatible `qcom,adreno-gmu-630.2` / `qcom,adreno-gmu`.
- GMU, PDC and PDC sequencer resources at `0x0506a000`, `0x0b280000`, `0x0b480000`.
- IRQs 304 and 305.
- Clock names `gmu`, `cxo`, `axi`, `memnoc`; providers are GPUCC/GCC.
- Power domains `cx` and `gx`.
- GMU IOMMU SID 5.

The donor GMU DT has a different binding/name set and separate GMU user/kernel context child devices using SIDs 4 and 5. This is not a harmless naming difference: the donor KGSL GMU context topology and target Adreno SMMU topology must be reconciled with Stage F before enabling GMU DMA.

Target `drivers/clk/qcom/gpucc-sdm845.c` (blob `46916a7e932218c4fa70661790310158d33c09ff`) provides the SDM845 GPUCC GMU clock source/branch and power-domain provider. The clock provider exists, but it does not implement the donor's complete clock-retention API.

## Clock retention API blocker

Donor `drivers/gpu/msm/adreno_a6xx.c` (blob `d2da0b05a2cc136e182ed8c75ffc89c3afa72dd5`) uses `qcom_clk_set_flags()` for `core_clk` and `mem_iface_clk`, toggling `CLKFLAG_RETAIN_PERIPH`, `CLKFLAG_RETAIN_MEM`, `CLKFLAG_NORETAIN_PERIPH` and `CLKFLAG_NORETAIN_MEM`. It also calls `qcom_clk_dump()` for diagnostics.

Donor clock provider:
- `drivers/clk/qcom/common.c`, blob `23ae982170be9b9c3bc61d838c7c241e62061dd3`, exports `qcom_clk_set_flags()`.
- `drivers/clk/qcom/clk-regmap.c`, blob `21102b2ceee13845264274e25dfd5196bb824012`, maintains a regmap-clock registry and supports per-clock `set_flags` operations.

Target:
- `drivers/clk/qcom/common.c`, blob `60d2a78d1395071fa344895d7e037f792f1e805b`, does not expose the donor helpers.
- `drivers/clk/qcom/clk-regmap.c`, blob `ce80db27ccf2af5f66ada93c02850d66af460994`, does not contain the donor regmap clock registry/set-flags implementation.

Do not add no-op helpers. Port the smallest provider API only after tracing which target clock objects need retention semantics, implementing matching callbacks and preserving CCF reference counts/runtime PM. The diagnostic dump can be treated separately from functional retention.

## Cross-stage blockers

- Stage C: GMU AOP/QMP packet channel remains blocked by shared AOSS message-RAM/IRQ ownership. GMU boot is not ready until one provider owns QMP/AOP and preserves existing AOSS services.
- Stage D: secure buffer / CP_PIXEL ownership is not closed. Do not enable secure GPU contexts.
- Stage E: MSM ION and legacy ABI are missing in target.
- Stage F: donor GMU user/kernel IOMMU contexts differ from target GMU SID 5 and target Adreno provider context-bank policy.
- Stage B: clock-retention provider API gap remains open.
- Firmware blobs, firmware hashes, TZ acceptance, HFI handshake, PDC/RSC behavior, GPU power sequencing and physical boot have not been tested.

## Required next gates

- [x] Confirm donor A630 firmware names and target DRM A630 firmware names.
- [x] Confirm target Beryllium ZAP DT path, PAS ID 13 and reserved-memory match with donor.
- [x] Confirm target MDT/PAS provider and target DRM loader pattern.
- [x] Confirm target GPUCC provider exists and clock-retention helper API is absent.
- [ ] Port/adapt target DRM ZAP MDT/PAS sequence into KGSL with bounded cleanup/shutdown and exact ROM firmware verification.
- [ ] Port GMU block parser, memory layout, SQE/GMU loading and firmware-version checks.
- [ ] Close Stage C QMP/AOP and Stage F GMU SMMU context contracts.
- [ ] Implement functional clock-retention provider callbacks, not stubs.
- [ ] Validate regulators, interconnect votes, OPP/devfreq, PDC/RSC sequencing, HFI response and suspend/resume.
- [ ] Physical POCO F1 GPU stress, thermal and recovery tests.

**Stage G remains PARTIAL.** ZAP/PAS has a proven source-level adaptation route and matching Beryllium reserved-memory DT, but KGSL/GMU implementation and hardware tests remain outstanding.
