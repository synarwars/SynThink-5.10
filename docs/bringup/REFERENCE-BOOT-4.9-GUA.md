# Reference audit: boot-4.9-gua.img
Updated: 2026-12-15

## Why this image matters

The ArrowOS release ZIP contains two boot images. The alternate `boot-4.9-gua.img` is not just a duplicate or opaque asset: it is a custom POCO F1 kernel image with a useful device-specific reference DTB set and driver feature markers. It should be treated as the primary legacy 4.9 hardware reference while bringing up 5.10.

## Parsed image facts

- Android boot image magic: `ANDROID!`.
- Android boot header version: 1; page size: 4096 bytes. The kernel is gzip compressed and carries its DTB variants appended to the kernel payload; the ramdisk is a separate gzip-compressed CPIO archive.
- The primary `boot.img` uses the same header version and page size, but has a 17-DTB tail containing 12 Qualcomm reference DTBs plus the five Beryllium variants.
- Kernel payload: 16,749,844 bytes, gzip compressed.
- Ramdisk: 1,362,149 bytes, gzip compressed.
- Kernel banner: `Linux version 4.9.337-SynThink (xMikkkaa@Sunny) (Ubuntu clang version 18.1.3 (1ubuntu1)) #0 SMP PREEMPT Sun Dec 13 01:19:45 UTC 2026`.
- Decompressed kernel: 39,421,976 bytes.
- Appended DTB tail: 2,232,003 bytes, containing five Beryllium DTBs.
- Its ramdisk `fstab.qcom` and Android 13 build properties match the primary `boot.img`, including EXT4/F2FS userdata with `fileencryption=ice`, first-stage EXT4 system/system_ext/vendor, and 3 GiB ZRAM with 512 MiB backing-device request.

## Five Beryllium DTB variants in boot-4.9-gua.img

| Model | Board ID | MSM ID |
|---|---:|---:|
| Beryllium P2 v2.1 | 0x3e | 0x20001 |
| Beryllium P1 v2.1 | 0x3d | 0x20001 |
| Beryllium P0 v2 | 0x3c | 0x20000 |
| Beryllium MP v2.1 | 0x45 | 0x20001 |
| Beryllium P0 v2.1 | 0x3c | 0x20001 |

This confirms that the 5.10 bring-up needs to preserve five device-specific board variants, including the distinct P0 v2 / P0 v2.1 SoC revision pair. A single MP v2.1 DTB is not a complete device matrix.

## Kernel feature markers

Strings in the decompressed 4.9 kernel include:
- `KernelSU:` diagnostic strings are present, but the embedded GUA config has `CONFIG_KSU` unset. Treat the strings as residual/family markers only, not proof of active root hooks. The primary ROM `boot.img` embedded config is the one that confirms `CONFIG_KSU=y` and `CONFIG_KSU_LSM_SECURITY_HOOKS=y`.
- Novatek NT36672 E10 firmware names and controller identifiers.
- FocalTech DT property names such as `focaltech,reset-gpio`, `focaltech,irq-gpio`, `focaltech,display-coords`.
- Qualcomm MSM camera symbols including `msm_camera` and CAMSS-related symbols.

These are binary string markers, not proof that every feature works at runtime. They are nevertheless valuable clues for locating the exact legacy driver interfaces and kernel feature set.

## How to use this reference

1. Use the five appended DTBs from this image as the canonical 4.9 device-tree baseline.
2. Compare their NVT/FTS regulator, reset, IRQ, firmware, CCI/CSIPHY/CSID, camera sensor, EEPROM, actuator, flash, display and board-revision properties against the 5.10 DTS.
3. Port the matching vendor touchscreen/camera interfaces where the Android 13 HAL expects them; do not replace vendor drivers with unrelated generic drivers solely because they compile.
4. Preserve the common ArrowOS ramdisk/fstab contract while moving the kernel to 5.10.
5. Integrate KernelSU in the 5.10 source and test it independently; retain Magisk compatibility through the boot/ramdisk flow.

The 4.9 GUA image is a reference artifact only. Do not flash it as a 5.10 test image, and do not claim the 5.10 kernel has inherited its features until those features are ported and validated.
