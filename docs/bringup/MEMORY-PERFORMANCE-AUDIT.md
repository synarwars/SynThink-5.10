# Memory reclaim and stutter audit
Updated: 2026-12-15

## Current Beryllium 5.10 baseline

The device defconfig already enables PSI, cgroups/memcg, CPU frequency/idle, thermal/devfreq and scheduler statistics. These are useful for Android 13 userspace memory management and performance diagnostics. The base build also enables ZRAM, ZSMALLOC, SWAP and ZRAM_WRITEBACK to match the exact ArrowOS fstab.

The selected `pundiramit/linux:beryllium-android-5.10` source does not expose `CONFIG_LRU_GEN` in `mm/Kconfig`; MGLRU is not currently enabled or integrated.

## MGLRU reference

The `kerneltoast/simple_lmk` repository's `linux-5.10` branch contains an MGLRU implementation:
- `mm/Kconfig`: `CONFIG_LRU_GEN`, `CONFIG_LRU_GEN_ENABLED`, and optional `CONFIG_LRU_GEN_STATS`.
- `mm/vmscan.c`: multi-generation reclaim paths.
- `mm/memcontrol.c`: memcg lifecycle integration.

This is a candidate reference for a carefully reviewed backport, not a drop-in patch. Compare all affected VM structures, page flags, memcg hooks, reclaim paths, debugfs/sysfs interfaces and vendor hooks before porting. Keep `CONFIG_LRU_GEN_STATS` off in production unless debugging requires it.

Reference: https://github.com/kerneltoast/simple_lmk/tree/linux-5.10

## Simple LMK compatibility blocker

The same `kerneltoast/simple_lmk:linux-5.10` tree contains `drivers/android/simple_lmk.c` and `CONFIG_ANDROID_SIMPLE_LMK`. Its Kconfig explicitly depends on:
```
depends on !ANDROID_LOW_MEMORY_KILLER && !MEMCG && !PSI
```

The current Beryllium defconfig enables both `CONFIG_MEMCG=y` and `CONFIG_PSI=y`. Therefore enabling this Simple LMK implementation as-is would require disabling two Android-relevant facilities. Do not blindly disable memcg or PSI merely to turn on Simple LMK; that could break Android's memory-control and pressure reporting behavior and change LMKD integration.

Reference files:
- https://github.com/kerneltoast/simple_lmk/blob/linux-5.10/drivers/android/Kconfig
- https://github.com/kerneltoast/simple_lmk/blob/linux-5.10/drivers/android/simple_lmk.c

## Recommended sequence

1. Keep PSI + memcg + Android userspace LMKD working in the base kernel.
2. Complete hardware boot and validate zram swap/writeback.
3. Evaluate an MGLRU backport from a compatible 5.10 source, with compile and reclaim stress tests.
4. Only consider Simple LMK if its dependency conflict is resolved by a reviewed port that preserves memcg/PSI semantics, or if the project explicitly chooses to drop those Android features after impact analysis.
5. Measure app launch/reload, reclaim latency, PSI stalls, zram ratio/writeback I/O and thermal behavior on the physical POCO F1 before claiming reduced stutter.

No performance tuning can guarantee zero stutter based only on compilation.
