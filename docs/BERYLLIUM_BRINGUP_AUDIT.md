# SynThink 5.10 Beryllium Bring-up Audit

Last checked: 2026-12-15 (repository default branch: main)

## Objective and safety boundary

Bring up the Linux 5.10 kernel on POCO F1 (Beryllium / SDM845) with the ArrowOS 13 Android userspace and vendor baseline whose supplied boot image contains Linux 4.9.337. The 4.9 vendor kernel-module ABI is NOT assumed to be compatible with 5.10. A successful compile is not proof of bootability, hardware operation, or safety.

Do not package or flash an image until the boot chain, DTB selection, vendor dependencies, ramdisk, AVB/vbmeta behavior, and recovery installation path are verified. Image.gz remains deliberately deferred.

## Evidence checked

- README.md on main: source branch `beryllium-android-5.10`, target `beryllium_defconfig`, DT source `sdm845-xiaomi-beryllium.dts`, Neutron Clang toolchain pinned to `06092026`.
- `.github/scripts/prepare-neutron-clang.sh`: downloads AntMan, syncs pinned toolchain, patches glibc, checks LLVM binaries, exports toolchain path through GITHUB_ENV/GITHUB_PATH.
- `.github/scripts/build-beryllium.sh`: host GCC smoke test; Linux 5.10 and device source guards; configures modules, swap/zram/writeback and MMC block; checks a set of Android/Qualcomm/storage/touch/display/thermal/memory symbols; builds vmlinux, modules and DTBs; checks output files and SHA256 manifest. It does not build Image.gz.
- `packaging/anykernel3/anykernel.sh`: explicitly a template; boot partition path and AVB behavior are not yet validated for release.
- README ROM audit notes ArrowOS boot image v1, 4096-byte page, 4.9.337 kernel, fstab.qcom, EXT4 system/system_ext/vendor, EXT4/F2FS userdata and cache, ICE encryption, appended Qualcomm DTBs, AVB0 vbmeta, and no top-level standalone dtbo.img or vendor_boot.img.
- The build script currently requires `CONFIG_TOUCHSCREEN_NT36XXX=y` but does not require/check `CONFIG_TOUCHSCREEN_FTS`. Thus the current config gate does not establish support for both Beryllium touch-panel variants.
- The build script checks generic thermal/CPU/memory options but does not yet establish complete SDM845 thermal zones, CPU OPP/CPR/DCVS, KGSL GPU, panel/backlight, battery/charger, or vendor firmware integration.

## Status matrix

| Area | Status | Evidence / remaining work |
|---|---|---|
| Linux 5.10 source selection | DONE (source selection only) | README identifies pundiramit/linux branch beryllium-android-5.10. Verify exact checked-out commit and tree contents in CI. |
| Toolchain preparation | IMPLEMENTED, runtime unverified | Script pins Neutron release and validates binaries; need successful Actions log. |
| Host/target compiler separation | IMPLEMENTED, runtime unverified | Explicit clang/LLD target and GCC host tools; no LLVM=1 umbrella switch. |
| Kernel core build | NOT VERIFIED | Need successful vmlinux build log. |
| Modules build | NOT VERIFIED | Need successful modules build and module inventory; vendor 4.9 .ko files cannot be presumed loadable. |
| DTB build | NOT VERIFIED | Need build success and compare every ROM-appended Beryllium DTB board variant, panel and reserved-memory layout. |
| ArrowOS ROM audit | PARTIAL | Boot header/fstab/filesystem/AVB/DTB facts documented; exact vendor modules, firmware, encryption and init dependencies still need extraction. |
| EXT4/system first-stage storage | CONFIG GATE PRESENT, runtime unverified | Must validate actual block paths, fs_mgr, SELinux and mount behavior on ROM. |
| F2FS/VFAT/encryption/ICE | CONFIG GATE PRESENT, runtime unverified | Kernel config is not proof of compatible inline crypto, ICE engine, key handling or userdata decryption. |
| Binder/ashmem/SELinux | CONFIG GATE PRESENT, runtime unverified | Verify Android userspace interfaces and SELinux policy interaction. |
| FTS + Novatek touch | GAP IN CONFIG GATE | NT36XXX is checked; FTS is not. Confirm exact panel variant from device/ROM and ensure the matching driver, DTS node, GPIO, pinctrl, QUP/GPI DMA and firmware are present. |
| Display/panel/backlight | PARTIAL CONFIG GATE | DRM_MSM and Tianma panel symbol are checked; compare EBBG and Tianma panels, DSI timings, WLED/backlight, clocks, regulators and DT. |
| GPU | PARTIAL CONFIG GATE | MSM DRM/GPU clock options checked; KGSL/vendor userspace interface, firmware, GMU, power levels and thermal throttling not audited. |
| CPU/performance | PARTIAL CONFIG GATE | CPU_FREQ is checked; SDM845 cpufreq-hw, OPP tables, CPR/DCVS, schedutil, cpuset/uclamp and thermal limits require audit. |
| Memory management | PARTIAL CONFIG GATE | PSI, CGROUPS, MEMCG and zram options checked; LMK/LMKD, reclaim, compaction, zram algorithm/writeback policy and pressure behavior need testing. |
| Thermal | PARTIAL CONFIG GATE | Generic THERMAL checked; all SDM845 thermal sensors/zones/trips/cooling devices and emergency shutdown behavior need validation. |
| Magisk | NOT VERIFIED | Magisk is primarily userspace/boot-ramdisk integration; preserve compatible ramdisk and verify boot image patch/AVB flow. |
| KernelSU | NOT VERIFIED | Confirm a compatible KernelSU implementation is actually integrated into this 5.10 tree, built, enabled and tested. Merely enabling MODULES is not KernelSU support. |
| Wi-Fi/modem/Bluetooth/audio/camera/sensors/USB | NOT VERIFIED | Inventory ROM vendor modules and firmware, then match kernel interfaces and DTS resources. |
| AnyKernel3 installer | SCAFFOLD ONLY | Do not flash; validate recovery, partition, header, ramdisk, DTB/DTBO and AVB first. |
| Image.gz | DEFERRED BY REQUEST | Do not enable until kernel-core/DTB/config audit gates pass. |
| Physical boot and runtime | NOT TESTED | Requires target device, serial/ramoops or recovery logs, and a recoverable backup/restore path. |

