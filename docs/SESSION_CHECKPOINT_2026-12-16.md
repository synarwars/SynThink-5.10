# SynThink 5.10 — session checkpoint 2026-12-16

## Verified CI state

- Main Build #177: run [49677565089](https://github.com/synarwars/SynThink-5.10/actions/runs/49677565089), job 153017919036 — **SUCCESS**. All 10 build steps passed, including patch-format validation, pinned Linux source checkout, vmlinux/modules/DTB compile, config/output/checksum verification and diagnostics upload.
- Main Build #180: run [49677600669](https://github.com/synarwars/SynThink-5.10/actions/runs/49677600669), job 153018045319 — **SUCCESS**. Same full build pipeline passed.
- Build #177 artifact: 16944168611, SHA-256 ZIP digest `1804b75b7ca789a1b95d77c38c4b244ab28604ad6e017e8720c8edf5b8713237`.
- Build #180 artifact: 16944228413, SHA-256 ZIP digest `de1814dc59333a15b33e5fa32e7879fd389d12157aa3ca662d77da274e8d8fe1`.
- Staging full-source audit #380: run [49679428300](https://github.com/synarwars/SynThink-5.10/actions/runs/49679428300), job 153024446809 — **SUCCESS**. It passed pinned source completeness, GPU/Android ABI source audit, upstream AnyKernel3 template validation, build-script and source-manifest checks.
- Latest staging branch commit at this checkpoint: `f0c7a4a681e8b210a70b712874ea3fa56e407f3c`.
- Staging source audit #379 was cancelled by a newer push under concurrency policy; this is not a kernel compile failure.

## What these passes mean — and do not mean

- Linux 5.10.3 source can be built reproducibly for the Beryllium target with the current build framework and selected configuration.
- The main build outputs are diagnostic build outputs; they do not prove that the Arrosos13 vendor Linux 4.9 ABI is satisfied or that the phone boots.
- The main Build #177/#180 generated DTB artifacts still need binary inspection against the selected Arrosos13 MP v2.1 FDT. In particular, verify the device-specific XBL carveout `0x85d00000 + 0x200000`, removed_region endpoint, and every reserved-memory owner before accepting the memory map.
- No physical-device boot, runtime UFS/ext4 mount, touchscreen probe, display/GPU acceleration, camera, USB/charging, thermal or root-manager test is claimed.
- `Image.gz`, boot repacking, flashable ZIP and partition writes remain deferred by explicit user instruction.

## Newly recorded touchscreen evidence

- Exact POCO F1 Linux 4.9.337 donor is pinned: Aozora v10 commit `49ad7e7fe816d44bc99f6cacd21c142e79e04e66`.
- Donor source contains FocalTech FT8719 driver matching `focaltech,focal` and Novatek driver matching `novatek,NVT-ts`. The donor DTS has alternative Tianma NT36672A and EBBG FT8719 panel paths; both touch nodes share reset/IRQ GPIOs, so do not enable both blindly.
- FTS vendor source has embedded FT8719 firmware/pramboot but depends on Xiaomi DRM blank notifier APIs absent from target 5.10.3. A real 5.10 DRM/DPU notifier bridge is required; do not use a no-op notifier.
- NVT vendor driver expects firmware files `novatek_nt36672_e10.fw` and hardware variants. The inspected ROM/vendor and supplied modem-image filename inventories did not contain these names. Actual device modem/firmware partition contents remain unknown; boot-time update must stay disabled until verified.
- The target generic NT36xxx driver is not equivalent to the full 4.9 vendor NVT driver. NVT compatible/reset-gpios candidate remains subject to actual chip ID, build and generated-DTB verification.
- Detailed records: [TOUCHSCREEN_BACKPORT_PLAN.md](TOUCHSCREEN_BACKPORT_PLAN.md), [TOUCHSCREEN_PANEL_AUDIT.md](TOUCHSCREEN_PANEL_AUDIT.md).

## Remaining compatibility gates (ordered)

