# ArrowOS 13 / Linux 4.9 boot and touchscreen audit — 2026-12-17

Source artifact: `ArrowOS13-beryllium-ROM-vendor-audit`, workflow #49.
- Workflow: https://github.com/synarwars/SynThink-5.10/actions/runs/49958115662
- Artifact SHA-256: `17392029d6a22a8294ff466a7eef0e9f8baf5129cf91e11fd2c5e187c0e59fb0`
- ROM archive: `source-romarrow13.zip`, SHA-256 verified by the workflow as `fe4bc469ca706968d47273c42056d69520efd8e52b4fe9e3e1f34810f9852da1`

## Boot image facts

### ArrowOS 13 `boot.img`

- Android boot header v1, page size 4096.
- Kernel payload: gzip, 22,779,258 bytes; uncompressed kernel 39,462,936 bytes.
- Ramdisk: gzip, 1,364,576 bytes; uncompressed ramdisk 3,029,760 bytes.
- Appended DTB region: 7,108,841 bytes containing 17 DTBs.
- Kernel identifies as Linux `4.9.337-Etude-Op.13-No.2`.
- Boot image size: 67,092,480 bytes.
- Cmdline includes the Qualcomm serial console, `swiotlb=2048`, `androidboot.usbcontroller=a600000.dwc3`, UFS boot device and Android init/recovery settings.

### Alternate `boot-4.9-gua.img`

- Android boot header v1, page size 4096.
- Kernel payload: gzip, 16,749,844 bytes.
- Ramdisk: gzip, 1,362,149 bytes.
- Appended DTB region: 2,232,003 bytes containing five Beryllium DTBs.
- Kernel identifies as `4.9.337-SynThink` (Clang 18.1.3 build).
- This is a valuable Linux 4.9 boot-layout/DTB reference, not a source-code donor.

### Beryllium board matrix

The stock ROM image carries these Beryllium variants:

| DTB | Board ID | MSM ID |
|---|---:|---:|
| P2 v2.1 | 62, 0 | 321, 131073 |
| P1 v2.1 | 61, 0 | 321, 131073 |
| MP v2.1 | 69, 0 | 321, 131073 |
| P0 v2 | 60, 0 | 321, 131072 |
| P0 v2.1 | 60, 0 | 321, 131073 |

The current Linux 5.10 build matrix only verifies MP v2.1; the other four variants are still deferred. A package containing only the MP v2.1 DTB cannot be advertised as universal across all Beryllium revisions. Build and validate all five device-tree variants, or identify the exact device board ID before release packaging.

## Touchscreen findings

The stock ArrowOS and alternate 4.9 reference DTB inventories both expose the following legacy nodes on the Beryllium variants:

- NVT at I2C address `0x62`, compatible `novatek,NVT-ts`, firmware names `novatek_nt36672_e10_hw01.fw` and `...hw02.fw`, vendor ID `0x46`, hardware versions 1/2, reset GPIO 32 and IRQ GPIO 31.
- FocalTech at I2C address `0x38`, compatible `focaltech,focal`, project `e10`, maximum 10 touches, coordinates 1080x2246, lockdown address `0x1fa0`, timeout `0x3e8`, reset GPIO 32 and IRQ GPIO 31.

The ROM kernel configs confirm `CONFIG_TOUCHSCREEN_NT36XXX=y` and `CONFIG_TOUCHSCREEN_FTS=y`; the generic EDT `CONFIG_TOUCHSCREEN_FT5X06` is disabled. Thus the legacy ROM's `focaltech,focal` node belongs to the separate custom FTS driver family, not automatically to the Linux EDT driver.

Important compatibility issue:
- The current SynThink NVT patch registers `novatek,nt36672a`, while the ROM DTB uses `novatek,NVT-ts`. Add a deliberate compatible alias or migrate the Beryllium DTS to the modern binding; do not leave a silent probe mismatch.
- The current EDT FTS port registers `focaltech,ft5452` and `focaltech,ft8719`, while the legacy ROM DTB uses `focaltech,focal`. This generic node does not prove which FocalTech chip is installed. Do not map it to FT5452 or FT8719 without a panel/chip identification path.
- Upstream Linux device-tree work distinguishes Tianma + NVT NT36672A from EBBG + FT8719. Use separate panel-specific DTBs and never enable both drivers as if they were the same physical controller. References: https://lore-kernel.gnuweeb.org/lkml/20241208-pocof1-touchscreen-support-v2-1-5a6e7739ef45%40joelselvaraj.com/ and https://lkml.iu.edu/hypermail/linux/kernel/2405.2/04443.html

