# ArrowOS 13 Android cgroup and scheduler compatibility

Status: source/config audit complete; scheduler interface port not yet integrated.

## ROM evidence

System audit run #20 reconstructed the ArrowOS system EXT4 image and passed `e2fsck -fn` with exit 0. The extracted `hw-init.rc` and `lmkd.rc` show these kernel-facing interfaces:

- `/dev/memcg/memory.pressure_level` for Android native LMKD.
- `/dev/stune/*/schedtune.boost` and `schedtune.prefer_idle`.
- `/dev/blkio/blkio.weight`, `blkio.group_idle` and `blkio.bfq.weight`.
- `/dev/cpuset/*`, `/dev/cpuctl/*`, and BinderFS.
- Scheduler sysctls including `sched_tunable_scaling`, `sched_latency_ns`, `sched_wakeup_granularity_ns` and `sched_child_runs_first`.

The fstab requests 3 GiB ZRAM, eight compression streams and a 512 MiB backing file. Android 13 fs_mgr creates `/data/per_boot/zram_swap`, attaches a loop device and writes it to `/sys/block/zram0/backing_dev`. POCO F1 primary storage is UFS 2.1.

## Current Linux 5.10 source state

| ROM interface | Current kernel support | Status |
|---|---|---|
| PSI / memory pressure | `CONFIG_PSI=y`, `CONFIG_MEMCG=y` | Present |
| CPU and cpuset groups | `CONFIG_CGROUPS`, `CONFIG_CGROUP_SCHED`, `CONFIG_CPUSETS`, `CONFIG_CGROUP_CPUACCT`, `CONFIG_UCLAMP_TASK_GROUP` | Present in defconfig |
| blkio weights | `CONFIG_BLK_CGROUP`, BFQ and BFQ group scheduling | Build script explicitly enables/checks BFQ for `blkio.bfq.weight` |
| schedtune cgroup | Source `init/Kconfig` has no `SCHED_TUNE` or `CGROUP_SCHEDTUNE`; defconfig has UCLAMP task groups instead | **Missing ROM ABI** |
| Binder | Binder IPC and BinderFS | Present |
| ZRAM backing | ZRAM, ZSMALLOC, SWAP, ZRAM_WRITEBACK, BLK_DEV_LOOP | Build script enables/checks; CI must pass |
| scheduler sysctls | `CONFIG_DEBUG_KERNEL` and `CONFIG_SCHED_DEBUG` | Build script enables/checks |

### Critical schedtune gap

The ROM's init script explicitly writes `/dev/stune/nnapi-hal/schedtune.boost` and `schedtune.prefer_idle`. UCLAMP task-group support does not create those schedtune files. The current 5.10 fork has no schedtune controller implementation, so these writes cannot be treated as supported merely because UCLAMP is enabled.

Android common 5.10 provides a reference implementation with `SCHED_TUNE`, `CGROUP_SCHEDTUNE` and `kernel/sched/tune.c`:
- Kconfig reference: https://android.googlesource.com/kernel/common/+/60a02c0d815e1df9bb8e6dd14105c31d8c298f2d/init/Kconfig
- Scheduler implementation: https://android.googlesource.com/kernel/common/+/60a02c0d815e1df9bb8e6dd14105c31d8c298f2d/kernel/sched/tune.c
- Interface documentation: https://android.googlesource.com/kernel/common/+/60a02c0d815e1df9bb8e6dd14105c31d8c298f2d/Documentation/scheduler/sched-tune.txt

Do not copy only `tune.c` or add a Kconfig symbol without the scheduler enqueue/dequeue, task migration, cgroup and trace hooks. Port the complete matching Android common 5.10 change set, reconcile it with this fork's UCLAMP/EAS scheduler, then verify `/proc/cgroups` exposes schedtune and the expected files exist at runtime. If the complete port conflicts with UCLAMP, decide on a single supported interface based on ArrowOS userspace requirements; do not create a fake sysfs shim that reports boosts but does not affect scheduling.

## LMKD policy

ArrowOS uses native userspace `lmkd` and its PSI/memcg interfaces. Preserve PSI, memcg, swap and ZRAM behavior first. Do not add Simple LMK or another kernel killer as a competing reclaim/kill policy without proving that the ROM does not rely on native LMKD. MGLRU is also not present in this source tree and needs a separate compatible backport plus memory-pressure tests.

## Required verification after port

1. `olddefconfig` retains every required cgroup, BFQ, PSI and schedtune symbol.
2. `/proc/cgroups` exposes `memory`, `cpu`, `cpuset`, `blkio` and `schedtune` as expected by the ROM's cgroups configuration.
3. `/dev/stune` exposes `schedtune.boost` and `schedtune.prefer_idle`; `/dev/blkio` exposes the BFQ weight controls.
4. Native LMKD can read PSI/memcg pressure; ZRAM backing attaches successfully to UFS-backed `/data`.
5. Verify scheduler behavior and frame-time/latency under load on the physical POCO F1. No stutter-free claim from compile-time config alone.
