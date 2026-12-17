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
