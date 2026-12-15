# ArrowOS 13 ZRAM backing-device audit
Updated: 2026-12-15

## Exact ROM configuration

The extracted ArrowOS 13 `fstab.qcom` contains:

```fstab
/dev/block/zram0 none swap defaults zramsize=3221225472,max_comp_streams=8,zram_backingdev_size=512M
```

This is a 3 GiB ZRAM device with eight compression streams and a 512 MiB backing file request. This is not merely an optional optimization inferred from a generic Android ROM; it is an explicit flag in the actual ROM fstab extracted from the supplied release asset.

## Android 13 fs_mgr behavior

Android 13 QPR3 fs_mgr source shows that `zram_backingdev_size` is parsed into the fstab entry and passed to `PrepareZramBackingDevice()`. That code creates `/data/per_boot/zram_swap`, allocates a loop device, enables direct I/O, and writes the loop device path to `/sys/block/zram0/backing_dev`.

References:
- Android 13 QPR3 fs_mgr: https://android.googlesource.com/platform/system/core/+/refs/heads/android13-qpr3-s8-release/fs_mgr/fs_mgr.cpp
- fstab parser: https://android.googlesource.com/platform/system/core/+/25d759901/fs_mgr/fs_mgr_fstab.cpp
- Linux 5.10 ZRAM documentation: https://kernel.org/doc/html/v5.10/admin-guide/blockdev/zram.html

Linux ZRAM requires `CONFIG_ZRAM_WRITEBACK` for the `backing_dev` sysfs interface. Therefore the kernel must enable `CONFIG_ZRAM_WRITEBACK=y` to honor this ROM fstab behavior.

## Kernel config policy

Required built-in baseline:
- `CONFIG_BLOCK=y`
- `CONFIG_SYSFS=y`
- `CONFIG_CRYPTO=y`
- `CONFIG_ZSMALLOC=y`
- `CONFIG_ZRAM=y`
- `CONFIG_ZRAM_WRITEBACK=y`
- `CONFIG_SWAP=y`

The kernel option only provides the interface. It does not force background page writeback by itself. Userspace still chooses whether/when to write idle or incompressible pages. The build should not add a kernel-side automatic writeback policy or tune writeback thresholds without runtime measurements.

## Current repository alignment

- `.github/scripts/build-beryllium.sh` enables and checks `CONFIG_ZRAM_WRITEBACK=y`.
- `.github/workflows/build-5.10.yml` must check the same enabled state and must not assert that the option is disabled.
- The run associated with commit `9c16ca5bcca4c4a07efd6d53f7fa14e0874988f4` used a workflow version that still asserted writeback was disabled while its build script enabled it. Treat that run as an expected verification failure; a later run using the aligned workflow is required.
- This support is not yet physically tested on the device. Confirm that Android creates `/data/per_boot/zram_swap`, attaches the loop device, populates `/sys/block/zram0/backing_dev`, sets 3 GiB disksize, and successfully enables swap. Monitor writeback I/O and flash wear before tuning it.

## Safety note

Do not disable `CONFIG_ZRAM_WRITEBACK` while keeping `zram_backingdev_size=512M` in the ROM fstab; fs_mgr's backing-device setup would fail. Conversely, enabling the interface does not require writing pages to flash automatically. Runtime policy remains a separate userspace decision.
