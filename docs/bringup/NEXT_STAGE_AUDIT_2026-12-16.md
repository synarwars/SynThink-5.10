# SynThink-5.10 next-stage engineering audit

Date: 2026-12-16 13:46 UTC  
Target: POCO F1 / Beryllium, Snapdragon 845  
ROM baseline: ArrowOS 13, Linux 4.9.337 vendor kernel  
Kernel source: pinned Linux 5.10.3 commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`  
Framework branch: `main`

## CI evidence

- Latest confirmed successful kernel build remains #292 (framework SHA `4ab09247dfde1606dd1f4ede611365dcbc642fdf`).
- Builds #293–#297 all compiled/linked the kernel core but failed in the new matrix gate because it required five variant DTB filenames that do not exist in the pinned Linux 5.10 source tree. Root cause: the source `arch/arm64/boot/dts/qcom/Makefile` builds `sdm845-xiaomi-beryllium.dtb`, not the five vendor-revision filenames.
- Corrected `.github/scripts/verify-beryllium-dtb-matrix.sh` to validate the canonical Beryllium DTB when present and report the four absent vendor variants as **DEFERRED**. It does not synthesize variants by changing only root IDs. The standalone MP v2.1 identity gate remains in place. This gate is still only a root identity check, not semantic equivalence.
- Follow-up run after this correction is required; do not call the matrix gate passed until its log confirms the canonical DTB check and the final CI output/checksum/artifact steps succeed.

- Build #290 passed: https://github.com/synarwars/SynThink-5.10/actions/runs/49808865165
- Build #291 passed: https://github.com/synarwars/SynThink-5.10/actions/runs/49808900126
- #291 tested framework SHA `140a882d98898157797594bd53a07bb03c63d5a2`; main advanced afterward with documentation-only commits.
- #291 passed all 12 job steps: checkout, patch preflight, host dependencies, pinned Neutron Clang, exact pinned kernel checkout, compile, config/output/checksum checks, and artifact upload.
- #291 produced AArch64 `vmlinux`, MP v2.1 DTB and diagnostics. DTB identity: board-id `(69,0)`; msm-id `(321,0x20001)`; DTB size 87,848 bytes.
- Artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49808900126/artifacts/17006412625 (159,915,485 bytes; SHA-256 `6082f626266bb2a680aaeb29403dac785591a99bb5e05d4cfa91416dacf65b99`; expires 2026-12-30).
- Module inventory reports zero loadable `.ko` files; this configuration builds selected drivers in-kernel. `CONFIG_MODULES=y` alone does not mean modules were produced.
- Build logs show BakaSU/ReSukiSU v4.2.0-rc3 compiled. This does not establish runtime root functionality.

## Completion matrix

| Area | Current evidence | Remaining gate |
|---|---|---|
| Core build | #290/#291 passed | Repeat on latest framework after substantive changes |
| ROM boot compatibility | ROM baseline and 17 appended DTBs audited | Boot chain, vendor ABI, reserved memory, actual boot |
| Board DTBs | Canonical Beryllium DTB/MP v2.1 identity checked; #293–#297 matrix gate exposed missing variant targets | Four vendor revision DTS/DTB definitions, semantic golden-FDT comparison and per-device selection |
| NVT | NT36xxx/NT36672A patch path compiles | Exact legacy binding, firmware source, rails, GPIO polarity, ESD, suspend/resume and wake test |
| FTS FT5452 | EDT match/binding compiles | Actual FTS vendor protocol/firmware; no proven DT2W |
| FTS FT8719 | EDT match, optional IOVCC and gesture code compile | EBBG panel coupling, electrical properties, firmware, actual hardware gesture/suspend test |
| DT2W | NVT and FT8719 opt-in source paths compile | Hardware wake IRQ and suspend-current validation; FT5452 remains open |
| DT2S | Android-layer behavior documented | Implement/test in Android UI/framework; do not fake a kernel wake gesture |
| Root | BakaSU Manual Hook compiles | App install, grant/revoke, SELinux enforcing, reboot, OTA and suspend tests |
| Magisk | Ramdisk/boot-image plan only | Header, ramdisk, fstab, cmdline, AVB and runtime test |
| Memory/scheduler | PSI, memcg, ZRAM, UCLAMP, BFQ config gates | LMKD contract, encryption, memory pressure, latency and stutter benchmarks |
| GPU/display | DRM/MSM and GPU config/firmware inventory | Legacy KGSL/GMU/ION, secure display, clocks, panel variants and thermal coupling |
| Camera/media | No complete vendor port evidence | camera_v2, VIDC/CVP, sensor/media ABI and HAL tests |
| Thermal/power | TSENS/thermal-zone source checks | PMIC, charger, fuel gauge, cooling maps, thermal trips and soak tests |
| USB | USB DWC3/Type-C config gates | Role switch, PD, MTP/ADB/file transfer, charging and suspend tests |
| Audio/connectivity | No full subsystem validation | Audio/DSP, Wi-Fi/BT, modem/IPA/RMNET, GNSS, fingerprint and sensors |
| LZ4 1.11.1 | Upstream kernel series researched | 5.10 API-aware backport, decompressor, zram/f2fs and malformed-input tests |
| Packaging | Deferred by user | Image.gz and flashable package intentionally not generated |

## Critical compatibility rule

Linux 5.10 is not binary-compatible with Linux 4.9 kernel modules. The objective is to port the ROM's required vendor-facing kernel interfaces, device tree, reserved-memory layout, firmware, boot image and userspace contracts. Do not reuse 4.9 proprietary modules as if they were 5.10 modules. Do not claim a universal Beryllium DTB based on the single MP v2.1 output.

## Immediate next work

1. Build a semantic five-board DTB matrix from the exact ROM golden FDTs; do not derive board variants by changing only IDs.
2. Complete EBBG FT8719 panel driver + EDT touch association on Linux 5.10 DRM/input APIs; preserve Tianma/NVT as a separate configuration.
3. Trace Adreno 630 KGSL/GMU/ION and camera/media/VIDC interfaces against the ArrowOS vendor userspace before tuning.
4. Complete PMIC/charging/USB and thermal contracts, then add automated static/DTB/config gates.
5. Perform LZ4 API compatibility analysis before any kernel code replacement.
6. Add separate BakaSU and Magisk runtime test plans; physical validation remains mandatory.

## Safety and release criteria

No flashable release or bootability claim until the actual phone boots with correct board DTB, mounts/decrypts userdata, initializes the correct display/touch controller, maintains charging/thermal control, and passes suspend/resume, camera, USB, root, and extended stability tests. Keep `Image.gz` deferred until structural and hardware gates are ready.