## Vendor/runtime facts

- Vendor module inventory: zero `.ko` files found in the reconstructed vendor image. This suggests the ROM's vendor kernel drivers are built-in, but does not remove userspace/kernel ABI requirements.
- Vendor firmware inventory includes `a630_gmu.bin`, `a630_sqe.fw`, `a630_zap.*`, `CAMERA_ICP.elf`, IPA firmware and TAS2559 DSP firmware.
- Vendor graphics HAL inspection finds a KGSL sysfs reference `/sys/class/kgsl/kgsl-3d0/gpu_available_frequencies`; KGSL/Adreno is therefore a boot/runtime requirement for the original graphics stack.
- Ramdisk fstab uses userdata encryption with ICE, zram swap configured to 3 GiB with 8 streams and a 512 MiB backing device, plus UFS and USB OTG mount entries. Kernel config/runtime gates must retain UFS/ICE, zram/writeback, USB and storage support.

## Packaging consequence

The boot images are header v1, page size 4096, with gzip kernel and ramdisk plus appended DTBs. AnyKernel3 must preserve the original ramdisk/cmdline/AVB state and install the correct kernel+DTB payload. Do not append only the MP v2.1 DTB and claim broad board support. First produce the five DTB variants and test image composition against the extracted Linux 4.9 reference. Physical recovery flash/boot remains a separate mandatory gate.

This audit is based on the ROM artifact and source DTB metadata. It does not prove that Linux 5.10 boots on the device.


## Shared GPIO / panel-selection safety

The legacy ROM DTB metadata shows both controller nodes refer to the same physical reset/interrupt pins:
- NVT reset GPIO 32 flags 0; IRQ GPIO 31 flags 8193.
- FocalTech reset GPIO 32 flags 1; IRQ GPIO 31 flags 2.

The reset polarity differs, and both nodes claim the same GPIO lines. Do not activate both NVT and FTS in one panel DTB. Build distinct Tianma/NVT and EBBG/FT8719 device-tree profiles (or prove a safe mutually-exclusive selection mechanism). A generic `focaltech,focal` node is not sufficient to identify FT5452 versus FT8719.


## Linux 5.10 driver contract recheck

Build #380's resolved config differs from the stock ROM config and must be tracked explicitly:
- SynThink #380 has `CONFIG_TOUCHSCREEN_NT36XXX=y` and `CONFIG_TOUCHSCREEN_EDT_FT5X06=y`.
- The SynThink config does not enable the ROM's separate custom `CONFIG_TOUCHSCREEN_FTS` driver. The EDT driver is a different driver family; it must not be treated as a drop-in match for legacy `focaltech,focal` without a validated compatible/property translation.
- The SynThink build script currently adds explicit EDT match data for `focaltech,ft5452` and `focaltech,ft8719`, optional IOVCC power sequencing, and an FT8719-only gesture implementation. These are source/build integrations, not proof that the ROM's generic FTS node probes or that the actual panel is FT8719.

Upstream driver/device-tree evidence narrows the hardware mapping:
- The upstream EDT patch adds FT5452 (5 contacts) and FT8719 (10 contacts). Its cover letter identifies FT8719 as the Poco F1 EBBG variant and FT5452 as the Shift6mq controller, not the default Poco F1 panel: https://lkml.iu.edu/hypermail/linux/kernel/2405.2/04443.html and https://lkml.iu.edu/hypermail/linux/kernel/2405.2/04444.html
- The reviewed Poco F1 DT series identifies Novatek NT36672A with Tianma and FocalTech FT8719 with EBBG. It also states FT8719 is integrated with the EBBG panel and should be power-sequenced through the `panel` phandle. The two variants are represented as separate Tianma and EBBG DTS profiles, with shared QUP/GPI-DMA/pinctrl support: https://lore-kernel.gnuweeb.org/lkml/lrgjgfupvtceac54tag7rn2hgglgaogic2n33q6vshbvv5exgq%40eqefsbvvdkdz/T/
- The upstream Tianma profile binds `novatek,nt36672a-ts` to `display_panel`; the EBBG profile binds `focaltech,ft8719` to `display_panel`. This is a safer reference than copying the ROM's generic vendor node verbatim.

