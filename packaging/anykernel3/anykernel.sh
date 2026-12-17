### SynThink 5.10 - POCO F1 (beryllium)
## AnyKernel3 installer. Writes only the A-only boot partition.

properties() { '
kernel.string=SynThink 5.10 for POCO F1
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

# POCO F1 (beryllium) uses A-only boot partition layout.
block=/dev/block/bootdevice/by-name/boot;
is_slot_device=0;
ramdisk_compression=auto;
patch_vbmeta_flag=auto;

. tools/ak3-core.sh;

dump_boot;
write_boot;
