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

"""Common lifecycle, framing and request/reply behavior for Gurux media."""

import json
import logging
import threading
from typing import Any, Optional, List
from .validation_error import GXValidationError
from xml.etree import ElementTree as ET

from ._localization import gettext as _
from .async_media import AsyncMedia
from .enums import TraceLevel, TraceTypes, MediaState
from .synchronous_media_base import GXSynchronousMediaBase
from .media import IGXMedia
from .media_state_event_args import MediaStateEventArgs
from .property_changed_event_args import PropertyChangedEventArgs
from .receive_event_args import ReceiveEventArgs
from .receive_parameters import ReceiveParameters
from .trace_event_args import TraceEventArgs
from .transaction_gate import TransactionGate


class GXMediaBase(IGXMedia):
    """Provide shared transport behavior. Concrete drivers own their I/O handles."""

    def __init__(self) -> None:
        """Create private buffers, event subscribers and counters for this media."""
        self._listeners = []
        self._gate = TransactionGate()
        self._buffer = GXSynchronousMediaBase()
        self._buffer.close()
        self._packets = GXSynchronousMediaBase()
        self._trace = TraceLevel.OFF
        self._eop = None
        self._counter_lock = threading.Lock()
        self.reset_byte_counters()
        self._async = AsyncMedia(self)

    def get_validation_errors(self) -> List[GXValidationError]:
        """Collect all configuration problems without opening the transport."""
        return []

    def validate(self) -> None:
        """Preserve the blocking API by raising ValueError on the first invalid field."""
        errors = self.get_validation_errors()
        if errors:
            raise ValueError(errors[0].message)

    def add_listener(self, listener: Any) -> None:
        """Subscribe a media or transport-specific listener on the calling thread."""
        self._listeners.append(listener)

    def remove_listener(self, listener: Any) -> None:
        """Remove one subscription, raising ValueError if absent."""
        self._listeners.remove(listener)

    def _emit(self, method: str, event: Any) -> bool:
        """Notify all subscribed listeners and return False if any callback failed."""
        success = True
        for listener in tuple(self._listeners):
            callback = getattr(listener, method, None)
            if callback is None:
                legacy = "".join(word.title() for word in method.split("_")[1:])
                callback = getattr(listener, "on" + legacy, None)
            if callback:
                try:
                    callback(self, event)
                except Exception:
                    success = False
                    # Dispatching on_error here could recurse into a failing listener.
                    logging.getLogger(__name__).exception("Listener failed in %s", method)
        return success

    def _changed(self, name: str) -> None:
        """Report a change using the original serialized property name."""
        self._emit("on_property_changed", PropertyChangedEventArgs(name))

    def _state(self, state: MediaState) -> None:
        """Trace a lifecycle transition and notify listeners."""
        if self.trace >= TraceLevel.INFO:
            self._emit("on_trace", TraceEventArgs(TraceTypes.INFO, state))
        self._emit("on_media_state_change", MediaStateEventArgs(state))

    def _error(self, error: Exception) -> None:
        """Notify listeners of a transport error and trace it if enabled."""
        if self.trace >= TraceLevel.ERROR:
            self._emit("on_trace", TraceEventArgs(TraceTypes.ERROR, error))
        self._emit("on_error", error)

    @property
    def trace(self) -> TraceLevel:
        """Minimum diagnostic verbosity for future events."""
        return self._trace

    @trace.setter
    def trace(self, value: TraceLevel) -> None:
        """Change diagnostic verbosity."""
        self._trace = value

    @property
    def eop(self) -> Any:
        """Optional delimiter for listener packets, independent of receive criteria."""
        return self._eop

    @eop.setter
    def eop(self, value: Any) -> None:
        """Discard incomplete event packets when framing changes."""
        self._eop = value
        self._packets = GXSynchronousMediaBase()

    def _start_session(self, *, datagrams: bool = False) -> None:
        """Isolate new input from readers and fragments of the previous session."""
        self._buffer.close()
        self._buffer = GXSynchronousMediaBase(datagrams=datagrams)
        self._packets = GXSynchronousMediaBase()
        self.reset_byte_counters()

    def _publish(
        self,
        data: bytes,
        sender: str,
        packets: Optional[GXSynchronousMediaBase] = None,
        event_factory: Any = ReceiveEventArgs,
    ) -> None:
        """Count input and deliver buffered replies or complete listener packets."""
        session = self._buffer
        with self._counter_lock:
            self._received += len(data)
        if self.trace == TraceLevel.VERBOSE:
            self._emit("on_trace", TraceEventArgs(TraceTypes.RECEIVED, data))
        if session is not self._buffer:
            return
        if self.get_is_synchronous():
            session.append_data(data)
        elif self.eop is None:
            self._emit("on_received", event_factory(bytearray(data), sender))
        else:
            buffer = packets if packets is not None else self._packets
            buffer.append_data(data)
            args = ReceiveParameters()
            args.wait_time = 0
            args.eop = self.eop
            while buffer.receive(args):
                self._emit("on_received", event_factory(args.reply, sender))
                args.reply = None

    def _sent_data(self, data: bytes) -> None:
        """Count a successful write and publish a verbose trace."""
        with self._counter_lock:
            self._sent += len(data)
        if self.trace == TraceLevel.VERBOSE:
            self._emit("on_trace", TraceEventArgs(TraceTypes.SENT, data))

    def get_bytes_received(self) -> int:
        """Return bytes received since the last reset."""
        with self._counter_lock:
            return self._received

    def get_bytes_sent(self) -> int:
        """Return bytes written since the last reset."""
        with self._counter_lock:
            return self._sent

    def reset_byte_counters(self) -> None:
        """Atomically clear both traffic counters."""
        with self._counter_lock:
            self._sent = self._received = 0

    @staticmethod
    def get_bytes(data: Any) -> bytes:
        """Convert strings, integer bytes and byte sequences to immutable wire data."""
        return bytes(GXSynchronousMediaBase.to_bytes(data))

    def get_synchronous(self) -> TransactionGate:
        """Return the shared lock-compatible request/reply gate."""
        return self._gate

    def begin_synchronous(self) -> TransactionGate:
        """Return a context manager reserving input before the request is sent."""
        return self._gate

    def get_is_synchronous(self) -> bool:
        """Return whether a transaction owns incoming data."""
        return self._gate.locked()

    def reset_synchronous_buffer(self) -> None:
        """Discard buffered replies and wake existing readers."""
        self._buffer.reset()

    def receive(self, args: ReceiveParameters) -> bool:
        """Block for args.wait_time milliseconds, returning whether a reply matched."""
        return self._buffer.receive(args)

    async def receive_async(self, args: ReceiveParameters) -> bool:
        """Await a matching reply or timeout. Cancellation leaves pending bytes intact."""
        return await self._buffer.receive_async(args)

    def as_async(self) -> AsyncMedia:
        """Return the shared async interface, including its transaction context."""
        return self._async

    async def open_async(self) -> None:
        """Open off-loop and clean up a cancelled connection attempt."""
        await self._async.open()

    async def close_async(self) -> None:
        """Await completion of blocking transport cleanup."""
        await self._async.close()

    async def send_async(self, data: Any, receiver: Any = None) -> None:
        """Write data off-loop to an optional peer, waiting for pending I/O on cancellation."""
        await self._async.send(data, receiver)

    def __enter__(self) -> "GXMediaBase":
        """Open and return this transport."""
        self.open()
        return self

    def __exit__(self, *exc: Any) -> None:
        """Close even if the context body failed."""
        self.close()

    async def __aenter__(self) -> "GXMediaBase":
        """Open asynchronously and return this transport."""
        await self.open_async()
        return self

    async def __aexit__(self, *exc: Any) -> None:
        """Await shutdown on context exit."""
        await self.close_async()

    @staticmethod
    def _boolean(value: Any) -> bool:
        """Decode XML and JSON Boolean fields, rejecting unknown spellings."""
        text = str(value).lower()
        if text not in ("true", "false", "0", "1"):
            raise ValueError(_("Invalid Boolean setting."))
        return text in ("true", "1")

    def _settings_dict(self, xml: bool) -> dict:
        """Return transport-specific wire fields for XML or JSON serialization."""
        raise NotImplementedError

    def _apply_settings(self, fields: dict) -> None:
        """Validate and apply a transport-specific settings mapping."""
        raise NotImplementedError

    def get_settings(self) -> str:
        """Return escaped XML fragments in the transport's legacy format."""
        parts = []
        for name, value in self._settings_dict(True).items():
            node = ET.Element(name)
            node.text = str(value)
            parts.append(ET.tostring(node, encoding="unicode") + "\r\n")
        return "".join(parts)

    def set_settings(self, value: Optional[str]) -> None:
        """Load XML fragments or a wrapped document while closed. Empty input resets defaults."""
        root = ET.fromstring("<Settings>" + (value or "") + "</Settings>")
        node = root.find(self.get_media_type())
        self._apply_settings(
            {item.tag: item.text or "" for item in (root if node is None else node)}
        )

    settings = property(get_settings, set_settings)
    name = property(lambda self: self.get_name(), doc="Configured endpoint name.")
    media_type = property(
        lambda self: self.get_media_type(), doc="Transport identifier."
    )
    bytes_received = property(get_bytes_received)
    bytes_sent = property(get_bytes_sent)
    is_synchronous = property(get_is_synchronous)

    @property
    def json_settings(self) -> str:
        """Return the transport settings as a JSON object."""
        return json.dumps(self._settings_dict(False))

    @json_settings.setter
    def json_settings(self, value: Optional[str]) -> None:
        """Load a JSON object while closed. None restores defaults."""
        fields = json.loads(value) if value else {}
        if not isinstance(fields, dict):
            raise ValueError(_("Expected a settings object."))
        self._apply_settings(fields)

    def copy(self, target: Any) -> None:
        """Load settings from another instance of this transport."""
        self.json_settings = target.json_settings
