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

"""Synchronous transport contract."""

from typing import Any

from abc import abstractmethod
from .receive_parameters import ReceiveParameters
from ._compat import CompatibleABC, method_alias


class IGXMedia(CompatibleABC):
    """Media contract accepting modern and historical subclasses."""

    _legacy_methods = {
        "addListener": "add_listener",
        "removeListener": "remove_listener",
        "getName": "get_name",
        "isOpen": "is_open",
        "getMediaType": "get_media_type",
        "getSettings": "get_settings",
        "setSettings": "set_settings",
        "getSynchronous": "get_synchronous",
        "getIsSynchronous": "get_is_synchronous",
        "resetSynchronousBuffer": "reset_synchronous_buffer",
        "getBytesSent": "get_bytes_sent",
        "getBytesReceived": "get_bytes_received",
        "resetByteCounters": "reset_byte_counters",
    }

    @abstractmethod
    def add_listener(self, listener: Any) -> None:
        """Add listener for this transport.

        Args:
            listener: Event subscriber to register.

        Returns:
            None. Future events are delivered to the subscriber.
        """

    @abstractmethod
    def remove_listener(self, listener: Any) -> None:
        """Remove listener for this transport.

        Args:
            listener: Previously registered subscriber to remove.

        Returns:
            None. The subscriber stops receiving subsequent events.
        """

    @abstractmethod
    def copy(self, target: Any) -> None:
        """Copy for this transport.

        Args:
            target: Compatible media instance receiving the settings.

        Returns:
            None. The destination configuration is updated.
        """

    @abstractmethod
    def get_name(self) -> str:
        """Get name for this transport.

        Returns:
            A connection identifier chosen by the transport.
        """

    @abstractmethod
    def open(self) -> None:
        """Open the configured connection and make it ready for I/O.

        Returns:
            None once the connection is ready.

        Raises:
            Exception: Invalid settings or a connection failure.

        Release partially acquired resources if opening fails.

        This is a blocking synchronous contract. Transport events may originate
        on background threads; implementations document their synchronization rules.
        """

    @abstractmethod
    def is_open(self) -> bool:
        """Is open for this transport.

        Returns:
            True if a connection is ready for I/O; otherwise False.
        """

    @abstractmethod
    def close(self) -> None:
        """Close the connection, release resources and wake pending receives.

        Returns:
            None after transport background work and resource cleanup complete.

        Repeated calls must safely leave the connection closed.

        This is a blocking synchronous contract. Transport events may originate
        on background threads; implementations document their synchronization rules.
        """

    @abstractmethod
    def send(self, data: Any, receiver: Any = None) -> None:
        """Send a payload without waiting for the peer's reply.

        Args:
            data: Transport-supported payload.
            receiver: Optional destination; None uses the default peer.

        Returns:
            None after the transport's send operation completes.

        Raises:
            Exception: Invalid payload, unavailable connection or transport failure.

        This is a blocking synchronous contract. Transport events may originate
        on background threads; implementations document their synchronization rules.
        """

    @abstractmethod
    def get_media_type(self) -> str:
        """Get media type for this transport.

        Returns:
            The transport type identifier.
        """

    @abstractmethod
    def get_settings(self) -> str:
        """Get settings for this transport.

        Returns:
            The serialized media configuration.
        """

    @abstractmethod
    def set_settings(self, value: Any) -> None:
        """Set settings for this transport.

        Args:
            value: Serialized configuration accepted by the transport.

        Returns:
            None. Settings are applied according to transport lifecycle restrictions.
        """

    @abstractmethod
    def get_synchronous(self) -> Any:
        """Get synchronous for this transport.

        Returns:
            A synchronous context manager enabling buffered request/reply mode.
        """

    @abstractmethod
    def get_is_synchronous(self) -> bool:
        """Get is synchronous for this transport.

        Returns:
            True while buffered receive mode is enabled.
        """

    @abstractmethod
    def receive(self, args: ReceiveParameters) -> bool:
        """Wait for input matching ReceiveParameters.

        Args:
            args: Mutable packet criteria and accumulated reply.

        Returns:
            True for a matching packet; False on timeout or closure. all_data may
            append partial data on timeout while still returning False.

        Raises:
            Exception: A validation error or transport failure.

        Preserve EOP/count/peek and unread-byte semantics documented by ReceiveParameters.
        Serialize request/reply exchanges in the appropriate buffering context.

        This is a blocking synchronous contract. Transport events may originate
        on background threads; implementations document their synchronization rules.
        """

    @abstractmethod
    def reset_synchronous_buffer(self) -> None:
        """Reset synchronous buffer for this transport.

        Returns:
            None. Unread buffered input is cleared.
        """

    @abstractmethod
    def get_bytes_sent(self) -> int:
        """Get bytes sent for this transport.

        Returns:
            The nonnegative transmitted byte counter.
        """

    @abstractmethod
    def get_bytes_received(self) -> int:
        """Get bytes received for this transport.

        Returns:
            The nonnegative received byte counter.
        """

    @abstractmethod
    def reset_byte_counters(self) -> None:
        """Reset byte counters for this transport.

        Returns:
            None. Both transmitted and received counters are reset.
        """

    @abstractmethod
    def validate(self) -> Any:
        """Validate for this transport.

        Returns:
            Transport-specific validation result; existing implementations may return None.
        """

    @property
    @abstractmethod
    def trace(self) -> Any:
        """Media trace."""

    @property
    @abstractmethod
    def eop(self) -> Any:
        """Media eop."""


for _old, _new in IGXMedia._legacy_methods.items():
    setattr(IGXMedia, _old, method_alias(_old, _new))

__all__ = ["IGXMedia"]