## High-priority next work

1. Obtain the latest Actions run and failing job log. Do not infer build success from the presence of scripts.
2. Inspect the actual upstream 5.10 defconfig and Kconfig symbols. Confirm the script's required symbols exist and survive olddefconfig; correct missing/renamed symbols rather than guessing.
3. Audit both Beryllium display/touch variants: Tianma + Novatek NT36xxx/NT36672A and EBBG + FocalTech FT8719. Check source drivers, defconfig, DTS, GPIO/pinctrl, QUPv3/GPI DMA and firmware. Keep both supported only if the source and board description truly support both.
4. Compare ROM-appended DTBs and reserved-memory regions against the 5.10 DTS. Validate bootloader handoff and DTB/DTBO placement.
5. Inventory all ROM vendor .ko modules and firmware. Classify each as reusable only if ABI-compatible, replaceable with a 5.10 in-tree/out-of-tree driver, or a blocker. Do not load 4.9 modules into 5.10 by assumption.
6. Audit storage/encryption/ICE, AVB, SELinux, Binder, ION/dma-buf, Qualcomm IPC, display/GPU, thermal, power and modem dependencies.
7. Only after the above, complete vmlinux/modules/DTB build and artifact verification. Then proceed to Image.gz and packaging, followed by controlled physical-device boot testing.

## Reference leads

- Linux 5.10 LLVM build documentation: https://www.kernel.org/doc/html/v5.10/kbuild/llvm.html
- Device source branch (as recorded in README): https://github.com/pundiramit/linux/tree/beryllium-android-5.10
- Beryllium DT/touchscreen patch discussion: https://lkml.iu.edu/2410.0/09248.html
- Beryllium touchscreen enablement discussion (QUPv3/GPI DMA and panel variants): https://lkml.iu.edu/2503.0/00359.html
- Beryllium FTS/NT36XXX config precedent: https://github.com/Demon000/61c4a67b680cfdb9a527e40ee29fd660
- AnyKernel3 upstream: https://github.com/osm0sis/AnyKernel3

References are leads for source comparison, not proof that the current 5.10 branch contains or correctly integrates those patches.

## Source-level verification update (2026-12-15)

The selected upstream branch `pundiramit/linux:beryllium-android-5.10` was inspected directly, not inferred from README alone.

### Confirmed source facts

