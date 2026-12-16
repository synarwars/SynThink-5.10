# Arrosos13 / Build #26 reserved-memory reconciliation

Last updated: 2026-12-15

## Scope and evidence

- Comparison source: Boot Compatibility Audit #7, run https://github.com/synarwars/SynThink-5.10/actions/runs/49653499413, artifact 16933861045.
- ROM candidate selected by MSM ID + board ID: Beryllium MP v2.1, board ID 0x45. This is a DTB identity match only; the physical phone's board ID has not been read.
- Kernel-side comparison: historical Build #26 Beryllium DTB, not a device-tested handoff.
- The parser reports 14 exact address+size matches, 5 cross-tree intersections with non-identical ranges, 5 ROM regions without exact Build #26 matches and 6 Build #26 regions without exact ROM matches.
- These are differences between two DTBs. Cross-tree intersections are not proof that two reservations collide at runtime. Runtime ownership depends on bootloader, firmware, memory map and the exact FDT actually passed to Linux.

## Exact findings

### Matching ranges

The following ranges have exact start and size matches: HYP, QSEECom, camera, IPS firmware, IPA GSI, GPU, ADSP, WLAN firmware, modem, Venus/video, CDSP, MBA, SLPI and SPSS. Names and compatible strings differ for several nodes, so address/size equality alone does not prove the consumers or no-map semantics are identical.

### XBL region discrepancy — BLOCKER

| Tree | Start | Size | End (exclusive) |
|---|---:|---:|---:|
| Arrosos13 ROM | 0x85d00000 | 0x200000 | 0x85f00000 |
| Build #26 | 0x85e00000 | 0x100000 | 0x85f00000 |

Build #26 covers only the upper 1 MiB of the ROM-declared 2 MiB range. The lower 1 MiB at 0x85d00000–0x85e00000 is not represented by an exact Build #26 reservation. Do not infer this is safe or harmless without bootloader/firmware ownership evidence.

### Removed-region discrepancy — BLOCKER

ROM declares one no-map range:
- Start 0x85fc0000
- Size 0x4940000
- End exclusive 0x8a900000

Build #26 splits the area into:
- 0x85fc0000 + 0x20000
- 0x85fe0000 + 0x20000 (qcom,cmd-db)
- 0x86000000 + 0x200000
- 0x86200000 + 0x4900000

These Build #26 ranges form a contiguous reservation from 0x85fc0000 through 0x8ab00000. This is 2 MiB larger than the ROM's removed_region endpoint (0x8a900000). The ROM's QSEECom range begins at 0x8ab00000, leaving a 2 MiB gap between the end of its removed_region and QSEECom; Build #26 reserves through that gap. This needs reconciliation against the exact bootloader memory map and firmware carveout definitions before modifying anything.

### ROM-only regions requiring explanation

| Region | Start | Size | no-map | Required investigation |
|---|---:|---:|---|---|
| continuous splash | 0x9d400000 | 0x2400000 | no | Boot splash / display handoff and whether the 5.10 DRM/DPU or future SDE path consumes it |
| ramdump framebuffer | 0xaf000000 | 0x1000000 | yes | Crash/ramdump ownership and whether the region must remain reserved |
| ramoops | 0xb0000000 | 0x400000 | no | Persistent crash log/ramoops availability and boot-time ownership |

Do not simply copy these nodes. First identify the firmware and kernel consumers and whether the memory is available on the actual hardware revision.

### Build-only RMTFS region

Build #26 declares:
- Start 0xf6301000
- Size 0x200000
- Compatible qcom,rmtfs-mem
- no-map

The ROM selected FDT does not contain an exact matching reserved-memory entry in this comparison. Verify whether the ROM supplies RMTFS through a different FDT node, shared-memory service, bootloader reservation or firmware path. Do not remove or resize it without evidence.

## Required closure work

1. Obtain actual board ID / revision from the device or bootloader and confirm the bootloader-selected FDT.
2. Obtain the actual firmware/bootloader memory map, including XBL, HYP, QSEE, ADSP, modem, CDSP, SLPI, SPSS, Venus, GPU, splash, ramoops, ramdump and RMTFS.
3. Check every region's start, size, end, alignment, no-map/reusable flags, compatible, consumer phandle and firmware-loader expectations.
4. Prove there are no same-tree overlaps or unreserved firmware carveouts; distinguish intentional aliases/subranges from collisions.
5. Compare the exact appended FDT selected by the Arrosos13 boot chain against the generated 5.10 DTB and its overlays.
6. Only after the map is reconciled, prepare an isolated DT-only change and rerun DTB validation. No kernel source or DTB change is authorized by this report alone.

