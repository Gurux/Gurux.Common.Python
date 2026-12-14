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

"""Timestamped transport trace event."""

from typing import Any, Optional

import datetime
from ._compat import _UNSET, legacy_keywords, method_alias
from .common import GXCommon
from ._localization import gettext as _


class TraceEventArgs:
    """Trace category and an owned copy of the payload range.

    Attributes:
        timestamp: Local wall-clock time captured at construction.
        type: Trace category, normally a TraceTypes value.
        data: Copied byte range or the original nonbyte payload object.

    """

    timestamp: datetime.datetime
    type: Any
    data: Any

    def __init__(
        self,
        trace_type: Any = _UNSET,
        data: Any = None,
        index: int = 0,
        length: Optional[int] = None,
        **kwargs: Any,
    ) -> None:
        """Capture a trace timestamp, category and selected payload bytes.

        Args:
            trace_type: Trace category, normally TraceTypes; defaults to None.
            data: Payload or descriptive object to trace.
            index: First byte to copy for bytes/bytearray payloads.
            length: Byte count to copy, or None for the remaining bytes.
            **kwargs: Deprecated traceType is accepted instead of trace_type.

        Raises:
            TypeError: Unknown keywords or both category names are supplied.
            ValueError: A byte-payload slice falls outside the source range.

        Byte payloads are sliced into independent storage. Other objects are retained
        by reference. timestamp uses local wall-clock time at construction.
        """
        legacy = legacy_keywords(kwargs, {"traceType": "trace_type"})
        if legacy and trace_type is not _UNSET:
            raise TypeError(_("Specify only trace_type"))
        if trace_type is _UNSET:
            trace_type = None
        self.timestamp = datetime.datetime.now()
        self.type = legacy.get("trace_type", trace_type)
        if isinstance(data, (bytes, bytearray)):
            if (
                index < 0
                or index > len(data)
                or (length is not None and (length < 0 or index + length > len(data)))
            ):
                raise ValueError(_("Invalid trace payload range"))
            self.data = data[index:] if length is None else data[index : index + length]
        else:
            self.data = data

    def data_to_string(self) -> str:
        """Format the trace payload without changing it.

        Returns:
            Uppercase hexadecimal bytes, an empty string for false payloads, or str(data).
        """
        if not self.data:
            return ""
        if isinstance(self.data, (bytes, bytearray)):
            return GXCommon.to_hex(self.data)
        return str(self.data)

    dataToString = method_alias("dataToString", "data_to_string")

    def __str__(self) -> str:
        """Format timestamp, trace category and payload separated by tabs.

        Returns:
            A local HH:MM:SS timestamp followed by the category and data_to_string().
        """
        return (
            self.timestamp.strftime("%H:%M:%S")
            + "\t"
            + str(self.type)
            + "\t"
            + self.data_to_string()
        )


__all__ = ["TraceEventArgs"]