- Upstream root Makefile reports Linux `VERSION=5`, `PATCHLEVEL=10`, `SUBLEVEL=3` (Linux 5.10.3). Record the exact branch commit in every CI build; do not assume this branch is a current 5.10.y stable point.
- Upstream defconfig blob: `b14610d8e24c936d43e6ba0d20748e99ed9b0de5`. It enables `CONFIG_TOUCHSCREEN_NT36XXX=y`, `CONFIG_DRM_PANEL_TIANMA_FHD_NT36672A=y`, `CONFIG_ARM_QCOM_CPUFREQ_HW=y`, UFS host/QCOM/crypto, Qualcomm GPI DMA, SDM845 display/GPU clocks, thermal core, Android Binder, ashmem, ION, EXT4/F2FS, inline encryption, SELinux and zram-related baseline support as visible in the file.
- Upstream Beryllium DTS blob: `711b0696eea3e6488e9f865f55fb20cb1ef0dc62`. It contains one combined `sdm845-xiaomi-beryllium.dts`, a Tianma NT36672A display path and a Novatek touchscreen node on I2C14.
- That Novatek node currently declares `compatible = "novatek,nt36525"` and has an explicit source TODO saying it should be `novatek,nt36672A`. This mismatch must be resolved against the actual NT36xxx driver's OF match table before trusting touch probe.
- The same DTS enables `&gpi_dma1` and `&qupv3_id_1`, which are required infrastructure for the touchscreen I2C path.
- This selected branch does not contain separate `sdm845-xiaomi-beryllium-ebbg.dts` or `sdm845-xiaomi-beryllium-tianma.dts` at the checked paths. Its current DTS therefore does not establish support for both panel variants.
- The selected branch touchscreen Kconfig does not define `CONFIG_TOUCHSCREEN_FTS` or `CONFIG_TOUCHSCREEN_FOCALTECH`; the defconfig has NT36XXX only. Do not add a guessed config symbol. Port the actual FocalTech FT8719 driver/compatible/bindings and EBBG DTS as a coherent patch series, or explicitly scope this build to Tianma until EBBG support is complete.
- The upstream DTS exposes `&ufs_mem_hc` and `&ufs_mem_phy`; internal storage is UFS. The build script's MMC options relate to SD/MMC support and must not be described as the internal /data storage path. Retain UFS controller, PHY and crypto requirements for internal storage.
- The selected tree contains `ARM_QCOM_CPUFREQ_HW` and its driver, plus `QCOM_TSENS` and `QCOM_SPMI_TEMP_ALARM` Kconfig/Makefile entries. Their actual enabled state and DTS thermal sensor/zone wiring still require resolved-config and DTS validation. Generic `THERMAL=y` alone is insufficient.
- The 5.10 branch contains the Tianma panel Kconfig symbol. EBBG FT8719 panel support is found in newer upstream kernel sources, but cannot be assumed present in this 5.10.3 branch. Porting it requires the panel driver, Kconfig/Makefile, bindings and matching EBBG DTS/power sequencing.

### Touchscreen and panel reference design

The upstream Beryllium touchscreen patch series documents the shared QUPv3/GPI DMA and pinctrl requirements and separate device descriptions for Tianma/Novatek and EBBG/FocalTech. The EBBG FT8719 touchscreen is panel-coupled and requires correct power sequencing. Use these as porting references, not as proof they are already present in the selected branch.

References:
- https://lists.openwall.net/linux-kernel/2024/10/08/111
- https://lore-kernel.gnuweeb.org/lkml/20241208-pocof1-touchscreen-support-v2-3-5a6e7739ef45%40joelselvaraj.com/T/
- https://linux.googlesource.com/linux/kernel/git/torvalds/linux/+/master/arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-ebbg.dts
- https://linux.googlesource.com/linux/kernel/git/torvalds/linux/+/master/drivers/gpu/drm/panel/Kconfig
- https://kernelsu.org/guide/faq.html

### Revised next gates

1. Pin and report the upstream source commit SHA used by CI; confirm whether the project intentionally remains on 5.10.3 or will move to a selected later 5.10.y revision without losing device patches.
2. Correct the Novatek OF compatible only after checking the exact NT36xxx driver match table and device firmware expectations.
3. Port EBBG FT8719 touchscreen + panel as a complete patch series (driver, Kconfig, Makefile, DT binding, shared GPIO/pinctrl/GPI-DMA, EBBG panel power sequencing and separate DTB). Do not fake this with a config-only change.
4. Add a preflight audit that checks actual Kconfig symbol definitions, defconfig states, DTS compatibles, DTB targets and source commit. Fail early on missing required pieces with a useful message.
5. Validate UFS + inline crypto/ICE path, TSENS/PMIC thermal sensors and QCOM CPUFreq HW in the resolved config and DTS.
6. Audit KGSL separately from DRM/MSM display. The presence of `DRM_MSM` and GPU clock-controller support does not prove Android vendor KGSL compatibility or Adreno 630 firmware/GMU operation.
7. Integrate KernelSU only after choosing a compatible non-GKI integration revision for this legacy 5.10 device tree. Magisk compatibility remains a boot-ramdisk/AVB/package validation, not a kernel config switch.

