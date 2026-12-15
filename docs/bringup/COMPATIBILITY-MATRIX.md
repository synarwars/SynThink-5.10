# SynThink 5.10 — POCO F1 / ArrowOS 13 compatibility matrix

This document is the integration gate for moving the Beryllium Linux 5.10 source onto the ArrowOS 13 userspace currently shipped with a Linux 4.9 boot image. A successful compile is necessary, but it is not proof of boot compatibility.

## Platform baseline

| Area | Evidence / current state | Required gate |
|---|---|---|
| SoC | Qualcomm SDM845 / Beryllium | Keep Qualcomm clock, interconnect, pinctrl, regulator, power-domain and firmware dependencies enabled. |
| Primary storage | UFS 2.1 | Boot cmdline explicitly names `androidboot.boot_devices=soc/1d84000.ufshc`; require UFSHCD, platform, Qualcomm and UFS crypto support, then validate ICE/fscrypt mounts at runtime. |
| Existing ROM kernel | Linux 4.9.337 | Do not assume Linux 4.9 vendor kernel modules can load on 5.10. Rebuild any required external module against this exact 5.10 tree and config. |
| Boot image | Android boot header v1, gzip kernel payload, appended FDT collection | Preserve ramdisk, cmdline, AVB/vbmeta behavior and select a DTB matching the physical board revision. Image.gz packaging remains deferred. |
| Filesystems | ROM mounts system/system_ext/vendor as EXT4; userdata supports EXT4/F2FS | Require EXT4, F2FS, VFAT, dm-verity, dm-crypt, default-key, fscrypt inline crypto and OverlayFS; validate real mount/encryption after boot. |
| Removable storage | ROM fstab exposes `/storage/sdcard1` through `8804000.sdhci` | Keep MMC/SDHCI support for the removable SD slot; this is not the primary `/data` storage path. |

## Device revision and panel variants

ArrowOS boot image audit found five Beryllium FDT variants: P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1. The current 5.10 DTS board ID `<69 0>` corresponds to MP v2.1 only. Keep board-specific differences; do not duplicate a single DTB under several board IDs.

A follow-up audit of all five Beryllium DTBs found both touchscreen nodes in every variant: Novatek `novatek,NVT-ts` at I2C 0x62 (status `ok`) and FocalTech `focaltech,focal` at I2C 0x38 (status property absent, therefore enabled by DT default). Each DTB also contains four panel descriptions: Tianma RM69299 command mode (1080x2248), Tianma NT36672A video (1080x2246), EBBG FT8716 video (1080x2160), and EBBG FT8719 video (1080x2246). The ROM DTB inventory alone does not prove which one is selected at runtime. Do not blindly enable all four panel pipelines or assume a single Tianma NT36672A DTS supports all hardware revisions; determine the panel-selection mechanism and preserve the matching touch/panel pairing.

The upstream POCO F1 touchscreen patch series separates shared prerequisites from panel-specific touch support:

- Shared QUPv3/GPI-DMA and pinctrl requirements.
- Novatek NT36672A touchscreen for the Tianma panel variant.
- FocalTech FT8719 touchscreen for the EBBG panel variant.

The patch series was accepted upstream as:
- Common touchscreen infrastructure: `424246ed3e5d1d7b4a33e2b13a30c8d1b284fad5`
- Tianma touchscreen node: `2be670d00b4002f56b11a57a510540001ef1cacb`
- EBBG touchscreen node: `a18226be95c7ae7c9ec22fd31a6124bef5675c64`

Reference discussion: https://lists.openwall.net/linux-kernel/2024/10/08/111 and acceptance: https://lists.openwall.net/linux-kernel/2025/05/11/431.

## Touchscreen driver compatibility blockers

### Novatek

- ArrowOS ROM DTB node currently advertises `novatek,NVT-ts`.
- The selected 5.10 `nt36xxx.c` OF match table advertises only `novatek,nt36525`, even though its chip-ID table includes an NT36672A family entry.
- The current driver requests generic `reset` GPIO and supplies `vdd` / `vio`. The ROM node uses vendor-specific reset properties and `vddio`, `lab`, `ibb` supplies, with a vendor-specific NVT node at I2C address 0x62.
- Current upstream Linux has a separate `novatek-nvt-ts.c` driver and binding for `novatek,nt36672a-ts`, used with a different DT representation and I2C address. This is a better reference for a modern device-tree port, but it is not a drop-in match for the ROM's legacy node.
- Therefore adding `novatek,NVT-ts` to the old OF table alone is unsafe. Port the proper Beryllium NT36672A integration or reconcile the DTB properties, power sequencing, firmware loading, IRQ polarity and suspend/resume behavior as one tested change.

### FocalTech

- ROM DTB advertises `focaltech,focal`; upstream POCO F1 EBBG support uses the FT8719 controller and a dedicated `focaltech,fts` binding.
- The 5.10 branch's `edt-ft5x06.c` does not contain FT8719 chip data or a `focaltech,ft8719` OF match, so it is not currently usable for this device.
- Current upstream Linux has added FT8719 support to the EDT driver and a dedicated EBBG FT8719 panel driver. The safer port candidate is the upstream FT8719 support plus its matching binding/DT nodes, rather than blindly enabling the generic old 5.10 driver or importing an unrelated vendor FTS stack.
- Upstream EBBG DT uses `focaltech,ft8719`, standard reset/IRQ GPIOs, `iovcc` / `vcc` supplies and a panel phandle. The ROM DT uses vendor-specific `focaltech,focal` properties. Reconcile the binding, supply rails, GPIO polarity, firmware/bootloader behavior, gesture wake, suspend/resume and coordinate range as a single controlled port. Enable only for the matching EBBG variant.