## Status

- [x] Static ROM/Build #26 range extraction and comparison completed.
- [x] Exact-match and non-identical-range counts recorded.
- [x] XBL 1 MiB start discrepancy identified.
- [x] Removed-region 2 MiB end discrepancy identified.
- [ ] Actual physical board ID confirmed.
- [ ] Bootloader/firmware memory map obtained.
- [ ] Splash, ramoops, ramdump and RMTFS ownership resolved.
- [ ] All ranges accepted against actual hardware.
- [ ] Device boot test.

**Decision:** reserved-memory gate remains BLOCKED. Do not change DT reserved-memory nodes, enable new secure memory consumers, or proceed to flashable packaging based on static DTB comparison alone.


## Candidate XBL correction on main — validation pending

Main branch now contains a reversible CI-only patch candidate that changes the XBL reservation from 0x85e00000 + 0x100000 to 0x85d00000 + 0x200000, matching the selected Arrosos13 MP v2.1 FDT range. It is not yet accepted: the physical board ID and bootloader memory map remain unverified, and the remaining removed_region/splash/ramoops/ramdump/RMTFS differences are still open. The patch is applied in the build workspace and does not change the pinned kernel submodule. Main build runs #173–#176 failed at patch-format validation before compilation; corrected validation builds #177–#180 are pending.


## Device-specific XBL patch revision — validation pending

The XBL candidate on main was revised to match the upstream Beryllium-specific pattern: the Beryllium DTS deletes the generic xbl_mem node and adds a board-local xbl-mem@85d00000 reservation (2 MiB). The shared sdm845.dtsi is left unchanged, avoiding a global change to unrelated SDM845 devices.

The lightweight main workflow beryllium-patch-check.yml now applies the NVT and XBL patches to the exact pinned Linux 5.10.3 source and checks that the generic SDM845 DTSI is unchanged. This checks patch applicability only, not compilation, DTB semantics, physical firmware ownership or boot. Full kernel builds are manual-dispatch only.


## Build #189 generated DTB reconciliation — 2026-12-16

The actual Build #189 DTB was extracted and compared with the Arrosos13 MP v2.1 FDT extracted from boot-compatibility artifact 16933861045. The XBL range now exactly matches: 0x85d00000 + 0x200000. Across all reserved-memory entries there are 15 exact start+size matches, 4 ROM entries without exact matches (removed-region, continuous splash, ramoops and ramdump framebuffer), and 5 kernel entries without exact matches (four split removed-region child reservations and RMTFS). Four cross-tree intersections are the split kernel ranges inside the ROM's removed-region aggregate.

The ROM removed-region aggregate ends at 0x8a900000; the kernel's split reservations extend through 0x8ab00000. The 2 MiB endpoint difference remains unresolved. ROM-only splash, ramdump framebuffer and ramoops, and kernel-only RMTFS ownership remain open. No same-tree overlaps were found in the extracted kernel reservation list. The actual physical board ID and bootloader-selected FDT remain unverified.

**Decision:** XBL mismatch is closed for Build #189's generated DTB only. The overall reserved-memory contract remains BLOCKED. Do not alter other ranges or flash a DTB until bootloader/firmware ownership is proven.


## Build #205 CMA configuration checkpoint — 2026-12-16

The Build #205 generated config confirms `CONFIG_CMA=y`, `CONFIG_DMA_CMA=y`, `CONFIG_CMA_SIZE_MBYTES=16`, `CONFIG_CMA_AREAS=16`. The Aozora Beryllium 4.9 donor `beryllium_defconfig` also uses `CONFIG_CMA_SIZE_MBYTES=16` (its `CMA_AREAS` is 7). Thus the configured CMA byte size matches the donor baseline; this does not validate the final Android bootargs, all reserved-memory overlaps, or future camera/ION/secure allocation demand.

Keep the 16 MiB setting unchanged until the full ION/CP_PIXEL, camera, display and multimedia heap inventory is complete. Do not increase CMA speculatively or overlap the existing modem, ADSP, CDSP, GPU ZAP, WLAN, TZ/HYP or other reserved regions. Final CMA size and bootargs must be tested against the exact ROM-selected DTB and allocation traces.
