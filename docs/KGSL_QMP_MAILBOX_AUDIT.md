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


## ROM 4.9 device-tree reconciliation — 2026-12-16

The earlier target-vs-donor note is now cross-checked against the pinned ROM baseline (`Kaiyaa77Ar/aozora_kernel_beryllium@49ad7e7fe816d44bc99f6cacd21c142e79e04e66`):

- ROM Linux 4.9 `arch/arm64/boot/dts/qcom/sdm845.dtsi` contains exactly one `qmp_aop` node with `compatible = "qcom,qmp-mbox"`, label `aop`, `reg = <0xc300000 0x100000>, <0x1799000c 0x4>`, names `msgram` and `irq-reg-base`, `qcom,irq-mask = <0x1>`, interrupt GIC SPI 389, descriptor offset 0 and one mailbox cell. It also has an `aop-msg-client` using `&qmp_aop`.
- Pinned target Linux 5.10.3 `sdm845.dtsi` has no `qmp_aop`, `qcom,qmp-mbox`, or AOP QMP node. It does contain the distinct `apss_shared` mailbox and `QCOM_AOSS_QMP` implementation; neither establishes the donor's `qmp_pkt` transport contract.
- The Beryllium 5.4 donor defines the matching AOP node and has `MSM_QMP` Kconfig/Makefile plus `drivers/mailbox/msm_qmp.c`. This is the most device-relevant implementation candidate.
- The 5.10.251 cross-check includes additional SMEM fallback/AOSS shim handling and rounds RX payload length to a 4-byte boundary before checking mailbox capacity. The latter is a relevant bounds-safety improvement to review; do not transplant the newer platform fallback wholesale.
- The ROM DTS evidence resolves the node shape, but not whether the firmware/board revision in the user's installed ROM uses precisely this carveout and interrupt routing. Keep hardware runtime verification open.

**Decision:** QMP audit is complete at source/DT comparison level. No code or DTS patch has been applied. Next implementation must add the mailbox controller, Kconfig/Kbuild, safe diagnostic logging replacement for donor IPC logging, and matching target DTS node as one reviewable series; then compile the controller and validate AOP/GMU message flow before enabling KGSL.

## Target AOSS handler source inspection — 2026-12-16

The pinned target file `drivers/soc/qcom/qcom_aoss.c` was inspected directly at commit `8675b51ec28a3feafed4e230dd9f62f11b3d8903`:

- Its AOSS client maps the first memory resource with `devm_ioremap_resource()`, requests a mailbox channel with `mbox_request_channel()` for the outgoing doorbell, then separately obtains the platform IRQ and calls `devm_request_irq(..., IRQF_ONESHOT, "aoss-qmp", ...)`.
- The AOSS client implements its own message-buffer handshake, QDSS clock, power domains and thermal cooling devices. It is not the donor `qcom,qmp-mbox` mailbox-controller implementation.
- The donor `msm_qmp.c` uses the same QMP descriptor/message-RAM protocol family but provides a mailbox controller and has a distinct controller-side IRQ/doorbell path. The donor source includes `linux/ipc_logging.h`, which the target tree does not provide.
- Therefore, merely adding the donor `qmp_aop` node alongside the target `aoss_qmp` client is unsafe: both drivers may claim the same AOP message RAM and incoming interrupt line. The target AOSS IRQ request is not shared (`IRQF_ONESHOT`, no `IRQF_SHARED`).

