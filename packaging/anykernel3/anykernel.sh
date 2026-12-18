### SynThink 5.10 - POCO F1 (beryllium)
## AnyKernel3 installer. Resolves and writes only the verified A-only boot partition.

properties() { '
kernel.string=SynThinkV1 for POCO F1
do.devicecheck=1
do.modules=0
do.systemless=1
do.cleanup=1
do.cleanuponabort=0
device.name1=beryllium
device.name2=Pocophone F1
device.name3=
device.name4=
device.name5=
supported.versions=
supported.patchlevels=
supported.vendorpatchlevels=
'; }

# ArrowOS 13 / Beryllium is A-only. Recovery fstab does not list boot,
# so resolve the live by-name node exposed by this recovery instead of assuming
# one fixed device path. Never fall back to system/system_ext/vendor.
block="";
for candidate in \
  /dev/block/bootdevice/by-name/boot \
  /dev/block/platform/*/by-name/boot \
  /dev/block/by-name/boot; do
  if [ -e "$candidate" ]; then
    block="$candidate"
    break
  fi
done
if [ -z "$block" ]; then
  echo "ERROR: cannot resolve the POCO F1 A-only boot partition in this recovery."
  echo "Checked bootdevice/by-name, platform/*/by-name and block/by-name."
  exit 1
fi

# Select exactly one Beryllium DTB using the board identity exposed by recovery.
# Do not concatenate multiple FDT blobs: the kernel must receive one matching FDT.
read_be32_hex() {
  od -An -N4 -j "$2" -tx1 "$1" 2>/dev/null | tr -d ' \n'
}
dt_root="/proc/device-tree"
[ -r "$dt_root/qcom,board-id" ] || dt_root="/sys/firmware/devicetree/base"
board_hex="$(read_be32_hex "$dt_root/qcom,board-id" 0)"
msm_rev_hex="$(read_be32_hex "$dt_root/qcom,msm-id" 4)"
if [ "${#board_hex}" -ne 8 ] || [ "${#msm_rev_hex}" -ne 8 ]; then
  echo "ERROR: recovery does not expose valid Beryllium qcom,board-id/qcom,msm-id."
  exit 1
fi
board_id=$((0x$board_hex))
msm_rev=$((0x$msm_rev_hex))
case "$board_id:$msm_rev" in
  60:131072) selected_dtb="sdm845-xiaomi-beryllium-p0-v2.dtb" ;;
  60:131073) selected_dtb="sdm845-xiaomi-beryllium-p0-v2.1.dtb" ;;
  61:131073) selected_dtb="sdm845-xiaomi-beryllium-p1-v2.1.dtb" ;;
  62:131073) selected_dtb="sdm845-xiaomi-beryllium-p2-v2.1.dtb" ;;
  69:131073) selected_dtb="sdm845-xiaomi-beryllium.dtb" ;;
  *)
    echo "ERROR: unsupported Beryllium board identity: board=$board_id msm_rev=$msm_rev"
    echo "Refusing to flash a guessed DTB."
    exit 1
    ;;
esac
if [ ! -s "Image.gz" ] || [ ! -s "$selected_dtb" ]; then
  echo "ERROR: kernel image or selected DTB is missing: $selected_dtb"
  exit 1
fi
cat Image.gz "$selected_dtb" > Image.gz-dtb || exit 1
[ -s Image.gz-dtb ] || exit 1
echo "Selected Beryllium DTB: $selected_dtb (board=$board_id msm_rev=$msm_rev)"

# AnyKernel3 core uses uppercase global variables. Lowercase names are ignored.
BLOCK="$block";
IS_SLOT_DEVICE=0;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;

. tools/ak3-core.sh;

dump_boot;
write_boot;
