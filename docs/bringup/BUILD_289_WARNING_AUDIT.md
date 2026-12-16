# SynThink 5.10 — Build #289 warning audit

Updated: 2026-12-16  
Build: [#289](https://github.com/synarwars/SynThink-5.10/actions/runs/49805189936)  
Framework SHA: `f2bb091f20f5037b3fa907c7d7fddc717c50d813`  
Result: SUCCESS; all workflow steps completed.

## Build outputs

- AArch64 `vmlinux` linked.
- One Beryllium MP v2.1 DTB compiled (87,848 bytes).
- Resolved kernel config and SHA256SUMS verified.
- Module inventory contains zero loadable `.ko` files; selected drivers are built-in.
- Diagnostics artifact: `SynThink-5.10-beryllium-build-diagnostics`, 159,916,335 bytes.
- Artifact SHA-256: `ab40d145e96ced96d709042653da1fadd1c076c928cb980bedfbf81416ec657d`.
- Image.gz and flashable packaging intentionally deferred.

## Warning groups seen in CI

The log contains 320 warning/error-pattern matches, but this raw count includes repeated diagnostics and host utility messages. It must not be interpreted as 320 unique kernel defects.

| Group | Evidence | Initial priority | Required action |
|---|---|---|---|
| Host dependency probe | `ldd: printf: write error: Broken pipe` | Low | Confirm probe uses a pipe consumer that exits early; not a kernel warning. |
| Host OpenSSL API deprecations | `scripts/extract-cert.c`: OpenSSL 3.0 deprecated ENGINE/error-line APIs | Low/medium | Keep host tool build working; migrate only if upstream-compatible change is straightforward. |
| Unused/set-but-unused variables | initramfs, hrtimer, tracing, OOM, workingset, GUP, SLUB, audio, QCOM, DRM | Low/medium | Check configuration guards and conditional compilation; do not mass-delete state. |
| Clang default-init diagnostics | BPF syscall/verifier, BPF BTF/iterators, io_uring, fs-verity, net IPv6 fields | High until reviewed | Inspect each object and control flow; initialize only where semantics require it, preserving UAPI behavior. |
| Alignment diagnostic | `block/blk-mq.c`: 8-byte aligned argument passed to 32-byte aligned parameter | High until reviewed | Inspect struct/member alignment and target call contract; fix only with a proven alignment-safe change. |
| Driver-specific unused diagnostics | TAS2559, Qualcomm AOSS/serial, Adreno/DPU | Medium | Review active config paths and vendor ABI; retain functional code. |

## Important interpretation

- The successful build proves the current selected configuration compiles and passes the workflow's output/config/hash assertions.
- A warning is not automatically a runtime bug, and a green build is not a warning-free build.
- The warning log should be archived with the artifact and reviewed against the exact pinned Linux source commit.
- No global `-Wno-*` suppression is approved.
- The KVM CLIDR patch is present and the build passed, but the log has not yet been proven free of the exact original diagnostic. Search the complete log for `clidr` and the warning's original text before marking it resolved.

## Next warning-triage gate

1. Download and preserve the artifact while it is retained (expires 2026-12-30).
2. Extract the complete build log and deduplicate warnings by file, line, warning class and message.
3. Review high-priority uninitialized/default-init and alignment warnings first.
4. For each source change, run the full kernel build and relevant static checks; do not alter unrelated warnings in bulk.
5. Maintain a before/after warning baseline and record any intentionally retained diagnostics.

## Not validated by Build #289

Physical boot; ArrowOS 13 Linux 4.9 vendor ABI; all five Beryllium board DTBs; panel/touch controller selection; full NVT/FTS power and firmware behavior; DT2W/DT2S on hardware; Adreno KGSL/GMU runtime; camera; audio; USB transfer; charging; suspend/resume; thermal soak; encrypted /data; BakaSU root grant/revoke; Magisk boot patching; long-run stutter/performance.

See also [PROGRESS_2026-12-16.md](../PROGRESS_2026-12-16.md), [BOOT_COMPATIBILITY.md](BOOT_COMPATIBILITY.md), and [TOUCHSCREEN_PORT_PLAN.md](TOUCHSCREEN_PORT_PLAN.md).
