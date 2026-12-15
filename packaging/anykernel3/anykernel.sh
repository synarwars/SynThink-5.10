### SynThink 5.10 - POCO F1 (beryllium)
## Device-specific AnyKernel3 installer configuration.
## This file is an overlay/reference; it is not flashable by itself.

### AnyKernel setup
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

### AnyKernel install
boot_attributes() {
  set_perm_recursive 0 0 755 644 "$RAMDISK"/*
  set_perm_recursive 0 0 750 750 "$RAMDISK"/init* "$RAMDISK"/sbin
}

# POCO F1 is an A-only device. Confirm this block path against the actual
# recovery environment before creating or distributing a flashable ZIP.
BLOCK=/dev/block/bootdevice/by-name/boot;
IS_SLOT_DEVICE=0;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;

# Import the complete upstream installer functions from the pinned template.
. tools/ak3-core.sh;

# Boot install: preserve the existing ramdisk and only replace the boot image
# components handled by AnyKernel3. Do not add vendor/modem/firmware writes.
dump_boot;
write_boot;
## end boot install
