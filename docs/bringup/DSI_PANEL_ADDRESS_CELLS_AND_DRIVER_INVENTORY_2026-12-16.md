# DSI panel address-cell correction and built-in driver inventory — 2026-12-16

## DSI warning root cause and correction

Build #301 exposed a DTC warning on `/soc@0/mdss@ae00000/dsi@ae94000/panel@0:reg`: the child `panel@0` has `reg = <0>` but inherited the SoC bus cell format (`#address-cells = 2`, `#size-cells = 1`). The `reg` value is the DSI panel virtual channel, not a memory-mapped address/size tuple.

The exact pinned `sdm845.dtsi` defines `dsi0` as the DSI controller and already declares `#address-cells = <1>; #size-cells = <0>;` inside its `ports` child. The panel is a sibling of `ports`, so it needs the same one-cell/no-size child addressing on the DSI controller itself.

Build framework commit `caec3c9f0617d6052e0e654e8dd1e144bf1f474e` now adds these properties to the Beryllium `&dsi0` overlay before DTB compilation:

```dts
&dsi0 {
    #address-cells = <1>;
    #size-cells = <0>;
    ...
};
```

The transformation rejects duplicate `&dsi0` overlays and ambiguous duplicate declarations. The same transformation is mirrored in the patch-validation workflow. Patch validation #81 (run `49828854134`) and #82 (run `49828896952`) passed; #83 (run `49829191855`) also passed after the follow-up script changes.

## DTC warning gate

Build workflow commit `0fd8b56db315b45a16d6f48d546bb2676c50588a` adds a targeted CI failure gate for the exact `panel@0:reg` `reg_format` and `avoid_default_addr_size` warnings. It does not suppress DTC warnings globally. A clean build is still required to confirm the correction.

## Built-in driver inventory

Build #301 reported zero loadable `.ko` files despite `CONFIG_MODULES=y`. That can be valid when selected drivers are built-in, but `.ko` count alone cannot demonstrate driver presence.

Build script commit `749e2692ff924ee7cf737c8ccc358934c2533e27` now requires Kbuild's `modules.builtin`, copies it to the diagnostic output, counts it, and verifies the NVT `nt36xxx` and EDT `edt-ft5x06` driver entries. Workflow commit `b2c198023593166c57dc5c9b8167c307c88db51c` includes the inventory and count in the uploaded artifact. CI commit `0fd8b56db315b45a16d6f48d546bb2676c50588a` verifies both entries and the artifact checksum manifest.

This is an inventory gate for those two touch drivers only; it does not establish that every required vendor driver is present or functional. Other subsystems need their own expected-driver inventories and ABI audits.

## Current validation runs

- Build #302: https://github.com/synarwars/SynThink-5.10/actions/runs/49828853396
- Build #303: https://github.com/synarwars/SynThink-5.10/actions/runs/49829191767
- Build #304: https://github.com/synarwars/SynThink-5.10/actions/runs/49829249812
- Build #305: https://github.com/synarwars/SynThink-5.10/actions/runs/49829691497
- Build #306: https://github.com/synarwars/SynThink-5.10/actions/runs/49829756120
- Patch validation #81: https://github.com/synarwars/SynThink-5.10/actions/runs/49828854134
- Patch validation #82: https://github.com/synarwars/SynThink-5.10/actions/runs/49828896952
- Patch validation #83: https://github.com/synarwars/SynThink-5.10/actions/runs/49829191855

At the time of this audit, builds #302–#306 are in progress. Do not mark the DTC warning resolved or the built-in inventory verified until a full build completes and its artifact is inspected.

## Local directory status

Repository changes are committed to GitHub. A local clone refresh was attempted, but the runtime could not resolve `github.com` (`Could not resolve host`), so `/mnt/data/SynThink-5.10` was not synchronized. Do not treat the local directory as current until a clone/fetch succeeds.

## Remaining work

- Inspect the completed build log to confirm the targeted DTC warnings disappeared.
- Inspect `modules.builtin` artifact and confirm NVT/EDT entries; expand inventories for UFS/ICE, KGSL/GMU, camera, PMIC, USB-PD, thermal and other required device drivers.
- Continue five-board DTB semantic port and ROM golden comparison.
- Continue vendor ABI, Magisk/BakaSU runtime, physical boot, power/thermal, camera, GPU, USB and stability validation.
- Keep `Image.gz` and flashable packaging deferred.
