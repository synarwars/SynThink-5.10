#!/usr/bin/env python3
"""Stage the EBBG FT8719 MIPI-DSI panel driver for the pinned Linux 5.10 tree."""
from __future__ import annotations

import pathlib
import shutil
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: apply-ebbg-ft8719-panel.py KERNEL_SOURCE")

root = pathlib.Path(sys.argv[1])
repo_root = pathlib.Path(__file__).resolve().parents[2]
source = repo_root / "source-input" / "panel-ebbg-ft8719.c"
target = root / "drivers/gpu/drm/panel/panel-ebbg-ft8719.c"
kconfig = root / "drivers/gpu/drm/panel/Kconfig"
makefile = root / "drivers/gpu/drm/panel/Makefile"
defconfig = root / "arch/arm64/configs/beryllium_defconfig"

for path in (source, kconfig, makefile, defconfig):
    if not path.is_file():
        raise SystemExit(f"required EBBG panel input missing: {path}")

driver_text = source.read_text()
required_driver_tokens = (
    'compatible = "ebbg,ft8719"',
    'mipi_dsi_dcs_write_buffer',
    'regulator_bulk_enable',
    '"vddio"',
    '"vddpos"',
    '"vddneg"',
    'MIPI_DSI_MODE_VIDEO_BURST',
)
missing = [token for token in required_driver_tokens if token not in driver_text]
if missing:
    raise SystemExit(f"EBBG driver source is incomplete: {missing}")

if target.exists() and target.read_text() != driver_text:
    raise SystemExit(f"refusing to overwrite a different existing driver: {target}")
shutil.copyfile(source, target)

ktext = kconfig.read_text()
entry = '''config DRM_PANEL_EBBG_FT8719
	tristate "EBBG FT8719 panel driver"
	depends on GPIOLIB && OF
	depends on DRM_MIPI_DSI
	depends on BACKLIGHT_CLASS_DEVICE
	help
	  Say Y here to enable the 1080x2246 EBBG FT8719 MIPI-DSI
	  panel used by the EBBG variant of the Xiaomi POCO F1.
'''
anchor = "config DRM_PANEL_ELIDA_KD35T133\n"
if entry.strip() not in ktext:
    if ktext.count(anchor) != 1:
        raise SystemExit("unexpected panel Kconfig insertion point")
    ktext = ktext.replace(anchor, entry + "\n" + anchor, 1)
    kconfig.write_text(ktext)

mtext = makefile.read_text()
object_line = "obj-$(CONFIG_DRM_PANEL_EBBG_FT8719) += panel-ebbg-ft8719.o"
if object_line not in mtext:
    anchor = "obj-$(CONFIG_DRM_PANEL_ELIDA_KD35T133) += panel-elida-kd35t133.o"
    if mtext.count(anchor) != 1:
        raise SystemExit("unexpected panel Makefile insertion point")
    mtext = mtext.replace(anchor, object_line + "\n" + anchor, 1)
    makefile.write_text(mtext)

dtext = defconfig.read_text()
config_line = "CONFIG_DRM_PANEL_EBBG_FT8719=y"
mipi_config_line = "CONFIG_DRM_MIPI_DSI=y"
for required_config in (mipi_config_line, config_line):
    if required_config not in dtext.splitlines():
        dtext = dtext.rstrip() + "\n" + required_config + "\n"
defconfig.write_text(dtext)

if target.read_text() != source.read_text():
    raise SystemExit("staged EBBG panel driver differs from reviewed source")
if object_line not in makefile.read_text():
    raise SystemExit("EBBG panel object is not wired into Kbuild")
for required_config in (mipi_config_line, config_line):
    if required_config not in defconfig.read_text().splitlines():
        raise SystemExit(f"required panel configuration is absent from Beryllium defconfig: {required_config}")

print("PASS: EBBG FT8719 panel driver staged; Kconfig, Kbuild and defconfig wired.")
print("NOTE: compile validation is required; EBBG panel hardware and display timing remain untested.")
