# DRM panel notifier compatibility audit for Beryllium FTS/NVT

Last updated: 2026-12-15

## Why this is required

The exact Beryllium Linux 4.9.337 FTS/NVT touch drivers use the Xiaomi legacy DRM blank notifier API:
- drm_register_client()
- drm_unregister_client()
- DRM_EARLY_EVENT_BLANK / DRM_EVENT_BLANK
- DRM_BLANK_UNBLANK / DRM_BLANK_POWERDOWN / DRM_BLANK_LP1

The 5.10.3 target uses upstream DRM panel APIs and does not provide this Xiaomi notifier interface. The 5.4.302 donor adds a bridge, but it cannot be copied unchanged into the target.

## Donor bridge examined

Repository: https://github.com/umrsrn1318/akedore-neo
Commit: 435c610eeec8938f69134a63e7723fdb9c8fe6ed

Files:
- drivers/input/xiaomi_drm_notifier.c
- include/drm/drm_notifier.h
- include/drm/drm_panel.h
- drivers/gpu/drm/drm_panel.c

The donor bridge:
1. Exposes a blocking notifier chain through legacy drm_register_client()/drm_unregister_client().
2. Registers a notifier against a drm_panel via drm_panel_notifier_register().
3. Converts DRM_PANEL_BLANK_UNBLANK / POWERDOWN / LP into legacy blank events.
4. Searches for a panel node carrying qcom,mdss-dsi-panel-name and retries discovery for up to 60 seconds.
5. Provides weak no-op dsi_panel_doubleclick_enable() and dsi_get_display_name() functions. The donor comments explicitly state that DT2W does not work without a real panel-power hook.

## Target 5.10.3 API audit

Pinned target: pundiramit/linux@8675b51ec28a3feafed4e230dd9f62f11b3d8903

- include/drm/drm_panel.h has drm_panel_prepare/unprepare/enable/disable and of_drm_find_panel().
- drivers/gpu/drm/drm_panel.c implements those lifecycle wrappers.
- Target header and core do not contain drm_panel_notifier_register(), drm_panel_notifier_call_chain(), struct drm_panel_notifier or a notifier head in struct drm_panel.
- Target source has no include/drm/drm_notifier.h, drm_register_client(), drm_panel_notifier_register(), dsi_panel_doubleclick_enable() or drm_panel_reset_skip_enable().
- The 5.4 donor's panel discovery depends on qcom,mdss-dsi-panel-name. The target Beryllium panel is described by its upstream DRM panel compatible and does not expose the same vendor MDSS panel-name contract.
- The target panel node / registered drm_panel device-node identity must be confirmed before a notifier bridge can bind reliably.

## Safe implementation design

1. Add a generic notifier head to struct drm_panel, initialized by drm_panel_init().
2. Add exported drm_panel_notifier_register(), unregister() and call-chain functions with proper locking and lifetime rules.
3. Emit EARLY and normal blank events from the target DRM panel lifecycle at well-defined points around disable/enable (and add LP events only if the target panel stack has a real LP/doze transition).
4. Build a legacy compatibility layer exposing drm_register_client()/unregister() for the ported Xiaomi touch drivers. Map only events that the target panel core can truthfully provide.
5. Bind the bridge to the actual registered Beryllium panel node using the target OF graph/panel identity; do not depend on qcom,mdss-dsi-panel-name.
6. Do not provide a fake-success dsi_panel_doubleclick_enable() implementation. Keep gesture/DT2W disabled until a real panel doze/power-retention API is implemented and validated.
7. Validate notifier registration/unregistration on panel probe/remove, event order, suspend/resume, display blank/unblank and touch IRQ state. Avoid calling notifier callbacks while holding panel locks if callbacks can re-enter display/touch code.

## Risks

- Incorrect event ordering can leave the touch controller asleep after display unblank or active during deep panel powerdown.
- A notifier chain must not outlive its drm_panel or retain a freed panel pointer.
- LP/gesture events cannot be synthesized from ordinary enable/disable callbacks; the target display stack must expose a real low-power state.
- A notifier shim alone does not implement DT2W. It only transports screen blank/unblank state.
- Porting the full vendor panel stack is not authorized as part of this small compatibility layer.

## Status

- [x] Donor legacy notifier API and bridge inspected.
- [x] Target 5.10.3 DRM panel API inspected.
- [x] Missing APIs and incompatible panel-discovery property identified.
- [ ] Implement generic drm_panel notifier API in an isolated patch series.
- [ ] Confirm target panel node identity and lifecycle call sites.
- [ ] Add legacy compatibility bridge without no-op gesture claims.
- [ ] Integrate FTS/NVT drivers with display blank events.
- [ ] Implement and validate actual doze/DT2W only if panel supports it.
- [ ] Runtime suspend/resume and touch testing.

**Decision:** FTS/NVT vendor-driver port is blocked on a real DRM panel notifier integration. Do not copy the donor notifier shim or enable gesture features until the target display event source and panel-power behavior are implemented.


## Touch callback event contract confirmed from donor

The exact donor callbacks show why event ordering matters:
- FTS suspends on DRM_EARLY_EVENT_BLANK while the in-cell panel still has power; its source comment warns that waiting until DRM_EVENT_BLANK is too late because I2C writes can NACK after panel powerdown.
- NVT also handles POWERDOWN on the early event and resumes on the normal UNBLANK event.
- Therefore a target bridge must emit EARLY_EVENT_BLANK before the panel disable/power transition and the normal event after the panel transition. A late-only event is not compatible.
- DT2W is separate: the 4.9 Beryllium display driver implements dsi_panel_doubleclick_enable() by setting the panel's TDDI double-click power-retention flag. The 5.4 donor shim's weak no-op does not implement this behavior. The target 5.10 panel driver has no equivalent function today.
- The target tree contains an upstream DRM panel implementation for the Tianma NT36672A display path, so the notifier can be attached to a real drm_panel lifecycle. The exact active panel node and its registration identity must still be confirmed against the final generated DTB.

## Revised safe event plan

- On panel disable: send EARLY_EVENT_BLANK with POWERDOWN before invoking the panel disable callback; if disable fails, send a compensating UNBLANK event and do not send the final POWERDOWN event. On successful disable, send normal EVENT_BLANK with POWERDOWN.
- On panel enable: send EARLY_EVENT_BLANK with UNBLANK before enabling; if enable fails, keep the panel state marked blank and do not send normal UNBLANK. On success, send normal EVENT_BLANK with UNBLANK.
- LP/gesture state is not synthesized. Only emit LP if a real low-power panel transition is exposed by the target panel driver.
- Do not call the notifier chain while holding the panel registry mutex; callbacks may queue work and call back into display/touch paths.
