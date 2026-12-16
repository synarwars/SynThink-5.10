# Continuation checkpoint — touchscreen wake lifecycle CI gate

Updated: 2026-12-16 23:25 UTC  
Branch: `main`

## Commits in this continuation

- `ce4560d2d38e0f3318eb380724d931773ccfcc31` — add `.github/scripts/audit-touch-wake.py`.
- `549ad934bf04c60f61bc852f4b4aa89cdb7b8710` — run the static wake-lifecycle audit in Beryllium patch validation.

## What the new check enforces

After the exact Linux 5.10.3 patch set is applied, CI now inspects the NVT and EDT/FT8719 suspend, resume and IRQ-report function bodies. It requires explicit wake-IRQ enable/disable paths, controller gesture-mode entry/exit, wake event reporting, and rejects synthesizing `KEY_POWER` from the screen-off touch IRQ.

This is a regression-prevention check on source structure. It does **not** prove that the vendor firmware command/register protocol is correct, that the IRQ polarity/electrical wiring matches the panel, that suspend current is acceptable, or that DT2W works on the phone. FT5452 DT2W remains unimplemented; FT5452 match data is not gesture support. DT2S remains an Android userspace/UI event behavior.

## CI triggered by these commits

- Patch validation #106 (script-only commit): queued at last poll — https://github.com/synarwars/SynThink-5.10/actions/runs/49930819231
- Patch validation #107 (workflow wiring): in progress at last poll — https://github.com/synarwars/SynThink-5.10/actions/runs/49930830835
- Kernel Build #339 (script-only commit): in progress at last poll — https://github.com/synarwars/SynThink-5.10/actions/runs/49930819156

The prior Build #338 and patch validation #105 remain successful baselines. The new CI outcomes must be checked before treating this change as validated.

## Release blockers unchanged

- KGSL donor is staged but disabled; 12 external API/header dependencies remain unresolved.
- Only MP v2.1 DTB is currently built; four Beryllium board variants are not ported.
- FT5452 gesture support and all physical NVT/FTS gesture tests remain open.
- Magisk boot-image integration and BakaSU runtime grant/revoke remain untested.
- Camera/ISP, VIDC, display variants, thermal/suspend, CPU/stutter measurements, USB/PD/charging and LZ4 v1.11.1 backport remain incomplete.
- No Android boot.img or recovery ZIP exists. No POCO F1 boot test has been performed.

## Local directory

GitHub repository and audit ledger are updated. A persistent full local kernel checkout is not mounted in this session, so a separate local directory has not been synchronized.
