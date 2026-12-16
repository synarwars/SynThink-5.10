# KGSL Stage G — GPU clocks, regulators, GMU firmware and power sequencing audit

Date: 2026-12-16  
Target: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3)  
Beryllium donor: `umrsrn1318/akedore-neo@435c610eeec8938f69134a63e7723fdb9c8fe6ed` (Linux 5.4.302)

## Verdict

**Stage G source audit: PARTIAL; GPU/GMU integration remains BLOCKED. No KGSL, GPUCC, SCM, Kconfig, Kbuild or DTS source was modified.**

The target already has a basic SDM845 GPUCC provider, GPU/GX power domains, generic regulator framework, QCOM MDT loader and SCM PAS APIs. However, the target GPUCC is materially smaller than the Beryllium 5.4 donor GPUCC, and the KGSL A6xx GMU path depends on a complete set of clock, voltage-corner, reset, QMP mailbox, PDC/RSCC, HFI and firmware sequencing contracts. Presence of generic clock/SCM APIs is not proof that the donor GMU can operate.

## GPUCC provider delta

Target `drivers/clk/qcom/gpucc-sdm845.c` blob: `46916a7e932218c4fa70661790310158d33c09ff` (229 lines).  
Donor `drivers/clk/qcom/gpucc-sdm845.c` blob: `8a68ee8c2f5f2e7aa7555da4a3de1f3dacf65918` (846 lines).

The target provider exposes a limited clock set, including CXO, CX GMU clock, GMU source and PLL1, and two GPU power domains (CX/GX). The donor adds a much larger SDM845 GPUCC contract:
- VDD regulator classes and voltage-corner tables for GX and CX;
- GPU PLL0/PLL1 output paths and GX GFX3D clock source/branch;
- additional CX/GX GMU, ACD, APB, SNOC-DVM and VSENSE clocks;
- GPUCC reset map and reset-controller wiring;
- clock rate-to-voltage-corner voting and SoC-specific frequency tables.

The target file does not contain an equivalent donor-sized VDD/clock/reset implementation. A donor GPUCC file copy is not safe: it must be reconciled with the target's clock-regmap API, regulator framework, GPUCC binding IDs, reset IDs, power-domain ownership and other SDM845 consumers. The earlier clock-retention provider audit also remains open: target lacks the donor's full `qcom_clk_set_flags` / `clk_regmap_ops.set_flags` contract.

## GMU / firmware / power dependencies

Donor `drivers/gpu/msm/adreno_a6xx_gmu.c` blob: `f0ff690c00ebd9608cdcb22a29a9627849d46c77` (3,541 lines).  
Donor `drivers/gpu/msm/adreno_a6xx.c` blob: `d2da0b05a2cc136e182ed8c75ffc89c3afa72dd5` (2,815 lines).

The donor GMU implementation contains:
- AOP QMP mailbox packet usage (`linux/mailbox/qmp.h`), which is not provided by the target AOSS QMP implementation; see Stage C ownership audit.
- GMU user/kernel IOMMU contexts and memory windows.
- PDC sequencer microcode, TCS/RSCC low-power configuration and GMU reset/start/stop sequence.
- HFI initialization and firmware response handshakes.
- GMU firmware and ZAP shader loader interactions.
- CX/GX regulator and clock sequencing, power-domain interactions, retention, idle and suspend/resume handling.
- Fault snapshots and explicit timeout/error paths.

The target has generic MDT/PAS support:
- `drivers/soc/qcom/mdt_loader.c` blob `24cd193dec55053ef3cf30e5136690dd0500bfa7` exports `qcom_mdt_get_size`, `qcom_mdt_load` and `qcom_mdt_load_no_init`.
- `drivers/firmware/qcom_scm.c` blob `6f431b73e617d8a6446b94af7dc77f1bc8082790` exports PAS init-image, memory-setup, auth-and-reset and shutdown calls.

These APIs may support replacing the donor's subsystem-restart/PIL ZAP loader, but only after verifying the exact firmware image names, MDT segment layout, PAS peripheral ID, reserved-memory base/size/alignment, memory ownership and shutdown behavior. The firmware payload's presence in a ROM image does not prove its PAS ID or memory layout. Do not guess a ZAP carveout size or authenticate firmware into an arbitrary region.

## DT / power sequencing constraints

The target common SDM845 DTS contains the Adreno 630 node, GPU SMMU reference, GPUCC clock references, CX/GX power domains, GMU node and OPP table. The exact Beryllium board-selected DTB and all inherited/overridden properties still need reconciliation against the actual Arrosos13 ROM DTB.

Before any clock or GMU source port, validate:
1. GPUCC clock IDs and rates against the donor's KGSL clock names and the actual target clock provider.
2. CX/GX regulator supply names, voltage corners, load votes, enable order and rollback.
3. GPUCC reset IDs and reset sequencing; no duplicate reset ownership between KGSL, GMU and clock provider.
4. GMU resource names/offsets, wrapper/PDC/RSCC register windows, interrupts and power-domain dependencies.
5. QMP AOP channel, shared-memory/IRQ ownership and mailbox packet protocol, closed under Stage C.
6. ZAP MDT ELF program headers, PAS ID, reserved-memory size and SCM ownership transitions, closed with Stage D.
7. GMU IOMMU context and firmware DMA windows, closed under Stage F.
8. HFI version, firmware ABI, timeout/recovery and cold/warm boot sequencing.
9. Suspend/resume, retention, thermal throttling and GPU reset recovery.

## Stage G status

- [x] Target GPUCC and donor GPUCC source sizes/API surface compared.
- [x] Missing donor VDD voltage-corner, PLL/GFX3D, clock/reset provider capabilities identified.
- [x] Donor A6xx GMU QMP/PDC/RSCC/HFI/power dependencies inventoried.
- [x] Target MDT loader and SCM PAS APIs confirmed present.
- [ ] Donor GPUCC port plan reconciled against target clock IDs, regulator and reset providers.
- [ ] Clock-retention helper/provider gap closed.
- [ ] QMP AOP transport ownership and GMU mailbox channel closed (Stage C).
- [ ] ZAP MDT/PAS ID, firmware segments, reserved memory and secure ownership proven (Stage D).
- [ ] GMU IOMMU context and DMA windows proven (Stage F).
- [ ] Complete HFI/GMU power sequence adapted and compiled.
- [ ] Hardware validation: cold boot, GPU load, idle/retention, thermal throttling, suspend/resume and recovery.

## Decision / next framework

Do not import the donor GMU or GPUCC wholesale and do not enable KGSL while these providers are unresolved. Stage G remains source-audit partial. Next framework: Stage H — SDE/DSI/display ownership, panel and Android HWC/DRM ABI. KGSL GPU bring-up remains blocked by Stages C, D, E, F and G.
