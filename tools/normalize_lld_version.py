#!/usr/bin/env python3
"""Normalize Linux 5.10's LLD parser for LLVM version strings with suffixes."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit(f"usage: {sys.argv[0]} path/to/scripts/lld-version.sh")

path = Path(sys.argv[1])
if not path.is_file():
    raise SystemExit(f"ERROR: LLD version script not found: {path}")

text = path.read_text()
old_version = "VERSION=$(echo $linker_string | cut -d ' ' -f 2)"
new_version = r'''VERSION=$(printf '%s\\n' "$linker_string" | grep -oE '[0-9]+\\.[0-9]+\\.[0-9]+' | head -n 1)
if [ -z "$VERSION" ]; then
\techo 0
\texit 1
fi'''.replace("\\t", "\t")
old_printf = r'printf "%d%02d%02d\\n" $MAJOR $MINOR $PATCHLEVEL'
new_printf = r'printf "%d%02d%02d\\n" "$MAJOR" "$MINOR" "$PATCHLEVEL"'

if new_version in text and new_printf in text:
    print("LLD version parser already normalized")
else:
    if text.count(old_version) != 1:
        raise SystemExit("ERROR: unexpected lld-version.sh VERSION parser context")
    if text.count(old_printf) != 1:
        raise SystemExit("ERROR: unexpected lld-version.sh printf context")
    text = text.replace(old_version, new_version, 1)
    text = text.replace(old_printf, new_printf, 1)
    path.write_text(text)
    print("LLD version parser normalized")

check = path.read_text()
if new_version not in check or new_printf not in check:
    raise SystemExit("ERROR: normalized LLD parser verification failed")
if old_version in check or old_printf in check:
    raise SystemExit("ERROR: legacy LLD parser fragments remain")