Required follow-up before enabling touch wake in a release DTB:
1. Preserve generic MP v2.1 as wake-disabled until panel identity is resolved.
2. Create panel-specific Tianma/NVT and EBBG/FT8719 DTS variants using the upstream panel-link/power sequencing design adapted to Linux 5.10.
3. Port or translate the legacy `novatek,NVT-ts` and `focaltech,focal` properties only if retaining the stock ROM nodes; verify all regulator names, GPIO polarities, IRQ trigger, I2C controller and firmware paths.
4. Keep FT5452 generic EDT match/gesture support as an optional driver capability only; do not attach it to a Beryllium DTB without hardware evidence.
5. Run DT schema checks, compile all five board-ID variants, then verify NVT/FTS mutual exclusion and panel power sequencing. Physical touch and suspend/resume tests remain mandatory.


## Binary extraction and five-DTB differential — 2026-12-17 02:33 UTC

The workflow #49 artifact was downloaded and independently inspected locally. The extracted `boot-4.9-gua.img` SHA-256 is `7ee552be8c2351a096c908ea99bf55dcf75a2b75fbf5509343a980aff5b68f5e`. It is an Android boot header v1 image with 4096-byte pages. Its kernel payload is a gzip stream followed by the concatenated DTB blob (not a separate boot-header DTB field): the kernel payload is 16,749,844 bytes, gzip output is 39,421,976 bytes, and the trailing FDT sequence is 2,232,003 bytes. The five DTBs were extracted from that payload and saved in the local workspace at `/mnt/data/SynThink-5.10-workspace/arrowos-audit-49/images/boot-4.9-gua-dtbs/`.

| Extracted DTB | Board ID | MSM ID | Bytes | SHA-256 |
|---|---:|---:|---:|---|
| `appended-dtb-00.dtb` | 62, 0 | 321, 131073 | 446385 | `46f091ab0a75423c1f0d776afc1b0f27d06e051dad5ec2c360a6fb3acca44801` |
| `appended-dtb-01.dtb` | 61, 0 | 321, 131073 | 446385 | `ed8f893d31c337fd2259cf5964fdca9e67e36d83bdd2a5c30c6f8d37eb06597a` |
| `appended-dtb-02.dtb` | 60, 0 | 321, 131072 | 446463 | `3a1a04250ebbefc4e8fd3d596f2d63c960dab18c6f4c3223c46ae11919e32010` |
| `appended-dtb-03.dtb` | 69, 0 | 321, 131073 | 446385 | `154b99ff64e0b3ab508f4857cafb03c3abeac5f6b8a8551221ff9d19b67dd41f` |
| `appended-dtb-04.dtb` | 60, 0 | 321, 131073 | 446385 | `092a780ee3903b55bc9ae47b8e53e9dbb80b12a198fe36ab9aa3aed8a463958c` |

All five FDTs contain 2,881 nodes. Relative to MP v2.1 (DTB 03), P2 v2.1, P1 v2.1 and P0 v2.1 differ only in root `qcom,board-id` and `model`. P0 v2 differs in six properties: root `qcom,board-id`, `qcom,msm-id`, `model`, plus `qcom,enable-ahb-bus-workaround` under SPMI, `qcom,no-asid-retention` under apps SMMU, and the GCC compatible string. This gives a concrete, small hardware-delta matrix for porting the five 4.9 profiles to native 5.10 DTS; it does **not** justify relabeling one compiled 5.10 DTB as all five.

