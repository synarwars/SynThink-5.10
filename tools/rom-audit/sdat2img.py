#!/usr/bin/env python3
"""Reconstruct an Android block OTA .new.dat + transfer.list partition image."""
from __future__ import annotations

import pathlib
import sys

BLOCK_SIZE = 4096


def parse_rangeset(value: str):
    numbers = [int(x) for x in value.split(",")]
    count = numbers[0]
    if count % 2 or len(numbers) != count + 1:
        raise ValueError(f"invalid transfer-list range set: {value}")
    return list(zip(numbers[1::2], numbers[2::2]))


def zero_range(output, start: int, end: int):
    output.seek(start * BLOCK_SIZE)
    remaining = (end - start) * BLOCK_SIZE
    zero = bytes(1024 * 1024)
    while remaining:
        chunk = min(remaining, len(zero))
        output.write(zero[:chunk])
        remaining -= chunk


def main():
    if len(sys.argv) != 4:
        raise SystemExit("usage: sdat2img.py transfer.list new.dat output.img")
    transfer_path, data_path, image_path = map(pathlib.Path, sys.argv[1:])
    lines = transfer_path.read_text(encoding="ascii").splitlines()
    if len(lines) < 2:
        raise SystemExit("ERROR: transfer list is incomplete")
    version = int(lines[0])
    total_blocks = int(lines[1])
    command_start = 4 if version >= 2 else 2
    if len(lines) < command_start:
        raise SystemExit("ERROR: transfer list header is truncated")

    # Some vendor transfer lists contain new ranges extending slightly beyond
    # the header's total_blocks value. Preserve every declared new block and
    # report the discrepancy instead of silently truncating valid input.
    image_blocks = total_blocks
    for line in lines[command_start:]:
        if not line:
            continue
        fields = line.split()
        if fields[0] == "new":
            for _start, end in parse_rangeset(fields[1]):
                image_blocks = max(image_blocks, end)

    new_bytes = 0
    commands = 0
    erase_ranges_skipped = 0
    with data_path.open("rb") as source, image_path.open("w+b") as output:
        output.truncate(image_blocks * BLOCK_SIZE)
        for line in lines[command_start:]:
            if not line:
                continue
            fields = line.split()
            op = fields[0]
            if op == "new":
                ranges = parse_rangeset(fields[1])
                for start, end in ranges:
                    if start < 0 or end < start or end > image_blocks:
                        raise SystemExit(f"ERROR: invalid new range {start}:{end}")
                    size = (end - start) * BLOCK_SIZE
                    data = source.read(size)
                    if len(data) != size:
                        raise SystemExit("ERROR: new.dat ended before transfer list was satisfied")
                    output.seek(start * BLOCK_SIZE)
                    output.write(data)
                    new_bytes += size
            elif op in ("zero", "erase"):
                ranges = parse_rangeset(fields[1])
                for start, end in ranges:
                    if start < 0 or end < start:
                        raise SystemExit(f"ERROR: invalid {op} range {start}:{end}")
                    if op == "zero":
                        if end > image_blocks:
                            raise SystemExit(f"ERROR: invalid zero range {start}:{end}")
                        zero_range(output, start, end)
                    else:
                        # erase may refer to blocks in the old partition tail,
                        # beyond the new image size declared by total_blocks.
                        # Those blocks do not exist in the reconstructed image.
                        clipped_end = min(end, image_blocks)
                        if start < image_blocks and clipped_end > start:
                            zero_range(output, start, clipped_end)
                        if end > total_blocks:
                            erase_ranges_skipped += 1
            elif op in ("stash", "free"):
                # Stash/free only manage source blocks for incremental commands.
                continue
            elif op in ("move", "bsdiff", "imgdiff"):
                raise SystemExit(
                    f"ERROR: transfer command '{op}' requires the old partition image; "
                    "this OTA cannot be reconstructed from .new.dat alone"
                )
            else:
                raise SystemExit(f"ERROR: unsupported transfer-list operation: {op}")
            commands += 1

        trailing = source.read(1)
        if trailing:
            raise SystemExit("ERROR: unused bytes remain in new.dat after applying transfer list")

    print(f"image={image_path}")
    print(f"transfer_version={version}")
    print(f"header_total_blocks={total_blocks}")
    print(f"reconstructed_blocks={image_blocks}")
    print(f"header_block_count_delta={image_blocks - total_blocks}")
    print(f"image_bytes={image_blocks * BLOCK_SIZE}")
    print(f"new_data_bytes={new_bytes}")
    print(f"commands_applied={commands}")
    print(f"erase_ranges_clipped_or_outside_image={erase_ranges_skipped}")


if __name__ == "__main__":
    main()
