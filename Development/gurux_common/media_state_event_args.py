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

"""Media lifecycle notification data."""

from typing import Any

from .enums.media_state import MediaState


class MediaStateEventArgs:
    """An argument class for media state changed event.

    Attributes:
        state: Connection lifecycle state supplied by the media.
        accept: Whether an incoming connection is accepted; initially True.

    """

    state: MediaState
    accept: bool
    # pylint: disable=too-few-public-methods

    def __init__(self, state: Any = MediaState.CLOSED) -> None:
        """Store a media lifecycle notification.

        Args:
            state: MediaState value, defaulting to CLOSED.

        accept starts True; event handlers may set it False to reject a connection.
        """
        ###Media state.
        self.state = state
        ###Is connection accepted.
        self.accept = True

    def __str__(self) -> str:
        """Return the media state's standard enum representation.

        Returns:
            The string produced by str(state).
        """
        return str(self.state)


__all__ = ["MediaStateEventArgs"]
