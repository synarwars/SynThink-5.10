# DTB and KGSL focused continuation — 2026-12-17

## Latest completed base build

- Build #397: PASS — https://github.com/synarwars/SynThink-5.10/actions/runs/49972766709
- Build #397 compiled the pinned Linux 5.10.3 source and produced ARM64 kernel outputs plus DTB identity checks. It remains a CI compile result, not physical boot validation.
- New DTB profile-differentiation audit is being added to the build path. The next build will publish its report under `kernel/out/dist/beryllium-dtb-profile-audit.md`.

## DTB focus — current finding

The five board IDs/MSM IDs are known, and CI checks those identity tuples. However, the current generator derives P0 v2, P0 v2.1, P1 v2.1 and P2 v2.1 by copying the MP v2.1 DTS body and changing identity values; P0 v2 additionally gets three known SPMI/SMMU/GCC deltas. This is not a complete port of board-specific pinctrl, PMIC, reserved-memory, regulators, clocks, camera/peripheral wiring or panel/touch configuration.

The new audit normalizes identity properties and the known P0-only overlay, hashes the remaining DTS payloads, and reports groups with identical payloads. It is deliberately informational so the known-good compile is not hidden, but duplicate profiles are explicitly not considered hardware-complete or flash-safe.

Required next DTB work:
1. Extract the five exact Beryllium FDTs from the ArrowOS 13 boot image and retain their SHA256 hashes.
2. Decode and compare each golden FDT's reserved-memory ranges, PMIC/pinctrl, regulators, clocks, GPIOs, interrupts, active DSI panel and touch-controller nodes.
3. Replace the clone-based DTS generator with real shared/common + board-revision wrappers and reviewed per-board deltas. Do not import vendor-only downstream include files verbatim into upstream-style 5.10.
4. Compile all five resulting DTBs; run FDT structural checks and semantic allowlist comparisons against the five ROM goldens.
5. Keep NVT/FTS and panel choices mutually exclusive per actual physical panel. Do not enable unknown touch nodes or gesture wake based only on board identity.
6. Confirm bootloader selection and boot each board/panel combination on matching hardware before release.

## KGSL focus — current finding

- rebaseexp KGSL donor is staged byte-for-byte in CI (105 files).
- Existing header inventory is a source-tree presence check only; it does not prove Linux 5.10 API compatibility.
- KGSL is intentionally disabled in the 5.10 build because the donor references downstream ION UAPI and other missing interfaces. DRM_MSM is not a replacement for the Qualcomm KGSL userspace ABI required by the ROM vendor graphics stack.
- A separate Linux 5.10.246 donor inventory found 22 missing external headers and a broad dependency set. It is a reference for API evolution, not a drop-in driver.
- The Aozora 4.9.337 source is the closest legacy Beryllium behavior/ABI reference; Akedore 5.4 and the 5.10.246 donor are intermediate API references.

Required next KGSL work:
1. Build a complete dependency map for the selected 105-file donor: Kconfig symbols, Makefile objects, headers, UAPI, tracepoints and Qualcomm helper APIs.
2. Reconcile the ION/DMA-BUF allocator and userspace UAPI first; do not stub or fake KGSL ioctl/device interfaces.
3. Port and compile core KGSL independently, then A6xx/Adreno 630 and GMU/HFI, then Beryllium power/DT/firmware.
4. Match GX/CX clocks, GDSC, regulators, GMU, SMMU/IOMMU, LLCC, interconnect/bus votes, RPMh and firmware names to ROM evidence.
5. Ensure KGSL and DRM_MSM do not claim conflicting GPU resources. Preserve the DSI display pipeline separately.
6. Enable CONFIG_QCOM_KGSL only after the complete dependency graph compiles and ABI checks pass; then test GPU probe, GMU firmware, reset/recovery, power collapse, thermal throttling, suspend/resume and vendor userspace on hardware.

## Release gate

No boot.img or recovery ZIP should be labelled ready until the exact boot header/ramdisk/DTB placement and matching board selection are validated. No "boot-safe" or "bug-free" claim is supported by CI compilation alone.

## Automated audit additions — 2026-12-17

