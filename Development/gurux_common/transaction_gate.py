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

"""Exclusive reservation shared by async tasks and blocking callers."""

from ._localization import gettext as _
import asyncio
import threading
from typing import Any


class TransactionGate:
    """Lock-compatible transaction flag, with no mutex held during user I/O."""

    def __init__(self) -> None:
        """Create an unreserved gate with independent waiters."""
        self._condition = threading.Condition()
        self._busy = False
        self._waiters = set()

    def locked(self) -> bool:
        """Return whether incoming bytes should be buffered."""
        with self._condition:
            return self._busy

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        """Reserve the gate, waiting at most timeout seconds or indefinitely for -1."""
        with self._condition:
            if not self._condition.wait_for(
                lambda: not self._busy,
                None if blocking and timeout == -1 else timeout if blocking else 0,
            ):
                return False
            self._busy = True
            return True

    async def acquire_async(self) -> None:
        """Wait without blocking a thread, unregistering on cancellation."""
        loop = asyncio.get_running_loop()
        while True:
            with self._condition:
                if not self._busy:
                    self._busy = True
                    return
                event = asyncio.Event()
                waiter = (loop, event)
                self._waiters.add(waiter)
            try:
                await event.wait()
            finally:
                with self._condition:
                    self._waiters.discard(waiter)

    def release(self) -> None:
        """Release one reservation and wake waiting threads and tasks."""
        with self._condition:
            if not self._busy:
                raise RuntimeError(_("Cannot release an unlocked transaction."))
            self._busy = False
            self._condition.notify()
            for loop, event in self._waiters:
                if not loop.is_closed():
                    loop.call_soon_threadsafe(event.set)

    def __enter__(self) -> bool:
        """Wait for an exclusive reservation."""
        return self.acquire()

    def __exit__(self, *exc: Any) -> None:
        """Release on normal or exceptional context exit."""
        self.release()

    async def __aenter__(self) -> "TransactionGate":
        """Reserve the transaction without blocking the event loop."""
        await self.acquire_async()
        return self

    async def __aexit__(self, *exc: Any) -> None:
        """Release async ownership even on task cancellation."""
        self.release()
