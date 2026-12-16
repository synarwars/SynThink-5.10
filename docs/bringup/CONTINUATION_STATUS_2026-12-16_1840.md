# Continuation status — 2026-12-16 18:40 UTC

Repository: https://github.com/synarwars/SynThink-5.10  
Target: POCO F1 (beryllium), Linux 5.10 on the user's Linux 4.9-based ROM/userspace/vendor baseline.

## Latest verified CI state

- Kernel build #316, run 49868607279: job Build Linux 5.10 for beryllium completed with **success**.
- Patch validation #90, run 49868607249: previously recorded successful.
- Source archive intake run #7, 49878151322: job ingest completed with **success**.
- The intake workflow retrieves and verifies the existing hydra5.4.zip and rebaseexp.zip release assets, pinned Linux 5.10.3 target, Akedore NEO 5.4 donor, Qualcomm 5.10 KGSL donor and Beryllium Linux 4.9 device references.
- Build #316 artifact is a diagnostic bundle, not a boot image or recovery ZIP. It contains raw ARM64 Image and one MP v2.1 DTB; it has zero loadable modules. Do not describe this as a complete hardware build or boot-tested kernel.

## Compatibility boundary

- Keep Linux 5.10 as the target.
- rebaseexp remains the primary known-booting Linux 4.9 ROM/DTB/vendor-behavior reference as reported by the device owner. It is not the target kernel.
- hydra5.4 and Akedore NEO Linux 5.4 are selective implementation references only; neither is a drop-in 4.9 or 5.10 kernel.
- A Linux 5.10 kernel cannot load arbitrary Linux 4.9 vendor modules by assuming ABI compatibility. Audit actual ROM vendor modules, firmware, HAL interfaces, DT/DTBO, boot header, cmdline, reserved memory and ramdisk before boot packaging.
- Do not claim successful boot until tested on the actual POCO F1 and exact ROM.

## Subsystem completion ledger

| Subsystem | Verified state | Still required |
|---|---|---|
| Build framework | #316 compile and artifact checks passed | New build after each source/patch integration |
| Board DTBs | MP v2.1 DTB compiled | Port and validate all five actual ROM board/revision DTBs; preserve their real FDT content |
| BakaSU/ReSukiSU | v4.2.0-rc3 Manual Hook compile/static checks recorded | Verify root grant/revoke, SELinux, manager, modules, boot and suspend/resume on device |
| Magisk | Ramdisk/boot metadata audited | Boot-image repack round-trip, AVB/vbmeta handling and Magisk runtime validation |
| FTS FT5452 | EDT compatible/chip-data build support recorded | Confirm physical controller, full vendor protocol, power rails and actual DT2W implementation |
| FTS FT8719 | EDT match/IOVCC and candidate gesture path recorded | Confirm EBBG panel/controller and firmware; validate gesture register/IRQ and suspend behavior |
| NVT NT36672A | Compatible correction and optional wake path compile checks recorded | Validate controller firmware/event protocol, reset/IRQ/regulators and real DT2W wake |
| DT2W | Partial source paths exist | End-to-end gesture-mode, IRQ-wake, suspend-current and repeated resume tests for each confirmed controller |
| DT2S | Not a kernel feature in current implementation | Implement as Android UI/framework behavior unless device-specific evidence proves otherwise |
| Display/panels | Tianma DRM path/config present | Panel variants, DSI timing, backlight, regulators, splash and boot-logo handoff |
| GPU | DRM/MSM source/config present | KGSL userspace ABI, Adreno 630/GMU, SMMU, DMA-BUF/ION, firmware, devfreq and vendor ioctl compatibility |
| Camera/video | Not complete | Camera v2, ISP/CSIPHY/CCI, VIDC, firmware and camera HAL compatibility |
| CPU/performance | CPUFreq/cpuidle/cgroups/UCLAMP config work present | OPP/DVFS, schedtune ABI, thermal interaction, sustained-load and frame-pacing benchmarks |
| Memory/stutter | PSI, memcg, ZRAM, ZSMALLOC, swap and writeback interface build checks present | LMKD policy, reclaim behavior, scheduler tuning, MGLRU decision and measured latency/pressure tests |
| Thermal | TSENS and PM8998 SPMI temperature/ADC drivers built-in | Complete trip maps, GPU/charger cooling, throttling and thermal soak |
| USB/data | DWC3 Qualcomm glue/configfs/Type-C config present | Device role, MTP/file transfer, OTG, charging negotiation and suspend/resume |
| Charging/battery | PMIC ADC/thermal support present | Fuel gauge, SMB2/SMB1355/QNOVO/USB-PD and battery-data integration |
| Storage/encryption | UFS/ICE, dm-crypt/verity and filesystem config checks present | Actual encrypted /data mount and boot-chain validation |
| LZ4 v1.11.1 | Upstream tag pinned as reference | Kernel-specific API-aware backport, decompressor/ZRAM/F2FS tests; no userspace-source overlay |
| Flash packaging | Not complete | Correct boot image header/ramdisk/DTB handling, guarded TWRP/OrangeFox installer, backup/restore and abort checks |
| Physical validation | Not performed | Actual device boot, hardware matrix, root, charging, camera, GPU, suspend and long-soak tests |

## Required next engineering stages

1. Restore and checksum-verify the exact private stock and working boot images plus extracted five golden DTBs before any boot-image manipulation.
2. Compare the complete five-board FDTs and port their true board-specific nodes and reserved-memory regions into the 5.10 source.
3. Port KGSL/Adreno 630 from the Linux 5.10 donor with rebaseexp/4.9 as the ABI and hardware-behavior reference; resolve dependencies rather than copying a 5.4 subtree wholesale.
4. Complete the exact active panel's touchscreen/display/firmware/power path. Keep mutually exclusive FTS/NVT panel variants selectable by verified DTB, not enabled simultaneously.
5. Port camera/ISP/VIDC, charger/fuel-gauge/USB-PD, thermal and scheduler contracts against the exact ROM's vendor stack.
6. Integrate BakaSU Manual Hook as the non-GKI path; validate Magisk ramdisk separately. Do not claim coexistence before separate runtime tests pass.
7. Backport LZ4 kernel changes in isolated, tested commits; preserve the existing kernel LZ4 until the replacement passes boot decompression and filesystem/ZRAM regression tests.
8. Run full clean build, all five DTB checks, config/driver inventory, warning audit and artifact checksum verification.
9. Only after source-level gates pass, create one guarded TWRP/OrangeFox All-in-One ZIP. Then require physical POCO F1 boot and subsystem tests before calling it release-ready.

## Release decision

**No flashable ZIP is produced by this checkpoint.** The existing Build #316 output is not suitable to package as a complete release. A recovery ZIP must not be labelled complete or safe while KGSL/Adreno, camera/video, charger, panel/controller selection, full five-DTB support and physical boot validation remain open. The user requested one All-in-One recovery ZIP; that remains the packaging target, not a claim that it currently exists.

This ledger is a progress record, not evidence that the listed remaining implementation has been completed.