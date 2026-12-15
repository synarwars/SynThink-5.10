# Per-ROM compatibility records

This directory tracks the exact Android ROM builds targeted by SynThink Linux
5.10 on POCO F1 (beryllium). Compatibility is assessed per ROM build; never
assume that all ROMs using Linux 4.9 share the same boot chain or vendor ABI.

## Workflow

1. Copy `templates/ROM_PROFILE.md` into a new profile named for the ROM and
   build identifier.
2. Record the original boot image, ramdisk, active fstab, first-stage init,
   system partition layout, DTB/DTBO and vendor module evidence.
3. Confirm system is ext4 and all first-stage mount dependencies are built in
   or otherwise available before system mount.
4. Compare boot image header, offsets, cmdline/bootconfig, ramdisk and DTB
   handling with the SynThink packaging method.
5. Identify 4.9 vendor modules and their symbol/ABI dependencies. Do not assume
   binary modules can be reused with 5.10.
6. Define a recovery/rollback method before attempting a flash.
7. Record boot logs and proof of system mounted as ext4 after physical testing.

## Status meanings

- `UNKNOWN`: ROM/build not yet identified or evidence missing.
- `AUDIT IN PROGRESS`: images and configuration are being inspected.
- `READY FOR DEVICE TEST`: static compatibility review is complete; this is
  not a boot success.
- `BOOT PASS`: physical POCO F1 boot, system ext4 mount and basic hardware
  checks passed for this exact ROM build.
- `FAIL`: include exact stage, logs and recovery result.

No ROM profile is marked compatible until it has device evidence.
