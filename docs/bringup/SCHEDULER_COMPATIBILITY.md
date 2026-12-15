# ArrowOS 13 scheduler compatibility plan

Updated: 2026-12-15

## ROM contract

The audited ArrowOS system image includes `hw-init.rc`, and the vendor image includes `init.qcom.rc` plus `init.qcom.power.rc`. These scripts write both modern utilization-clamp controls and legacy schedtune/sched_boost paths; however, writes in an init script do not prove that a controller is mounted or that the kernel exposes the target sysfs node.

Observed controls:
- `/dev/cpuctl` groups and `cpu.uclamp.min` / `cpu.uclamp.latency_sensitive`.
- `hw-init.rc` contains conditional writes to `/dev/stune` and `schedtune.boost` / `schedtune.prefer_idle`, but the ROM's `cgroups.json` does not define a `stune` mount.
- Scheduler sysctls including `sched_tunable_scaling`, `sched_latency_ns`, `sched_wakeup_granularity_ns`, and `sched_child_runs_first`.

The current Linux 5.10 Beryllium defconfig enables `CONFIG_UCLAMP_TASK=y`, `CONFIG_UCLAMP_TASK_GROUP=y`, `CONFIG_SCHEDSTATS=y`, and Energy Model. The active CPU cgroup path uses `cpu.uclamp.min` and `cpu.uclamp.latency_sensitive`. Do not backport legacy schedtune solely because stale writes exist; first verify whether any init service actually mounts or uses `/dev/stune` at runtime.

The ROM also writes scheduler sysctls. In this 5.10 branch, `kernel/sysctl.c` places `sched_latency_ns`, `sched_wakeup_granularity_ns`, and `sched_tunable_scaling` behind `CONFIG_SCHED_DEBUG`; `sched_child_runs_first` is unconditional. The build framework now enables `CONFIG_DEBUG_KERNEL` and `CONFIG_SCHED_DEBUG`, and CI verifies them together with `BLK_CGROUP`, `CGROUP_SCHED`, `CPUSETS`, `CGROUP_CPUACCT`, `CGROUP_FREEZER`, UCLAMP and scheduler stats. `CONFIG_SCHED_DEBUG` Kconfig describes the runtime overhead as minimal.

## 4.9 reference inventory

Pinned Beryllium reference: https://github.com/ethan-halsall/Simple-Kernel/tree/785c41b88bc46ca1aa4661d8a0ea678e4b42171f

Relevant files and integration points:
- `kernel/sched/tune.c`: boost-group accounting, task attach/detach, cgroup files, per-CPU boost state, prefer-idle and task/CPU boost APIs.
- `kernel/sched/tune.h`: scheduler-facing API and disabled-config stubs.
- `kernel/sched/Makefile`: builds `tune.o` under `CONFIG_SCHED_TUNE`.
- `init/Kconfig`: `CONFIG_SCHED_TUNE` and `CONFIG_CGROUP_SCHEDTUNE`.
- `kernel/sched/fair.c`: enqueue/dequeue hooks, boost-margin calculations and prefer-idle placement decisions.
- `kernel/sched/rt.c`: enqueue/dequeue accounting hooks.
- Cgroup registration: `schedtune_cgrp_subsys` with legacy cgroup file operations.

The 4.9 implementation is not a drop-in file copy for 5.10. Linux 5.10 changed scheduler internals, task-group/cgroup interfaces, PELT/uclamp integration and several function signatures. A mechanical cherry-pick could compile incorrectly or corrupt scheduler accounting.

## Port strategy

1. Finish a green 5.10 base build first; keep scheduler modifications out of the baseline while the core configuration gate is pending.
2. Diff the pinned 4.9 implementation against the exact 5.10 scheduler APIs and cgroup v1 registration.
3. Only port `/dev/stune` if a runtime audit proves it is mounted and consumed. If needed, port the smallest required interface: `schedtune.boost` and `schedtune.prefer_idle` with safe task attach/detach and cleanup.
4. Reconcile boost semantics with 5.10 PELT and UCLAMP rather than applying a second independent utilization boost that double-counts task demand.
5. Port CPU placement/prefer-idle behavior only where its scheduler invariants are preserved; validate hotplug, migration, enqueue/dequeue, fork/exit and cgroup attach/detach paths.
6. Check whether all scheduler sysctls written by `hw-init.rc` exist in the resolved 5.10 config. Enable `CONFIG_SCHED_DEBUG` only if required by the actual sysctl table and safe for the target build.
7. Build with `W=1` where practical, run static checks and inspect scheduler tracepoints. After first physical boot, test task placement, cpufreq response, foreground/background latency, suspend/resume and CPU hotplug.

## Performance policy

- Keep `CONFIG_PSI`, cgroups/memcg, UCLAMP and the ROM's userspace LMKD path.
- Do not add Simple LMK blindly. The ROM starts userspace `/system/bin/lmkd` and configures PSI-based thresholds; a kernel LMK replacement could conflict or double-kill.
- Do not claim reduced stutter based only on compiling scheduler code. Require repeatable foreground latency, app-switch, memory-pressure, thermal and sustained-I/O tests on the POCO F1.

## Current status

- UCLAMP: enabled in defconfig.
- Legacy schedtune cgroup: missing in current 5.10 source; the ROM cgroups.json does not mount it, so no port is currently justified without runtime evidence.
- Scheduler sysctl compatibility: requires resolved-config and runtime verification.
- Port implementation: not started; intentionally staged after a green base build.


## Additional findings from the complete vendor-init audit (#43)

- `init.qcom.rc` explicitly mounts `/dev/blkio` as the blkio cgroup and writes `blkio.weight`. `init.qcom.power.rc` writes `schedtune.*` under `/dev/stune`, but no `mount cgroup ... /dev/stune schedtune` was found in the supplied ramdisk, system `cgroups.json`, or extracted vendor init files. Treat these schedtune writes as legacy/stale until runtime confirms the mount exists.
- The same power init writes `/proc/sys/kernel/sched_boost`. The selected Linux 5.10 source has no `sched_boost` or `schedtune` implementation in `kernel/sysctl.c`, `kernel/sched/core.c` or `kernel/sched/fair.c`. This sysctl write will not be supported by the current source. UCLAMP is present and is the modern path, but it is not a one-to-one semantic replacement for sched_boost.
- Vendor init writes `cfq` to UFS block queues `/sys/block/sda` and `/sys/block/sdf`. Linux 5.10 in this source has MQ deadline, Kyber and BFQ, not CFQ. BFQ + BFQ_GROUP_IOSCHED are enabled as the intended replacement. Because the legacy `cfq` write will fail, select BFQ explicitly at boot (e.g. `elevator=bfq` in the final boot cmdline) or verify the actual default scheduler on device before claiming BFQ is active. Keep command-line/AnyKernel packaging work deferred with the image stage.
- `hw-init.rc` writes `sched_latency_ns`, `sched_wakeup_granularity_ns`, `sched_tunable_scaling`, and `sched_child_runs_first`; the build now enables `CONFIG_SCHED_DEBUG` and verifies the resolved options.
- Decision: do not blindly port the entire 4.9 schedtune subsystem into 5.10 before a clean boot. First verify the actual cgroup mounts and UCLAMP behavior. If a missing global `sched_boost` control demonstrably breaks the ROM power HAL, port a narrowly scoped compatibility implementation with scheduler-accounting review rather than copying 4.9 hooks mechanically.
