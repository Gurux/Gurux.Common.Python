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

"""Trace verbosity flags used by Gurux transports."""

from enum import IntFlag


class TraceLevel(IntFlag):
    """Independent trace verbosity flags; numeric values retain the legacy API."""

    # pylint: disable=too-few-public-methods

    OFF = 0x0
    """Output no tracing and debugging messages."""

    ERROR = 0x1
    """Output error-handling messages."""

    WARNING = 0x2
    """Output warnings and error-handling messages."""

    INFO = 0x4
    """Output informational messages, warnings, and error-handling messages."""

    VERBOSE = 0x8
    """Output all debugging and tracing messages."""


__all__ = ["TraceLevel"]
