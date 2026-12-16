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
| P2 v2.1 | 0x00dd9651 | 446385 | <62 0> | <321 0x20001> | 46f091ab0a75423c1f0d776afc1b0f27d06e051dad5ec2c360a6fb3acca44801 |
| MP v2.1 | 0x00f205b2 | 446385 | <69 0> | <321 0x20001> | 154b99ff64e0b3ab508f4857cafb03c3abeac5f6b8a8551221ff9d19b67dd41f |

All five entries are distinct. The same five identity tuples were also found in the original `boot.img`.

## Observed touchscreen nodes

Each FDT contains:
- Novatek at `/soc/i2c@a98000/novatek@62`, compatible `novatek,NVT-ts`, address `0x62`.
- FocalTech at `/soc/i2c@a98000/focaltech@38`, compatible `focaltech,focal`, address `0x38`.

This does not prove both controllers are populated or active on every device. Do not enable both unconditionally. Their reset/IRQ, regulators, panel association and active controller must be checked against the real hardware and downstream driver behavior.

## Porting decision

The current Linux 5.10 source commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903` has one Beryllium DTS target and that target is fixed to MP v2.1 identity. The five ROM FDTs are now available as local golden references, but they are not source DTS files. Do not manufacture five DTBs by changing only `qcom,board-id`/ `qcom,msm-id`.

The actual downstream 4.9 source DTS/DTI include hierarchy and panel/touch implementation are still needed to safely port the five variants. The upstream Beryllium DTS is only a baseline and explicitly has limited initial hardware coverage; it is not a substitute for the ROM's downstream device tree.

## Build/package gate

- [x] Extract and hash five ROM FDT goldens.
- [x] Verify board/MSM identity tuples and cross-check original boot image.
- [x] Record shared NVT/FTS touchscreen nodes.
- [ ] Port common downstream Beryllium hardware description to Linux 5.10 bindings.
- [ ] Add five independently validated DTS targets, preserving each full identity tuple.
- [ ] Compare compiled DTBs semantically against each golden, including reserved memory, regulators, GPIO/pinctrl, display and touch.
- [ ] Build all kernel subsystems and validate root integration.
- [ ] Complete final source/build/DTB/installer audit.
- [ ] Only after all gates pass, create one TWRP/OrangeFox All-in-One recovery ZIP.
- [ ] Physical boot and hardware regression tests.

No flashable ZIP or device boot success is claimed by this record.
