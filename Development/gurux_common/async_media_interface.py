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

"""Native async media contract, separate from the blocking IGXMedia contract."""

from typing import Any, AsyncContextManager

from abc import ABC, abstractmethod
from .receive_parameters import ReceiveParameters


class IGXAsyncMedia(ABC):
    """Awaitable transport operations using Python task cancellation.

    Implementations serialize connection lifecycle changes. Failed or cancelled
    open must release acquired resources; close wakes receivers and finishes
    transport background work. Never call blocking I/O on the event loop.
    Use ``async with media`` for connection ownership, and
    ``async with media.begin_synchronous()`` around a request/reply exchange.
    The latter enables buffering before send and serializes the whole exchange,
    so concurrent requests cannot receive each other's replies.

    Unlike the C# interface, this contract does not inherit synchronous methods
    with the same names. Configuration can be shared with a blocking transport.
    """

    @abstractmethod
    async def open(self) -> None:
        """Open the configured connection and make it ready for I/O.

        Returns:
            None once the connection is ready.

        Raises:
            Exception: Invalid settings or a connection failure.

        Release partially acquired resources if opening fails.

        Await this method on the owning event loop. Cancellation propagates as
        asyncio.CancelledError after implementation-defined cleanup; do not block
        the loop or retain a thread lock across an await.
        """

    @abstractmethod
    async def close(self) -> None:
        """Close the connection, release resources and wake pending receives.

        Returns:
            None after transport background work and resource cleanup complete.

        Repeated calls must safely leave the connection closed.

        Await this method on the owning event loop. Cancellation propagates as
        asyncio.CancelledError after implementation-defined cleanup; do not block
        the loop or retain a thread lock across an await.
        """

    @abstractmethod
    async def send(self, data: Any, receiver: Any = None) -> None:
        """Send a payload without waiting for the peer's reply.

        Args:
            data: Transport-supported payload.
            receiver: Optional destination; None uses the default peer.

        Returns:
            None after the transport's send operation completes.

        Raises:
            Exception: Invalid payload, unavailable connection or transport failure.

        Await this method on the owning event loop. Cancellation propagates as
        asyncio.CancelledError after implementation-defined cleanup; do not block
        the loop or retain a thread lock across an await.
        """

    @abstractmethod
    async def receive(self, args: ReceiveParameters) -> bool:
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

        Await this method on the owning event loop. Cancellation propagates as
        asyncio.CancelledError after implementation-defined cleanup; do not block
        the loop or retain a thread lock across an await.
        """

    @abstractmethod
    def begin_synchronous(self) -> AsyncContextManager[Any]:
        """Create a context for exclusive buffered request/reply ownership.

        Returns:
            An async context manager enabling receive buffering before send and
            serializing the complete request/reply exchange, including across awaits.

        The context must release ownership on exceptions or cancellation. It must
        use task-aware synchronization rather than a thread lock held across await.
        """

    async def __aenter__(self) -> "IGXAsyncMedia":
        """Open the transport and take ownership for an async with statement.

        Returns:
            This media instance after open completes successfully.

        Raises:
            asyncio.CancelledError: Opening is cancelled; open must clean up resources.
            Exception: A connection error reported by the implementation.
        """
        await self.open()
        return self

    async def __aexit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> bool:
        """Await transport shutdown on leaving an async with statement.

        Args:
            exc_type: Exception class from the context body, or None.
            exc_value: Exception instance from the context body, or None.
            traceback: Traceback from the context body, or None.

        Returns:
            False, so exceptions raised by the context body are not suppressed.

        Raises:
            asyncio.CancelledError: Shutdown is cancelled; the transport implementation
                remains responsible for releasing acquired resources.
        """
        await self.close()
        return False


__all__ = ["IGXAsyncMedia"]
