# Beryllium board identity and reserved-memory audit

Last updated: 2026-12-15

## Objective

Close the POCO F1 board/bootloader DTB contract before any image packaging or physical boot. Target remains the Arrosos13 Android 13 ROM with Linux 4.9.337 vendor environment and ext4 first-stage system mounts. This is a static source audit; no device memory layout is accepted without matching bootloader/ROM evidence.

## Confirmed evidence

- The supplied Arrosos13 `boot-4.9-gua.img` contains a Beryllium P2 v2.1 DTB candidate with board ID `(69, 0)` and MSM ID `(321, 0x20001)`.
- The generated Linux 5.10.3 Beryllium DTB in Build #165 reports the same board ID and MSM ID, and its FDT bounds/identity checks passed.
- The separate `boot.img` candidate contains a generic SDM845 QRD DTB. It is not the correct board DTB to assume for Beryllium.
- The ROM scan also found other appended Beryllium DTB candidates with board IDs `0x3e`, `0x3d`, and `0x3c`. The handset's actual selected board/revision is still unknown.
- The ROM boot ramdisk declares system, system_ext and vendor as ext4 first-stage mounts. This is ramdisk configuration evidence, not proof of the live partition map or successful runtime mounts.

## XBL reserved-memory finding

The current build patch `patches/beryllium/0002-match-xbl-reservation-to-vendor-dtb.patch` changes the shared SDM845 node from:

- old generic range: `0x85e00000 + 0x00100000` (1 MiB)
- Beryllium target range: `0x85d00000 + 0x00200000` (2 MiB)

The resulting range is contiguous after the existing hyp reservation ending at `0x85d00000`, and ends at `0x85f00000). This matches the newer Beryllium firmware reservation described by an upstream 2026 Linux patch: Xiaomi's later XBL needs one additional MiB below the older 1 MiB region. The upstream Beryllium-specific implementation deletes the generic XBL node and adds a 2 MiB `xbl-mem@85d00000` node in the Beryllium common DTSI.

References:
- https://android.googlesource.com/kernel/common/+/9d508827c7939242e8ed6b06f66aa87d9f7ea832/arch/arm64/boot/dts/qcom/sdm845.dtsi
- https://lkml.iu.edu/hypermail/linux/kernel/2609.1/20461.html
- https://linux.googlesource.com/linux/kernel/git/bpf/bpf-next/+/refs/heads/master/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi

## Important scope limitation

The existing patch edits the generic `arch/arm64/boot/dts/qcom/sdm845.dtsi` reservation. The upstream Beryllium fix applies the override in the device-specific Beryllium common DTSI. Before expanding this patch, review whether the same device-specific override pattern can be used in the pinned 5.10.3 tree, so unrelated SDM845 boards are not silently affected. Do not change it without checking include order, label references, and the final flattened DTB.

The XBL match is one carveout only. It does not close the remaining TrustZone/QSEE, AOP, SMEM, RMTFS, camera, IPA, ADSP, WLAN, modem, Venus, CDSP, MBA, SLPI, SPSS, framebuffer/splash, CMA and dynamic reserved-memory contracts.

## Gate matrix

| Check | Status |
|---|---|
| Beryllium board ID in selected ROM boot image | FOUND (P2 v2.1 candidate) |
| Generated Linux 5.10 DTB board/MSM identity | PASS (static FDT) |
| Physical handset board ID | UNKNOWN |
| Correct bootloader-selected appended DTB | NOT VERIFIED |
| XBL 2 MiB range | MATCHES newer Beryllium upstream reference |
| XBL patch placement device-specificity | REVIEW REQUIRED |
| Full reserved-memory range overlap audit | NOT COMPLETE |
| Firmware ownership / loader-size audit | NOT COMPLETE |
| CMA and framebuffer/splash contract | NOT COMPLETE |
| Physical boot / memory pressure test | NOT TESTED |

## Required next actions

1. Obtain the handset's actual board/revision and selected DTB evidence from the device or stock boot chain.
2. Compare every reserved-memory tuple between the exact Arrosos13 Beryllium FDT and the pinned 5.10.3 final DTB: base, size, alignment, no-map/reusable, compatible, labels and consumers.
3. Verify non-overlap and adjacency, including hyp/XBL/AOP/cmd-db/SMEM/TZ/QSEE/RMTFS and all remoteproc/media regions.
4. Reconcile modem/DSP/GPU firmware load spans and bootloader-owned splash/framebuffer memory.
5. Review the generic-versus-device-specific XBL patch placement before changing it.
6. Re-run DTB build, FDT identity checks, overlap checker and boot-compatibility artifact audit after any DTS patch.
7. Keep original boot and firmware partitions untouched; physical boot remains a later controlled test.

No kernel source, DTS, firmware or ROM partition was changed by this document.


## Build #165 actual DTB comparison — 2026-12-15

The Build #165 diagnostic artifact (ID 16942089491) was downloaded and its DTB parsed against the selected Arrosos13 MP v2.1 FDT candidate from Boot Compatibility Audit #7.

- Build #165 and the ROM selected candidate both report MSM ID (321, 0x20001) and board ID (69, 0). This confirms static identity match only.
- Build #165's actual DTB still contains the old XBL reservation `0x85e00000 + 0x100000`; it does **not** contain the newer ROM 2 MiB XBL range. The XBL patch was introduced after Build #165 and must not be reported as already verified.
- Build #165's actual DTB retains the removed-region split through `0x8ab00000`, while the ROM's single removed_region ends at `0x8a900000`; the 2 MiB endpoint difference remains unresolved.
- The current main build script now points the XBL patch at the repository-root `patches/beryllium/` directory. Build #168 and #169 failed before compilation because the previous script revision pointed at the wrong relative path. Build #170 is the first run using the corrected path; wait for its DTB artifact and parse the output before closing the XBL gate.
- The staging branch has a separate manual-only `vmlinux dtbs` workflow; it has not yet been dispatched to validate its independent framework.

Decision: board identity is statically matched; reserved-memory remains BLOCKED. The current XBL correction is pending Build #170 output and full carveout review. No physical board ID or bootloader-selected live FDT has been obtained.
