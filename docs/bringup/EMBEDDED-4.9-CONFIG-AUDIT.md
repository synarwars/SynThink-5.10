# Embedded Linux 4.9 kernel config audit
Updated: 2026-12-15
Source: ArrowOS audit run #47, artifact `ArrowOS13-beryllium-ROM-vendor-audit`.

## Embedded configs recovered from both boot images

The ROM audit found and extracted IKCONFIG payloads from both compressed kernels:

| Image | Embedded config header | Options |
|---|---|---:|
| `boot.img` | `# Linux/arm64 4.9.337 Kernel Configuration` | 1,625 |
| `boot-4.9-gua.img` | `# Linux/arm64 4.9.230 Kernel Configuration` | 1,524 |

The alternate GUA kernel banner reports 4.9.337-SynThink, while its embedded config header says 4.9.230. Treat the extracted config as the embedded build configuration snapshot, and use the stock `boot.img` 4.9.337 config as the closest ROM compatibility baseline. Do not assume the GUA config snapshot fully describes every post-config patch in its binary.

## Features enabled in the stock ROM 4.9.337 config

- Touch: `CONFIG_TOUCHSCREEN_NT36XXX=y`, `CONFIG_TOUCHSCREEN_FTS=y`, Synaptics DSX and forced I2C support.
- Camera: `CONFIG_MEDIA_CAMERA_SUPPORT=y`, `CONFIG_SPECTRA_CAMERA=y`.
- Root: `CONFIG_KSU=y`, `CONFIG_KSU_LSM_SECURITY_HOOKS=y`.
- Android scheduler ABI: `CONFIG_SCHED_TUNE=y`, `CONFIG_CGROUP_SCHEDTUNE=y`.
- Memory: `CONFIG_PSI=y`, `CONFIG_MEMCG=y`, `CONFIG_ZRAM=y`, `CONFIG_ZRAM_WRITEBACK=y`, `CONFIG_ZSMALLOC=y`, `CONFIG_SWAP=y`.
- UFS/ICE: `CONFIG_SCSI_UFSHCD=y`, platform UFS, `CONFIG_SCSI_UFS_QCOM=y`, `CONFIG_SCSI_UFS_QCOM_ICE=y`.
- Fingerprint: `CONFIG_INPUT_FINGERPRINT=y`, `CONFIG_FINGERPRINT_FPC_TEE=y`, `CONFIG_FINGERPRINT_GOODIX_TA=y`.
- Power/battery/haptics: `CONFIG_QPNP_FG_GEN3=y`, `CONFIG_QPNP_SMB2=y`, `CONFIG_QPNP_QNOVO=y`, `CONFIG_LEDS_QPNP_HAPTICS=y`, `CONFIG_REGULATOR_QPNP_LABIBB=y`.
- Audio: WCD934X, WSA881X, TAS2559, QDSP6, WCD DSP GLINK and SDM845 machine support.
- Secure world: `CONFIG_QCOM_SCM=y`, `CONFIG_QSEECOM=y`.

The GUA 4.9.230 config retains the touch, Spectra camera, schedtune, fingerprint, fuel-gauge, charger and haptics groups, but has `CONFIG_KSU` unset and `CONFIG_ZRAM_WRITEBACK` unset. This differs from the stock ROM boot config and is why the two images must be tracked separately.

## Difference against the compiled Linux 5.10 Run #102 config

Run #102 compiled `vmlinux`, modules target and the Beryllium DTB and uploaded its generated `.config`. That generated config has:
- Present: NT36XXX, MSM DRM, audio/QDSP6/WCD, UFS QCOM, `SCSI_UFS_CRYPTO`, block inline crypto, EXT4/F2FS, ZRAM/ZSMALLOC/SWAP/ZRAM_WRITEBACK, PSI/memcg, ATH10K and QCA Bluetooth HCI UART.
- Missing: vendor FocalTech `TOUCHSCREEN_FTS`, Synaptics DSX, Qualcomm `SPECTRA_CAMERA`, `SCHED_TUNE` / `CGROUP_SCHEDTUNE`, `KSU`, FPC/Goodix fingerprint, QPNP SMB2/FG Gen3 and QPNP haptics.

The 5.10 UFS crypto option is a newer API replacement for the old 4.9 `SCSI_UFS_QCOM_ICE`; do not copy the obsolete symbol into the 5.10 tree.

## Implications and order

1. Preserve the 5.10 core build and its modern UFS inline-crypto path.
2. Port the complete Android 5.10 schedtune interface expected by ArrowOS `/dev/stune`; UCLAMP is not an equivalent ABI.
3. Integrate BakaSU v4.2.0-rc3 manual hooks (or the chosen KSU-compatible implementation) after the base build; stock 4.9 config proves KernelSU was enabled in the ROM's primary boot image.
4. Port FocalTech and retain the existing Novatek family with the exact ROM DT properties and firmware.
5. Port Qualcomm Spectra camera_v2 and sensor graph expected by the camera HAL.
6. Port FPC/Goodix fingerprint, QPNP SMB2/fuel gauge, and QPNP haptics only after confirming the actual PMIC and sensor variants in the Beryllium DTBs.
7. Test each subsystem on hardware; an enabled config symbol is not proof that its driver probes or the HAL works.

## Evidence and artifacts

- ROM audit run #47: https://github.com/synarwars/SynThink-5.10/actions/runs/49668381504
- Artifact SHA256: `279de0222f2058d67d48d1493b8ca703580c9b2f7d1a6869307e9b5af95d68e0`
- Embedded config files in the artifact: `images/boot.config` and `images/boot-4.9-gua.config`.
- Dual-image DTB report: `boot-images-comparison.json`.

The configs are evidence of the original kernel build settings, not a substitute for probing and runtime tests on the physical POCO F1.