No successful compile, touchscreen runtime, root runtime, or physical boot is claimed by this source inspection.

## NT36672A binding correction added to build framework (2026-12-15)

A small source patch is now tracked in this repository:

- `patches/beryllium/0001-nt36xxx-add-nt36672a-compatible.patch`
- The patch adds `novatek,nt36672a` to the existing NT36xxx driver's OF match table while retaining the `novatek,nt36525` legacy match.
- It changes the Beryllium DTS touchscreen compatible to `novatek,nt36672a`.
- The selected driver's chip-ID table already contains an `NT36672A_IC` entry and memory map, so the alias makes the device-tree match explicit without removing existing compatibility.
- `.github/scripts/build-beryllium.sh` now applies the patch idempotently (skips when both new entries already exist), checks the expected old source before applying, and verifies the resulting driver/DTS strings before proceeding.

Important validation boundary: the patch has been committed and its source anchors were checked against the selected upstream branch. It has NOT yet been executed by GitHub Actions, compiled, or tested on hardware. The next CI run must confirm that the patch applies cleanly to the exact cloned revision and that the driver compiles.

Current panel/touch scope remains incomplete:
- Tianma + NT36XXX/NT36672A: source integration now has an explicit OF-compatible patch; still needs DTB build and device runtime testing.
- EBBG + FT8719: still not integrated in this selected 5.10.3 source branch. Needs a real driver + panel + DTS/power-sequencing backport; no fake FTS Kconfig toggle has been added.


## Detailed touchscreen port plan

The concrete two-variant driver/panel backport plan is now tracked in [docs/TOUCHSCREEN_BACKPORT_PLAN.md](TOUCHSCREEN_BACKPORT_PLAN.md). It records the selected branch's actual OF match tables, the NT36672A patch, both FocalTech FT8719 port candidates, required DTS/panel power sequencing, and the build/runtime gates. The 2023 dedicated Focaltech FTS driver is a candidate, not yet accepted as safe to merge; the 2025 upstream EDT route is also incomplete in this 5.10.3 branch because its current edt-ft5x06 OF table does not match FT8719.

The selected 5.10 branch's `edt-ft5x06.c` currently matches EDT FT5206/5306/5406/5506, Evervision FT5726 and FocalTech FT6236 only. Do not add the EBBG `focaltech,ft8719` DTS node until a matching driver-side OF ID and panel power-sequencing implementation are included.

## Root integration plan

Magisk and KernelSU requirements are tracked in [docs/ROOT_COMPATIBILITY.md](ROOT_COMPATIBILITY.md). The selected tree is device-specific/non-GKI: the archived KernelSU guide identifies v0.9.5 as the last non-GKI-supported version, so no latest-version setup script should be used. Magisk is a ramdisk/boot-image integration and requires preserving boot metadata and AVB behavior. KernelSU root and Magisk can coexist only with the documented module-manager limitations; full dual module-manager compatibility is not claimed.


## BakaSU / ReSukiSU root target update (2026-12-15)