The upstream AOSS binding documents the standard `qcom,sdm845-aoss-qmp` client as a per-client message-RAM region plus IRQ and APCS mailbox doorbell; the AOSS driver owns QDSS clock, subsystem power-domain and cooling interfaces. See the [AOSS QMP binding](https://android.googlesource.com/kernel/common/+/90c90cda05aecf0f7c45f9f35384b31bba38455f/Documentation/devicetree/bindings/soc/qcom/qcom,aoss-qmp.yaml) and [AOSS driver implementation](https://cos.googlesource.com/third_party/kernel/+/fd652e8791927778c8a793c9b65fb9d0560329da/drivers/soc/qcom/qcom_aoss.c).

**Implementation gate:** before coding, enumerate every AOP QMP client and its message-buffer offset/channel in both ROM 4.9 and donor 5.4; decide whether to (a) adapt the AOSS client to the donor mailbox controller without duplicate memory/IRQ ownership, or (b) keep the target AOSS client and implement a compatible GMU transport through its existing QMP channel. Preserve QDSS clock, power-domain and cooling semantics. Do not merge handlers or add the DT node until one owner is selected and the shared-memory protocol is verified.

No QMP code or DTS change has been applied by this audit.


## Full AOP QMP consumer inventory — 2026-12-16

A direct scan of the pinned Beryllium 5.4.302 SDM845 DTS and the ROM 4.9.337 SDM845 DTS confirms that the AOP mailbox is a shared platform transport, not a GPU-private channel. The 5.4 tree contains these consumer references to qmp_aop:

- aop-msg-client: qcom,debugfs-qmp-client, mailbox name aop.
- clock_aop: qcom,aop-qmp-clk-v1, mailbox name qdss_clk.
- remote processor/PIL consumers: mss-pil, adsp-pil, slpi-pil, spss-pil and cdsp-pil.
- A6xx GMU requests its own mailbox channel through the mailbox framework; its AOP packet is struct qmp_pkt (u32 size plus data pointer).

The 4.9 SDM845 DTS independently contains the same broad client families, including debugfs, QDSS clock and remote processor PIL clients. This confirms that replacing or disabling the shared QMP provider without preserving all client contracts risks breaking subsystem boot/shutdown and tracing/clock control, not merely KGSL.

The 5.4 qmp_aop node describes 0xc300000/0x100000 message RAM and 0x1799000c/4 IRQ register resource, GIC SPI 389 rising edge, mask 1, mailbox descriptor offset 0 and one mailbox cell. These source DTS facts do not prove that the installed phone firmware has identical runtime ownership; they do establish the source-level compatibility contract that a port must preserve.

### Updated safe implementation gate

1. Treat the donor MSM_QMP controller as the provider for multiple clients, not a GPU-only helper.
2. Before selecting a provider architecture, enumerate every actual target 5.10 consumer and the exact per-client buffer/channel semantics, not just DTS phandles.
3. If retaining target QCOM_AOSS_QMP, prove how the GMU obtains the donor qmp_pkt protocol without introducing a second owner of the AOP message RAM or IRQ. If replacing it, port all required AOSS semantics (QDSS clock, power domains, cooling) and all QMP clients as one coordinated dependency series.
4. Keep the AOP node disabled/absent until resource ownership, interrupt handling, protocol handshake and client migration are reviewed together.
5. Only then implement the minimal controller/transport, run W=1 compile and DT validation, and test AOP message flow plus remoteproc/QDSS clients on hardware.

No QMP implementation or DTS enablement is made by this inventory update.


## Target 5.10 AOSS implementation and resource ownership — 2026-12-16

Direct inspection of the pinned target pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903 shows that drivers/soc/qcom/qcom_aoss.c is not merely a consumer wrapper. It is itself the qcom,sdm845-aoss-qmp platform driver and owns the AOSS QMP protocol lifecycle:

- Maps the DT memory resource reg = <0 0x0c300000 0 0x100000>.
- Acquires mailbox channel 0 from &apss_shared and uses it as the doorbell (mbox_send_message / mbox_client_txdone).
- Requests GIC SPI 389 itself using devm_request_irq(... IRQF_ONESHOT, "aoss-qmp", ...).
- Validates QMP magic and protocol version 1, negotiates link/channel state, then serializes message-RAM transactions and waits for the remote side to clear the message length.
- Registers QDSS clock support, generic power domains and AOSS cooling devices. Target DTS consumers reference &aoss_qmp for remoteproc load-state power domains and CoreSight/STM APB clock paths.

This sharpens the previous shared-resource warning: the target already has an active AOSS QMP implementation and a defined doorbell/IRQ/message-RAM contract. The donor 5.4 drivers/mailbox/msm_qmp.c is a separate mailbox-controller architecture exposing per-channel struct qmp_pkt transactions. It cannot be dropped on top of the target AOSS driver without first reconciling who owns the message RAM, how IRQ 389 is delivered/acknowledged, the doorbell channel, packet framing and the target AOSS services. Do not assume the two implementations are interchangeable merely because both use the name QMP.

### Safe decision / next design gate

1. Preserve the existing target AOSS driver and its services as the baseline; do not replace it or add another handler for the same resource yet.
2. Audit the actual target KGSL/GMU source tree and DT mailbox references to determine whether it already has a target-compatible AOP client. The donor GMU expects mailbox channel 0 and struct qmp_pkt; that contract must be implemented deliberately, not emulated by a blind cast into the target AOSS string-message protocol.
3. If GMU needs a new packet channel, design a single provider/resource owner that preserves AOSS link negotiation, QDSS clock, power domains, cooling, remoteproc and CoreSight clients. Document message layout and IRQ/doorbell routing before code.
4. Only after design review, implement a minimal adapter/provider patch and validate with W=1 compile, DT schema/DTB checks, and hardware tests for AOSS, remoteproc, QDSS and GMU.

Current status: target AOSS owner mapped; donor 5.4 QMP packet API mapped; no compatible GMU bridge proven; no QMP source or DTS change made. KGSL/A6xx integration remains blocked by this transport/API gap.


## IRQ flag and message-RAM collision confirmed from source — 2026-12-16

A direct inspection of the donor 5.4 SDM845 DTS and qmp_mbox probe code confirms the collision is concrete, not only conceptual:

- Donor qmp_aop maps message RAM 0x0c300000/0x100000 and a second register resource at 0x1799000c/4; its GIC SPI is 389 rising-edge and it requests that IRQ with IRQF_TRIGGER_RISING | IRQF_SHARED.
- Target qcom_aoss maps the same message-RAM physical range 0x0c300000/0x100000 and its DTS also assigns GIC SPI 389 rising-edge. Its probe requests the IRQ with IRQF_ONESHOT but without IRQF_SHARED.
- Linux shared IRQ registration requires all handlers on the line to opt into sharing. Therefore the donor provider cannot simply be enabled beside the existing target AOSS handler; the flag mismatch alone makes the naive dual-driver arrangement invalid. Even if IRQ flags were reconciled, both implementations map the same message RAM and use different protocol framing/state machines, so concurrent ownership would still be unsafe.
- The target's APS shared mailbox is a separate doorbell route. The donor qmp provider uses this type of mailbox for TX notification while handling RX on SPI 389; target qcom_aoss also obtains a mailbox channel for its doorbell. Matching the doorbell does not resolve the shared RX IRQ or message-RAM ownership conflict.

**Decision:** keep donor qmp_mbox DTS node and driver disabled/unported until a single-owner migration design is complete. A safe port must consolidate IRQ handling (shared flags and status demultiplexing), message-RAM protocol arbitration, AOSS link negotiation and all client APIs. Do not attempt to solve this by changing IRQF flags alone.


## Stage C QMP transport closure — 2026-12-16

- Source-level comparison now pins target `qcom_aoss.c` blob `ed2c687c16b3135878c47f9ef0ffe6a58b40f079` and donor `msm_qmp.c` blob `5513358ef07272c38790857df9c021c6c1fcc8b9`.
- Confirmed both implementations map the same AOP message RAM `0x0c300000/0x100000` and use SPI 389. Target AOSS requests the IRQ without `IRQF_SHARED`; donor MSM QMP requests `IRQF_SHARED`. The dual-driver arrangement is invalid even before considering that both map the same message RAM with different protocol state machines.
- Target AOSS also owns QDSS clock, power-domain and cooling services. Replacing it with the donor QMP driver without migrating these services would regress existing SoC functionality.
- Decision: retain target AOSS as the only current owner; no donor QMP DTS node, driver or second IRQ handler is enabled. IRQ flag edits alone are explicitly rejected.
- New detailed design checkpoint: `docs/KGSL_STAGE_C_QMP_TRANSPORT_AUDIT.md`.
- KGSL GMU remains blocked until a single-owner provider architecture preserves every AOSS client while exposing the donor GMU packet channel. No source or DTS implementation is claimed.
