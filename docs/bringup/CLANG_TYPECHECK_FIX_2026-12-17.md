# Clang typecheck warning fix — 2026-12-17

## Root cause

The 241-warning initialization bucket in Build #367 is dominated by `typeof(x) __dummy2;` inside `include/linux/typecheck.h`. When `x` is const-qualified, Clang 24 reports `-Wdefault-const-init-var-unsafe`. The variable is a compile-time type-check temporary and its value is not read.

## Change

- Patch: `.github/patches/beryllium/0010-clang-typecheck-const-init.patch`
- Change: `typeof(x) __dummy2 = (typeof(x))0;`
- Build script applies the patch idempotently and checks the resulting declaration.
- Patch-validation workflow applies the same patch to the pinned Linux 5.10.3 source.
- Build workflow checks patch syntax.

This follows the upstream kernel fix proposed by Nathan Chancellor in May 2025. It does not suppress the warning globally or alter the type comparison.

## Verification in progress

- Patch Validation #147: https://github.com/synarwars/SynThink-5.10/actions/runs/49957589376
- Build #379: https://github.com/synarwars/SynThink-5.10/actions/runs/49957629075

A local patch-applicability fixture reconstructed from the exact pinned upstream header passed `git apply --check`. This is not a substitute for the in-flight CI build. Do not claim warning reduction until Build #379 completes and its compiler-warning inventory is inspected.

## Separate warning

Build #367 also reports the blk-mq CSD alignment warning despite the SMP prototype backport helper. Keep this as an open regression to investigate from the actual post-patch compiler inputs; do not suppress it or change `struct request` layout speculatively.
