# SynThink 5.10 integration research addendum — 2026-12-16

This addendum records upstream reference findings. It does not mark any driver or subsystem as integrated.

## FocalTech FT5452 / FT8719 candidate

A current upstream Linux `edt-ft5x06.c` has explicit chip data and OF matches for both:
- `focaltech,ft5452` with a 5-contact profile.
- `focaltech,ft8719` with a 10-contact profile.

It also has a generic suspend/resume path, regulator sequencing, reset GPIO handling, threaded IRQ handling and input-mt setup. This makes it a concrete candidate for a carefully versioned backport into the selected 5.10 branch; it is stronger than assuming the old 5.10 generic EDT driver already supports these chips.

The support itself is a small upstream change: commit `832f54c9ccd3a3f32d1db905462d3c58b4df52bd` adds 12 lines to `edt-ft5x06.c` (chip data, I2C IDs and OF matches) and the companion binding commit `fe962300973046147cd6b582fb71aae81e2509be` documents the two compatibles. The selected SynThink 5.10.3 file has the older pre-regmap layout, but its chip-data/ID/OF tables are structurally compatible with that minimal patch; a separate local patch can be adapted and compile-checked without importing the large modern driver rewrite.

There is also a November 2026 RFC series for double-tap wake on FT5452, adding a separate gesture input device and controller gesture-register handling. It is an RFC, not an accepted upstream interface, and it targets FT5452 specifically. Do not assume it applies to FT8719 or that it can be enabled by a DT property alone.

Important limitation: the ROM's EBBG FT8719 node currently uses vendor compatible `focaltech,focal`, vendor reset/IRQ GPIO properties and LAB/IBB/VDDIO rail names. The upstream EDT binding uses standard `focaltech,ft8719` / `focaltech,ft5452` plus its own regulator and GPIO conventions. Do not merely add an OF alias. First compare the 5.10 driver against the current upstream implementation and the ROM's actual electrical/power contract. In particular:
- Resolve whether the physical panel is FT8719 or FT8716 before selecting its touch node.
- Preserve active-low reset and IRQ polarity exactly from the ROM FDT.
- Map regulator consumer names and sequencing without bypassing PMIC constraints.
- Validate firmware/configuration and report protocol on the actual controller.
- Implement double-tap wake as a real controller gesture command + IRQ wake path, not just `wakeup-source` or `device_may_wakeup()`.
- Test suspend/resume and screen-off gesture wake on device.

References:
- Current upstream EDT driver with FT5452/FT8719 matches and chip data: https://gbmc.googlesource.com/linux/+/d088afa7de3cbe689954dad49e7058d2c4b8944c/drivers/input/touchscreen/edt-ft5x06.c
- Minimal upstream FT5452/FT8719 driver commit: https://git.zx2c4.com/linux-rng/commit/drivers?id=832f54c9ccd3a3f32d1db905462d3c58b4df52bd
- Upstream DT binding commit: https://git.zx2c4.com/linux-rng/commit/Documentation?id=fe962300973046147cd6b582fb71aae81e2509be
- FT5452 double-tap wake RFC (not merged): https://lists.openwall.net/linux-kernel/2026/11/04/1733
- Linux kernel touchscreen Kconfig/device support index: https://cateee.net/lkddb/web-lkddb/INPUT_TOUCHSCREEN.html
- Existing FocalTech FT8719 vendor-family source reference: https://github.com/PrimoDev23/kernel_xiaomi_whyred/tree/master/drivers/input/touchscreen/focal_ft8719
- Existing Novatek wake-gesture implementation reference: https://android.googlesource.com/kernel/msm/+/03c2d42aa4bc362578b3824a81583638e2e23151/drivers/input/touchscreen/nt36xxx/nt36xxx.c

## NVT DT2W/DT2S

Downstream Novatek NT36xxx sources contain a wake-gesture path with a controller host command, IRQ-wake enablement and gesture event reporting. This is a reference only: the exact firmware event IDs and command sequence must match the Beryllium NT36672A firmware/config pair. The current SynThink minimal OF/reset binding patch does not implement the full gesture path.

