#!/usr/bin/env bash
set -Eeuo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 KERNEL_SOURCE PINNED_510246_DONOR" >&2
  exit 2
fi

KERNEL_DIR="$(cd "$1" && pwd)"
DONOR_DIR="$(cd "$2" && pwd)"
required=(
  drivers/soc/qcom/msm_subsystem_restart.c
  drivers/soc/qcom/subsystem_notif.c
  drivers/soc/qcom/ramdump.c
  drivers/soc/qcom/sysmon-qmi.c
  drivers/soc/qcom/peripheral-loader.c
  drivers/soc/qcom/peripheral-loader.h
  drivers/soc/qcom/subsys-pil-tz.c
  drivers/soc/qcom/secure_buffer.c
  drivers/soc/qcom/trace_secure_buffer.h
  drivers/soc/qcom/minidump_private.h
  drivers/soc/qcom/elf.h
  include/soc/qcom/subsystem_restart.h
  include/soc/qcom/subsystem_notif.h
  include/soc/qcom/ramdump.h
  include/soc/qcom/sysmon.h
  include/soc/qcom/secure_buffer.h
  include/trace/events/trace_msm_ssr_event.h
  include/trace/events/trace_msm_pil_event.h
  include/linux/mailbox/qmp.h
)

for rel in "${required[@]}"; do
  test -s "$DONOR_DIR/$rel" || {
    echo "ERROR: pinned SSR/PIL donor file missing: $rel" >&2
    exit 1
  }
  mkdir -p "$KERNEL_DIR/$(dirname "$rel")"
  install -m 0644 "$DONOR_DIR/$rel" "$KERNEL_DIR/$rel"
done

# The 5.10.246 generic PIL source includes Lahaina interconnect IDs, but this
# driver obtains its ICC path from DT and does not use any Lahaina ID macros.
# Remove that unused SoC-specific include for the SDM845 Beryllium target.
python3 - "$KERNEL_DIR/drivers/soc/qcom/subsys-pil-tz.c" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
s = p.read_text()
old = "#include <dt-bindings/interconnect/qcom,lahaina.h>\n"
if old in s:
    if s.count(old) != 1:
        raise SystemExit("unexpected Lahaina include count in generic PIL source")
    s = s.replace(old, "")
if "MASTER_APPSS_PROC" in s or "SLAVE_EBI1" in s:
    raise SystemExit("generic PIL source unexpectedly uses Lahaina-specific interconnect IDs")
p.write_text(s)
PY

python3 - "$KERNEL_DIR/drivers/soc/qcom/Kconfig" "$KERNEL_DIR/drivers/soc/qcom/Makefile" <<'PY'
from pathlib import Path
import sys

kconfig = Path(sys.argv[1])
makefile = Path(sys.argv[2])
k = kconfig.read_text()
m = makefile.read_text()
entries = """
# SynThink: coherent Qualcomm SSR/PIL prerequisites for the Adreno ZAP loader.
config MSM_PIL
	tristate "Qualcomm Peripheral Image Loader"
	select FW_LOADER

config MSM_SUBSYSTEM_RESTART
	tristate "Qualcomm Subsystem Restart"
	select MSM_PIL
	select QCOM_QMI_HELPERS

config MSM_PIL_SSR_GENERIC
	tristate "Qualcomm generic TrustZone PIL subsystem driver"
	depends on MSM_SUBSYSTEM_RESTART

config QCOM_SECURE_BUFFER
	tristate "Qualcomm secure buffer helpers"
	depends on QCOM_SCM
"""
if "config MSM_SUBSYSTEM_RESTART" not in k:
    pos = k.rfind("endmenu")
    if pos < 0:
        raise SystemExit("QCOM Kconfig has no endmenu")
    k = k[:pos] + entries + "\n" + k[pos:]
make_entries = (
    "obj-$(CONFIG_MSM_PIL) += peripheral-loader.o",
    "obj-$(CONFIG_MSM_SUBSYSTEM_RESTART) += subsystem_restart.o",
    "subsystem_restart-y := msm_subsystem_restart.o subsystem_notif.o ramdump.o sysmon-qmi.o",
    "obj-$(CONFIG_MSM_PIL_SSR_GENERIC) += subsys-pil-tz.o",
    "obj-$(CONFIG_QCOM_SECURE_BUFFER) += secure_buffer.o",
)
for entry in make_entries:
    if entry not in m:
        m = m.rstrip() + "\n" + entry + "\n"
kconfig.write_text(k)
makefile.write_text(m)
PY

for rel in "${required[@]}"; do test -s "$KERNEL_DIR/$rel"; done
grep -Fq 'config MSM_SUBSYSTEM_RESTART' "$KERNEL_DIR/drivers/soc/qcom/Kconfig"
grep -Fq 'obj-$(CONFIG_MSM_SUBSYSTEM_RESTART) += subsystem_restart.o' "$KERNEL_DIR/drivers/soc/qcom/Makefile"
grep -Fq 'subsystem_get' "$KERNEL_DIR/include/soc/qcom/subsystem_restart.h"
echo "PASS: pinned Linux 5.10.246 SSR/PIL source, public headers, trace events and secure-buffer support staged."
echo "NOTE: source staging is not compile/runtime certification; config remains opt-in until build checks pass."
