# Build #214 resolved config and DTB audit

Date: 2026-12-16
Build: https://github.com/synarwars/SynThink-5.10/actions/runs/49721318188
Build commit: bfdeb8818e43c33cd0dc0017e62d0251d33899e1
Pinned kernel source: 8675b51ec28a3feafed4e230dd9f62f11b3d8903

## Artifact integrity

- vmlinux SHA-256: 64a76c6b26283dedf48f414d3ae7ad8dfcbba26c3cc60dabbd0ed7b72d0fab89.
- sdm845-xiaomi-beryllium.dtb SHA-256: cbadeeeb74eaaca484b7214807b25f6edb55264bdc2e55ceb4b54e9bc5a79f8a.
- Resolved config: kernel.config in the Build #214 diagnostics artifact.

## Confirmed configuration groups

- Android core: CONFIG_ANDROID=y, CONFIG_ANDROID_BINDER_IPC=y.
- Root integration: CONFIG_KSU=y, CONFIG_KSU_MANUAL_HOOK=y, automatic setuid/initrc/input hooks enabled. BakaSU source objects were archived into drivers/kernelsu/built-in.a and linked into vmlinux. Runtime manager handshake, root grant, modules and SELinux behavior remain untested.
- CPU/memory: CPUFreq + schedutil, devfreq governors, PSI, MEMCG, memory hotplug, zRAM/zsmalloc.
- Thermal: generic thermal framework, CPUFreq/devfreq cooling and QCOM TSENS enabled. Board-specific sensor calibration, trips, PMIC thermals and sustained load behavior remain unverified.
- Storage: ext4 and F2FS enabled, including F2FS compression and LZ4 codec.
- USB: DWC3 + QCOM glue, gadget/configfs, USB role switch, Type-C/TCPM and USB storage enabled. This is compile/config presence only; actual Type-C controller, PHY, charger role, VBUS, data transfer and suspend/resume still need board validation.
- Memory/display foundation: ION, ARM SMMU, DRM/MSM and SDM845 display-related nodes/config are present.
- Camera: generic V4L2 framework is present, but no Qualcomm camera ISP/ICP/CSIPHY/CSID/CCI/VFE stack was found in the resolved config. Camera functionality is not integrated.
- Charging: PMIC SPMI, regulators, Type-C and generic power_supply are present, but no dedicated battery gauge/charger driver was found in the resolved config. Charging and battery reporting are not accepted.

## DTB observations

The built DTB identifies xiaomi,beryllium and qcom,sdm845; contains an Adreno 630.2 GPU node, a ZAP shader memory-region reference, reserved-memory entries, a Novatek I2C node with compatible novatek,nt36672a, and a DSI panel node tianma,nt36672a.

This is the generated kernel DTB, not proof it matches the Arrosos13 vendor FDT/DTBO. The previously inspected ROM vendor FDT candidate advertises novatek,NVT-ts; exact installed ROM FDT, board revision and panel node must be compared before selecting bindings. Do not merge FTS and NVT nodes on shared reset/IRQ resources.

## Critical blockers

1. KGSL: CONFIG_QCOM_KGSL and KGSL source/Kconfig/Makefile integration are absent. DRM/MSM is not a drop-in Android vendor KGSL implementation. Adreno 630 acceleration remains BLOCKED until KGSL/GMU, SMMU context banks, QMP/AOP, clocks, secure VMID/buffers, ZAP firmware and SDE/HWC ABI are closed.
2. Camera: vendor ISP/ICP/CSIPHY/CSID/CCI and firmware path absent from this config; generic V4L2 alone is insufficient.
3. Charging: dedicated charger and fuel-gauge integration absent from this config; generic power_supply alone is insufficient.
4. Touch: NVT/EDT object compile passed, but exact panel IC, ROM compatible, firmware, regulators, IRQ/reset and DT2W/DT2S are not runtime-verified.
5. ROM boot: generated DTB/reserved-memory has not been compared to the actual Arrosos13 boot FDT/DTBO and reserved-memory/firmware layout.

## Status

- Build vmlinux + DTB: PASS.
- Build configuration presence: PASS for the groups listed above.
- Hardware/runtime functionality: NOT TESTED.
- Arrosos13 Linux 4.9 ROM boot compatibility: OPEN/BLOCKED pending exact ROM boot artifacts and vendor ABI comparison.
- Image.gz and boot image: intentionally deferred.

## Exact DTB identity and reserved-memory map

Generated DTB root properties:
- model: Xiaomi Pocophone F1
- compatible: xiaomi,beryllium; qcom,sdm845
- qcom,msm-id: 0x141, 0x20001
- qcom,board-id: 0x45, 0

Twenty reserved-memory child ranges were parsed:
- 0x85700000 + 0x00600000
- 0x85d00000 + 0x00200000
- 0x85fc0000 + 0x00020000
- 0x85fe0000 + 0x00020000 (qcom,cmd-db)
- 0x86000000 + 0x00200000
- 0x86200000 + 0x04900000 (TZ)
- 0x8ab00000 + 0x01400000
- 0x8bf00000 + 0x00500000
- 0x8c400000 + 0x00010000
- 0x8c410000 + 0x00005000
- 0x8c415000 + 0x00002000
- 0x8c500000 + 0x01e00000 (ADSP)
- 0x8e300000 + 0x00100000 (WLAN MSA)
- 0x8e400000 + 0x07800000 (MPSS/modem)
- 0x95c00000 + 0x00500000
- 0x96100000 + 0x00800000
- 0x96900000 + 0x00200000
- 0x96b00000 + 0x01400000
- 0x97f00000 + 0x00100000
- 0xf6301000 + 0x00200000 (qcom,rmtfs-mem)

These are generated-DTB values only. They must be diffed against the exact Arrosos13 selected FDT and vendor firmware reservations before boot. A syntactically valid map is not proof of correct TZ, modem, ADSP, WLAN, RMTFS, GPU or splash-framebuffer ownership. Upstream Beryllium bring-up also documents a bootloader-dependent SMMU/splash framebuffer handoff hazard; see ARROSOS13_BOOT_CHAIN_COMPAT_AUDIT.md.