The requested BakaSU v4.2.0-rc3 release was inspected directly. Its tag resolves to commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`. This is a non-GKI device kernel, so the candidate integration mode is `CONFIG_KSU=y` + `CONFIG_KSU_MANUAL_HOOK=y`; the GKI2 Tracepoint Syscall Redirect mode is not the correct first choice. SUSFS remains disabled because BakaSU's integration guide says non-GKI SUSFS requires a separate manual kernel-side backport.

The tagged setup script is not being run as-is: it uses legacy ReSukiSU repository naming and can track a moving branch. A deterministic CI integration must clone Baka-SU/BakaSU and checkout the exact tag commit, then link its kernel subtree and Kconfig/Makefile entries idempotently. This integration is deliberately not yet applied while the base kernel build is still unverified.

Status:
- BakaSU tag and commit pinned: DONE.
- Hook-mode suitability assessed: DONE (manual hook candidate).
- Reproducible integration procedure documented: DONE.
- BakaSU source linked into SynThink kernel: NOT DONE.
- Manual hook code compiled and validated: NOT DONE.
- Manager/root/SELinux/runtime tests: NOT DONE.
- Magisk + BakaSU coexistence: NOT TESTED; initially plan Magisk ramdisk plus BakaSU root only, one module manager at a time.

See [docs/BAKASU_INTEGRATION.md](BAKASU_INTEGRATION.md). References: https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3 and https://bakasu.org/guide/build.


### BakaSU manual-hook source audit (2026-12-15)

A further source-level compatibility scan was performed against the exact BakaSU v4.2.0-rc3 `kernel/Kbuild` and `tools/manual_hook_check.mk`, then against the selected POCO F1 5.10 branch. This changes the integration assessment: BakaSU is not a link-only drop-in.

The selected 5.10 branch has no BakaSU manual-hook markers in the required source files:
- `fs/exec.c`: no `ksu_handle_execveat`.
- `fs/open.c`: no `ksu_handle_faccessat`.
- `fs/stat.c`: no `ksu_handle_stat`, `ksu_handle_newfstat_ret`, or `ksu_handle_fstat64_ret`.
- `kernel/reboot.c`: no `ksu_handle_sys_reboot`.
- `drivers/input/input.c`: no explicit BakaSU input hook; BakaSU's default input-handler path is intended to supply this automatically.
- `security/security.c`: no obsolete `ksu_handle_rename` marker was found.

The exact tagged Kbuild also rejects obsolete `ksu_vfs_read_hook` and `is_ksu_transition` markers. Neither was found in the scanned source. The build config already requires `CONFIG_KALLSYMS_ALL=y`, which avoids the tagged Kbuild's additional static-symbol export patch set.

**New blocker:** port and review the required manual hook patches for execveat, faccessat, stat path/return handling and sys_reboot before enabling `CONFIG_KSU`. Validate compat 32-bit paths and call ordering. Then let BakaSU's own `manual_hook_check.mk` enforce the source contract in CI. Do not enable root Kconfig prematurely.

See [docs/BAKASU_INTEGRATION.md](BAKASU_INTEGRATION.md) for the exact requirements and remaining gates.


## ArrowOS 13 ROM audit workflow passed (2026-12-15)

The ROM audit workflow completed successfully in [run #33](https://github.com/synarwars/SynThink-5.10/actions/runs/49666658601). The uploaded artifact was downloaded and inspected; it reports archive CRC success and records the ROM archive SHA-256. Detailed findings are in [docs/ARROWOS13_ROM_COMPATIBILITY.md](ARROWOS13_ROM_COMPATIBILITY.md).

New confirmed facts:
- The ROM has 17 appended DTBs, five of which are Beryllium board variants (P2 v2.1, P1 v2.1, MP v2.1, P0 v2, P0 v2.1). All five contain both the Novatek `novatek,NVT-ts` node at I2C 0x62 and FocalTech `focaltech,focal` node at I2C 0x38.
- ROM touch nodes reference IRQ GPIO31, reset GPIO32, VDDIO/LAB/IBB rails and active/suspend pinctrl. NVT DTB references two firmware names: `novatek_nt36672_e10_hw01.fw` and `novatek_nt36672_e10_hw02.fw`.
- Four alternative panel descriptions are present: Tianma RM69299 command, Tianma NT36672A video, EBBG FT8716 video and EBBG FT8719 video. The 5.10 branch's single Tianma DTS is not sufficient for all variants.
- The legacy ROM's NVT/FocalTech compatibles differ from the selected 5.10 branch's current compatibles. A driver that merely probes NT36672A or FT8719 under a newer compatible string does not establish ROM DTB compatibility. Preserve/port the ROM contracts or prove a safe translation.
- No populated vendor/system module directories or module-load lists were found in the audited ROM payload. This means critical device drivers were likely built into the old kernel; the replacement 5.10 kernel must supply them built-in or via a deliberately validated alternative.
- Adreno 630 firmware files `a630_gmu.bin`, `a630_sqe.fw`, and `a630_zap.*` are present in the audited firmware tree. Match KGSL/GMU firmware request paths and ABI.
- The audited ROM uses userspace `/system/bin/lmkd`, v1 blkio/cpu/cpuset/memory cgroups, cgroup-v2 freezer, PSI-oriented LMKD properties and 3 GiB zram with 512 MiB backing device. Do not blindly replace this with Simple LMK; first preserve the LMKD/PSI/memcg/zram contract and test memory pressure.
- The NVT firmware names referenced by the DTB were not found in the audited `/firmware` listing. Their source/path remains a blocker to resolve.

The ROM audit run passing is not a kernel build or boot test. The Linux 5.10 build run #129 is still pending at the latest check; no successful vmlinux/modules/DTB compile is claimed.


## Corrected latest verification — Actions #155 (2026-12-15)

The previous sections above contain historical statuses from earlier failed/cancelled runs. The latest baseline was rechecked directly:
- Actions run `49668538969` / build #155, commit `ba29b254d5b2db6b46fd90877315add32498e33c`, completed with conclusion `success`.
- All main job steps passed, including kernel source checkout, patch validation/application, toolchain, config, `vmlinux`, modules target, MP v2.1 DTB, artifact checks and checksums.
- Update the status interpretation: core compile/output verification is now **PASS for the current baseline**, not “not verified”.
- This pass still covers only the existing MP v2.1 DTB. It does not validate the other four board revisions, physical boot, panel/touch operation, KGSL, camera, VIDC, charging or root.

### Newly verified downstream DTB source structure

The five downstream board wrappers were inspected directly:
- P0 v2 includes `sdm845-v2.dtsi`; P0 v2.1/P1/P2/MP include `sdm845-v2.1.dtsi`.
- Board pinctrl and board-data includes differ by P0/P1/P2/MP.
- Board data inheritance is P1 -> P0, P2 -> P1, MP -> P2.
- The SoC v2/v2.1 includes change PDC/TLMM, CPU/GCC/camera/GPU/display clock and SMMU properties. A simple ID-only wrapper around the MP DTS is unsafe.

Added `.github/scripts/verify-beryllium-dtb-matrix.sh` to check all five full identity tuples with `fdtget`. It is a validation harness and is not yet wired to CI because the four additional DTB sources have not been ported.

### BakaSU root findings

BakaSU v4.2.0-rc3 is pinned to commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`. Official documentation supports Manual Hook for non-GKI kernels; Tracepoint is GKI2-only and SUSFS requires a separate manual backport. The tagged BakaSU Kbuild requires exact hook markers. Current selected 5.10 sources are missing required manual hook call sites in `fs/exec.c`, `fs/open.c`, `fs/stat.c` and `kernel/reboot.c`. Do not link/enable BakaSU until those are ported and its own checker passes. Magisk remains a separate ramdisk/boot-image integration and runtime test.

