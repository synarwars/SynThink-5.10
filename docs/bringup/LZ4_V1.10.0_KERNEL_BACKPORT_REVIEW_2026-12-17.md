# LZ4 v1.10.0 kernel backport feasibility review

Updated: 2026-12-17

## Requested upstream candidate

- Release: https://github.com/lz4/lz4/releases/tag/v1.10.0
- Upstream release commit: `ebb370c` (GitHub verified tag commit).
- Upstream implementation reviewed: `lib/lz4.c`, `lib/lz4.h`, `lib/lz4hc.c`, `lib/lz4hc.h`.
- Target kernel line: pinned POCO F1 Linux 5.10.3 branch `beryllium-android-5.10`.

The supplied URL is the official **v1.10.0** tag. This review treats it as a candidate for the kernel's internal LZ4 implementation, not as a userspace executable/library upgrade.

## Target kernel baseline

Linux 5.10 uses a kernel-specific LZ4 API in `include/linux/lz4.h` and split implementation files under `lib/lz4/`:

- `lz4_compress.c`
- `lz4hc_compress.c`
- `lz4_decompress.c`
- `lz4defs.h`

The kernel header exposes concrete stream-state layouts and kernel work-memory sizing macros such as `LZ4_MEM_COMPRESS` and `LZ4HC_MEM_COMPRESS`. The boot-time decompressor also has a separate freestanding/pre-boot compilation path in `lib/decompress_unlz4.c`.

## Compatibility findings

The v1.10.0 public upstream headers declare `LZ4_stream_t` and `LZ4_streamHC_t` as incomplete/opaque types in their normal API. Static allocation is exposed separately through implementation details and initialization helpers. The Linux 5.10 kernel interface instead exposes concrete stream layouts to callers and expects its own kernel memory-size and initialization contract.

Other differences requiring review include:

- Upstream v1.10.0 is organized as standalone userspace library sources and headers; Linux 5.10 has kernel-adapted split sources and freestanding decompressor code.
- The target kernel exposes legacy interfaces including `LZ4_decompress_fast()`; upstream v1.10.0 still contains that symbol, but matching symbol names alone do not establish identical buffer, alignment, lifetime, or error-handling contracts.
- The target kernel's zram, F2FS, crypto, and pre-boot decompressor consumers must continue to use the kernel wrapper API and its exact work-memory assumptions.
- Userspace multithreaded CLI improvements in the release do not automatically improve single-threaded in-kernel decompression or Android runtime performance.

Therefore, replacing the existing `lib/lz4/*.c` and headers with upstream files is **not approved**. A compatibility layer or carefully adapted kernel-specific implementation is required.

## Port experiment plan

1. Keep the current Linux 5.10 implementation as the rollback baseline.
2. Import the v1.10.0 algorithm sources into an isolated experimental patch/branch; do not overwrite the production kernel API in the first step.
3. Adapt the compressor and HC compressor to the existing kernel work-memory allocation, alignment, reset, and lifetime contract.
4. Adapt safe/fast decompression to kernel return-value and bounds-checking conventions. Preserve the boot-time freestanding path separately; do not pull libc, heap, or userspace-only headers into it.
5. Audit every in-tree LZ4 consumer, including zram, F2FS, crypto, initramfs/kernel decompression and architecture-specific pre-boot code.
6. Run normal kernel build, pre-boot decompressor build, LZ4 vectors/round-trip tests, zram tests, F2FS tests, and compressed-kernel/initramfs regression tests.
7. Compare generated compressed outputs and decompression compatibility against the unmodified baseline before considering runtime enablement.

## Current SynThink status

- Production kernel LZ4 source is unchanged.
- v1.10.0 has been reviewed as a candidate; no source import or API migration has yet been applied.
- Existing CI call-site inventory is reconnaissance only, not an LZ4 upgrade test.
- The earlier v1.11.1 review remains a separate candidate assessment; neither version is currently integrated.
- No LZ4 performance or boot-time improvement is claimed.

## Acceptance criteria

Do not mark the backport complete until all kernel callers compile, pre-boot decompression remains functional, zram/F2FS and compression/decompression regression tests pass, the normal ARM64 kernel build succeeds, and physical boot validation is completed separately.

The priority is preserving the Linux 5.10 kernel API and boot compatibility, not changing a version label.


## Direct source identity/API inventory — 2026-12-17 Build #367 follow-up

The exact files were fetched from the selected kernel branch and the official LZ4 `v1.10.0` tag. These are source identities for a reproducible comparison, not a compatibility certification.

| Target Linux 5.10.3 file | Git blob SHA |
|---|---|
| `lib/lz4/lz4_compress.c` | `90bb67994688d929905e062728ff0cb610b8b60c` |
| `lib/lz4/lz4hc_compress.c` | `e7ac8694b797d89b618edf72e089fd844380836a` |
| `lib/lz4/lz4_decompress.c` | `00cb0d0b73e165a92ab1fe55e9ba1c6855f1520e` |
| `lib/lz4/lz4defs.h` | `c91dd96ef6291764601037de837e6e5014dbf42c` |
| `include/linux/lz4.h` | `b16e15b9587a110fdce82b2271ef4b9097644357` |

| Official LZ4 v1.10.0 file | Git blob SHA |
|---|---|
| `lib/lz4.c` | `a2f7abee19fb9a5c768f2a6c266acf5b571f0855` |
| `lib/lz4hc.c` | `4d8c36a6978fcae09e4c4a936572b4b271513466` |
| `lib/lz4.h` | `80e3e5ca04d22db9ec4980dfc43672a13984aa15` |
| `lib/lz4hc.h` | `992bc8cdd7703e7ff49b01137a00bf6f004683a6` |

The direct inventory confirms that v1.10.0's public headers expose initialization APIs such as `LZ4_initStream()` / `LZ4_initStreamHC()` and generic opaque-state `void *` interfaces, while the Linux kernel wrapper exposes concrete stream state and `LZ4_MEM_COMPRESS` / `LZ4HC_MEM_COMPRESS` sizing contracts. The Linux implementation also contains the legacy `LZ4_decompress_fast()` family and kernel-specific split/boot decompressor paths. This reinforces the decision not to replace the kernel sources wholesale.

Build #367 still compiles the existing Linux kernel LZ4 implementation. The CI LZ4 contract audit does **not** demonstrate that v1.10.0 code is linked into the kernel. No performance claim is made.
