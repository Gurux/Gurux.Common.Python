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

"""Receive criteria shared by blocking and asynchronous media."""

from typing import Any

from ._compat import property_alias
from ._localization import gettext as _


class ReceiveParameters:
    """Packet criteria and accumulated reply.

    wait_time is milliseconds: -1 waits indefinitely and 0 polls. With an EOP,
    count is the minimum total packet length. Integer lists are one byte pattern;
    sequences of bytes/strings are alternative patterns. all_data returns all
    bytes on success or partial bytes on timeout. peek preserves returned bytes.
    A partial timeout returns False. Cancellation preserves unread bytes.

        Attributes:
            wait_time: Maximum wait in milliseconds; -1 means infinite and 0 polls.
            all_data: Return all available bytes, including partial data on timeout.
            reply: Accumulated bytearray, bytes or UTF-8 string, initially None.
            peek: Preserve bytes returned by the receive operation.
            eop: Single byte pattern or sequence of alternative patterns, or None.

    """

    wait_time: int
    all_data: bool
    reply: Any
    peek: bool
    eop: Any

    def __init__(self) -> None:
        """Initialize empty receive conditions and reply storage.

        wait_time defaults to -1 (infinite wait); count is zero, eop/reply are None,
        and all_data/peek are False. Set count, eop or all_data before receiving.
        """
        self.wait_time = -1
        self.all_data = False
        self.reply = None
        self.peek = False
        self.eop = None
        self._count = 0

    @property
    def count(self) -> int:
        """Return the minimum packet length in bytes, including an EOP when set.

        Returns:
            A nonnegative byte count. Receiving may reset it to zero.
        """
        return self._count

    @count.setter
    def count(self, value: int) -> None:
        """Set the minimum packet length.

        Args:
            value: Nonnegative number of bytes.

        Raises:
            ValueError: value is negative.
        """
        if value < 0:
            raise ValueError(_("count must be nonnegative"))
        self._count = value

    waitTime = property_alias("waitTime", "wait_time")
    allData = property_alias("allData", "all_data")


__all__ = ["ReceiveParameters"]
