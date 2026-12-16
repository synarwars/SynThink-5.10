# SynThink-5.10 — current engineering checkpoint

Date: 2026-12-16 (UTC)  
Target: Xiaomi POCO F1 / beryllium, Qualcomm SDM845  
Kernel target: Linux 5.10.3 on the ArrowOS 13 userspace/vendor environment currently shipped with Linux 4.9.337.

This is the current status record. It supersedes older progress entries where a lower build number or earlier commit is described as the latest. It does not claim physical bootability or release readiness.

## Latest verified build

- GitHub Actions: [Build #280](https://github.com/synarwars/SynThink-5.10/actions/runs/49800091812) — **success**.
- Framework commit: `364d6cd0b760d65d422fc7def7cf1980414a36a0`.
- Pinned kernel source commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903` from `pundiramit/linux`.
- Job: all build, configuration, output, FDT identity, checksum and artifact-upload steps passed.
- Output: AArch64 `vmlinux`; MP v2.1 Beryllium DTB, FDT v17, 87,848 bytes; board ID `(69,0)`; MSM ID `(321,0x20001)`.
- `modules.count=0`; the module target ran and its empty inventory was verified. No loadable `.ko` files were produced by this build. This does not prove that the vendor's required modules have been ported.
- Artifact: [Build #280 diagnostics](https://github.com/synarwars/SynThink-5.10/actions/runs/49800091812/artifacts/16999559817), 159,915,248 bytes, SHA-256 `0d12640c6f9c6ce51f5c6b78d983c215baac17fd2f7729b632dcd4df7dded488`.
- `Image.gz` and flashable packaging were not generated, as requested.

## Patch validation and integration evidence

- [Patch validation #70](https://github.com/synarwars/SynThink-5.10/actions/runs/49792216913) passed on source framework commit `65096cfaa03368d98f70354f19270cfc5680ea56`.
- The build path stages BakaSU v4.2.0-rc3 at commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`, links its kernel subtree, adds Kconfig/Makefile entries, and applies the Manual Hook call-site transformation.
- Build #280 resolved `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, and the selected automatic setuid/initrc/input hooks. Tracepoint and SUSFS remain disabled.
- Build #280 log confirms the pinned BakaSU Kbuild Manual Hook checker ran and reported the required hooks found: `ksu_handle_execveat`, `ksu_handle_faccessat`, `ksu_handle_stat`, `ksu_handle_newfstat_ret`, `ksu_handle_fstat64_ret` and `ksu_handle_sys_reboot`; it also confirmed the selected LSM/input-handler auto-hook modes. This closes the tagged source-checker/compile gate, but is not a physical root test and does not prove manager detection, `su` grant/revoke or runtime stability.
- NVT NT36672A matching and its double-tap wake source path are staged.
- EDT FT5452/FT8719 match data, optional IOVCC power sequencing, and FT8719-specific double-tap wake source are staged.
- FTS FT5452 is match-data support only at this stage; no confirmed FT5452 gesture protocol is implemented. FT8719 and NVT DT2W source paths are compile-checked, not tested on the phone.
- **DT2S is not implemented/validated.** Screen-off double-tap-to-sleep needs an explicit Android/input policy and acceptance test; it must not be confused with kernel wake-on-double-tap.
- The selected DTB still uses the Tianma NT36672A/NVT baseline. Do not activate an EBBG FT8719 node without confirming panel identity, regulator rails, reset/IRQ polarity, firmware and pinctrl on the target hardware.

## Build-warning debt

Build #280 log contains 313 compiler warning lines across 81 distinct warning messages. See [Build #280 warning audit](BUILD_280_WARNING_AUDIT.md).

A targeted patch has since been added to explicitly initialize the local arm64 KVM CLIDR descriptor:
- Patch: `.github/patches/beryllium/0007-kvm-clidr-explicit-init.patch`.
- Build script and patch-validation workflow have been updated to apply and assert it.
- These changes were committed after Build #280. Patch validation [#75](https://github.com/synarwars/SynThink-5.10/actions/runs/49804865697) passed on framework commit `4a6b2ffb5856b302dea81de7cf262eaed83f51f5`; the exact pinned source accepted patch 0007. Full Build [#288](https://github.com/synarwars/SynThink-5.10/actions/runs/49804865903) is running on that same commit. Earlier full Build #285 compiled `arch/arm64/kvm/sys_regs.c` with the explicit initialization patch and the observed log contains no `clidr` warning, but its full build/output/checksum gates have not completed. Do not mark the full build as passed until Actions reports success.

## Subsystem status

| Area | Current evidence | Remaining gate |
|---|---|---|
| Kernel core/toolchain | Build #280 passed | Repeat CI after latest patch; runtime boot |
| DTB | MP v2.1 compiles and identity is checked | Port/compare all five ROM board revisions and semantic memory map |
| ROM 4.9 compatibility | ArrowOS 13 boot/ramdisk/vendor audit exists | Replace/rebuild 4.9-only modules; preserve userspace/vendor interfaces |
| Touch | NVT + EDT match/gesture code compiles | Correct panel-specific driver, firmware, rails, GPIOs, suspend/resume and ESD tests |
| DT2W | NVT and FT8719 source paths staged | Actual device wake tests |
| DT2S | Not implemented | Specify and implement at correct input/Android layer |
| Display/GPU | DRM MSM and GPUCC config gates pass | Legacy Adreno 630 KGSL/GMU/ION vendor contract and panel variants |
| CPU/thermal | CPUFreq HW, TSENS and thermal config/source checks | PMIC VADC/temp alarms, GPU cooling, thermal/charging device tests |
| Memory/stutter | PSI, memcg, ZRAM/writeback interface, BFQ and UCLAMP config gates pass | Preserve LMKD/fs_mgr behavior; benchmark latency, reclaim, I/O and sustained load |
| Storage | UFS/ICE, dm-crypt/verity and filesystem config gates pass | Encrypted `/data` and fs_mgr runtime boot test |
| USB/charging | DWC3, configfs and Type-C config gates pass | USB-PD PHY, SMB2/QPNP, MTP/PTP/ADB/OTG and actual charging tests |
| Camera/video | Source gap audits exist | camera_v2/VFE/CSID/CSIPHY/CCI/sensors and VIDC/CVP port |
| Root: BakaSU | Pinned source staged; config and kernel compile passed | Official checker confirmation, manager detection, su grant/revoke, SELinux, reboot and suspend tests |
| Root: Magisk | Initrd/ramdisk prerequisites configured | Preserve and test Android boot v1 ramdisk, AVB and Magisk-patched boot |
| LZ4 | In-tree kernel LZ4 retained | API/consumer diff vs upstream v1.11.1; selective kernel-safe backport and tests |
| Physical stability | No physical boot evidence | Boot, encryption, touch, display, camera, thermal, charge, USB, suspend and long soak |

## Compatibility rules

- This is a Linux 5.10 kernel replacement for a ROM environment originally built around Linux 4.9.337. Linux 4.9 vendor `.ko` modules are not binary ABI-compatible by assumption; required modules must be rebuilt/ported for 5.10 or replaced.
- The repository contains build framework, patches, scripts and audits; CI fetches the complete kernel source from the pinned external repository. The main repository is not itself a complete in-tree Linux source checkout.
- Do not claim that DRM MSM substitutes for the legacy KGSL ABI, or that DWC3/Type-C config alone proves USB transfer or charging.
- Do not claim reduced stutter without repeatable device benchmarks. Preserve ArrowOS LMKD, PSI, memcg, ZRAM, BFQ and UCLAMP behavior before tuning.
- LZ4 v1.11.1 is a userspace release. Do not replace `lib/lz4` wholesale; selectively backport only kernel-compatible fixes.
- Magisk ramdisk support and BakaSU kernel hooks are separate paths. Test separately and do not claim simultaneous module-manager compatibility.

## Next engineering queue

1. Let the current Actions runs validate patch 0007, the updated build script and patch-check workflow. Record exact run IDs and source SHA.
2. Re-run the full build on the newest `main`; inspect the updated warning set and confirm the KVM warning is gone.
3. Extend DTB work from the single MP v2.1 target to the five real ROM board revisions, with semantic checks for reserved memory, ramoops, splash/CMA, QSEE, modem/ADSP, camera, GPU and secure display. Do not create identity-only wrappers.
4. Complete NVT and FTS/FT8719/FT5452 power, firmware, reset/IRQ, suspend/resume and recovery behavior. Add a separately reviewed DT2S implementation/acceptance path.
5. Port the legacy Adreno 630 KGSL/GMU/ION-facing driver contract and required firmware/cooling integration.
6. Port camera_v2 and media/VIDC/CVP dependencies.
7. Port PMIC fuel-gauge/SMB2/QPNP/QNOVO, USB-PD PHY, thermal alarm/VADC and charging dependencies.
8. Validate UFS/ICE/encryption, Android ZRAM backing, USB data roles, audio/DSP, Wi-fi/BT, modem, GNSS, fingerprint and sensors against the ROM's HAL/service contract.
9. Complete BakaSU's tagged integration checker and physical root tests; separately validate Magisk boot-image preservation/AVB.
10. Compare kernel LZ4 APIs and consumers with v1.11.1, then selectively backport/test safe changes.
11. Only after source/config and device bring-up gates pass, prepare `Image.gz`, boot image integration and flashable packaging.

## Release gate

No flashable release, bug-free claim, all-hardware-supported claim, or bootability claim until the exact Beryllium board/panel, boot chain, encrypted storage, vendor HAL interfaces, root modes, touch/display, power/thermal, camera, USB/charging and stability have passed physical-device testing.


---

## Newest checkpoint — Build #309 passed; raw Image build queued (2026-12-16 16:14 UTC)

Build #309 is the latest completed full build: [run 49838207464](https://github.com/synarwars/SynThink-5.10/actions/runs/49838207464), all 12 steps passed. Its artifact is diagnostics only, not flashable. The build framework now adds the uncompressed ARM64 `Image` target and exports it to `out/dist/Image`; `Image.gz` remains deferred.

- Build #310: [run 49842804344](https://github.com/synarwars/SynThink-5.10/actions/runs/49842804344), compiling the new raw Image target.
- Build #311: [run 49842839718](https://github.com/synarwars/SynThink-5.10/actions/runs/49842839718), newest workflow revision; toolchain setup passed and source checkout/build were still running at the last check.
- Patch validation #86: [run 49842803365](https://github.com/synarwars/SynThink-5.10/actions/runs/49842803365), passed.

Do not call raw Image flashable. After the newest build passes, integrate it into a temporary boot image using the exact ArrowOS 13 boot image, actual board-matched DTB and preserved Android boot v1 ramdisk/header/AVB metadata. No physical boot has yet been verified. Local GitHub checkout synchronization is blocked in this environment by DNS resolution failure; repository updates are committed to GitHub and this limitation is explicit.
