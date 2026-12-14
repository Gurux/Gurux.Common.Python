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

"""Deprecated API bridges used by the PEP 8 interface."""

from typing import Any, Callable, Dict

import importlib
import inspect
import sys
from types import ModuleType
import warnings
from abc import ABC
from functools import wraps

from ._localization import gettext as _

_UNSET = object()
"""Sentinel distinguishing an omitted canonical argument from explicit None."""


def obsolete(old: str, new: str, *, stacklevel: int = 3) -> None:
    """Emit a localized DeprecationWarning without changing warning filters.

    Args:
        old: Historical API name being used.
        new: Recommended replacement name or expression.
        stacklevel: warnings.warn stack depth including this helper; callers adjust
            this for extra wrapper frames so consumers see their own source line.

    Returns:
        None. The default level of 3 identifies the caller of a direct wrapper.
    """
    warnings.warn(
        _("{old} is obsolete; use {new} instead.").format(old=old, new=new),
        DeprecationWarning,
        stacklevel=stacklevel,
    )


def method_alias(old: str, new: str) -> Callable[..., Any]:
    """Build a warning-emitting historical method forwarding to a new name.

    Args:
        old: Historical attribute name, used in warning text.
        new: Canonical method name dynamically resolved on the instance.

    Returns:
        A callable preserving positional arguments and translating listener keyword
        aliases; its docstring and __deprecated__ attribute identify the replacement.
    """

    def forward(self, *args, **kwargs):
        """Warn and forward arguments/return value to the canonical instance method."""
        obsolete(old, new)
        return getattr(self, new)(*args, **_canonical_keywords(new, kwargs))

    forward.__name__ = old
    forward.__doc__ = f"Deprecated: use {new} instead."
    forward.__deprecated__ = forward.__doc__
    return forward


def property_alias(old: str, new: str) -> property:
    """Build a warning-emitting read/write property forwarding to a new name.

    Args:
        old: Historical property name.
        new: Canonical instance attribute used for both reads and writes.

    Returns:
        A property sharing the canonical storage and validation. Deletion is not
        provided because the migrated legacy properties do not support deletion.
    """

    def get(self):
        """Warn and read the canonical property without copying its value."""
        obsolete(old, new)
        return getattr(self, new)

    def set_value(self, value):
        """Warn and assign through the canonical property's own validation."""
        obsolete(old, new)
        setattr(self, new, value)

    return property(get, set_value, doc=f"Deprecated: use {new} instead.")


def renamed_keywords(**mapping: str) -> Callable[..., Any]:
    """Accept deprecated keyword spellings while preserving Python argument binding.

    Args:
        mapping: Historical argument names and their canonical replacements.

    Returns:
        A decorator that warns before forwarding. Duplicate values raise TypeError.
    """

    def decorate(function: Callable[..., Any]) -> Callable[..., Any]:
        """Retain the public signature and documentation of the canonical function."""

        @wraps(function)
        def forward(*args: Any, **kwargs: Any) -> Any:
            """Translate only supplied aliases and let Python check positional conflicts."""
            for old, new in mapping.items():
                if old in kwargs:
                    if new in kwargs:
                        raise TypeError(_("Specify only {name}").format(name=new))
                    obsolete(old, new)
                    kwargs[new] = kwargs.pop(old)
            return function(*args, **kwargs)

        return forward

    return decorate


def legacy_keywords(kwargs: Any, mapping: Dict[str, str]) -> Dict[str, Any]:
    """Translate explicitly supplied historical constructor keywords.

    Args:
        kwargs: Extra keywords supplied by the caller.
        mapping: Allowed historical names mapped to their canonical names.

    Returns:
        Canonical names and supplied values; each accepted alias emits a warning.

    Raises:
        TypeError: A keyword is not in mapping. Constructors validate canonical/alias
            conflicts separately, before choosing their effective values.
    """
    result = {}
    for old, value in kwargs.items():
        if old not in mapping:
            raise TypeError(_("Unexpected keyword argument: {name}").format(name=old))
        obsolete(old, mapping[old], stacklevel=4)
        result[mapping[old]] = value
    return result


class CompatibleABC(ABC):
    """Accept camelCase-only subclasses while exposing snake_case members."""

    _legacy_methods = {}

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Bridge legacy overrides before ABC abstract-method resolution.

        Args:
            **kwargs: Cooperative subclass-creation options forwarded to the base class.

        Install modern wrappers for camelCase-only implementations and warning wrappers
        for old names. Preserve class-specific super dispatch and abstractness.
        """
        super().__init_subclass__(**kwargs)
        mappings = {}
        for base in reversed(cls.__mro__):
            mappings.update(base.__dict__.get("_legacy_methods", {}))
        for old, new in mappings.items():
            implementation = cls.__dict__.get(old)
            if implementation is not None:
                if new not in cls.__dict__:
                    setattr(cls, new, _modern_override(new, implementation))
                setattr(cls, old, _legacy_override(cls, old, new, implementation))


def _modern_override(
    new: str, implementation: Callable[..., Any]
) -> Callable[..., Any]:
    """Wrap a legacy implementation under its canonical name.

    Args:
        new: Canonical name exposed to callers.
        implementation: Class-specific historical implementation to call.

    Returns:
        A wrapper preserving return values and abstractness while translating
        event/error keyword arguments to the historical e/ex parameter names.
    """
    parameters = inspect.signature(implementation).parameters
    mapping = {
        modern: legacy
        for modern, legacy in (("event", "e"), ("error", "ex"))
        if legacy in parameters and modern not in parameters
    }

    @wraps(implementation)
    def modern(self, *args, **kwargs):
        """Forward canonical listener keywords to the class's legacy implementation."""
        translated = dict(kwargs)
        for canonical, legacy in mapping.items():
            if canonical in translated:
                translated[legacy] = translated.pop(canonical)
        return implementation(self, *args, **translated)

    modern.__name__ = new
    modern.__isabstractmethod__ = getattr(implementation, "__isabstractmethod__", False)
    return modern