The binary audit also confirms that every one of these five 4.9 DTBs contains both `novatek,NVT-ts` and `focaltech,focal` nodes. NVT explicitly reports `status = "ok"`; FocalTech has no status property (which DeviceTree treats as enabled by default). Both nodes reference the shared reset/IRQ GPIO lines with different polarity metadata. The source image therefore does not itself establish a safe single-controller selection. The 5.10 port must identify the physical panel/controller and implement a deliberate mutually-exclusive selection or a proven safe probe policy before enabling either controller; do not copy both enabled nodes blindly.

**Packaging implication:** the working 4.9 image's DTBs are appended after the gzip stream inside the boot kernel payload. The 5.10 deliverable must therefore be a verified gzip kernel plus the complete, correctly ordered five-variant 5.10 FDT set (or a device-specific single FDT chosen from verified hardware identity). The existing `Image.gz` alone is not the final `Image.gz-dtb` payload. A repack/parse round-trip must preserve the original header, ramdisk, cmdline and AVB/vbmeta behavior before generating a recovery ZIP.


## ROM 4.9 versus current 5.10 config gates

The extracted `boot-4.9-gua` config shows:
- `CONFIG_QCOM_KGSL=y`, `CONFIG_QCOM_KGSL_IOMMU=y`;
- `CONFIG_ION=y`, `CONFIG_ION_MSM=y`;
- `CONFIG_DRM_MSM=y`;
- `CONFIG_SCSI_UFS_QCOM_ICE=y`, `CONFIG_CRYPTO_DEV_QCOM_ICE=y`;
- `CONFIG_ZRAM=y` (writeback disabled in that 4.9 config).

The Build #380 Linux 5.10 config shows:
- `CONFIG_QCOM_KGSL` disabled, while `CONFIG_DRM_MSM=y`;
- generic `CONFIG_ION=y` and `CONFIG_ION_SYSTEM_HEAP=y`, but no `CONFIG_ION_MSM`;
- `CONFIG_SCSI_UFS_CRYPTO=y`, which builds the 5.10 `ufs-qcom-ice.o` path, and the SDM845 SoC DTS provides the UFS ICE register resource (`reg-names = "std", "ice"`);
- `CONFIG_ZRAM_WRITEBACK=y`.

Therefore UFS inline crypto has a 5.10 implementation/config/resource path and should be runtime-tested rather than marked absent. The major GPU compatibility gap remains KGSL + Qualcomm ION ABI/heaps: generic ION/system heap is not automatically equivalent to the ROM's `ION_MSM` behavior. Preserve and validate the legacy KGSL/ION userspace ABI before enabling the vendor graphics stack.


## Legacy FocalTech node property contract (ROM binary extraction)

The five extracted ArrowOS boot-image Beryllium FDTs expose the legacy `focaltech@38` node with:
- `compatible = "focaltech,focal"`, I2C address `0x38`;
- `interrupt-parent = <&tlmm>`, IRQ GPIO 31 with legacy interrupt flags;
- `focaltech,reset-gpio = <&tlmm 32 GPIO_ACTIVE_HIGH>`;
- `vddio-supply`, `lab-supply`, and `ibb-supply`;
- `focaltech,max-touch-number = <10>`, coordinates 1080x2246, project `e10`, lockdown offset `0x1fa0`, timeout `0x3e8`;
- active/suspend pinctrl states and `focaltech,cutoff-power`.

This is not a direct property match for the current Linux 5.10 EDT integration, which expects `vcc-supply` and optional `iovcc-supply` and uses standard `reset-gpios`. Do not mechanically map `lab-supply`/`ibb-supply` onto EDT touch-controller rails: these are panel-bias rails in the display power domain. The FocalTech controller must be linked to the EBBG panel power lifecycle, and actual FT8719 IOVCC/VCC requirements must be traced from its hardware/driver source.

The ROM's legacy node does not identify which panel is populated. The 5.10 implementation needs separate Tianma+NVT and EBBG+FT8719 profiles, with the inactive controller absent/disabled, and must preserve GPIO polarity, IRQ trigger, I2C bus timing, regulator ownership and suspend/resume ordering. No EBBG DTB is enabled by this audit.


## Verified kernel payload / appended-DTB layout

