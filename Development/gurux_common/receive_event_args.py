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

"""Received payload and sender information."""

from typing import Any

from ._compat import _UNSET, legacy_keywords, property_alias
from .common import GXCommon
from ._localization import gettext as _


class ReceiveEventArgs:
    """Data received from a media connection.

    Attributes:
        data: Received payload retained by reference.
        sender_information: Optional transport-specific peer identifier.

    """

    data: Any
    sender_information: Any

    def __init__(
        self, data: Any = None, sender_information: Any = _UNSET, **kwargs: Any
    ) -> None:
        """Store a received payload and optional sender identity.

        Args:
            data: Received payload; retained by reference without conversion.
            sender_information: Optional transport-specific sender string; defaults
                to None when omitted.
            **kwargs: Deprecated senderInfo is accepted instead of sender_information.

        Raises:
            TypeError: Unknown keywords or both sender argument names are supplied.

        No payload copy is made; callers retain responsibility for mutable ownership.
        """
        legacy = legacy_keywords(kwargs, {"senderInfo": "sender_information"})
        if legacy and sender_information is not _UNSET:
            raise TypeError(_("Specify only sender_information"))
        if sender_information is _UNSET:
            sender_information = None
        self.data = data
        self.sender_information = legacy.get("sender_information", sender_information)

    senderInformation = property_alias("senderInformation", "sender_information")

    def __str__(self) -> str:
        """Format sender and payload for display.

        Returns:
            Sender followed by a colon and hexadecimal bytes or the string payload.
            A missing sender is formatted as an empty string.
        """
        data = (
            GXCommon.to_hex(self.data)
            if isinstance(self.data, (bytes, bytearray))
            else str(self.data)
        )
        return f'{self.sender_information or ""}:{data}'


__all__ = ["ReceiveEventArgs"]
