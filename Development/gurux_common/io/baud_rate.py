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

"""Common serial communication speeds in baud."""

from enum import IntEnum


class BaudRate(IntEnum):
    """Defines a list of commonly supported serial communication rates (baud rates)."""

    BAUD_RATE_38400 = 38400
    """38,400 baud."""
    BAUD_RATE_19200 = 19200
    """19,200 baud."""
    BAUD_RATE_9600 = 9600
    """9,600 baud."""
    BAUD_RATE_4800 = 4800
    """4,800 baud."""
    BAUD_RATE_2400 = 2400
    """2,400 baud."""
    BAUD_RATE_1800 = 1800
    """1,800 baud."""
    BAUD_RATE_600 = 600
    """600 baud."""
    BAUD_RATE_300 = 300
    """300 baud."""


__all__ = ["BaudRate"]