- `.github/scripts/audit-beryllium-dtb-profiles.py` now hashes normalized board DTS payloads after removing identity-only properties and the known P0 v2 overlay. CI publishes the report in the build summary and diagnostic output.
- `.github/scripts/audit-kgsl-build-closure.py` inventories KGSL Kconfig dependency references and recursive Makefile/Kbuild object references against the pinned 5.10.3 source. CI publishes the report alongside the existing external-header audit.
- These audits are intentionally static and do not mark DTB profiles or KGSL complete. Their purpose is to expose missing source/contract work without hiding the green baseline compile or enabling an incomplete GPU driver.
- Latest audit-integrated build #407: PASS — https://github.com/synarwars/SynThink-5.10/actions/runs/49975195376. It produced the kernel core, five generated DTBs and diagnostic artifact (190,897,409 bytes); this is still CI-only, not device boot validation.
- Build #407 DTB profile audit found all five generated DTS payloads identical after identity properties and the P0 overlay are removed. The generator currently clones the MP v2.1 payload; board-specific DTB work remains incomplete and must be based on the ROM golden FDTs.
- Build #407 KGSL closure scan reported one missing Kconfig symbol (`MSM_SUBSYSTEM_RESTART`) and a false-positive composite object (`msm_kgsl.o`). The audit parser was corrected in commit `568ac24e98d337195d5346e189ea133a31ac843b` to recognize composite Kbuild targets and continued Kconfig expressions; its next CI run must verify the corrected counts.
- Latest repository commit: `568ac24e98d337195d5346e189ea133a31ac843b`. The follow-up CI run is expected from this push.


## KGSL follow-up: subsystem restart dependency

The pinned Linux 5.4.302 Akedore reference defines `MSM_SUBSYSTEM_RESTART` as a real Qualcomm subsystem-restart framework option. It selects `MSM_PIL` and `QCOM_QMI_HELPERS`; the KGSL donor's Kconfig selects it. The pinned Linux 5.10.3 target does not declare this symbol in `drivers/soc/qcom/Kconfig`, and the target tree does not contain the legacy `include/soc/qcom/subsystem_restart.h` or the corresponding downstream SSR implementation at the expected paths.

This is not a harmless Kconfig spelling mismatch. The framework covers remote-subsystem lifecycle, notification and recovery contracts used by Qualcomm downstream clients. Do not add a dummy Kconfig declaration or empty header to silence the audit. The next KGSL port stage must either:
- port the coherent SSR/PIL/QMI helper framework with its required headers, sources, trace events and device-tree bindings, adapting Linux 4.9/5.4 APIs to the exact 5.10 tree; or
- prove from the complete KGSL donor call graph that the selected KGSL configuration can be built without SSR, and remove the dependency only through a reviewed patch series.

The next audit commit recognizes composite Kbuild targets so `msm_kgsl.o` is not incorrectly reported as a missing `msm_kgsl.c`; the corrected scan is being re-run in build #410.


## Build #410 evidence review

- Build #410 completed successfully at commit `568ac24e98d337195d5346e189ea133a31ac843b`: https://github.com/synarwars/SynThink-5.10/actions/runs/50049632755
- The build compiled the pinned Linux 5.10.3 ARM64 kernel and generated all five named Beryllium DTBs. The DTB matrix audit passed all five board/MSM identity tuples and isolated the P0 v2 SPMI/SMMU/GCC deltas. It explicitly does not prove panel/hardware-node correctness or physical boot.
- Compiler inventory: 63 warning lines, 0 errors (55 unused-code, 7 deprecated-API, 1 other). These remain visible and unsuppressed.
- KGSL external-header inventory: 12 of 94 referenced kernel-style headers are absent in the pinned target. Missing contracts include RPMh regulator levels, QMP mailbox, KGSL userspace headers/UAPI, ION UAPI, secure-buffer helpers, minidump, boot stats, performance helpers and subsystem restart. KGSL remains intentionally unbuilt/disabled.
- LZ4 v1.10.0 is pinned and structurally audited only. No upstream userspace LZ4 files were copied into the kernel; kernel stream/work-memory APIs and PREBOOT decompression remain unchanged.
- The diagnostic artifact contains Image, Image.gz, vmlinux, config, five DTBs and audit reports. It does not contain a boot.img or recovery ZIP.