### Updated blockers

- Five-board DTS source port and semantic comparison with ArrowOS golden DTBs.
- Full ROM NVT contract and EBBG FocalTech FT8719 driver/panel port.
- KGSL/Adreno 630 GMU ABI and firmware compatibility.
- MSM camera_v2, VIDC and sensor/media pipeline.
- Legacy schedtune `/dev/stune` contract vs current UCLAMP.
- SDM845 thermal zones, PMIC charging/fuel-gauge, battery and haptics.
- USB role/PD, data transfer and charging validation.
- Audio, Wi-Fi, Bluetooth, modem, fingerprint, GNSS, secure-world and DSP HAL interfaces.
- Magisk ramdisk/AVB installer validation and BakaSU Manual Hook port.
- Physical POCO F1 boot, recovery/rollback and sustained runtime testing.

No claim of “bug-free” or safe boot is made until the physical device tests pass.

## Build #452 verified — 2026-12-17

Build #452 passed the full current compile pipeline on commit ebb170bfe586840f64ad8aa71ca5fc1aac78b8e0. The successful job generated vmlinux, Image, Image.gz, the built-in/module inventories, SSR/PIL modules, LZ4 v1.10.0 compatibility audit, KGSL API inventory and seven Beryllium DTB outputs (six normal profiles plus one isolated KGSL test profile). BakaSU v4.2.0-rc3 compiled with Manual Hook selected.

The run's checks are limited to source/build/configuration and DTB identity. The seven DTBs are not yet proven semantically equivalent to all five ROM golden DTBs; the profile audit itself continues to flag identity-only payloads. No physical POCO F1 boot, touchscreen gesture, GPU rendering, camera, charging, USB data or root-manager runtime test is claimed.

Next automated build adds a dedicated touch-wake audit report. It distinguishes compiled FT5452/FT8719/NVT code from actual panel selection and wakeup-source activation.