The audit artifact was used to reconstruct the original kernel payload byte-for-byte:
- Stock `boot.img`: kernel payload is 15,670,417 bytes of gzip stream followed immediately by 7,108,841 bytes of raw concatenated DTBs (17 files). The total equals the Android header's 22,779,258-byte kernel size.
- Alternate `boot-4.9-gua.img`: 14,517,841 bytes of gzip stream followed by 2,232,003 bytes of raw concatenated DTBs (5 Beryllium files). The total equals its 16,749,844-byte kernel size.
- In both images, the first FDT magic occurs exactly at the end of the gzip stream, and the concatenated extracted DTBs byte-for-byte match the kernel payload suffix.

Therefore the correct kernel payload composition for this ROM is `Image.gz` followed by the raw DTBs in bootloader-selectable order (`Image.gz-dtb`), not a DTB appended inside the gzip stream and not a standalone boot.img replacement. AnyKernel3 can replace this payload while preserving the existing header-v1 ramdisk/cmdline.

## Board DTB delta

A normalized comparison of the five stock Beryllium DTBs shows P2 v2.1, P1 v2.1, MP v2.1 and P0 v2.1 have identical device-tree content after root model/board-id/msm-id normalization. P0 v2 has three additional legacy hardware properties:
- `qcom,enable-ahb-bus-workaround` on the SPMI arbiter;
- GCC compatible `qcom,gcc-sdm845-v2` instead of `qcom,gcc-sdm845-v2.1`;
- `qcom,no-asid-retention` on the apps SMMU.

The 5.10 target's mainline SPMI/SMMU/GCC drivers do not currently parse these vendor-specific quirks. Plan: generate and validate the four v2.1 DTBs from the common 5.10 board source first; keep P0 v2 deferred until its SPMI/SMMU quirks are explicitly ported and audited.


## EBBG FT8719 DRM panel driver gap — 2026-12-17 03:17 UTC

The pinned Linux 5.10.3 target contains the Tianma NT36672A panel driver but no EBBG FT8719 DRM panel driver/Kconfig symbol. Upstream EBBG FT8719 panel support was introduced after Linux 5.10 (Linux 6.0). The upstream implementation sequences three panel rails (`vddio`, `vddpos`, `vddneg`), reset GPIO and 4-lane RGB888 DSI video mode at 1080x2246. The upstream EBBG touchscreen DTS also links the FT8719 controller to the panel through `panel = <&display_panel>`, so touch power lifecycle follows the EBBG panel.

A first Linux 5.10-adapted driver source and idempotent staging helper have been committed for compile evaluation:
- `source-input/panel-ebbg-ft8719.c`
- `.github/scripts/apply-ebbg-ft8719-panel.py`

The target 5.10 DSI header provides `mipi_dsi_dcs_write_buffer()` but not the newer `mipi_dsi_dcs_write_seq()` helper, so the staged source wraps the older API. The source is now wired into `build-beryllium.sh`: the helper stages the file, adds Kconfig/Kbuild entries, selects `CONFIG_DRM_PANEL_EBBG_FT8719=y`, and the CI workflow requires that symbol and compiles the object. Build #388 is the first complete build attempt with this integration; it has not yet passed compile validation at this checkpoint. The driver is still **not attached to an EBBG DTS profile**, and no hardware timing/power validation has occurred. Local staging note: `/mnt/data/build384-audit/next-stage/EBBG_FT8719_PANEL_PORT_STAGING.md`.

References: https://lists.openwall.net/linux-kernel/2022/06/01/315 and https://github.com/torvalds/linux/blob/v6.0/drivers/gpu/drm/panel/panel-ebbg-ft8719.c .


## Tianma panel regulator-name mismatch corrected — 2026-12-17 03:24 UTC

A source-to-driver comparison found that the Linux 5.10 Tianma panel driver requests regulator consumer name `vddio`, but the Beryllium DTS spelled the property `vddi0-supply` (zero instead of the letter 'o'). That mismatch could leave the panel driver's I/O rail unresolved even though the DTS compiled. The build preparation now rewrites it to `vddio-supply` and asserts that the panel's `vddio`, `vddpos`, and `vddneg` rails match the driver's consumer names. It also asserts the NVT hardware I2C address `0x62` and the driver's separate firmware dummy address `0x01`.

