# SynThink-5.10 — session checkpoint

Updated: 2026-12-16 17:47 UTC  
Repository: https://github.com/synarwars/SynThink-5.10  
Target: POCO F1 (beryllium), Linux 5.10 kernel on ArrowOS 13 / Linux 4.9.337 vendor environment.

## Repository state

- Verified `main` HEAD after this session's CI-summary correction: `8903dca770c6e85cc5d2b93298e2d99af91e77e1` (`ci: fix build summary line separation`).
- Fixed a literal `\\n` embedded between two `echo` statements in the build workflow summary block; it is now a real line break.
- Full builds #313, #314 and #315 were observed running concurrently. #315 is the build for the corrected current HEAD: https://github.com/synarwars/SynThink-5.10/actions/runs/49863808749 . Do not count any as successful until the run completes and its artifact is checked.
- Latest previously completed raw kernel build remains #311; it produced uncompressed ARM64 `Image` and only the MP v2.1 DTB. It is diagnostic output, not a boot image or flash ZIP.

## Boot-image custody

- The two user-supplied boot images are documented by hash in `docs/bringup/BOOT_IMAGE_INPUTS_2026-12-16.md`.
- They are not mounted in this session's `/mnt/data`; the current local directory is therefore a notes/ledger directory, not a full source checkout and not a copy of the original boot images.
- Do not fabricate golden DTBs from hashes. Re-extract only after the original binaries are available in the working runtime and verify hashes first.

## Verified baseline / outstanding gates

- Build #311: Linux 5.10.3 ARM64 compile and MP v2.1 DTB compile succeeded; `Image.gz` intentionally deferred.
- BakaSU v4.2.0-rc3 source is pinned and compile/static hook checks exist; runtime and manager integration remain untested.
- NVT and EDT FT5452/FT8719 code paths exist in the build framework; FT5452 DT2W is not implemented; FT8719/NVT gestures are not hardware validated; DT2S needs ROM userspace policy.
- One DTB only is currently compiled; all five board variants and semantic parity remain outstanding.
- Adreno 630 legacy KGSL/GMU, camera_v2/VIDC, charger/fuel-gauge/USB-PD, complete panel variants, vendor ABI, scheduler/schedtune, LZ4 v1.11.1 backport and physical hardware tests remain release blockers.
- AnyKernel3 is only a scaffold. No boot image, `Image.gz`, or flashable ZIP is created by this checkpoint.

## Packaging rule

Do not package until the source/DTB/boot-image/AVB/root compatibility audit and current-HEAD build gates pass. Final deliverable remains one guarded TWRP/OrangeFox All-in-One recovery ZIP; never write modem/vendor/firmware or unrelated partitions.


## Live recheck — 2026-12-16 17:50 UTC

- The checkpoint itself is now committed as `397fd8aa7daad099d2af85be4b296c26abbea73b`; this is the current `main` HEAD.
- Build #315 (current build for the fixed workflow HEAD `8903dca770c6e85cc5d2b93298e2d99af91e77e1`) has passed setup, framework checkout, patch-format validation, host dependency installation and pinned toolchain installation. Source checkout is in progress; kernel compilation and output validation have not started yet.
- Build #314 is still compiling the earlier LZ4 inventory pipeline commit. It is not a current-HEAD verification.
- The FT5452 gesture RFC has been reviewed as an architectural reference. It uses newer helpers (`guard(mutex)`, `input_device_enabled()`) and is an RFC, so it cannot be applied verbatim to this 5.10.3 tree. The 5.10 adaptation must preserve input open/close and suspend/resume locking.
- No new flashable artifact or device boot result exists.
