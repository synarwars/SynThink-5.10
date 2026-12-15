### SynThink 5.10 - POCO F1 (beryllium)
## AnyKernel3 installer template; not release-ready until partition validation.

properties() { '
kernel.string=SynThink 5.10 for POCO F1
do.devicecheck=1
do.modules=0
do.systemless=1
do.cleanup=1
do.cleanuponabort=0
device.name1=beryllium
device.name2=
device.name3=
device.name4=
device.name5=
supported.versions=
supported.patchlevels=
supported.vendorpatchlevels=
'; }

boot_attributes() {
  set_perm_recursive 0 0 755 644 "$RAMDISK"/*
  set_perm_recursive 0 0 750 750 "$RAMDISK"/init* "$RAMDISK"/sbin
}

# POCO F1 is an A-only target. Verify this path on the actual recovery before
# enabling a public flashable release.
BLOCK=/dev/block/bootdevice/by-name/boot;
IS_SLOT_DEVICE=0;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;

. tools/ak3-core.sh;

# boot install
dump_boot;
write_boot;
## end boot install
