# KGSL Stage C — QMP transport and provider ownership closure

Updated: 2026-12-16
Target kernel: `pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903` (Linux 5.10.3)
Beryllium donor: `umrsrn1318/akedore-neo` (Linux 5.4.302)
Scope: source-level provider/API audit only. No target kernel code or DTS has been modified by this stage.

## Outcome

<badge>BLOCKED — provider architecture must be resolved before importing KGSL GMU</badge>

A source-level comparison confirms the target's `qcom_aoss` driver and donor's `msm_qmp` driver are two distinct implementations over the same AOP message-RAM / interrupt resources. The donor controller cannot safely be added as a second independent owner.

## Evidence pinned to source

### Target 5.10.3 AOSS owner

- File: `drivers/soc/qcom/qcom_aoss.c`
- Blob: `ed2c687c16b3135878c47f9ef0ffe6a58b40f079`
- Target AOSS maps message RAM at `0x0c300000/0x100000`.
- It acquires the APSS shared mailbox channel for its TX doorbell.
- It requests GIC SPI 389 for RX and owns the message-RAM QMP link lifecycle.
- It also registers AOSS QDSS clock support, power domains and cooling devices.
- Target DTS has the AOSS node; it does not expose the donor's `qcom,qmp-mbox` AOP node.

### Beryllium 5.4.302 donor MSM QMP controller

- Repository: https://github.com/umrsrn1318/akedore-neo
- File: `drivers/mailbox/msm_qmp.c`
- Blob: `5513358ef07272c38790857df9c021c6c1fcc8b9`
- Header: `include/linux/mailbox/qmp.h`; packet is `struct qmp_pkt { u32 size; void *data; }`.
- Kconfig symbol: `CONFIG_MSM_QMP`; Makefile wires `msm_qmp.o`.
- DT compatible: `qcom,qmp-mbox`.
- Controller implements mailbox link/channel negotiation, per-channel descriptor state, TX/RX packet handling, worker-based IRQ processing and acknowledgement.
- Probe requests the RX IRQ with `IRQF_TRIGGER_RISING | IRQF_NO_SUSPEND | IRQF_SHARED`.
- The donor DTS describes message RAM `0x0c300000/0x100000`, IRQ register `0x1799000c/4`, GIC SPI 389 rising edge, IRQ mask 1, descriptor offset 0 and one mailbox cell.

### Collision / non-equivalence

- Both drivers map the same physical message RAM.
- Both use GIC SPI 389.
- Target AOSS requests its IRQ without `IRQF_SHARED`; donor MSM QMP requests the same IRQ with `IRQF_SHARED`. A shared IRQ line requires compatible shared registration; the donor cannot simply be enabled beside the existing target handler.
- The doorbell channel being present does not solve the RX interrupt ownership or the incompatible QMP protocol framing/state machine.
- Target AOSS is a service provider for QDSS clocks, power domains and cooling in addition to message transport. Replacing it with the donor driver without migrating those clients would regress unrelated SoC functions.
- A packet typedef or wrapper around `mbox_send_message()` does not implement the donor's link/channel protocol.

## Decision

1. Preserve the target AOSS driver and current DTS unchanged.
2. Do not add the donor `qmp_aop` node, enable `CONFIG_MSM_QMP`, or request SPI 389 from a second driver.
3. Do not patch IRQ flags alone. That would not arbitrate message RAM or reconcile protocol state.
4. Before any implementation, inventory all target AOSS/QMP consumers and their phandles, then compare them with all donor QMP clients.
5. Evaluate a single-owner multiplexer/transport architecture only after the complete client list and message framing are documented. It must retain AOSS link negotiation, QDSS clock, power-domain, cooling and remoteproc/CoreSight contracts while adding the GMU's packet channel.
6. If one provider cannot safely expose both APIs, use a coordinated single-owner rewrite/migration, not dual mapping of the same resource.
7. Require source review, `W=1` compile, DT schema/DTB checks and hardware validation of AOSS, QDSS, remoteproc and GMU before unblocking KGSL.

## Acceptance criteria

- [ ] Every target AOSS and donor QMP consumer has a recorded owner and API.
- [ ] A single owner is defined for message RAM and SPI 389.
- [ ] IRQ acknowledgement/trigger semantics and suspend/wake behavior are preserved.
- [ ] GMU packet framing, channel negotiation, timeout and error recovery are proven.
- [ ] Existing QDSS clock, power-domain, cooling and remoteproc clients remain functional.
- [ ] No duplicate DT resource ownership.
- [ ] `W=1` compile and DT validation pass.
- [ ] Physical POCO F1 runtime tests pass.

## Explicit status

No provider source was ported. No target Kconfig, Makefile, header or DTS change was made. KGSL/A6xx GMU remains blocked. This is a completed audit/design checkpoint, not a driver implementation or boot result.
