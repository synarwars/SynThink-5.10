# KGSL Adreno ZAP / PIL / SSR dependency port plan — 2026-12-17

## Verified call path

The staged rebaseexp KGSL donor's Adreno source includes \`soc/qcom/subsystem_restart.h\` and calls \`subsystem_get(name)\` in \`adreno_zap_shader_load()\`. This is not a dead header dependency: it is the vendor path that authenticates/boots the Adreno ZAP shader peripheral and holds a reference until the driver releases it.

The pinned Linux 5.10.246 Qualcomm-derived reference (\`facebookincubator/oculus-linux-kernel@dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f\`) confirms:
- \`drivers/soc/qcom/msm_subsystem_restart.c\` implements \`subsystem_get()\`, \`subsystem_get_with_fwname()\` and \`subsystem_put()\`.
- \`drivers/soc/qcom/peripheral-loader.c\` implements the PIL firmware loading/boot/shutdown path used by the SSR framework.
- \`drivers/soc/qcom/Kconfig\` defines \`MSM_SUBSYSTEM_RESTART\`, which selects \`MSM_PIL\` and \`QCOM_QMI_HELPERS\`.
- \`drivers/soc/qcom/Makefile\` builds \`peripheral-loader.o\` for \`CONFIG_MSM_PIL\` and the composite \`subsystem_restart.o\` from \`msm_subsystem_restart.o\`, \`subsystem_notif.o\`, \`ramdump.o\` and \`sysmon-qmi.o\` for \`CONFIG_MSM_SUBSYSTEM_RESTART\`.

Therefore the missing \`MSM_SUBSYSTEM_RESTART\` symbol and \`subsystem_restart.h\` must not be papered over with a dummy Kconfig entry or stub function. The actual dependency is the SSR/PIL firmware lifecycle path.

## Port scope before enabling KGSL

1. Port the coherent SSR/PIL framework from the pinned 5.10.246 reference, not just its public header:
   - \`msm_subsystem_restart.c\`, \`subsystem_notif.c\`, \`ramdump.c\`, \`sysmon-qmi.c\`;
   - \`peripheral-loader.c\` and its private header;
   - public subsystem restart/notifier/PIL/ramdump/sysmon headers;
   - trace event headers and tracepoint definitions;
   - the exact Kconfig/Makefile object graph.
2. Reconcile the framework's QMI/SMEM, secure-buffer, ramdump, minidump, boot-stats, memory-assignment, IRQ, wakeup-source and firmware-loader dependencies against the pinned 5.10.3 target.
3. Port the Beryllium SSR/PIL DT nodes and firmware contract from the ROM/4.9 source only after checking each node against the target driver and reserved-memory map.
4. Verify the Adreno ZAP shader's subsystem name and firmware filename against the ROM vendor firmware inventory. Do not assume a generic name or silently fall back to a different firmware.
5. Build SSR/PIL independently with \`CONFIG_MSM_SUBSYSTEM_RESTART=y\`, then build KGSL with the actual Adreno A6xx/630 object set. Confirm the linker resolves \`subsystem_get\` and \`subsystem_put\` from the real framework.
6. Runtime validation must cover ZAP authentication/load, GMU boot, GPU probe/reset/recovery, suspend/resume and power collapse on the POCO F1.

## Why a reduced stub is unsafe

\`subsystem_get()\` is reference-counted and can power/authenticate a remote peripheral, acquire dependencies, and trigger cleanup on \`subsystem_put()\`. Returning success without the real SSR/PIL state machine would let KGSL continue without a loaded/authenticated ZAP shader and would mask a GPU bring-up failure. Keep \`CONFIG_QCOM_KGSL\` disabled until the real implementation and its DT/firmware contracts compile and are validated.

## Pinned references

- 5.10.246 donor: https://github.com/facebookincubator/oculus-linux-kernel/tree/dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f/drivers/soc/qcom
- 5.4.302 KGSL reference: https://github.com/umrsrn1318/akedore-neo/tree/435c610eeec8938f69134a63e7723fdb9c8fe6ed/drivers/gpu/msm
- 4.9.337 Beryllium source: https://github.com/Kaiyaa77Ar/aozora_kernel_beryllium/tree/49ad7e7fe816d44bc99f6cacd21c142e79e04e66
