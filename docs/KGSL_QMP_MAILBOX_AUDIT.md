# MSM QMP mailbox provider — KGSL A6xx bring-up audit

## Result

The Beryllium 5.4.302 donor's A6xx GMU uses the generic Linux mailbox client API with a Qualcomm-specific packet:

- `drivers/gpu/msm/adreno_a6xx_gmu.c` includes `<linux/mailbox/qmp.h>` and passes `struct qmp_pkt` to `mbox_send_message()`.
- Donor packet header: `include/linux/mailbox/qmp.h`, containing `u32 size` and `void *data`.
- Donor mailbox controller: `drivers/mailbox/msm_qmp.c`, Kconfig symbol `MSM_QMP`, Makefile object `msm_qmp.o`, DT compatible `qcom,qmp-mbox`.
- The controller is not just a packet typedef: it implements the QMP shared-memory protocol, link/channel negotiation, TX acknowledgement, RX worker and interrupt handling.

Pinned target Linux 5.10.3 has `CONFIG_MAILBOX=y` and `CONFIG_QCOM_AOSS_QMP=y`, but no `MSM_QMP` Kconfig/Makefile entry, no `msm_qmp.c`, and no `linux/mailbox/qmp.h`. The target's existing AOSS QMP support is a separate provider and does not implement the donor's `qcom,qmp-mbox` protocol.

## Device-tree delta to investigate

The donor SDM845 common DTS defines `qmp_aop: qcom,qmp-aop@c300000` with:

- compatible: `qcom,qmp-mbox`
- shared-memory resource: `0x0c300000 / 0x100000`
- IRQ-register resource: `0x1799000c / 0x4`
- interrupt: GIC SPI 389, rising edge
- IRQ mask: `0x1`
- mailbox descriptor offset: `0x0`
- `#mbox-cells = <1>`, label `aop`, and `qcom,early-boot`

The pinned target's SDM845 DTS currently has the APSS shared mailbox node at 0x17990000 but no `qmp_aop` / `qcom,qmp-mbox` node. Do not assume that the APSS shared mailbox node is the AOP QMP controller. Confirm the register map, interrupt routing, ownership and board revision before adding the donor QMP node.

## Minimal-port strategy

1. Port the exact donor `msm_qmp.c` controller and `qmp.h` packet structure as an isolated patch.
2. Add `CONFIG_MSM_QMP` and `msm_qmp.o` wiring under the existing generic `MAILBOX` framework.
3. Audit the donor controller's non-core dependencies. The donor uses IPC logging only for diagnostics (`ipc_log_context_create`, `ipc_log_string`); the pinned target has no `linux/ipc_logging.h`. Prefer replacing those diagnostic calls with standard `pr_debug` / `pr_err` logging rather than importing the entire IPC logging framework. Preserve protocol state transitions and error handling.
4. Confirm the AOP shared-memory region and SPI 389 mapping against the actual Beryllium board DTS/firmware before enabling the DT node.
5. Compile the controller with `W=1`, validate mailbox probe and GMU message flow on hardware, and only then enable the KGSL A6xx GMU AOP path.

No QMP controller source, Kconfig, Makefile or DT node has been imported into the target by this audit. No firmware or partition has been flashed or written. The KGSL source port remains blocked on provider and UAPI patch integration.

## Same-major QMP source cross-check

The arter97 Linux 5.10.251 reference also contains `msm_qmp.c`, `qmp.h`, and `MSM_QMP` Kconfig/Kbuild wiring. Its newer controller adds optional SMEM fallback (`qcom,remote-pid`, SMEM item 629), AOSS/shim mailbox handling and extra suspend/hibernate paths. The Beryllium 5.4.302 donor controller directly matches the Arrosos SDM845 QMP AOP node with explicit `msgram` and `irq-reg-base` resources and does not require the newer SMEM fallback. Therefore use the Beryllium 5.4 controller as the device-specific source, while comparing the 5.10.251 fixes/API changes before porting; do not blindly transplant the SM8475 shim/SMEM path.


### ZAP PAS API detail

The pinned target 5.10.3 exports `qcom_scm_pas_auth_and_reset()` and `qcom_scm_pas_shutdown()`, plus `qcom_mdt_get_size()` and `qcom_mdt_load()`. It does not expose the 5.10.251 reference's convenience helper `qcom_scm_pas_shutdown_retry()`. The backport should call the target shutdown API with explicit, bounded retry/error handling if the GPU PAS requires retry; do not import a second SCM implementation or pretend the helper already exists.