Acceptance requires:
1. Controller enters the documented low-power gesture mode during suspend.
2. IRQ is configured as a wake source only while gesture mode is enabled.
3. Double tap generates a wake event accepted by Android's input/wakeup stack.
4. Disabled gesture mode enters normal deep sleep and does not cause spurious wakeups.
5. Repeated suspend/resume, ESD recovery and low-battery behavior are stable.

## Gesture scope: DT2W versus DT2S

Keep the two behaviors as separate requirements:

- **DT2W (double-tap-to-wake)** requires the touchscreen controller/firmware to remain in a low-power gesture scan mode during suspend, a correctly configured wake-capable IRQ, gesture decoding and an Android wake event. NVT has downstream gesture-command examples; the recent EDT FT5452 double-tap proposal is still an RFC. FT8719 support must not inherit FT5452 gesture-register assumptions without evidence.
- **DT2S (double-tap-to-sleep)** is normally an Android UI/framework or launcher behavior while the display is awake. A kernel driver should not blindly convert arbitrary touch sequences into KEY_POWER because that can create accidental lock/suspend loops and conflicts with the input stack. If the requested behavior is to blank the display from a gesture, implement/test that in the ROM's system UI/gesture layer, with a kernel wake path remaining independent.

Acceptance: test wake and sleep separately, screen on/off, AOD/ambient display, pocket/proximity behavior, repeated taps, power button, suspend current and wake-source attribution. Keep DT2W disabled by default until the firmware and IRQ behavior are verified on the actual panel.

## LZ4 v1.11.1 — kernel-specific upstream work discovered

The requested userspace LZ4 release v1.11.1 is pinned to upstream tag commit `aa4647f`. The release fixes an old `LZ4_resetStreamHC()` initialization bug on dirty/uninitialized state, among other userspace/build fixes.

A significant Linux-kernel-specific series appeared on linux-mm in December 2026: `[PATCH v4 00/18] lib/lz4: stop forking upstream LZ4, vendor it instead`. It explains that the kernel fork's decompressor was last synced with upstream v1.8.3 in 2018 and compressor with v1.7.3 in 2017; it vendors upstream v1.11.1 plus four subsequent upstream fixes and adds kernel API glue and KUnit tests.

This is the right reference direction, but the series is based on linux-next and includes API/consumer changes across boot decompression, zram, f2fs, erofs and the LZ4 stream allocation API. It is not a drop-in patch for Linux 5.10. A direct cherry-pick or copying userspace `lib/` into kernel `lib/lz4` would be unsafe.

Plan:
1. Diff the selected 5.10 `lib/lz4`, `include/linux/lz4.h`, `lib/decompress_unlz4.c`, zram and f2fs consumers against the v1.11.1-based kernel series.
2. Identify security/correctness fixes that can be backported independently without changing stream structure or public kernel APIs.
3. If full vendoring is pursued, split it into reviewable steps and port the consumer API changes for this exact 5.10 tree.
4. Add compression/decompression round-trip, malformed-input bounds, zram, f2fs and boot-time decompression tests.
5. Keep the existing kernel LZ4 implementation until the candidate patch set builds and passes those tests.

References:
- LZ4 v1.11.1 release: https://github.com/lz4/lz4/releases/tag/v1.11.1
- Release notes and tag commit: https://github.com/lz4/lz4/releases
- Linux-mm kernel vendoring series: https://lore.kernel.org/linux-mm/20261210-lz4-vendor-upstream-v4-0-3e06db958eee@samsung.com/T/
- Kernel series overview mirror: https://lore-kernel.gnuweeb.org/linux-mm/20261210-lz4-vendor-upstream-v4-14-3e06db958eee%40samsung.com/T/

## BakaSU v4.2.0-rc3 integration gate

