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
is_slot_device=0;
ramdisk_compression=auto;
patch_vbmeta_flag=auto;

. tools/ak3-core.sh;

dump_boot;
write_boot;
