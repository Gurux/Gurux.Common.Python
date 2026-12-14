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

"""Bounded receive storage for blocking threads and asyncio tasks.

Port of the C# receive buffer's semantics using Python find(), monotonic time,
threading.Condition and event-loop futures. No worker thread is needed for an
async receive. Producers may append from any thread. One receiver at a time
inspects and consumes the shared storage, including across sync/async callers.
"""

from typing import Any, List, Optional, Tuple

from collections import deque
import asyncio
import threading
import time

from .receive_parameters import ReceiveParameters
from ._compat import _UNSET, legacy_keywords, method_alias, obsolete
from .enums.trace_level import TraceLevel
from ._localization import gettext as _


class GXSynchronousMediaBase:
    """Per-connection owned byte buffer with atomic packet consumption.

    New buffers are usable immediately for compatibility with existing media.
    Call open() when a transport opens and close() when it shuts down. Open and
    reset clear storage and invalidate pending readers; close invalidates readers
    without returning partial data. Defaults limit unread data to 16 MiB.
    Do not change receive parameters while an operation is pending.
    """

    def __init__(
        self,
        buffer_size: Any = _UNSET,
        maximum_size: int = 16 * 1024 * 1024,
        *,
        datagrams: bool = False,
        **kwargs: Any,
    ) -> None:
        """Create independent receive storage and synchronization state.

        Args:
            buffer_size: Initial capacity in bytes; omitted means 4096. The legacy
                length keyword is accepted with a deprecation warning.
            maximum_size: Maximum unread byte count, defaulting to 16 MiB.
            datagrams: Treat each append as a separate datagram.
            **kwargs: Only the deprecated length keyword is accepted.

        Raises:
            TypeError: Canonical and legacy size keywords are both supplied.
            ValueError: Initial size is nonpositive or exceeds maximum_size.

        The instance starts open. Producers may use any thread; receive operations
        serialize across threads and asyncio tasks. Storage is never shared between
        instances.
        """
        legacy = legacy_keywords(kwargs, {"length": "buffer_size"})
        if legacy and buffer_size is not _UNSET:
            raise TypeError(_("Specify only buffer_size"))
        if buffer_size is _UNSET:
            buffer_size = legacy.get("buffer_size", 4096)
        if buffer_size <= 0 or maximum_size < buffer_size:
            raise ValueError(_("Require 0 < buffer_size <= maximum_size"))
        self.trace = TraceLevel.OFF
        self._sync = threading.RLock()
        self._condition = threading.Condition(self._sync)
        self._buffer = bytearray(buffer_size)
        self._maximum_size = maximum_size
        self._start = 0
        self._datagrams = deque() if datagrams else None
        self._length = 0
        self._generation = 0
        self._closed = False
        self._finished = False
        self._error = None
        self._reading = False
        self._async_waiters = set()

    @property
    def count(self) -> int:
        """Return the unread byte count under the storage lock.

        Returns:
            The current number of buffered bytes; zero means no unread bytes.
        """
        with self._condition:
            return self._length

    @staticmethod
    def _resolve(future: asyncio.Future) -> None:
        """Complete a pending change signal on its owning loop; ignore cancellation."""
        if not future.done():
            future.set_result(None)

    def _pulse(self) -> None:
        """Wake readers while holding the condition lock."""
        self._condition.notify_all()
        waiters, self._async_waiters = self._async_waiters, set()
        for loop, future in waiters:
            try:
                loop.call_soon_threadsafe(self._resolve, future)
            except RuntimeError:
                # A caller may have disposed its event loop without awaiting
                # cancelled tasks. Never fail a transport producer for that.
                pass

    def open(self) -> None:
        """Start a clean connection generation, clear bytes/errors and wake readers.

        Returns:
            None.

        Thread-safe. Pending old-generation readers return False and cannot consume
        bytes appended for this new connection. The storage becomes available for use.
        """
        with self._condition:
            self._generation += 1
            self._closed = False
            self._finished = False
            self._error = None
            self._start = self._length = 0
            if self._datagrams is not None:
                self._datagrams.clear()
            self._pulse()

    def finish(self) -> None:
        """Signal peer EOF, allowing complete buffered replies to drain before False.

        Wake all readers. No new data is accepted until open starts a new session.
        Unlike local close, this preserves a final transport exception for readers.
        """
        with self._condition:
            self._finished = True
            self._pulse()

    def close(self) -> None:
        """Mark storage closed and wake pending readers without returning partial data.

        Returns:
            None.

        Thread-safe and repeatable. Pending reads return False; unread bytes remain
        until open or reset clears them. Later appends are ignored until open.
        """
        with self._condition:
            self._closed = True
            self._generation += 1
            self._pulse()

    def reset(self) -> None:
        """Clear unread bytes, invalidate pending reads and wake waiters.

        Returns:
            None.

        Thread-safe. The open/closed state and recorded transport error are retained.
        """
        with self._condition:
            self._start = self._length = 0
            if self._datagrams is not None:
                self._datagrams.clear()
            self._generation += 1
            self._pulse()

    def set_exception(self, error: BaseException) -> None:
        """Record a transport failure and wake readers so they can raise it.

        Args:
            error: Exception instance retained until open or legacy exception clearing.

        Raises:
            TypeError: error is not an exception instance.

        Thread-safe. This call does not consume bytes or change connection state.
        """
        if not isinstance(error, BaseException):
            raise TypeError(_("error must be an exception"))
        with self._condition:
            self._error = error
            self._pulse()

    @property
    def exception(self) -> Optional[BaseException]:
        """Access the deprecated transport-error property.

        Returns:
            The recorded exception instance or None, without clearing it.

        Reading emits DeprecationWarning; use set_exception and open to manage errors.
        """
        obsolete("exception", "set_exception() / open()")
        with self._condition:
            return self._error

    @exception.setter
    def exception(self, value: Any) -> None:
        """Set or clear the deprecated transport-error property.

        Args:
            value: Exception instance, or None to clear the stored failure.

        Emits DeprecationWarning and wakes readers. Prefer set_exception or open.
        """
        obsolete("exception", "set_exception() / open()")
        if value is not None:
            self.set_exception(value)
        else:
            with self._condition:
                self._error = None
                self._pulse()

    def append_data(
        self, data: Any, index: int = 0, count: Optional[int] = None
    ) -> None:
        """Copy a source range into owned storage and wake waiting readers.

        Args:
            data: Bytes, bytearray, memoryview, UTF-8 string, integer byte or byte sequence.
            index: Zero-based first source byte after conversion.
            count: Number of bytes to copy, or None for the remaining source bytes.

        Raises:
            ValueError: The source range or byte value is invalid.
            BufferError: Unread bytes would exceed maximum_size; no bytes are appended.

        Thread-safe. Closed storage ignores valid input. The condition lock is held
        only for storage changes; callbacks run on their owning event loops.
        """
        data = self.to_bytes(data)
        if count is None:
            count = len(data) - index
        if index < 0 or count < 0 or index + count > len(data):
            raise ValueError(_("Invalid source range"))
        if not count:
            return
        with self._condition:
            if self._closed or self._finished:
                return
            required = self._length + count
            if required > self._maximum_size:
                raise BufferError(_("Receive buffer capacity exceeded"))
            if required > len(self._buffer):
                capacity = min(self._maximum_size, max(required, len(self._buffer) * 2))
                replacement = bytearray(capacity)
                replacement[: self._length] = self._buffer[
                    self._start : self._start + self._length
                ]
                self._buffer = replacement
                self._start = 0
            elif self._start + required > len(self._buffer):
                self._buffer[: self._length] = self._buffer[
                    self._start : self._start + self._length
                ]
                self._start = 0
            end = self._start + self._length
            self._buffer[end : end + count] = data[index : index + count]
            if self._datagrams is not None:
                self._datagrams.append(count)
            self._length = required
            self._pulse()

    @staticmethod
    def to_bytes(value: Any) -> bytearray:
        """Convert a supported transport value to a bytearray.

        Args:
            value: Bytearray, bytes, memoryview, UTF-8 string, integer byte, or a list
                or tuple of integer bytes. Existing bytearrays are returned unchanged.

        Returns:
            A bytearray containing the converted bytes; it may alias the input.

        Raises:
            ValueError: The type is unsupported or an integer byte is out of range.
            TypeError: A byte sequence contains noninteger values.
        """
        if isinstance(value, bytearray):
            return value
        if isinstance(value, str):
            return bytearray(value.encode("utf-8"))
        if isinstance(value, int):
            return bytearray([value])
        if isinstance(value, (bytes, memoryview, list, tuple)):
            return bytearray(value)
        raise ValueError(_("Invalid data value"))

    @classmethod
    def index_of(
        cls, data: Any, pattern: Any, index: int = 0, count: Optional[int] = None
    ) -> int:
        """Find a byte pattern within a half-open source range.

        Args:
            data: Source value accepted by to_bytes.
            pattern: Nonempty pattern accepted by to_bytes.
            index: Inclusive starting byte offset.
            count: Exclusive ending offset, or None for the source end. For legacy
                compatibility this is an end position, unlike append_data's count.

        Returns:
            The first matching byte offset, or -1 when absent.

        Raises:
            ValueError: A byte value or pattern is invalid or empty.
        """
        pattern = cls.to_bytes(pattern)
        if not pattern:
            raise ValueError(_("Empty EOP pattern"))
        return cls.to_bytes(data).find(pattern, index, count)

    @classmethod
    def _patterns(cls, eop: Any) -> List[bytes]:
        """Normalize one byte pattern or alternative patterns; reject empty EOPs."""
        if eop is None:
            return []
        if (
            isinstance(eop, (list, tuple))
            and eop
            and not all(isinstance(value, int) for value in eop)
        ):
            values = eop
        else:
            values = [eop]
        result = [bytes(cls.to_bytes(value)) for value in values]
        if any(not pattern for pattern in result):
            raise ValueError(_("Empty EOP pattern"))
        return result

    @classmethod
    def _prepare(cls, args: ReceiveParameters) -> Tuple[List[bytes], Optional[float]]:
        """Validate receive criteria and return patterns plus a monotonic deadline."""
        if args.count < 0 or args.wait_time < -1:
            raise ValueError(_("Invalid count or wait_time"))
        patterns = cls._patterns(args.eop)
        if not patterns and not args.count and not args.all_data:
            raise ValueError(_("Either count, eop or all_data must be set"))
        deadline = (
            None if args.wait_time == -1 else time.monotonic() + args.wait_time / 1000
        )
        return patterns, deadline

    @staticmethod
    def _remaining(deadline: Optional[float]) -> Optional[float]:
        """Return remaining seconds, zero after expiry, or None for infinite wait."""
        return None if deadline is None else max(0, deadline - time.monotonic())

    def _inspect(
        self,
        args: ReceiveParameters,
        patterns: List[bytes],
        scanned: List[int],
        timed_out: bool,
    ) -> Optional[bool]:
        """Inspect and consume atomically with reader ownership and lock held."""
        length = self._datagrams[0] if self._datagrams else self._length
        packet = None
        if not patterns:
            if length >= max(1, args.count):
                packet = length if args.all_data else max(1, args.count)
        else:
            for number, pattern in enumerate(patterns):
                offset = max(scanned[number], 0, args.count - len(pattern))
                match = self._buffer.find(
                    pattern, self._start + offset, self._start + length
                )
                if match != -1:
                    end = match - self._start + len(pattern)
                    packet = end if packet is None else min(packet, end)
                # Recheck the overlap when a terminator spans two appends.
                scanned[number] = max(0, length - len(pattern) + 1)
        satisfied = packet is not None
        # A later datagram cannot complete this one. Return the short reply.
        if self._datagrams and not satisfied:
            packet = length
        if packet is not None or (timed_out and args.all_data and length):
            if args.all_data:
                packet = length
            payload = self._buffer[self._start : self._start + packet]
            if args.reply is None:
                reply = payload
            elif isinstance(args.reply, str):
                reply = args.reply + payload.decode("utf-8")
            elif isinstance(args.reply, bytes):
                reply = args.reply + bytes(payload)
            elif isinstance(args.reply, bytearray):
                reply = args.reply + payload
            else:
                raise TypeError(_("reply must be bytes, bytearray, str or None"))
            # Convert before consuming: invalid replies never lose data.
            if not args.peek:
                self._start += packet
                self._length -= packet
                if self._datagrams:
                    self._datagrams[0] -= packet
                    if not self._datagrams[0]:
                        self._datagrams.popleft()
                if not self._length:
                    self._start = 0
            args.reply = reply
            args.count = 0
            return satisfied
        return False if timed_out else None

    def receive(self, args: ReceiveParameters) -> bool:
        """Block the calling thread until a packet, timeout or lifecycle change.

        Args:
            args: Mutable receive criteria and accumulated reply. Do not mutate it
                from another thread/task while this call is pending.

        Returns:
            True when packet conditions are satisfied; False on timeout or a connection
            generation change. With all_data, a timeout may still append partial bytes
            to reply. Successful or partial reads reset count to zero.

        Raises:
            ValueError: Count, wait_time or EOP conditions are invalid.
            TypeError: The existing reply has an unsupported type.
            UnicodeDecodeError: A string reply cannot decode the received UTF-8 bytes.
            BaseException: A transport failure recorded by set_exception is re-raised.

        Thread-safe; one reader inspects/consumes bytes at a time. wait_time is in
        milliseconds, includes reader contention, uses -1 for infinite wait and 0 for
        polling. Ordinary timeout preserves bytes unless all_data returns them. peek
        preserves returned bytes. Close/reset/reopen invalidates old readers without
        returning partial data. Never call this blocking method on an event-loop thread.
        """
        patterns, deadline = self._prepare(args)
        scanned = [0] * len(patterns)
        acquired = False
        with self._condition:
            generation = self._generation
            try:
                while True:
                    if generation != self._generation or self._closed:
                        return False
                    if not acquired and not self._reading:
                        self._reading = acquired = True
                    remaining = self._remaining(deadline)
                    if acquired:
                        if self._error is not None:
                            raise self._error
                        result = self._inspect(
                            args, patterns, scanned, self._finished or remaining == 0
                        )
                        if result is not None:
                            return result
                    elif remaining == 0:
                        return False
                    self._condition.wait(remaining)
            finally:
                if acquired:
                    self._reading = False
                    self._pulse()

    async def receive_async(self, args: ReceiveParameters) -> bool:
        """Await a packet using event-loop futures, without a worker thread.

        Args:
            args: Receive criteria and accumulated reply; see receive for packet,
                timeout, peek, count and partial-data semantics.

        Returns:
            True for a complete packet; False for timeout or an invalidated connection.
            A False timeout may still append partial reply bytes with all_data.

        Raises:
            asyncio.CancelledError: The calling task is cancelled. Unread bytes are
                preserved and reader ownership is released before propagation.
            ValueError: Receive conditions or EOP values are invalid.
            TypeError: The existing reply type is unsupported.
            UnicodeDecodeError: A string reply contains invalid UTF-8 bytes.
            BaseException: A recorded transport failure is re-raised.

        Producers may run on any thread. Reader ownership is shared with receive.
        No thread lock is held over an await; each task must await on its owning loop.
        """
        patterns, deadline = self._prepare(args)
        scanned = [0] * len(patterns)
        loop = asyncio.get_running_loop()
        acquired = False
        waiter = None
        with self._condition:
            generation = self._generation
        try:
            while True:
                with self._condition:
                    if generation != self._generation or self._closed:
                        return False
                    if not acquired and not self._reading:
                        self._reading = acquired = True
                    remaining = self._remaining(deadline)
                    if acquired:
                        if self._error is not None:
                            raise self._error
                        result = self._inspect(
                            args, patterns, scanned, self._finished or remaining == 0
                        )
                        if result is not None:
                            return result
                    elif remaining == 0:
                        return False
                    future = loop.create_future()
                    waiter = (loop, future)
                    self._async_waiters.add(waiter)
                try:
                    if remaining is None:
                        await future
                    else:
                        await asyncio.wait_for(future, remaining)
                except asyncio.TimeoutError:
                    pass  # Inspect once more under the lock before timing out.
                finally:
                    with self._condition:
                        self._async_waiters.discard(waiter)
                    waiter = None
        finally:
            with self._condition:
                if waiter is not None:
                    self._async_waiters.discard(waiter)
                if acquired:
                    self._reading = False
                    self._pulse()

    def get_sync(self) -> Any:
        """Return the reentrant thread lock protecting the receive storage.

        Returns:
            The instance-owned RLock, supporting acquire/release and with statements.

        Acquire only for short synchronous sections; never hold it across an await.
        """
        return self._sync

    def get_received_size(self) -> int:
        """Return a thread-safe snapshot of the unread byte count.

        Returns:
            The number of buffered bytes, equivalent to count.
        """
        return self.count

    def get_received_data(self) -> bytearray:
        """Return an owned, thread-safe snapshot of all unread bytes.

        Returns:
            A bytearray that can be changed without changing receive storage.
        """
        with self._condition:
            return self._buffer[self._start : self._start + self._length]

    def reset_received_size(self) -> None:
        """Clear unread bytes using reset and invalidate pending receivers.

        Returns:
            None. Connection state and stored transport errors are retained.
        """
        self.reset()

    def reset_last_position(self) -> None:
        """Retain the legacy search-reset operation as a harmless no-op.

        Returns:
            None. Every receive now owns its own incremental search positions.
        """

    def set_received(self) -> None:
        """Wake blocking and async receivers without changing stored data.

        Returns:
            None. Thread-safe; append_data already signals automatically.
        """
        with self._condition:
            self._pulse()

    appendData = method_alias("appendData", "append_data")
    getSync = method_alias("getSync", "get_sync")
    getReceivedSize = method_alias("getReceivedSize", "get_received_size")
    getReceivedData = method_alias("getReceivedData", "get_received_data")
    resetReceivedSize = method_alias("resetReceivedSize", "reset_received_size")
    resetLastPosition = method_alias("resetLastPosition", "reset_last_position")
    setReceived = method_alias("setReceived", "set_received")

    @classmethod
    def toBytes(cls, value: Any) -> bytearray:
        """Deprecated: use to_bytes()."""
        obsolete("toBytes", "to_bytes")
        return cls.to_bytes(value)

    @classmethod
    def indexOf(
        cls, data: Any, pattern: Any, index: int = 0, count: Optional[int] = None
    ) -> int:
        """Deprecated: use index_of()."""
        obsolete("indexOf", "index_of")
        return cls.index_of(data, pattern, index, count)


__all__ = ["GXSynchronousMediaBase"]
