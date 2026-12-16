# Stable 5.10.y merge audit — 2026-12-16

## Result

The audit workflow completed, but the merge-tree result is **not clean**. No merge or cherry-pick was applied.

- Source/downstream commit: `8675b51ec28a3feafed4e230dd9f62f11b3d8903`
- Linux stable target: `07cb8213d114e4f92a680fdc0c8466a7f4cb23e7`
- Merge base: `02164534cb86a559915089e09a560b672b8b1ddb`
- Downstream commits in source history: 2,109
- Stable commits in target history: 40,864
- `git merge-tree` exit: 1
- Content/modify-delete conflicts reported: **63**

The audit artifact is Actions run [49838240412](https://github.com/synarwars/SynThink-5.10/actions/runs/49838240412), artifact ID `17018754531` (stable merge-tree audit). Artifact SHA-256: `1987acf3c5a8cd18d42d30e41291f4004ce10b4c6d83cbec6f40e6236821e4cf`.

## Beryllium / Android / boot-sensitive conflicts

These are high-priority review areas, not a recommendation to take either side wholesale:

- `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium.dts`
- `arch/arm64/include/asm/thread_info.h`
- `arch/arm64/kernel/process.c`
- `drivers/android/binder.c`, `drivers/android/binder_alloc.c`
- `drivers/base/power/domain_governor.c`, `drivers/base/power/main.c`, `drivers/base/power/wakeup.c`
- `drivers/clk/clk.c`
- `drivers/dma-buf/dma-heap.c` and modify/delete conflict in `drivers/dma-buf/heaps/heap-helpers.c`
- `drivers/i2c/busses/i2c-qcom-geni.c`, `drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c`, `drivers/irqchip/qcom-pdc.c`
- `drivers/mmc/core/host.c`, `drivers/scsi/ufs/ufshcd.c`, `drivers/scsi/ufs/ufshcd.h`, `drivers/soc/qcom/qcom-geni-se.c`
- `drivers/staging/android/ion/ion.c`
- `fs/ext4/ext4.h`, `fs/ext4/inline.c`, `fs/ext4/namei.c`, `fs/overlayfs/dir.c`, `fs/overlayfs/file.c`, `fs/overlayfs/readdir.c`
- `include/linux/sched.h`, `kernel/sched/core.c`, `kernel/sched/cpufreq_schedutil.c`, `kernel/sched/fair.c`
- `kernel/power/suspend.c`, `kernel/workqueue.c`, `mm/page_alloc.c`
- `include/uapi/linux/videodev2.h` (camera/media UAPI)
- `drivers/usb/typec/tcpm/tcpm.c`, `drivers/usb/typec/tcpm/tcpci_maxim.c`, `drivers/usb/typec/ucsi/ucsi.c`, `drivers/usb/typec/ucsi/ucsi_acpi.c`

Other conflicts include generic networking, security/SELinux, objtool and build/link scripts. The complete list is in the workflow artifact's `conflict-summary.txt`; detailed merge-tree context is in `merge-tree.txt`.

## Decision

Do **not** merge Linux 5.10.276 wholesale. The 63 conflicts include Android Binder/ION, SDM845 DTS, UFS, suspend, scheduler, ext4/overlayfs, camera UAPI and USB Type-C paths that can break this ROM's boot/runtime contract if resolved mechanically.

Next safe sequence:
1. Create a reviewed conflict matrix for each conflict, classifying it as required security/stability fix, irrelevant subsystem, or downstream behavior that must be retained.
2. Inspect exact base/downstream/upstream hunks for the Beryllium DTS, Binder/ION, UFS, suspend and scheduler before any source edit.
3. Backport selected stable fixes in small topic batches with build and config checks after each batch.
4. Keep the current Linux 5.10.3 build baseline intact until a candidate batch passes; do not label the kernel stable-5.10.276.

## Interpretation

The workflow's successful status means the audit script ran and generated its evidence artifact. It does **not** mean the histories merge cleanly or that the stable target was integrated.