Keep the exact tag commit `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`. This is a pre-release. The project's official non-GKI guide says Manual Hook is the supported path and SUSFS is no longer supported out of the box on non-GKI kernels; SUSFS would need a separately matched backport. Do not turn on Tracepoint hooks just because the kernel version is 5.10: this device tree is not GKI 2.0.

The existing call-site map remains the integration checklist. No BakaSU source or hook code is yet linked into the production kernel build. Magisk boot ramdisk testing is separate; test each root path independently before any coexistence claim.

References:
- BakaSU v4.2.0-rc3: https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3
- Official integration guide: https://bakasu.org/guide/build

## Current CI checkpoint

The main branch now builds automatically when relevant framework, script, patch or workflow paths change. Two Actions runs were started after the CI workflow update:
- Patch validation run 12: **SUCCESS** — https://github.com/synarwars/SynThink-5.10/actions/runs/49737208274. The exact pinned 5.10.3 source accepted both Beryllium patches, and the shared NVT DTS transformation/assertions passed.
- Full Linux 5.10 build run 220: **IN PROGRESS at last poll** — https://github.com/synarwars/SynThink-5.10/actions/runs/49737215542. Host dependencies and pinned Neutron Clang setup passed; source checkout was still running. No kernel compile result is claimed yet.

The patch-validation regression was in the older workflow revision, which asserted the transformed `reset-gpios` property without first running the build script's DTS transformation. The current workflow includes that transformation and passed run 12. Build run 220 must still complete all compile/output checks.


## CI and FT5x06 backport update — 2026-12-16 07:00 UTC

### Build pipeline correction
- Build #220 compiled the kernel core, modules and DTB, then failed only in the output verification gate because `out/dist/vmlinux` was not staged. The build script now stages `vmlinux` plus both flat and canonical nested DTB copies.
- The first FT5x06 patch attempt had malformed unified-diff hunk counts. Actions #224/#225 and patch validation #16 correctly caught this before compilation. The patch has since been replaced with corrected hunks.
- A local structural/context validation against the exact pinned 5.10.3 source confirms all three driver hunks and the DT binding hunk match the source text. This is a preliminary check; GitHub Actions remains the authoritative `git apply`/compile gate.
- Patch validation #18 passed on commit `afcbda6`; full build #227 is still in progress on that same source revision. Earlier run #226 / validation #17 used the immediately preceding patch revision and should not be treated as final.
- Build #220 diagnostic artifact: https://github.com/synarwars/SynThink-5.10/actions/runs/49737215542

### FocalTech support boundary
- Patch `0003-edt-ft5452-ft8719-compatible.patch` adds match data, I2C IDs and DT binding compatibles to the EDT driver, with FT5452 = 5 points and FT8719 = 10 points.
- It intentionally does not activate an EBBG panel node or claim a complete FTS8719 vendor driver port. Exact panel power rails, reset/IRQ polarity, pinctrl and firmware protocol must be reconciled before adding the EBBG DTS variant.
- NVT and FTS DT2W remain unimplemented/unverified. DT2S remains a separate Android UI/framework behavior unless device-specific evidence proves a kernel requirement.


## Superseding implementation status — 2026-12-16 13:15 UTC

The earlier status paragraphs above describe the pre-integration stage. They are superseded by the current implementation and CI record below.

### FocalTech and Novatek

- The pinned build script now stages the EDT FT5452/FT8719 compatible data, optional IOVCC regulator sequencing and FT8719-specific DT2W path.
- The NVT NT36672A driver has an opt-in DT2W path based on the Beryllium vendor firmware command/event protocol.
- The selected MP v2.1 build still does not activate an EBBG FT8719 panel node. The actual panel/controller revision and vendor FDT electrical properties must be identified before selecting that node.
- FT5452 gesture handling is not implemented; the FT5452 match data is not evidence of DT2W.
- DT2W source paths are compile-checked, not hardware validated. DT2S remains a separate screen-on UI/framework feature; do not inject KEY_POWER from the kernel without a defined input policy.
- The 2025 upstream FT5452 DTS discussion warns that a wakeup-source declaration can keep regulators/IRQ active during suspend and cause battery drain. Keep the gesture opt-in and test suspend current, regulator shutdown and IRQ wake on each actual panel.

