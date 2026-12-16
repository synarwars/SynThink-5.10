# LZ4 v1.11.1 kernel backport feasibility review

Updated: 2026-12-16

## Upstream reference

The current upstream Linux integration proposal is Michal Wilczynski's
`[PATCH v3 00/18] lib/lz4: stop forking upstream LZ4, vendor it instead`
(2 December 2026):
- Cover letter: https://lkml.iu.edu/hypermail/linux/kernel/2612.0/06047.html
- Patch importing the four upstream files: https://lkml.iu.edu/hypermail/linux/kernel/2612.0/06054.html
- Build-environment patch: https://lists.openwall.net/linux-kernel/2026/12/02/2808
- Upstream release: https://github.com/lz4/lz4/releases/tag/v1.11.1

The series vendors the upstream v1.11.1 library unmodified under
`lib/lz4/upstream/`, then adds kernel compatibility glue and converts the
kernel's compressor/decompressor wrappers and callers. It is not a simple
replacement of the kernel's existing `lib/lz4/*.c` files.

## Why a direct v1.11.1 file swap is unsafe

The upstream proposal identifies API/ABI changes that require coordinated edits:
- LZ4 stream structures become incomplete types; callers must allocate using
  `LZ4_MEM_COMPRESS`, `LZ4HC_MEM_COMPRESS` and `LZ4_MEM_DECOMPRESS`, not
  `sizeof(struct ...)`.
- Several legacy geometry macros and helper interfaces change or disappear.
- Compressor work memory has an 8-byte alignment requirement.
- The in-kernel pre-boot decompressor path needs freestanding headers and cannot
  blindly include the normal kernel glue.
- zram and f2fs need coordinated buffer-sizing and stream-lifecycle changes.
- The proposal also removes legacy `LZ4_decompress_fast()` use and updates
  callers, tests and architecture-specific decompressor paths.

The v3 series contains 18 coordinated patches, including KUnit tests and caller
changes. Applying only the imported upstream source files would leave them
unused or break the existing kernel API.

## Linux 5.10 port strategy

1. Pin and fetch the exact v3 patch series plus its base revision; verify each
   patch's applicability to the repository's pinned Linux 5.10.3 source.
2. Split the series into source import, compatibility glue, compression API,
   decompression API, zram/f2fs callers, boot decompressor, and tests.
3. Port in small, dependency-ordered groups while preserving the existing
   `<linux/lz4.h>` public kernel interface until all callers are converted.
4. Build both normal kernel and pre-boot decompressor paths. Test LZ4 kernel
   compression/decompression, zram, f2fs and boot-image decompression with
   KUnit or host-side vectors where available.
5. Keep a clean rollback point and compare generated compressed images and
   decompression error handling before enabling the new implementation.

## Current SynThink status

- Existing kernel LZ4 implementation remains in place.
- CI currently inventories LZ4 call sites; it does not claim upstream v1.11.1.
- No upstream LZ4 source has been copied into the production build.
- No API migration has been applied yet.
- v1.11.1 backport is **planned, not implemented**.

## Acceptance criteria

Do not mark this task complete until all 18 upstream changes (or a reviewed
Linux 5.10-specific equivalent) are accounted for, all in-tree callers compile,
pre-boot decompression remains functional, zram/f2fs tests pass, and the kernel
build plus boot-image decompression regression tests pass. Physical boot is
still a separate release gate.

## Scope note

The upstream series is a Linux-kernel integration proposal; the standalone
userspace LZ4 release is not a drop-in kernel library update. Keep kernel APIs
and boot decompression compatibility as the priority over matching a version
string.
