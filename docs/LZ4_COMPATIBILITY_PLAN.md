# LZ4 v1.11.1 adoption and kernel compatibility plan

Updated: 2026-12-16

## Decision

Pin upstream LZ4 v1.11.1 for the optional host-side LZ4 CLI/tooling path. Do **not** replace the Linux 5.10 kernel's in-tree `lib/lz4` implementation with the upstream userspace source tree.

Upstream release:
- Repository: https://github.com/lz4/lz4
- Tag: `v1.11.1`
- Commit: `aa4647fad575d01a874aaaadcdbe8e6a40e072f5`
- Release: https://github.com/lz4/lz4/releases/tag/v1.11.1

## Why the split matters

The pinned Linux 5.10.3 source carries a kernel-adapted LZ4 implementation under `lib/lz4/`, including kernel-specific headers, types, unaligned access helpers, `FORCE_INLINE`, and decompression entry points consumed by kernel code. The upstream LZ4 v1.11.1 `lib/lz4.c` / `lib/lz4hc.c` are userspace library sources with a different build/API environment. Replacing the kernel files wholesale is not a safe version bump and may break kernel callers, boot decompression, initramfs handling, or ABI assumptions.

The LZ4 block format is intended to remain interoperable, but this must not be confused with source/API equivalence. The dedicated CI workflow builds the exact upstream CLI tag and runs compression/decompression round-trip checks. It also checks that the pinned kernel-specific implementation remains present and unchanged by this tooling-only update.

## Current integration scope

- [x] Record immutable upstream v1.11.1 tag and commit.
- [x] Build and test upstream CLI in a separate CI job — PASS, [run 49684821092](https://github.com/synarwars/SynThink-5.10/actions/runs/49684821092).
- [x] Keep Linux 5.10 in-tree codec and headers on their pinned kernel commit.
- [ ] Decide whether a host-side `lz4` binary is actually needed by a later image/initramfs packaging stage.
- [ ] If required, pin the host CLI binary build in the packaging workflow and record its checksum/version.
- [ ] Before changing kernel in-tree LZ4 code, compare upstream kernel-adapted implementations and run kernel decompressor/compressor test coverage plus boot tests.

## Release note relevance

v1.11.1 is a point release whose principal fix restores legacy `LZ4_resetStreamHC()` behavior on dirty memory; it also contains CLI and test fixes. This is relevant to the upstream userspace library/tooling, but is not a reason to overwrite the kernel's older adapted source automatically.

## Acceptance

The LZ4 tooling audit passes only when:
1. The checked-out upstream tag resolves to the exact commit above.
2. The upstream CLI reports v1.11.1.
3. A generated payload compresses and decompresses byte-identically.
4. The pinned kernel LZ4 sources and `include/linux/lz4.h` are present.
5. The report explicitly states this is not proof of kernel codec replacement or device boot.


## CI result — 2026-12-16

- Run: https://github.com/synarwars/SynThink-5.10/actions/runs/49684821092
- Result: SUCCESS; all 10 steps passed.
- Verified exact upstream tag commit, built the CLI, compressed/decompressed a deterministic payload, and confirmed byte-identical output.
- Verified the pinned Linux 5.10.3 kernel-adapted LZ4 source/header files are present.
- This does not modify the kernel codec and does not prove kernel boot-time decompression on hardware.


## Latest LZ4 audit reruns — 2026-12-16

- LZ4 audit #7: [run 49697604599](https://github.com/synarwars/SynThink-5.10/actions/runs/49697604599) — SUCCESS.
- LZ4 audit #8: [run 49697748381](https://github.com/synarwars/SynThink-5.10/actions/runs/49697748381) — SUCCESS.
- Both reruns validate the pinned upstream v1.11.1 host CLI and compression/decompression round trip while retaining the pinned kernel-adapted LZ4 implementation.
- This remains a host-tooling compatibility result. It does not upgrade `kernel/lib/lz4`, prove the kernel's boot decompressor on the handset, or establish boot success.
- Do not add the CLI to the current `vmlinux dtbs` path unless a later initramfs/packaging step demonstrates an actual dependency.


## Latest repeated verification — 2026-12-16

- LZ4 audit [49697748381](https://github.com/synarwars/SynThink-5.10/actions/runs/49697748381), run #8, completed **SUCCESS** on framework commit `187f2596cad3f958ad3ab9606a37bb0172265a17`.
- This repeats the immutable tag/CLI/round-trip/kernel-source-presence audit. The earlier successful audit [49697604599](https://github.com/synarwars/SynThink-5.10/actions/runs/49697604599) is also retained.
- Scope remains tooling-only: no upstream userspace source was copied over kernel `lib/lz4`; no kernel boot decompressor replacement or device boot test is claimed.


## Immutable upstream tag re-check — 2026-12-16

GitHub tag ref `refs/tags/v1.11.1` resolves to commit `aa4647fad575d01a874aaaadcdbe8e6a40e072f5`. Official release notes identify v1.11.1 as a point fix restoring legacy `LZ4_resetStreamHC()` behavior on dirty memory and include CLI/test fixes. This confirms the previously pinned host-tooling revision; it does not justify replacing the kernel-adapted `lib/lz4` source.
