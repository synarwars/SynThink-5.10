# ArrowOS 13 scheduler compatibility plan

Updated: 2026-12-15

## ROM contract

The audited ArrowOS system image includes `hw-init.rc`. It configures both modern utilization-clamp controls and legacy schedtune cgroups.

Observed controls:
- `/dev/cpuctl` groups and `cpu.uclamp.min` / `cpu.uclamp.latency_sensitive`.
- `/dev/stune` groups and `schedtune.boost` / `schedtune.prefer_idle`.
- Scheduler sysctls including `sched_tunable_scaling`, `sched_latency_ns`, `sched_wakeup_granularity_ns`, and `sched_child_runs_first`.

The current Linux 5.10 Beryllium defconfig enables `CONFIG_UCLAMP_TASK=y`, `CONFIG_UCLAMP_TASK_GROUP=y`, `CONFIG_SCHEDSTATS=y`, and Energy Model. It does not expose the legacy `/dev/stune` controller. UCLAMP is not a one-to-one replacement for schedtune's boost and prefer-idle behavior.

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
3. Port the smallest required interface first: create the expected `/dev/stune` cgroup and support `schedtune.boost` and `schedtune.prefer_idle` with safe task attach/detach and cleanup.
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
- Legacy schedtune cgroup: missing in current 5.10 source.
- Scheduler sysctl compatibility: requires resolved-config and runtime verification.
- Port implementation: not started; intentionally staged after a green base build.