## CI artifact audit visibility fix

Commit `d6a242818bc3fbf07857123de92b8df0f5545cec` adds both `beryllium-dtb-profile-audit.md` and `kgsl-build-closure-audit.md` to the diagnostic artifact copy list. They were already printed to the Actions summary, but were omitted from the downloadable diagnostic ZIP. The next build verifies both reports are packaged.


## Reserved-memory port — extracted ROM golden FDTs

The original ROM audit artifact `16940603745` was recovered and the five actual Beryllium DTBs were re-inspected. The ROM's `removed_region` is `0x85fc0000 + 0x4940000`, ending at `0x8a900000`. The earlier 5.10 tree's split AOP/CMD-DB/SMEM/TZ reservations totalled `0x4b40000` because TZ was `0x4900000`; this over-reserved 2 MiB. The correct TZ size is `0x4700000`.

Commits:
- `8fc209a` adds an idempotent DTS port script that restores the ROM's fixed carveout pool types and adds dynamic ADSP/QSEE TA/secure-SP/secure-display/mem-dump/CMA pools plus splash, ramoops and ramdump framebuffer reservations.
- `fcf4946` adds a source audit for 22 fixed regions and six dynamic pools.
- `3a0ffac` and `dc174f7` correct the audit to inspect inherited SDM845 nodes and combine their Beryllium overlay properties.
- `0ba2cdb` runs the memory-map port and audit before DTB generation.
- `7a80dda` integrates the new audit into CI and its downloadable artifact.

The audit is intentionally strict. If the fixed ranges, pool compatibles or dynamic sizes do not match the golden manifest, the build stops before compiling a DTB. Root compatible/model and the panel/touch alternatives remain separate unresolved contracts. The next build must prove the DTS parses, all five generated DTBs retain the expected memory map, and the report is packaged; no device boot is claimed.


## Additional GUA Linux 4.9 reference — P2 identity conflict

The separate supplied `boot-4.9-gua.img` was unpacked and its five appended FDTs were inspected directly. Its P2 v2.1 FDT reports board-id `0x3e` (MSM `0x141/0x20001`), while the independently audited ArrowOS 13 boot image reports P2 v2.1 as board-id `0x44`. The GUA reference's P0 v2, P0 v2.1, P1 v2.1 and MP v2.1 identities are `0x3c/0x20000`, `0x3c/0x20001`, `0x3d/0x20001` and `0x45/0x20001`.

Both P2 identities are now represented as separate generated DTBs: `p2-v2.1` (ArrowOS `0x44`) and `p2-v2.1-gua` (GUA `0x3e`). The build must not guess which P2 identity the target bootloader selects. The physical device's selected FDT/board tuple remains the final discriminator.

The five GUA golden FDTs also show the same normalized hardware payload across P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1 after root identity fields are excluded; P0 v2 is the only distinct profile and retains the expected revision-specific differences. This independently supports shared DTS payloads for the four v2.1 variants, but does not prove 5.10 driver compatibility or physical boot.

Reference FDT SHA-256:
- GUA P2 v2.1 (board-id 0x3e): `46f091ab0a75423c1f0d776afc1b0f27d06e051dad5ec2c360a6fb3acca44801`
- GUA P1 v2.1 (board-id 0x3d): `ed8f893d31c337fd2259cf5964fdca9e67e36d83bdd2a5c30c6f8d37eb06597a`
- GUA P0 v2 (board-id 0x3c, MSM rev 0x20000): `3a1a04250ebbefc4e8fd3d596f2d63c960dab18c6f4c3223c46ae11919e32010`
- GUA MP v2.1 (board-id 0x45): `154b99ff64e0b3ab508f4857cafb03c3abeac5f6b8a8551221ff9d19b67dd41f`
- GUA P0 v2.1 (board-id 0x3c): `092a780ee3903b55bc9ae47b8e53e9dbb80b12a198fe36ab9aa3aed8a463958c`

The source archive is an extracted CI artifact from run `50075288383`, artifact `17127220725`; this is a provenance record, not a permanent substitute for archiving the original boot image and FDT bytes.
