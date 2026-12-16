# Build #316 verification and next-stage audit — 2026-12-16

## Result

Build #316 completed successfully on SynThink framework commit `91d9446bb86f4d9a0f922225352d24a708e7e81b`:
https://github.com/synarwars/SynThink-5.10/actions/runs/49868607279

Patch validation #90 also completed successfully:
https://github.com/synarwars/SynThink-5.10/actions/runs/49868607249

Pinned kernel source: `pundiramit/linux`, commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`.
Artifact: `SynThink-5.10-beryllium-build-diagnostics`, ID `17033609045`, size 175,729,376 bytes, SHA-256 `18cce3e6fd9406399190d470039f1df75ff448babd126d85e66ee730fcd60571`.

## Independently inspected outputs

- ARM64 uncompressed `Image`: 60,293,632 bytes; SHA-256 `316359f4b19d8b5d238debda4210097de4b660d528ff0554361910c084760575`.
- `vmlinux`: 357,682,968 bytes.
- Beryllium MP v2.1 DTB: 87,880 bytes; SHA-256 `319bc69f6299ec3a7f58dcd8c59ef26676ae6da18358d216c7d3f9dfc0beb0eb`.
- Config, Image, DTB, module inventories and LZ4 call-site inventory passed independent SHA-256 verification after normalizing the runner's absolute paths.
- `CONFIG_MODULES=y`; selected drivers are built-in: 0 loadable modules, 707 built-in inventory entries.
- Required config checks passed for ZRAM/ZSMALLOC/writeback interface, UFS/inline crypto, ext4/F2FS, Binder/SELinux, KGSL-related DRM MSM core, touchscreen frameworks, thermal, cpufreq, USB DWC3/Type-C and BakaSU hooks.
- DTB validator now correctly checks the generic output as MP v2.1 exactly once: MP identity `board-id=[69,0]`, `msm-id=[321,131073]`. Four other board variants are still explicitly deferred.
- Compiler log: 312 warning occurrences, zero `error:` matches. Warnings are not treated as harmless: largest class is 197 Clang `-Wdefault-const-init-var-unsafe` occurrences from `include/net/ip6_fib.h` macro expansion; other classes include unused variables/labels, boolean bitwise operators, bitfield truncation and OpenSSL 3 deprecations. These need source-aware classification, not blanket suppression.

## What is present, and what is not yet proven

- BakaSU v4.2.0-rc3 source and manual-hook integration were staged and compiled; KSU and manual-hook config symbols are enabled. This does not prove manager install, root grant, SELinux behavior or runtime compatibility. Magisk ramdisk preservation and ReSukiSU runtime remain separate tests.
- FT5452 and FT8719 match-data/binding additions are checked; no panel/controller node is selected in the active DTS. The FT8719 wake patch is opt-in; the NVT wake patch is also opt-in. Neither gesture path has been tested on the actual panel/firmware. FT5452-specific gesture protocol is not established. DT2S is not implemented as a complete user-facing feature.
- Touchscreen, panel, power sequencing, display, GPU, thermal and USB/charging config presence is not equivalent to complete device-tree correctness or hardware operation.
- The current output is an uncompressed kernel Image plus one DTB, not a boot.img and not a recovery ZIP. No physical boot has been performed.
- LZ4 v1.11.1 is not backported. Existing LZ4 work is a call-site inventory and compatibility plan only.
- `Image.gz` remains deferred as requested.

## Next implementation gates

1. Port the four missing P0/P1/P2 DTS variants from the matching 4.9.337 reference into 5.10 bindings. Preserve each full board/MSM tuple and independently compare compiled FDT semantics against the five golden ROM FDTs. Do not synthesize variants by changing root IDs only.
2. Review the NVT and FT8719 wake patches for IRQ balance, suspend/resume error paths, controller protocol and wakeup-source wiring. Add FT5452 only after its exact gesture protocol is sourced. DT2S needs a safe Android/userspace policy and must not fake a hardware gesture.
3. Audit 312 compiler warnings by source and severity, prioritizing uninitialized-state and alignment warnings; retain a baseline and fail on newly introduced high-risk warnings.
4. Continue Qualcomm vendor support audit: KGSL/Adreno 630/GMU, camera_v2/VIDC, DSI panel variants, charging/fuel gauge/USB-PD, DWC3 gadget/MTP and vendor module ABI.
5. Backport LZ4 1.11.1 selectively to the kernel's LZ4 API and test in-kernel compression/decompression, ZRAM, F2FS and boot ramdisk compatibility. Do not import the userspace project wholesale.
6. Validate boot image v1 header, ramdisk, AVB/vbmeta, board selection, partition layout and recovery installer rollback against the two already supplied boot-image references.
7. Only after those source, build, DTB, root, boot-image and installer gates pass, create one guarded TWRP/OrangeFox All-in-One ZIP. Physical boot and hardware regression are still required before claiming boot compatibility.

**Packaging decision:** no flashable ZIP is produced by this audit. A test ZIP built around the current single MP DTB and unverified boot/ramdisk assumptions would risk a bootloop or loss of recovery. The requested recovery test package remains the next packaging milestone, not a verified deliverable yet.


## Follow-up verification — compiler warning inventory and artifact checksum

The full diagnostic ZIP was downloaded and inspected locally. Its archive SHA-256 is `18cce3e6fd9406399190d470039f1df75ff448babd126d85e66ee730fcd60571`; the uncompressed ARM64 `Image` is 60,293,632 bytes with SHA-256 `316359f4b19d8b5d238debda4210097de4b660d528ff0554361910c084760575`. The DTB SHA-256 is `319bc69f6299ec3a7f58dcd8c59ef26676ae6da18358d216c7d3f9dfc0beb0eb`. The LZ4 call-site inventory SHA-256 is `808ecad4b3288d68ce173a8f1e9925d10f608d510454f50f3fcf04bf06029c67`.

A reproducible warning-inventory helper is now part of CI. It records 312 warning lines and zero `error:` lines for #316, with 241 const-initialization-extension diagnostics, 55 unused-code, 7 deprecated-API, 5 boolean-bitwise, 3 bitfield/truncation and 1 other. The initial 197 count refers to the repeated `typeof (f6i->expires)` subset, not the complete const-initialization class. See [BUILD_316_COMPILER_WARNING_INVENTORY.md](BUILD_316_COMPILER_WARNING_INVENTORY.md). No warnings are suppressed or presumed harmless.
