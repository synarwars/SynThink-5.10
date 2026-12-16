# Build #180 generated DTB and config audit

Date: 2026-12-16  
Build: [Main Build #180](https://github.com/synarwars/SynThink-5.10/actions/runs/49677600669)  
Artifact: `SynThink-5.10-beryllium-build-diagnostics`, ID `16944228413`  
Source: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903`

## Artifact integrity and outputs

- Downloaded and inspected the actual Build #180 diagnostics ZIP.
- Files present: `sdm845-xiaomi-beryllium.dtb` (87,818 bytes), `kernel.config`, `build.log`, `modules.count`, `modules.list`, `source-commit.txt`, `SHA256SUMS`.
- The artifact checksum manifest validates the generated DTB; DTB SHA-256: `1d4fac086197410964e6602affea52c3f72915f7613ce4e276b745e7f7d05eae`.
- `modules.count` is **0** and `modules.list` is empty. This is a built-in-only configuration for selected drivers; it does not imply that all expected vendor drivers are present.
- No `Image.gz` is in the artifact, as requested.

## Confirmed generated-DTB changes

- The generated DTB contains `/reserved-memory/memory@85d00000` with `reg = <0 0x85d00000 0 0x200000>`. This proves the device-specific XBL candidate is present in the compiled DTB, not merely in a patch file.
- The generated NVT node is `novatek@62` with compatible `novatek,nt36672a`. This proves the candidate compatible change is present in this artifact; it does not prove that the physical touch IC is NT36672A or that probe/firmware/gestures work.
- UFS node `/soc@0/ufshc@1d84000` uses `qcom,sdm845-ufshc` and is `okay`; the QMP UFS PHY node is present and `okay`.
- DSI panel node is `tianma,nt36672a`; DSI controller and 10 nm PHY nodes are enabled in the generated tree.
- The main USB controller node is enabled with Qualcomm DWC3 and QUSB2/QMP USB3 PHY nodes in the tree.

## Remaining DT / memory caveat

- The XBL range now matches the selected Arrosos13 MP v2.1 candidate range, `0x85d00000 + 0x200000`.
- This does **not** close the full reserved-memory contract. The ROM `removed_region` endpoint remains different from the aggregate/split reservations in the generated kernel DTB; see `RESERVED_MEMORY_RECONCILIATION.md`. ROM-only splash/ramdump/ramoops and kernel-side RMTFS ownership also remain to be reconciled.
- Physical board revision and the bootloader-selected FDT remain unknown. The MP v2.1 candidate match is static evidence only.

## Config audit: useful baseline and explicit blockers

Confirmed in generated `kernel.config`:

- Storage/filesystem: `CONFIG_SCSI_UFSHCD=y`, `CONFIG_SCSI_UFSHCD_PLATFORM=y`, `CONFIG_SCSI_UFS_QCOM=y`, `CONFIG_SCSI_UFS_CRYPTO=y`, `CONFIG_BLK_INLINE_ENCRYPTION=y`, `CONFIG_EXT4_FS=y`.
- Thermal/CPU: `CONFIG_QCOM_TSENS=y`, `CONFIG_THERMAL=y`, `CONFIG_CPU_FREQ=y`, schedutil governor selected.
- Display: `CONFIG_DRM_MSM=y`, DSI enabled. This is the upstream DRM/MSM DPU path, not the Arrosos13 vendor KGSL/SDE ABI.
- Memory: generic `CONFIG_ION=y` and system heap are enabled, but this does not establish compatibility with the ROM's legacy Android ION ioctl/structure ABI.
- USB: `CONFIG_USB_DWC3=y`, `CONFIG_USB_DWC3_QCOM=y`, `CONFIG_USB_DWC3_GADGET=y`, Type-C and USB role-switch frameworks are selected; however `CONFIG_USB_DWC3_DUAL_ROLE` is not set and `CONFIG_USB_DWC3_HOST` is not set in this generated config. Host/data-role and charging/role-switch behavior need a focused closure audit.
- Touch: `CONFIG_TOUCHSCREEN_NT36XXX=y`; `CONFIG_TOUCHSCREEN_EDT_FT5X06` is not set. No FocalTech vendor FTS driver is present in this target build.
- No `CONFIG_QCOM_KGSL` driver is present in the config; the Android vendor KGSL interface remains a major userspace compatibility blocker.
- No BakaSU KSU config is enabled in this artifact; Magisk is not validated.

## Decisions / next work

1. Accept the XBL range as **generated-DTB verified for Build #180**, but keep the overall reserved-memory gate **BLOCKED** pending all carveouts and physical board identity.
2. Keep NVT compatible patch as a candidate only; confirm physical chip ID and actual reset/IRQ/supply properties before calling it correct.
3. Prioritize KGSL/SDE/ION ABI closure next, including userspace ioctl/compat expectations and the absence of KGSL in this config.
4. Audit USB host/dual-role and Type-C path against Arrosos13; current config is not enough to claim OTG/host/data-role support.
5. Port FocalTech FT8719 only after display notifier API bridge and panel variant are resolved.
6. Keep BakaSU and Magisk separate from this base artifact until the vendor ABI and boot baseline are stable.

**Result:** Build #180 is a successful compile and its actual DTB confirms the 2 MiB Beryllium XBL reservation and NVT compatible candidate. It is not a boot pass, not a full vendor ABI pass, and not evidence that all requested hardware functions work.
