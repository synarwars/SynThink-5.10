# FT5452 gesture RFC review and Linux 5.10 port plan

Updated: 2026-12-16

## Reference reviewed

The November 2026 upstream RFC by David Heidelberg proposes FT5452 gesture support in
`edt-ft5x06` using a separate `edt-ft5x06 gestures` input device, DT child nodes
(`event-tap-double`, swipe events), a gesture mask, and the PM core's wake IRQ handling.

References:
- RFC cover thread: https://patchew.org/linux/20261104-ft5x06-double-tap-v1-0-5a1bd80449cc%40ixit.cz/
- RFC driver patch: https://lists.openwall.net/linux-kernel/2026/11/04/1733
- RFC DT binding patch: https://lists.openwall.net/linux-kernel/2026/11/04/1732
- RFC discussion follow-up (2026-12-04): https://lkml.rescloud.iu.edu/2612.0/11448.html

The RFC author reports successful wake testing on their test device. It remains an RFC
and that report is not evidence for the Beryllium panel, firmware, IRQ wiring or ROM.

## Target-tree comparison

The pinned Beryllium Linux 5.10.3 `drivers/input/touchscreen/edt-ft5x06.c` differs
from the RFC's newer base:
- The target driver uses its own `edt_ft5x06_ts_readwrite()` and
  `edt_ft5x06_register_read/write()` helpers; it does not use the RFC's regmap path.
- The target's `edt_ft5x06_ts_data` has a single touchscreen input device and no
  gesture input device, gesture mask, event-child parsing or runtime gesture-mode state.
- The target suspend/resume implementation is older and must be adapted to its
  `edt_pmode`, IRQ and regulator sequencing rather than importing newer helper APIs.
- The existing Beryllium patch 0003 only adds FT5452/FT8719 match data. Patch 0006 is
  deliberately FT8719-only and uses a different vendor register protocol.

Therefore the RFC must not be cherry-picked or copied as a drop-in patch. In particular,
do not reuse FT8719 registers (0xd0/0xd1/0xd3 and related vendor sequence) for FT5452.
The RFC's FT5452 gesture mask and gesture-ID model is a distinct protocol.

## Proposed implementation stages

1. Confirm the active Beryllium panel/controller from the exact ROM FDT, panel identity,
   I2C address and firmware. Keep both FTS and NVT DT nodes disabled until this is known.
2. Adapt only the FT5452-specific gesture register/mask handling to the target's existing
   I2C helpers and locking model. Parse optional event child nodes only for FT5452 match
   data; absence of event nodes must preserve current behaviour.
3. Create a separate gesture input device so the screen-off compositor can receive
   double-tap while the normal touchscreen device is closed. Do not synthesize KEY_POWER
   from the touchscreen IRQ. Report the configured gesture key only after validating the
   controller's gesture ID and clearing/acknowledging the report as required by firmware.
4. Integrate suspend/resume using the target's Linux 5.10 PM callbacks and IRQ lifecycle.
   Every failure path must restore IRQ state; wake IRQ ownership must be balanced, and
   gesture mode must be disabled before normal touch reporting resumes.
5. Add DT schema coverage for optional event child nodes, then compile the target driver,
   run dt_binding_check/dtbs_check, and extend static regression tests for mask parsing,
   unsupported-chip gating, IRQ wake unwind and resume cleanup.
6. Hardware validation must verify normal multitouch, screen-off double tap, suspend wake,
   repeated suspend/resume, IRQ storms, ESD recovery, current draw and power-rail sequencing.

## Current status

- FT5452 compatible/match data: present in patch 0003.
- FT5452 gesture/DT2W implementation: **not implemented**.
- FT8719 vendor gesture path: separate patch 0006; static CI lifecycle audit passes,
  but physical protocol validation is pending.
- NVT wake path: static CI lifecycle audit passes; physical validation is pending.
- DT2S is a display/compositor/userspace policy, not a kernel gesture register feature.
- No Beryllium panel/controller identity has been established strongly enough to enable
  either touchscreen node in the production DTB.

## Acceptance rule

Do not mark FT5452 DT2W complete until the adapted driver compiles, the DT schema and
DTB checks pass, and a physical Beryllium device confirms both screen-off gesture delivery
and system suspend wake without breaking normal touch input or suspend power.
