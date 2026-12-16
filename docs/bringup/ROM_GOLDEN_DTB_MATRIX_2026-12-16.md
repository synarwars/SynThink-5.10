## Runtime custody correction — 2026-12-16 18:05 UTC

The table and SHA-256 values above are retained as the prior extraction record. The extracted golden FDT binary files under the previously recorded `/mnt/data/SynThink-5.10/golden/boot-working/` path are not present in the current continuation runtime. Only the Build #311 artifact files are currently mounted locally. Treat the hashes/identity tuples as historical evidence, not as proof that the raw golden FDT blobs are presently available for semantic DTB diff. Restore the original private boot images and re-extract/re-verify the five FDT blobs before claiming semantic parity.
# ROM golden DTB matrix — 2026-12-16

## Source and handling

The five reference FDT blobs were extracted byte-for-byte from the user-supplied `boot-working.img` and cross-checked against `boot.img`. The source images remain local and are not committed. Extracted read-only reference files are kept in the working directory at `/mnt/data/SynThink-5.10/golden/boot-working/`.

The extraction accepted FDT magic only when the big-endian FDT total-size field fit inside the image. Root properties were parsed from the FDT structure block. Hashes cover the complete FDT blobs.

## Verified Beryllium variants

| Variant | Offset in boot-working.img | Size | qcom,board-id | qcom,msm-id | SHA-256 |
|---|---:|---:|---:|---:|---|
| P0 v2 | 0x00eb35b3 | 446463 | <60 0> | <321 0x20000> | 3a1a04250ebbefc4e8fd3d596f2d63c960dab18c6f4c3223c46ae11919e32010 |
| P0 v2.1 | 0x00f8d563 | 446385 | <60 0> | <321 0x20001> | 092a780ee3903b55bc9ae47b8e53e9dbb80b12a198fe36ab9aa3aed8a463958c |
| P1 v2.1 | 0x00e46602 | 446385 | <61 0> | <321 0x20001> | ed8f893d31c337fd2259cf5964fdca9e67e36d83bdd2a5c30c6f8d37eb06597a |
| P2 v2.1 | 0x00dd9651 | 446385 | <68 0> (0x44) | <321 0x20001> | 46f091ab0a75423c1f0d776afc1b0f27d06e051dad5ec2c360a6fb3acca44801 |
| MP v2.1 | 0x00f205b2 | 446385 | <69 0> | <321 0x20001> | 154b99ff64e0b3ab508f4857cafb03c3abeac5f6b8a8551221ff9d19b67dd41f |

All five entries are distinct. The same five identity tuples were also found in the original `boot.img`.


## Board identity correction — user-confirmed values

The user has explicitly confirmed the five board/revision pairs as: P0 v2 `(0x3C, 0x20000)`, P0 v2.1 `(0x3C, 0x20001)`, P1 v2.1 `(0x3D, 0x20001)`, P2 v2.1 `(0x44, 0x20001)`, MP v2.1 `(0x45, 0x20001)`. The first value is `qcom,board-id[0]`; the second is the board revision encoded in `qcom,msm-id[1]` (the `qcom,msm-id` tuple also includes SoC ID `0x141`). This corrects the earlier P2 value `0x3E`; P2 must be `0x44`, not `0x3E`. The verification script has been updated to require `qcom,board-id = <0x44 0>` and `qcom,msm-id = <0x141 0x20001>` for P2 v2.1.

## Observed touchscreen nodes

Each FDT contains:
- Novatek at `/soc/i2c@a98000/novatek@62`, compatible `novatek,NVT-ts`, address `0x62`.
- FocalTech at `/soc/i2c@a98000/focaltech@38`, compatible `focaltech,focal`, address `0x38`.

This does not prove both controllers are populated or active on every device. Do not enable both unconditionally. Their reset/IRQ, regulators, panel association and active controller must be checked against the real hardware and downstream driver behavior.

## Porting decision

The current Linux 5.10 source commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903` has one Beryllium DTS target and that target is fixed to MP v2.1 identity. The five ROM FDTs are now available as local golden references, but they are not source DTS files. Do not manufacture five DTBs by changing only `qcom,board-id`/ `qcom,msm-id`.

A matching Linux 4.9.337 downstream reference has now been located at `https://github.com/khwonz/android_kernel_xiaomi/tree/beryllium`, branch head `feec8c889fa0e950815dd8d73c91e167e80e1d2e`. Its root Makefile identifies VERSION=4, PATCHLEVEL=9, SUBLEVEL=337. This is useful as a read-only technical reference, not a source tree to copy wholesale into SynThink.

The 4.9.337 reference contains the exact five board wrapper sources:
- `beryllium-p0-v2.dts`
- `beryllium-p0-v2.1.dts`
- `beryllium-p1-v2.1.dts`
- `beryllium-p2-v2.1.dts`
- `beryllium-mp-v2.1.dts`

Those wrappers include revision-specific `sdm845-v2.dtsi` / `sdm845-v2.1.dtsi`, the vendor SDE display description, per-board pinctrl and chained Beryllium common DTSI files. The 4.9 reference has board-specific touch/panel overlays, power rails, camera sensor descriptions, storage/USB, charging and other vendor nodes. These are the correct technical comparison inputs for the port, but they use downstream Qualcomm bindings and node names that are not source-compatible with the upstream-style 5.10 tree. Port each behavior into 5.10 bindings and validate it; do not copy the 4.9 DTS hierarchy verbatim or simply alter IDs.

The 4.9 reference's Beryllium DTS Makefile enumerates the same five variant names found in the ROM FDT matrix. This resolves the prior source-reference gap, but the actual 5.10 port and semantic parity work remain outstanding.

## Build/package gate

- [x] Extract and hash five ROM FDT goldens.
- [x] Verify board/MSM identity tuples and cross-check original boot image.
- [x] Record shared NVT/FTS touchscreen nodes.
- [x] Locate a matching Linux 4.9.337 Beryllium downstream reference and identify its five board wrapper sources (reference only).\n- [ ] Port common downstream Beryllium hardware description to Linux 5.10 bindings.
- [ ] Add five independently validated DTS targets, preserving each full identity tuple.
- [ ] Compare compiled DTBs semantically against each golden, including reserved memory, regulators, GPIO/pinctrl, display and touch.
- [ ] Build all kernel subsystems and validate root integration.
- [ ] Complete final source/build/DTB/installer audit.
- [ ] Only after all gates pass, create one TWRP/OrangeFox All-in-One recovery ZIP.
- [ ] Physical boot and hardware regression tests.

No flashable ZIP or device boot success is claimed by this record.