- Fix commit: `3dd4588e0129da805902203a6c6f3b8d1e6cfc58`.
- Build with EBBG FT8719 panel integration and corrected Tianma regulator name: https://github.com/synarwars/SynThink-5.10/actions/runs/49965974758 (queued at checkpoint).
- This is a static source-contract fix; regulator voltage/load and actual panel operation still require hardware testing.


## Five-board DTS generation port staged — 2026-12-17 03:31 UTC

The exact board matrix was compared against the five extracted ArrowOS 4.9 FDTs. The MP v2.1 profile is the common source; P2 v2.1, P1 v2.1 and P0 v2.1 differ only in root board-id/model, while P0 v2 additionally changes the root MSM revision plus three SoC properties: SPMI `qcom,enable-ahb-bus-workaround`, Apps SMMU `qcom,no-asid-retention`, and GCC compatible `qcom,gcc-sdm845-v2` (instead of v2.1).

A reproducible generator has been committed:
- `.github/scripts/generate-beryllium-dtbs.py` — generates the four missing DTS source files from the reviewed MP v2.1 base and appends the P0 v2-only SPMI/SMMU/GCC deltas.
- `.github/scripts/build-beryllium.sh` — now invokes the generator, builds all five DTBs, validates each board/MSM identity, and exports all five to the diagnostics artifact with SHA256 entries.
- `.github/scripts/verify-beryllium-dtb-matrix.sh` — changed from a permissive deferred-variant report to a strict five-DTB requirement and asserts P0 v2-only properties do not leak into the other profiles.
- `.github/workflows/build-5.10.yml` — requires all five DTB files in the artifact and compiles the generator script.

The latest validation/build pair is queued/running:
- Build: https://github.com/synarwars/SynThink-5.10/actions/runs/49969166421
- Patch Validation: https://github.com/synarwars/SynThink-5.10/actions/runs/49969166372

**Status:** source generation and CI assertions are staged; do not mark the four additional DTBs complete until this build compiles them and their FDT identities/properties pass. This is board identity/revision porting only; it does not yet make separate Tianma/NVT and EBBG/FT8719 panel wiring profiles. The EBBG FT8719 DRM panel driver compiled in Build #388 but remains unattached to an EBBG-specific DTS profile.


## P0 v2 SoC-property consumer audit — 2026-12-17 03:39 UTC

The five-DTB generator preserves the exact P0 v2 FDT deltas, but a follow-up source comparison found two target-driver semantic gaps that identity checks alone do not close:

- The pinned Linux 5.10 `drivers/clk/qcom/gcc-sdm845.c` match table contains only `qcom,gcc-sdm845`, while the legacy P0 v2 FDT uses `qcom,gcc-sdm845-v2` plus `syscon`. The generated P0 v2 compatible must retain the v2 identifier and include `qcom,gcc-sdm845` as a fallback compatible, or the 5.10 GCC clock driver may fail to bind.
- The pinned Linux 5.10 ARM SMMU driver does not currently parse `qcom,no-asid-retention`; the downstream Qualcomm implementation maps this property to context-wide TLB invalidation (`TLBIALL`) instead of ASID-specific invalidation. P0 v2's property is therefore not behaviorally implemented yet. Port this option with the corresponding invalidation behavior before claiming full P0 v2 runtime parity.
- The generic 5.10 SPMI PMIC arbiter driver also does not consume `qcom,enable-ahb-bus-workaround`. The downstream implementation uses a dummy AHB register read plus memory barrier for affected SPMI write transactions; applicability to the Beryllium PMIC arbiter revision must be verified before porting it.

These are now explicit bring-up gates: generated DTS identity PASS must not be reported as full P0 v2 SoC compatibility. References: https://android.googlesource.com/kernel/msm/%2B/975cca6a674717743cd614b8728cf27efb0b9215/Documentation/devicetree/bindings/iommu/arm%2Csmmu.txt and https://android.googlesource.com/kernel/msm/%2B/b985c43447a6ff7bfdfab5abd169042088b01b17/drivers/spmi/spmi-pmic-arb.c .