## Display and graphics

- Keep MSM DRM, DSI host/PHY, MDSS/SDE, GPU/GMU, clocks, regulators, IOMMU, interconnect and backlight dependencies coherent.
- Confirm actual panel vendor/model (Tianma RM69299, Tianma NT36672A, EBBG FT8716 or EBBG FT8719) before selecting panel DTS and driver. Current upstream support for Tianma NT36672A and EBBG FT8719 is a useful reference, but the other two ROM panel definitions still need matching 5.10 drivers or a proven vendor-compatible path.
- Compare DSI lane count, mode timings, reset sequence, power rails, backlight and touch coordinate dimensions with the matching ROM DTB and physical device.
- A successful DTB compile does not establish that the panel initializes or that touch coordinates are correct.

## Memory, performance and stability

- ArrowOS fstab requests a 3 GiB ZRAM device and 512 MiB backing store.
- The exact ROM fstab requests `/dev/block/zram0` with `zramsize=3221225472`, `max_comp_streams=8`, and `zram_backingdev_size=512M`. Android 13 fs_mgr's `PrepareZramBackingDevice()` creates `/data/per_boot/zram_swap`, attaches it to a loop device, then writes that loop path to `/sys/block/zram0/backing_dev`. Therefore the kernel must provide built-in `CONFIG_SWAP=y`, `CONFIG_ZSMALLOC=y`, `CONFIG_ZRAM=y`, `CONFIG_ZRAM_WRITEBACK=y`, and `CONFIG_BLK_DEV_LOOP=y`, plus BLOCK/SYSFS/CRYPTO and the required compression backends. Enabling the interface does not automatically perform writeback; userspace controls idle/writeback operations. Protect UFS endurance and foreground I/O latency with a conservative runtime policy.
- Keep PSI, memcg/cgroups, CPUFreq/CPUIdle, thermal, devfreq and Energy Model dependencies. Avoid arbitrary scheduler, CPU boost or thermal changes before a stable baseline boot.
- This source branch does not expose the MGLRU option expected by newer kernels, and it does not include the older Android in-kernel lowmemorykiller path. MGLRU/Simple-LMK work must be a deliberate compatible backport, not a guessed Kconfig toggle.
- Validate stutter with repeatable app launch, multitasking, memory-pressure, sustained I/O and thermal tests. No zero-stutter claim is valid from compile-only evidence.

## Android init scheduler and memory-pressure contract

- The extracted ArrowOS `system/etc/init/lmkd.rc` starts the userspace `/system/bin/lmkd` service and gives it `readproc`, `SYS_RESOURCE`, `SYS_NICE`, and PSI-related runtime property controls. Keep `CONFIG_PSI=y`, `CONFIG_CGROUPS=y`, `CONFIG_MEMCG=y`, `CONFIG_CPUSETS=y`, and `CONFIG_CGROUP_SCHED=y`; do not add Simple LMK as a replacement without first proving a need and checking LMKD interaction.
- `system/etc/init/hw/init.rc` creates `/dev/cpuctl` groups and writes `cpu.uclamp.min` / `cpu.uclamp.latency_sensitive`; the 5.10 defconfig has `CONFIG_UCLAMP_TASK=y` and `CONFIG_UCLAMP_TASK_GROUP=y`, which are the relevant modern interfaces.
- The same ROM init also creates `/dev/stune` groups and writes `schedtune.boost` / `schedtune.prefer_idle`. The selected 5.10 source has no `kernel/sched/tune.c` or schedtune Kconfig integration, so those legacy cgroup operations are not currently provided. This is a concrete Android-init compatibility gap: port the legacy schedtune interface carefully or demonstrate a supported userspace fallback; do not claim equivalent behavior merely because UCLAMP is enabled.
- The ROM init writes scheduler sysctls (`sched_tunable_scaling`, `sched_latency_ns`, `sched_wakeup_granularity_ns`, `sched_child_runs_first`); validate these nodes exist in the resulting kernel and that the writes succeed. Keep this separate from the `/dev/stune` cgroup interface.
- Reference legacy Beryllium implementation for schedtune review: https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f/kernel/sched.

## Root and module management

- Magisk is primarily a boot/ramdisk and init integration. Preserve the original ArrowOS ramdisk, init scripts, SELinux policy and AVB behavior; validate Magisk only after a working boot image is produced.
- KernelSU current official integration is GKI-oriented. The official non-GKI guide is archival and identifies v0.9.5 as the last non-GKI integration path. If KernelSU is required, pin the exact legacy version and verify its hooks/KPROBES against this 5.10 tree; do not install current mainline KernelSU blindly.
- `CONFIG_MODULES=y` only enables loadable module infrastructure. It does not make 4.9 modules ABI-compatible with 5.10.

## Acceptance gates before boot-image packaging

1. Build `vmlinux`, all configured modules and all Beryllium DTBs; validate required config and checksums.
2. Resolve the actual board ID and panel variant, then test the corresponding DTB selection.
3. Verify storage and encryption prerequisites against ArrowOS fstab, including the fs_mgr-created loop backing device for ZRAM; keep automatic writeback policy disabled until runtime measurements justify it.
4. Validate UFS/ICE encryption for userdata and SDHCI removable-card support; port and compile the correct touchscreen driver(s), display/panel support and all device-specific dependencies.
5. Review boot header, ramdisk, init, SELinux, AVB/vbmeta and cmdline preservation.
6. Package only after the above gates pass; perform a recoverable first boot and test storage, display, touch, radio, Wi-Fi, Bluetooth, audio, USB, sensors, root and suspend/resume.

`Image.gz` generation and flashable packaging remain explicitly deferred until the structural and compatibility gates are complete.
