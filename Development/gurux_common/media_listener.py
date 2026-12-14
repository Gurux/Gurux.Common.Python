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

"""Transport event listener contract."""

from typing import Any

from abc import abstractmethod
from ._compat import CompatibleABC, method_alias


class IGXMediaListener(CompatibleABC):
    """Media contract accepting modern and historical subclasses."""

    _legacy_methods = {
        "onError": "on_error",
        "onReceived": "on_received",
        "onMediaStateChange": "on_media_state_change",
        "onTrace": "on_trace",
        "onPropertyChanged": "on_property_changed",
    }

    @abstractmethod
    def on_error(self, sender: Any, error: BaseException) -> None:
        """Handle a transport failure from the media.

        Args:
            sender: Media instance raising the notification.
            error: Exception describing the failure.

        Returns:
            None; the transport does not consume a handler return value.

        May be invoked on a transport thread. Handlers must synchronize shared state
        and schedule any GUI/event-loop work on its owning thread.
        """

    @abstractmethod
    def on_received(self, sender: Any, event: Any) -> None:
        """Handle received data from the media.

        Args:
            sender: Media instance raising the notification.
            event: Corresponding Gurux event-argument object.

        Returns:
            None; the transport does not consume a handler return value.

        May be invoked on a transport thread. Handlers must synchronize shared state
        and schedule any GUI/event-loop work on its owning thread.
        """

    @abstractmethod
    def on_media_state_change(self, sender: Any, event: Any) -> None:
        """Handle a lifecycle transition from the media.

        Args:
            sender: Media instance raising the notification.
            event: Corresponding Gurux event-argument object.

        Returns:
            None; the transport does not consume a handler return value.

        May be invoked on a transport thread. Handlers must synchronize shared state
        and schedule any GUI/event-loop work on its owning thread.
        """

    @abstractmethod
    def on_trace(self, sender: Any, event: Any) -> None:
        """Handle a transport trace from the media.

        Args:
            sender: Media instance raising the notification.
            event: Corresponding Gurux event-argument object.

        Returns:
            None; the transport does not consume a handler return value.

        May be invoked on a transport thread. Handlers must synchronize shared state
        and schedule any GUI/event-loop work on its owning thread.
        """

    @abstractmethod
    def on_property_changed(self, sender: Any, event: Any) -> None:
        """Handle a setting change from the media.

        Args:
            sender: Media instance raising the notification.
            event: Corresponding Gurux event-argument object.

        Returns:
            None; the transport does not consume a handler return value.

        May be invoked on a transport thread. Handlers must synchronize shared state
        and schedule any GUI/event-loop work on its owning thread.
        """


for _old, _new in IGXMediaListener._legacy_methods.items():
    setattr(IGXMediaListener, _old, method_alias(_old, _new))

__all__ = ["IGXMediaListener"]
