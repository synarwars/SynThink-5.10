# Linux 4.9 reference source audit — Chimera / SynThink

Updated: 2026-12-15

## Reference source

The existing SynThink Linux 4.9 project README identifies:
- Kernel base: https://github.com/xMikkkaa/chimera_kernel_beryllium
- Root implementation: BakaSU, pinned to `v4.2.0-rc3`
- Package/install base: AnyKernel3

The custom `boot-4.9-gua.img` in the ArrowOS release has banner `4.9.337-SynThink` and build date 2026-12-13. Its appended DTBs provide five Beryllium variants (see `REFERENCE-BOOT-4.9-GUA.md`).

## Device feature config in Chimera 4.9

Direct inspection of `xMikkkaa/chimera_kernel_beryllium:main` `arch/arm64/configs/beryllium_defconfig` confirms:

### Touchscreens
- `CONFIG_TOUCHSCREEN_NT36XXX=y` — Novatek NT36xxx.
- `CONFIG_TOUCHSCREEN_FTS=y` — vendor FocalTech driver in `drivers/input/touchscreen/focaltech_touch`.
- `CONFIG_TOUCHSCREEN_SYNAPTICS_DSX_FORCE=y` and I2C force support.
- `CONFIG_CONFIG_TOUCHSCREEN_ST_FTS=y` also appears in this source tree; preserve exact symbol spelling only if its Kconfig definition confirms it is intentional.

This gives a concrete legacy reference for the two ROM DTB nodes:
- Novatek `novatek,NVT-ts`, firmware `novatek_nt36672_e10*.fw`.
- FocalTech `focaltech,focal`, project `e10`, vendor GPIO and supply properties.

### Touchscreen porting blockers found in the 4.9 vendor sources

- The Chimera Novatek driver is a much better fit than the 5.10 in-tree driver: it matches `NVT-ts`, reads `novatek,reset-gpio` / `novatek,irq-gpio`, reads the three regulator names from DT (`vddio`, `lab`, `ibb`), and loads the two NT36672 E10 firmware names from the `novatek,cfg_0/cfg_1` child nodes.
- The 4.9 Novatek driver still uses early-suspend and legacy DRM notifier hooks. The 5.10 port must retain its I2C/IRQ/firmware/PM behavior while replacing those legacy hooks with the standard 5.10 `dev_pm_ops` path.
- The Chimera FocalTech driver matches the ROM's custom `focaltech,reset-gpio`, `focaltech,irq-gpio`, `focaltech,max-touch-number`, `focaltech,display-coords` and `focaltech,project-name` properties. It also uses the ROM's `vddio`, `lab` and `ibb` supplies.
- The FocalTech 4.9 source additionally requests an `avdd` regulator, but the decoded ROM FocalTech node has no `avdd-supply` property. A 5.10 port must make this rail optional only after verifying the board power design; do not silently invent an AVDD phandle.
- FocalTech also contains legacy early-suspend and DRM notifier paths. Use standard 5.10 device PM callbacks and remove/replace the old interfaces rather than adding a fake early-suspend framework.

### Camera
- `CONFIG_MEDIA_CAMERA_SUPPORT=y`.
- `CONFIG_SPECTRA_CAMERA=y`.
- `CONFIG_MSM_CAMERA` and `CONFIG_MSMB_CAMERA` are not set in this defconfig.
- Source includes the vendor Qualcomm MSM camera stack under `drivers/media/platform/msm/camera_v2`.

The 5.10 source's mainline CAMSS driver is not a drop-in replacement for the vendor Spectra stack expected by the Android camera HAL. Porting the required camera path is a separate major task.

### Storage / encryption
- `CONFIG_SCSI_UFSHCD=y`, `CONFIG_SCSI_UFSHCD_PLATFORM=y`, `CONFIG_SCSI_UFS_QCOM=y`, `CONFIG_SCSI_UFS_QCOM_ICE=y`.
- `CONFIG_FS_ENCRYPTION=y`, EXT4/F2FS encryption and block inline encryption are enabled.
- `CONFIG_ZRAM=y`, `CONFIG_ZSMALLOC=y`, `CONFIG_SWAP=y`; `CONFIG_ZRAM_WRITEBACK` is disabled in this 4.9 reference defconfig despite the ArrowOS fstab backing-size flag.

For 5.10, use the newer UFS crypto API and the SDM845 embedded ICE path already present in the source DTS; do not copy the old `SCSI_UFS_QCOM_ICE` symbol blindly. The 5.10 target enables ZRAM writeback to expose the backing_dev interface requested by Android 13 fs_mgr.

## Root implementation

The SynThink 4.9 README specifies BakaSU `v4.2.0-rc3` as the root implementation. BakaSU is a KernelSU-family fork, so the `KernelSU:` strings found in the 4.9 GUA kernel are consistent with that family, but binary strings alone do not prove its exact configuration or runtime state.

For the 5.10 port:
1. Inspect the exact BakaSU commit/API pinned by the SynThink 4.9 build workflow.
2. Verify it supports this 5.10 kernel branch and its arm64 task/mm structures before importing.
3. Preserve Android 13 SELinux and boot/ramdisk compatibility.
4. Test root grant, daemon startup, manager handshake, mount namespace and module loading separately.
5. Test Magisk ramdisk patching separately. Do not assume KernelSU/BakaSU module mounting and Magisk Magic Mount can coexist without conflict.

## Porting policy

Treat Chimera 4.9 as a feature/DT compatibility reference, not as a patch source to copy wholesale. Port each driver with its matching DTS, firmware files, power/IRQ/reset semantics, kernel API adaptations, Kconfig and Makefile entries. Build each port incrementally and run a probe/runtime test before marking it supported.
