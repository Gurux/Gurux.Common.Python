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

"""Async adapter for blocking Gurux transports."""

import asyncio
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, TYPE_CHECKING
from .async_media_interface import IGXAsyncMedia

if TYPE_CHECKING:
    from .media_base import GXMediaBase
from .receive_parameters import ReceiveParameters


async def run_io(operation: Any, *args: Any) -> Any:
    """Run blocking I/O off-loop and finish outstanding work before cancellation."""
    work = asyncio.get_running_loop().run_in_executor(None, operation, *args)
    try:
        return await asyncio.shield(work)
    except asyncio.CancelledError:
        await asyncio.gather(work, return_exceptions=True)
        raise


class AsyncMedia(IGXAsyncMedia):
    """Expose the same transport through the asynchronous media contract."""

    def __init__(self, media: "GXMediaBase") -> None:
        """Share the supplied transport and its transaction lock."""
        self.media = media

    async def open(self) -> None:
        """Open off-loop and close a late connection on cancellation."""
        try:
            await run_io(self.media.open)
        except asyncio.CancelledError:
            await self.close()
            raise

    async def close(self) -> None:
        """Finish closing even if the caller cancels during cleanup."""
        await run_io(self.media.close)

    async def send(self, data: Any, receiver: Any = None) -> None:
        """Send to the selected peer, completing pending writes before cancellation."""
        await run_io(self.media.send, data, receiver)

    async def receive(self, args: ReceiveParameters) -> bool:
        """Wait for a complete reply or timeout without consuming on cancellation."""
        return await self.media.receive_async(args)

    @asynccontextmanager
    async def begin_synchronous(self) -> AsyncIterator["GXMediaBase"]:
        """Reserve request/reply mode until context exit, including cancellation."""
        lock = self.media.get_synchronous()
        await lock.acquire_async()
        try:
            yield self.media
        finally:
            lock.release()
