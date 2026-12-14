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

"""Trace event categories used by Gurux transports."""

from enum import Flag


class TraceTypes(Flag):
    # pylint: disable=too-few-public-methods
    """Trace Type enumerates where trace is sent."""
    SENT = 0x1
    """Data is sent."""
    RECEIVED = 0x2
    """Data is received."""
    ERROR = 0x4
    """Error has occurred."""
    WARNING = 0x8
    """Warning."""
    INFO = 0x10
    """Info. Example Media states are notified as info."""


__all__ = ["TraceTypes"]