### BakaSU

- Build #280 staged BakaSU v4.2.0-rc3 at the pinned commit, linked its kernel source, applied the Manual Hook transformer, enabled `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y`, and compiled successfully.
- Build #280 log shows BakaSU's own Kbuild Manual Hook checker reported the required hooks found. Patch validation #70 also passed.
- This closes source checker and compile gates only. Manager detection, root grant/revoke, SELinux runtime, reboot, suspend/resume and recovery remain untested on hardware.
- Magisk remains a separate boot-ramdisk integration and has not been tested with the ArrowOS boot image.

### LZ4 v1.11.1 decision

The current upstream kernel-specific v4 series (18 patches, dated 2026-12-10) vendors LZ4 v1.11.1 and changes the pre-boot decompressor, public kernel API, zram, f2fs, erofs in-place margin, build glue and KUnit coverage. It is based on linux-next, not this 5.10.3 device branch, and still calls for boot-maintainer/f2fs acknowledgements.

Therefore the project deliberately does **not** copy the userspace release into `lib/lz4` or cherry-pick the linux-next series wholesale. Keep the existing kernel implementation until a 5.10-specific port has passed boot decompression, zram, f2fs, erofs, malformed-input and round-trip tests. The release's standalone `LZ4_resetStreamHC()` point fix is not a reason to replace kernel LZ4 internals in isolation.

### Current CI

- Full Build #280: success — https://github.com/synarwars/SynThink-5.10/actions/runs/49800091812.
- Patch validation #74: success — https://github.com/synarwars/SynThink-5.10/actions/runs/49803702738; patch 0007 applies cleanly to the exact pinned Linux 5.10.3 source.
- Full build #285: in progress at last poll — https://github.com/synarwars/SynThink-5.10/actions/runs/49803702520. The KVM CLIDR translation unit has compiled with the new explicit-initialization patch and no longer emits the prior `clidr` warning in the observed log. Final output/checksum gates are still pending.
- Builds #282–#284 and patch validation #73 failed because the initial 0007 patch had an incorrect unified-diff hunk count. The hunk count was corrected; validation #74 then passed. Treat those failures as historical, not as successful builds.


## LZ4 v1.11.1 — additional upstream kernel research (2026-12-16)

- Official upstream LZ4 v1.11.1 is tag commit `aa4647f` (signed). Its principal point fix restores the legacy dirty-state behavior of `LZ4_resetStreamHC()`; in v1.11.0, using that obsolete function on dirty memory could write out of bounds at compression levels >=10. See https://github.com/lz4/lz4/releases/tag/v1.11.1.
- The pinned Beryllium Linux 5.10.3 source still has the older kernel-adapted implementation in `lib/lz4/lz4_compress.c`, `lz4_decompress.c`, `lz4hc_compress.c`, and `lz4defs.h`. This is not a drop-in copy of the standalone userspace library.
- Additional current upstream Linux discussion proposes a structured vendoring of LZ4 v1.11.1 into the kernel, with kernel glue, freestanding headers, and changes to decompressor and zram call paths. The series is multi-patch (18 patches in the v3 posting) and explicitly addresses kernel-specific alignment, memory allocation and pre-boot decompression constraints. References: https://lists.openwall.net/linux-kernel/2026/12/02/2801 and https://lkml.iu.edu/hypermail/linux/kernel/2612.0/06047.html.
- This is a useful engineering reference, not a ready-to-apply Linux 5.10 backport. Its kernel baseline and surrounding API/call-site assumptions must be compared against the pinned 5.10.3 source before any adoption.
- Decision: do not replace `lib/lz4` wholesale in the boot-critical branch yet. First build an API/call-site delta and isolate decompression, compression, HC, zram and pre-boot consumers; then backport the minimum compatible safety fixes with round-trip, malformed-input, boundary-size, HC-level and zram tests. Keep the boot compression format unchanged.
