# Beryllium reference DTB audit

## Reference source

The reference binaries below were extracted from the user-provided
`twrp-beryllium-v3.7.0-A12-V2.img` recovery image.

- Image SHA-256: `fef60886063aef84fcb8251eb1b023d232998db901108d52bc3bb60a787e9eaa`
- The kernel payload is a gzip-compressed kernel followed by 17 concatenated raw FDT blobs (no `QCDT` table header); five identify as Beryllium.
- These are hardware references from the supplied recovery image, not a claim
  that the recovery image is the target ArrowOS boot image.

## Beryllium DTBs extracted

| Profile | `qcom,board-id` | `qcom,msm-id` revision | Size | SHA-256 |
|---|---:|---:|---:|---|
| P0 v2 | `0x3c` | `0x20000` | 474,780 | `7348aa5df45e1dbba11138c317b8bece3cc3734f80829e26c8ccee3a6aadd4fa` |
| P0 v2.1 | `0x3c` | `0x20001` | 474,702 | `e86b7dd8fa49c3b470eea91a407cb9cc910670d3026263264519373bd0ca4e05` |
| P1 v2.1 | `0x3d` | `0x20001` | 474,702 | `e266add25bb7f673d273a90be645f0950f24b133a77c34cd4886aa56e49fe42a` |
| P2 v2.1 (TWRP/GUA reference) | `0x3e` | `0x20001` | 474,702 | `34b49e51250d4c56e5713bf525f5c65e6b1e9c1f30f1f06ea035bbd9931996a2` |
| MP v2.1 | `0x45` | `0x20001` | 474,702 | `44a53e81ff817a02c77a9e3155c8abb8b097e081e1421a11906d55b17df9a9ad` |

The ArrowOS reference profile retained by the build framework uses P2
`board-id 0x44`. The supplied TWRP image instead identifies its P2 profile as
`0x3e`. Both identities are preserved in the single recovery package:
`0x44` selects the ArrowOS P2 DTB and `0x3e` selects the TWRP/GUA P2 DTB.
Do not collapse these into one guessed P2 identity.

## Hardware findings

- All five reference DTBs contain the Adreno 630 KGSL, GMU, KGSL-IOMMU and
  KGSL-HYP nodes, including the GPU memory carveout.
- The PMI8998 WLED backlight controller is present at the 0xd800/0xd900
  register windows with OVP and short-circuit interrupts. The 5.10 build ports
  this to its native `qcom,pmi8998-wled` binding and enables the WLED driver.
- The active display in this supplied TWRP DTB is Tianma NT36672A. An EBBG
  FT8719 display node is also present but is not marked active.
- The active Novatek touchscreen node is present. A FocalTech node is also
  present in the legacy reference tree; its presence alone does not establish
  that it is the correct active controller for every handset.
- The five reference DTBs have the same principal hardware-node payload apart
  from root model/board identity. P0 v2 additionally carries the three
  board-specific AHB/SMMU/GCC deltas retained by the generator.

## Build integration

- The KGSL GPU/GMU/IOMMU overlay is applied to all six packaged 5.10 board
  profiles, not just the former GUA test profile.
- The installer chooses one DTB from the recovery's live
  `qcom,board-id` and `qcom,msm-id`; it refuses unknown identities.
- The generic 5.10 DTS selects Tianma NT36672A to match the active display in
  the supplied TWRP reference. The EBBG FT8719 driver is built as a capability,
  but an EBBG-specific active DTS profile is not claimed as validated.
- Physical boot, panel/backlight, touch, KGSL rendering, suspend/resume and
  thermal behavior still require testing on the target handset.
