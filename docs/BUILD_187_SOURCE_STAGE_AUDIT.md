# Build #187 and source audit #467 — verified checkpoint

Date: 2026-12-16
Branch: `work/full-source-bootstrap`
Target: POCO F1 (beryllium), Linux 5.10.3, Arrosos13 Android 13 with Linux 4.9 vendor/boot environment.

## CI results

- Build #187: [run 49697748464](https://github.com/synarwars/SynThink-5.10/actions/runs/49697748464) — **SUCCESS**.
- Source Audit #467: [run 49697748383](https://github.com/synarwars/SynThink-5.10/actions/runs/49697748383) — **SUCCESS**.
- Build artifact: `SynThink-5.10-beryllium-build-diagnostics`, ID `16954341472`, size 150,097,458 bytes; uploaded ZIP SHA-256 `7e928cfbe7f41cbbd69ebf136d135bccfc9ea9cb9d98017f02fccaae6c5ca33e`.
- Source audit artifact: `SynThink-5.10-GPU-ABI-source-audit`, ID `16953941874`.
- Build log confirms the diagnostics collector copied `vmlinux`, the generated Beryllium DTB and resolved kernel config, then uploaded seven diagnostic files. The build workflow did not generate `Image.gz`.
- Source audit checked the pinned Linux source, AnyKernel3 and BakaSU gitlinks, kernel structure and KGSL/ION audit scripts, ROM/firmware audit tools, required documentation/workflows, Python syntax and recursive submodule state.

## What this proves

- The current source-stage build job completed successfully and uploaded its diagnostic artifact.
- The pinned source/submodule and audit-tool structure passed the source audit.
- This is a compile/source-integrity checkpoint only. It does **not** prove a physical boot, Android userspace compatibility, graphics acceleration, panel/touch operation, charging, camera, suspend/resume, root grant or performance.

## Current engineering status

### Passed / recorded
- Linux 5.10.3 pinned source and recursive submodules.
- `vmlinux` and Beryllium DTB source-stage build #187.
- Source Audit #467.
- Build #185 generated-DTB identity and internal reserved-memory overlap checks; ROM/firmware ownership and exact bootloader-selected FDT remain open.
- LZ4 v1.11.1 host CLI audits #7 and #8 pass; kernel in-tree LZ4 remains intentionally unchanged.
- BakaSU v4.2.0-rc3 is pinned and prepared for Manual Hook; release-source hook gaps and runtime root remain open.
- Android ext4, Binder, PSI/memcg/zRAM prerequisites and CPUFreq frameworks are selected in the inspected resolved config; runtime behavior remains untested.

### Blocked / not yet proven
1. **GPU / display:** Arrosos13 expects legacy KGSL/SDE and ION interfaces. DRM/MSM is not assumed to be a drop-in replacement. KGSL Stage B provider audit is partial; clock-regmap API/lifetime, MSM QMP/AOP mailbox ownership, secure VMID assignment, SMMU context banks, ION compat and A630 ZAP reserved-memory remain open. No KGSL source is imported.
2. **Touch:** NVT driver selection does not prove the ROM `novatek,NVT-ts` binding, firmware or runtime probe. FocalTech `focaltech,focal` vendor driver and notifier integration are not yet ported. Confirm actual panel/controller variant before enabling both.
3. **Thermal / power:** Qualcomm TSENS provider and calibrated channels, cooling maps, PMIC charger/gauge, Type-C PMIC and charging path remain unresolved.
4. **USB:** Host/dual-role, QMP PHY, role-switch/extcon, data transfer and OTG need exact provider/DTS closure and runtime tests.
5. **Camera / multimedia:** Sensor-to-CCI/CSIPHY/CSID/ISP/ICP, firmware, Venus/FastRPC and audio/ADSP chains are not proven by generic V4L2 config.
6. **Memory / stability:** PSI/memcg/zRAM config is not proof of lmkd behavior, swap stability or stutter reduction. Need pressure, reclaim, suspend/resume and workload tests.
7. **Root:** BakaSU Manual Hook needs reviewed hook call-site integration and manager/root-grant test. Magisk is a separate ramdisk/boot-image test.
8. **Boot chain:** Actual board revision, appended FDT, reserved-memory firmware ownership, boot image/DTBO layout and recovery rollback are not closed.
9. **Physical boot:** NOT TESTED. No flash or partition write is authorized by this checkpoint.

## Next work order

1. Continue KGSL Stage B with a provider-by-provider contract: MSM QMP mailbox versus AOSS QMP resource ownership; clock-regmap registry and teardown semantics; SMMU context-bank mapping; secure-buffer/VMID API; legacy ION and 32-bit compat.
2. Resolve A630 ZAP MDT program-header load span and compare it to reserved-memory/firmware ownership before any DTS reservation.
3. Only after those providers close, prepare a minimal isolated KGSL/A630 compile patch. Keep SDE/display as a separate stage and never bind DRM Adreno and KGSL to the same GPU node.
4. In parallel, continue exact TSENS/PMIC/USB and FTS/NVT binding audits from the Arrosos13 vendor tree.
5. Keep `Image.gz`, boot.img repackaging and flashable ZIP deferred until static boot-critical blockers have evidence-based dispositions and rollback is verified.

## Safety / acceptance rule

Never label a subsystem PASS because its Kconfig symbol exists or because `vmlinux` links. Require source/API/DTS/firmware closure, then physical device logs and functional tests. Keep the original boot image and firmware untouched until a controlled, reversible device test is ready.