1. **Bootloader / board memory contract:** inspect Build #177/#180 DTB artifacts; reconcile selected physical board revision, XBL, removed_region, splash, ramoops, ramdump, RMTFS, TZ/QSEE and remoteproc reservations. Do not change ranges without source evidence.
2. **Android vendor ABI — highest functional blocker:** complete KGSL/SDE/MDSS/ION comparison against Arrosos13. Current target DRM/MSM DPU and ROM KGSL/SDE are distinct interfaces; enumerate ioctl, compat ioctl, memory allocation, sync/fence, GMU, SMMU, clocks and userspace expectations. Decide whether to port vendor KGSL/SDE or provide a fully compatible replacement. No graphics acceleration claim until tested.
3. **Storage and Android core:** UFS/QMP PHY, ICE, RPMh, ext4 first-stage mounts, dm-verity/fscrypt, Binder, SELinux, namespaces/cgroups and init/vendor hooks. Existing UFS/ext4 evidence is static only.
4. **Touch/display:** identify actual panel and touch IC from the device; port FTS and NVT only for confirmed variants; bridge suspend/blank notifications; verify regulators, pinctrl, GPIO ownership and firmware.
5. **Thermal / CPU / memory:** close TSENS, PMIC thermal/ADC, cooling maps, cpufreq/devfreq, LMK/MGLRU/PSI/cgroups and memory pressure. Defer scheduler/performance tweaks until correctness and runtime baseline.
6. **USB / charging / transfer:** close DWC3/QMP/Type-C, role-switch/extcon, gadget, charger PMIC, battery and USB data paths against vendor userspace.
7. **Camera / multimedia / audio / connectivity:** CSI/CCI/ISP, camera sensors, Venus/VIDC, FastRPC/CDSP, audio DSP, Wi-Fi/BT, modem and IPA firmware paths.
8. **Root:** separately integrate pinned BakaSU v4.2.0-rc3 using `CONFIG_KSU=y` + Manual Hook for this non-GKI target; compare every hook prototype/callsite and validate manager handshake. SUSFS is a separate manual non-GKI backport. Magisk requires independent ramdisk/boot integration testing.
9. **Runtime and boot:** only after static gates close, prepare a reversible test boot with original boot/recovery preserved; capture UART/earlycon, dmesg, mount, probe, suspend/resume and root logs.

## BakaSU decision

- User-pinned release: v4.2.0-rc3, exact commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`.
- Upstream documentation states Manual Hook supports non-GKI kernels; Tracepoint Syscall Redirect is GKI2-only. Use Manual Hook for this custom Beryllium kernel. The setup script must not be piped/run blindly because the exact release script follows a moving ReSukiSU branch; vendor the exact pinned source and review Kbuild/Kconfig/hook wiring.
- No BakaSU code is integrated yet. Magisk and BakaSU are not runtime-tested.

## Current checkpoint

- Compile pipeline: **PASS** on main Build #177 and #180.
- Staging full source audit: **PASS** on #380.
- Reserved-memory / generated-DTB acceptance: **OPEN**.
- KGSL/SDE/ION Android vendor ABI: **BLOCKED / OPEN**.
- FTS/NVT runtime and firmware closure: **OPEN**.
- BakaSU / Magisk: **NOT INTEGRATED / NOT TESTED**.
- Physical boot: **NOT TESTED**.
- Image.gz and packaging: **DEFERRED**.


## Correction after direct Build #180 artifact inspection

The pending generated-DTB check above has now been completed for Build #180. See [BUILD_180_DTB_CONFIG_AUDIT.md](BUILD_180_DTB_CONFIG_AUDIT.md).

- The actual DTB contains XBL `0x85d00000 + 0x200000` and the NVT node compatible `novatek,nt36672a`.
- UFS/QMP UFS PHY and Tianma DSI panel nodes are present/enabled in the generated DTB.
- The config confirms ext4, UFS/QCOM/ICE, TSENS/thermal, CPUFreq, DRM/MSM DSI, generic ION and DWC3 gadget support.
- Explicit blockers confirmed by the artifact: no KGSL config; generic ION does not prove legacy vendor ION ABI compatibility; no FocalTech driver; NVT is only a candidate binding; DWC3 dual-role and host config are disabled; no BakaSU config; zero loadable modules.
- XBL is now **generated-DTB verified**, but the overall reserved-memory contract remains **BLOCKED** due to other carveout differences and unknown physical board selection.
