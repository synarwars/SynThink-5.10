# Boot-image artifact note — Build #315

The CI artifact contains an uncompressed ARM64 Image (60,293,632 bytes) and one 87,880-byte MP v2.1 DTB. It contains no boot.img, ramdisk, AVB footer, or recovery ZIP. Do not flash or repack this diagnostic artifact directly.

The artifact was downloaded from GitHub Actions run #315 and independently hash-checked. It must be combined only with a verified, compatible boot image/ramdisk and board-matched DTB after the five-board semantic port and AVB/bootloader checks are complete.
