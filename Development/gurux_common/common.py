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

"""General byte conversion helpers for communication."""

from typing import Any, Tuple, Optional, List, Sequence
from .cmd_parameter import GXCmdParameter

import sys
from ._compat import obsolete
from ._localization import gettext as _


class GXCommon:
    """Static communication helpers."""

    def __new__(cls) -> Any:
        """Reject instantiation of this static helper class.

        Raises:
            TypeError: Always; call class methods directly instead.
        """
        raise TypeError(_("{name} is a static helper class").format(name=cls.__name__))

    @classmethod
    def get_version(cls) -> Tuple[int, int, int, str, int]:
        """Return the interpreter version used by this process.

        Returns:
            sys.version_info, including release level and serial number.
        """
        return sys.version_info

    @classmethod
    def to_hex(
        cls,
        value: Any,
        add_space: Optional[bool] = None,
        index: int = 0,
        count: Optional[int] = None,
    ) -> str:
        """Format transport bytes as uppercase hexadecimal pairs.

        Args:
            value: Iterable of integer bytes, or a false value for an empty result.
            add_space: True separates pairs, False joins them. Omit for legacy logs.
            index: First byte in the source.
            count: Number of bytes or None for the remainder.

        Returns:
            Uppercase pairs. Only the original single-argument form adds a trailing space.

        Raises:
            ValueError: The requested byte range falls outside the source.
        """
        if value is None:
            return ""
        if add_space is None and index == 0 and count is None:
            return "".join(f"{item:02X} " for item in value) if value else ""
        data = bytes(value)
        end = len(data) if count is None else index + count
        if not 0 <= index <= end <= len(data):
            raise ValueError(_("Invalid byte range."))
        return (" " if add_space is not False else "").join(
            f"{item:02X}" for item in data[index:end]
        )

    @staticmethod
    def get_parameters(args: Sequence[str], optstring: str) -> List[GXCmdParameter]:
        """Parse -x and /x flags in order. A colon requires a separate value.

        Stop at the first missing value. Invalid options raise ValueError.
        Negative numbers and paths longer than two characters are values.
        """
        result = []
        tokens = iter(args)
        for token in tokens:
            if (
                not token
                or len(token) != 2
                or token[0] not in "-/"
                or token[1] == ":"
                or token[1] not in optstring
            ):
                raise ValueError(_("Invalid option: {option}").format(option=token))
            option = GXCmdParameter(token[1])
            result.append(option)
            if option.tag + ":" in optstring:
                value = next(tokens, None)
                if value is None or (
                    len(value) == 2 and value[0] in "-/" and value[1].isalpha()
                ):
                    option.missing = True
                    break
                option.value = value
        return result

    @classmethod
    def hex_to_bytes(cls, value: Any) -> bytearray:
        """Decode a hexadecimal string using Python bytearray parsing.

        Args:
            value: Hexadecimal byte pairs, with spaces, hyphens or ASCII whitespace, or None.

        Returns:
            A new bytearray containing the decoded bytes.

        Raises:
            ValueError: The string contains invalid digits or an incomplete byte pair.
            TypeError: value is not a string.
        """
        if value is None:
            return bytearray()
        if isinstance(value, str):
            value = value.replace("-", "").replace(" ", "")
        return bytearray.fromhex(value)

    @classmethod
    def getVersion(cls) -> Tuple[int, int, int, str, int]:
        """Deprecated: use get_version()."""
        obsolete("getVersion", "get_version")
        return cls.get_version()

    @classmethod
    def toHex(cls, value: Any) -> str:
        """Deprecated: use to_hex()."""
        obsolete("toHex", "to_hex")
        return cls.to_hex(value)

    @classmethod
    def hexToBytes(cls, value: Any) -> bytearray:
        """Deprecated: use hex_to_bytes()."""
        obsolete("hexToBytes", "hex_to_bytes")
        return cls.hex_to_bytes(value)


__all__ = ["GXCommon"]
