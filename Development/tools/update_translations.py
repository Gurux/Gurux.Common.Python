# --------------------------------------------------------------------------
# Gurux Ltd
#
# Copyright (c) Gurux Ltd.
#
# This file is part of Gurux Device Framework.
#
# Commit: $Format:%H$
# Date:   $Format:%cI$
#
# This software is available under either of the following licenses:
#
# 1. GNU General Public License, version 2 only (GPL-2.0-only).
#    See the LICENSE file included with this distribution.
#
# 2. A commercial license granted by Gurux Ltd under a separate written
#    agreement. Use under this option requires a valid commercial license
#    and is governed by the terms of that agreement.
#
# If you have not obtained a commercial license from Gurux Ltd,
# use of this software is governed by GPL-2.0-only.
#
# Commercial licensing: https://www.gurux.fi/
#
# SPDX-License-Identifier: GPL-2.0-only OR LicenseRef-Gurux-Commercial
# --------------------------------------------------------------------------

"""Extract gettext message IDs and compile singular PO catalogs without dependencies.

Run from any directory with Python 3.8 or later. Use --check in CI to detect a
stale POT or MO file. Plural/context directives are rejected rather than ignored;
this package currently uses only singular messages without gettext contexts.
"""

import argparse
import ast
from pathlib import Path
import struct
from string import Formatter
from typing import Dict

ROOT = Path(__file__).resolve().parents[1]
"""Packaging root containing the Common source directory."""
LOCALE = ROOT / "gurux_common" / "locale"
"""Destination of the message template and language catalogs."""


def extract(package: Path = ROOT / "gurux_common") -> str:
    """Extract literal gettext calls into a deterministic UTF-8 POT document.

    Args:
        package: Source package containing translatable messages.

    Returns:
        Sorted singular message IDs, with source references and UTF-8 metadata.
    """
    messages: Dict[str, list] = {}
    paths = list(package.rglob("*.py"))
    example = package.parent / "example.py"
    if example.exists():
        paths.append(example)
    for path in sorted(paths):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "_"
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                messages.setdefault(node.args[0].value, []).append(
                    f"{path.relative_to(package.parent).as_posix()}:{node.lineno}"
                )
    lines = [
        f"# {package.name} translation template.",
        "# SPDX-License-Identifier: GPL-2.0-only OR LicenseRef-Gurux-Commercial",
        'msgid ""',
        'msgstr ""',
        '"Content-Type: text/plain; charset=UTF-8\\n"',
        "",
    ]
    for message, references in sorted(messages.items()):
        lines.extend(
            ["#: " + " ".join(references), "msgid " + quote(message), 'msgstr ""', ""]
        )
    return "\n".join(lines)


def quote(value: str) -> str:
    """Escape a string as a gettext-compatible double-quoted literal.

    Args:
        value: Unicode text to encode.

    Returns:
        A quoted literal preserving non-ASCII characters.
    """
    return (
        '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    )


def read_po(path: Path) -> Dict[str, str]:
    """Read singular PO messages, including multiline quoted continuations.

    Args:
        path: UTF-8 catalog to parse.

    Returns:
        Message IDs mapped to reviewed translations, including metadata. Fuzzy
        entries are excluded so gettext falls back to the source message.

    Raises:
        ValueError: A plural/context directive or unsupported line is present.
    """
    messages = {}
    entry = {}
    field = None
    pending_fuzzy = False
    entry_fuzzy = False
    for line in path.read_text(encoding="utf-8").splitlines() + [""]:
        line = line.strip()
        if not line:
            if "msgid" in entry and "msgstr" in entry and not entry_fuzzy:
                messages[entry["msgid"]] = entry["msgstr"]
            entry, field = {}, None
        elif line.startswith("#,"):
            pending_fuzzy = "fuzzy" in line[2:].replace(" ", "").split(",")
        elif line.startswith("#"):
            continue
        elif line.startswith(("msgid ", "msgstr ")):
            field, literal = line.split(" ", 1)
            if field == "msgid":
                if "msgid" in entry and "msgstr" in entry and not entry_fuzzy:
                    messages[entry["msgid"]] = entry["msgstr"]
                entry = {}
                entry_fuzzy, pending_fuzzy = pending_fuzzy, False
            entry[field] = ast.literal_eval(literal)
        elif line.startswith('"') and field:
            entry[field] += ast.literal_eval(line)
        else:
            raise ValueError(f"Unsupported PO syntax in {path}: {line}")
    return messages


def compile_mo(messages: Dict[str, str]) -> bytes:
    """Encode singular translations as a GNU little-endian MO catalog.

    Args:
        messages: Source strings mapped to translations; empty values fall back.

    Returns:
        Binary MO data suitable for gettext.GNUTranslations.

    Raises:
        ValueError: A translation changes a named formatting placeholder.
    """
    formatter = Formatter()
    for source, translated in messages.items():
        if source and translated:
            expected = {field for _, field, _, _ in formatter.parse(source) if field}
            actual = {field for _, field, _, _ in formatter.parse(translated) if field}
            if expected != actual:
                raise ValueError(f"Translation placeholders differ: {source}")
    entries = sorted(
        (key.encode("utf-8"), value.encode("utf-8"))
        for key, value in messages.items()
        if value or not key
    )
    size = len(entries)
    offset = 28 + size * 16
    sources, targets = bytearray(), bytearray()
    source_table, target_table = [], []
    for key, _value in entries:
        source_table.append((len(key), offset + len(sources)))
        sources.extend(key + b"\0")
    offset += len(sources)
    for _key, value in entries:
        target_table.append((len(value), offset + len(targets)))
        targets.extend(value + b"\0")
    header = struct.pack("<7I", 0x950412DE, 0, size, 28, 28 + size * 8, 0, 0)
    tables = b"".join(
        struct.pack("<2I", *entry) for entry in source_table + target_table
    )
    return header + tables + sources + targets


def main() -> None:
    """Update catalogs or fail if --check finds stale extraction/compiled data.

    Raises:
        SystemExit: A required generated catalog differs in check mode.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Reject stale catalogs.")
    parser.add_argument(
        "--package",
        type=Path,
        default=ROOT / "gurux_common",
        help="Path to the Gurux package.",
    )
    arguments = parser.parse_args()
    package = arguments.package.resolve()
    if not (package / "__init__.py").is_file():
        parser.error("Expected a Python package directory.")
    locale = package / "locale"
    template = locale / (package.name + ".pot")
    source = extract(package)
    if arguments.check:
        if not template.exists() or template.read_text(encoding="utf-8") != source:
            raise SystemExit("Translation template is stale.")
    else:
        locale.mkdir(parents=True, exist_ok=True)
        with template.open("w", encoding="utf-8", newline="\r\n") as stream:
            stream.write(source)
    for path in locale.glob("*/LC_MESSAGES/*.po"):
        binary = compile_mo(read_po(path))
        output = path.with_suffix(".mo")
        if arguments.check:
            if not output.exists() or output.read_bytes() != binary:
                raise SystemExit(f"Compiled catalog is stale: {output}")
        else:
            output.write_bytes(binary)


if __name__ == "__main__":
    main()