def _legacy_override(
    owner: type, old: str, new: str, implementation: Callable[..., Any]
) -> Callable[..., Any]:
    """Build a deprecated override that preserves cooperative super calls.

    Args:
        owner: Class declaring the historical implementation.
        old: Historical method name.
        new: Canonical dispatch name.
        implementation: Class-specific legacy callable.

    Returns:
        A warning wrapper dispatching to the canonical method, except that a child's
        super call executes this owner's implementation to prevent recursion.
    """

    @wraps(implementation)
    def forward(self, *args, **kwargs):
        """Preserve owner-specific super dispatch while warning about the old name."""
        obsolete(old, new)
        defining_class = next(
            base for base in type(self).__mro__ if old in base.__dict__
        )
        if defining_class is not owner:
            # A child's legacy override reached this method through super().
            return implementation(self, *args, **kwargs)
        return getattr(self, new)(*args, **_canonical_keywords(new, kwargs))

    forward.__deprecated__ = f"Deprecated: use {new} instead."
    forward.__doc__ = forward.__deprecated__
    return forward


def _canonical_keywords(new: str, kwargs: Any) -> Dict[str, Any]:
    """Translate historical listener keyword spellings at an old entry point.

    Args:
        new: Canonical method name; only on_* listeners require translation.
        kwargs: Caller-supplied keyword values.

    Returns:
        Keywords with e/ex translated to event/error when applicable.

    Raises:
        TypeError: A canonical keyword and its historical alias are both present.
    """
    if not new.startswith("on_"):
        return kwargs
    translated = dict(kwargs)
    for old, canonical in (("e", "event"), ("ex", "error")):
        if old in translated:
            if canonical in translated:
                raise TypeError(_("Specify only {name}").format(name=canonical))
            translated[canonical] = translated.pop(old)
    return translated


class _LegacyModule(ModuleType):
    """Deprecated module facade preserving the package's class exports."""

    def __init__(self, old: str, new: str) -> None:
        """Create a lazy facade without importing a second implementation.

        Args:
            old: Historical fully qualified module name.
            new: Canonical module imported when an export is accessed.
        """
        super().__init__(old, f"Deprecated: use {new} instead.")
        self._destination = new
        self.__deprecated__ = self.__doc__
        self.__package__ = old.rpartition(".")[0]

    def __getattr__(self, name: str) -> Any:
        """Resolve a canonical export while warning about the historical path.

        Args:
            name: Requested public symbol or __all__ metadata.

        Returns:
            The canonical symbol, preserving class identity; __all__ does not warn.

        Raises:
            AttributeError: An unsupported special attribute or absent export is requested.
        """
        if name == "__all__":
            module = importlib.import_module(self._destination)
            return getattr(
                module,
                "__all__",
                [key for key in vars(module) if not key.startswith("_")],
            )
        if name.startswith("__"):
            raise AttributeError(name)
        module = importlib.import_module(self._destination)
        value = getattr(module, name)
        obsolete(self.__name__, self._destination)
        return value


def install_legacy_imports() -> None:
    """Register lazy compatibility modules while preserving package exports.

    Returns:
        None. Populates historical names in sys.modules only when not already set.

    Imports the small enums/io packages to ensure cached child imports have valid
    parent attributes. Does not replace class exports such as io.BaudRate with
    modules, change class identity, or install a process-global import hook.
    """
    groups = {
        "": {
            "GXCommon": "common",
            "gxcommon": "common",
            "IGXMedia": "media",
            "igxMedia": "media",
            "igxmedia": "media",
            "IGXMediaListener": "media_listener",
            "igxmedia_listener": "media_listener",
            "MediaStateEventArgs": "media_state_event_args",
            "PropertyChangedEventArgs": "property_changed_event_args",
            "ReceiveEventArgs": "receive_event_args",
            "ReceiveParameters": "receive_parameters",
            "TimeoutException": "timeout_exception",
            "TraceEventArgs": "trace_event_args",
        },
        "enums.": {
            "MediaState": "media_state",
            "TraceLevel": "trace_level",
            "TraceTypes": "trace_types",
        },
        "io.": {
            "BaudRate": "baud_rate",
            "StopBits": "stop_bits",
            "Handshake": "handshake",
            "Parity": "parity",
        },
    }
    aliases = {
        "gurux_common." + group + old: "gurux_common." + group + new
        for group, names in groups.items()
        for old, new in names.items()
    }
    # Cached child modules bypass normal parent-package loading. Ensure the
    # parent attributes exist even when Common was imported before the media.
    for group in ("enums", "io"):
        importlib.import_module("gurux_common." + group)
    for old, new in aliases.items():
        # Pre-register facades: a late import must not replace package.GXCommon
        # or io.BaudRate (classes) with a module of the same historical name.
        sys.modules.setdefault(old, _LegacyModule(old, new))
