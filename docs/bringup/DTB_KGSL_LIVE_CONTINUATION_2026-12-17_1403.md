# DTB + KGSL live continuation — 2026-12-17 14:03 UTC

## Latest repository actions

- Previous source commit: `726c73c4c54c1c358b8c0e291d0f4531c3a11216` — fixes the P2 v2.1 generated board identity to ROM-golden `board-id 0x44` (decimal 68).
- Documentation reconciliation commit: `2039747a0c7ad191f7a4ca024568309865dc13d8` — updates `docs/bringup/BERYLLIUM_DTB_MATRIX.md` to distinguish the ROM-golden identity from the older downstream table value.
- Build #421: https://github.com/synarwars/SynThink-5.10/actions/runs/50069851715
- At 14:03 UTC, build #421 had completed checkout, pinned compiler/toolchain setup, LZ4 v1.10.0 audit, and byte-preserving staging of all 105 rebaseexp donor files. Kernel core + DTB compilation was still running. No compile result is claimed yet.

## DTB current state

- Five Beryllium board profiles remain in the build matrix.
- P2 v2.1 generator and verifier correction is committed in #421's source commit.
- ROM-golden identity tuple is the authority; older public downstream table records P2 as decimal 62, while the supplied ROM golden FDT records decimal 68 / `0x44`. The generator and CI verifier now use the ROM-golden value.
- A green DTB identity check is necessary but not sufficient: profile bodies are still largely cloned from MP v2.1, with only the known P0 v2 SPMI/SMMU/GCC deltas. Do not claim full board hardware parity.
- Next DTB tasks: obtain/re-extract all five ROM golden FDTs; semantically compare reserved-memory, PMIC, pinctrl, regulators, clocks, GPIO/IRQ, camera, active DSI panel and touch nodes; port real per-board deltas; compile and compare all five; test bootloader selection and physical hardware.

## KGSL current state

- 105-file rebaseexp donor staging completed in build #421 without modifying donor files.
- The donor KGSL driver is not yet enabled or compiled.
- The verified Adreno ZAP path calls `subsystem_get()`; target 5.10.3 lacks the coherent SSR/PIL/QMI framework expected by the donor. Do not add dummy symbols or stubs.
- Next tasks: port a coherent SSR/PIL/PIL-loader/QMI dependency closure; reconcile ION UAPI and DMA-BUF contracts; reconcile SMMU/IOMMU, GMU/HFI, RPMh, regulators, clocks, GDSC, interconnect, LLCC, reserved memory and firmware; build/link KGSL separately; verify vendor userspace ABI; only then enable KGSL.
- Ensure KGSL and DRM/MSM do not claim conflicting GPU resources.

## Release and compatibility gates

- Linux 5.10 on a Linux 4.9-based ROM requires matching vendor userspace ABI, DT/firmware contracts and boot image layout; kernel version alone does not guarantee compatibility.
- LZ4 v1.10.0 has passed the workflow's source/API audit step; kernel decompressor/stream interfaces must remain compatible with the target kernel.
- No physical boot success, KGSL runtime success, Magisk/BakaSU runtime validation, or recovery-flashable ZIP is claimed.
- Do not package a flash ZIP until the exact POCO F1 boot header, ramdisk, DTB placement/selection, modules, firmware, installer backup/restore and recovery-script behavior are verified.
- Local working directory is not mounted in this execution session. Repository updates and audit records are committed to GitHub; no claim of local-directory synchronization is made.

## Next action

Continue from build #421's actual result, fix source/build failures rather than hiding warnings, and keep each substantive DTB/KGSL port stage with its audit evidence in GitHub.
