See An [Gurux](http://www.gurux.org/ "Gurux") for an overview.

Join the Gurux Community or follow [@Gurux](https://twitter.com/guruxorg "@Gurux") for project updates.

gurux.common.python package implements interfaces that are needed for Gurux Media components and Gurux Device Framework. 
Purpose of Gurux Device Framework is help you to read your devices, meters and sensors easier.

For more info check out [Gurux](http://www.gurux.org/ "Gurux").

We are updating documentation on Gurux web page. 

If you have problems you can ask your questions in Gurux [Forum](http://www.gurux.org/forum).

You can get source codes from http://www.github.com/gurux or intall package: 

```python
pip install gurux-common
```

Python 3.8 or later is required.

### Naming and compatibility

Modules and members use PEP 8 names. Classes retain their existing CapWords
names, including the Gurux `GX` prefix. Use, for example:

```python
from gurux_common import GXCommon, ReceiveParameters, GXSynchronousMediaBase
from gurux_common.enums import TraceLevel

args = ReceiveParameters()
args.wait_time = 1000  # milliseconds; -1 waits indefinitely, 0 polls
args.eop = b"\r\n"
buffer = GXSynchronousMediaBase()
buffer.append_data(b"reply\r\n")
assert buffer.receive(args)
print(GXCommon.to_hex(args.reply))
```

Canonical modules include `common`, `media`, `media_listener`,
`receive_parameters`, `enums.trace_level` and `io.baud_rate`. Importing classes
from `gurux_common`, `gurux_common.enums` and `gurux_common.io` is supported.
Historical module spellings are deprecated compatibility facades; accessing
their exports emits `DeprecationWarning`. They refer to the same classes.

Old members such as `toHex()`, `getName()`, `onReceived()`, `waitTime`, `allData`
and `senderInformation` remain available, emit `DeprecationWarning`, and forward
to their snake_case counterparts. Old constructor keywords `traceType` and
`senderInfo` are also accepted with warnings. Existing media and listener
subclasses implementing camelCase methods remain usable by the modern API.
Warnings can be enabled with `python -Wd`. No removal version is scheduled.

### Shared receive buffer

Each media connection owns a separate `GXSynchronousMediaBase` instance.
Serial and network transports can reuse the implementation by forwarding
received bytes to `append_data()`, failures to `set_exception()`, and lifecycle
changes to `open()` / `close()`. This package does not replace the copies in
existing transport packages automatically.

The buffer supports blocking `receive(args)` and nonblocking
`await receive_async(args)` using the same owned storage. Async waiting does
not occupy a worker thread. Producers may run on transport threads; readers
are serialized across blocking and async calls. The unread byte limit defaults
to 16 MiB; exceeding it raises `BufferError` without discarding data.

`count` is the minimum packet length including the EOP. A byte string or list
of integers is one EOP pattern; a sequence such as `(b"\r\n", b"!")` supplies
alternatives, and the earliest ending match wins. `peek` retains returned
bytes. With `all_data`, timeout may append partial data to `reply` while
returning `False`. Successful receives reset `count` to zero. Replies are
bytearrays by default; an existing bytes, bytearray or UTF-8 string reply is
accumulated without changing its type.

Cancellation and ordinary timeout preserve unread data. Close and reset wake
pending receivers with `False`. Reopening clears buffered data and errors;
receivers belonging to the previous connection cannot consume new bytes.
`append_data(data, index, count)` interprets count as a length.

### Async media

`IGXAsyncMedia` is a separate abstract async contract rather than inheriting
blocking operations with conflicting names. Transport implementations supply
async `open`, `close`, `send`, `receive`, and an async context manager returned
by `begin_synchronous()`. Python task cancellation replaces C# cancellation
tokens. A concrete transport is required; this package supplies the interface
and buffer, not serial or socket I/O implementations.

```python
async def exchange(media, request):
    args = ReceiveParameters()
    args.eop = b"\r\n"
    args.wait_time = 1000
    async with media:
        async with media.begin_synchronous():
            await media.send(request)
            if not await media.receive(args):
                raise TimeoutError("No complete reply")
    return args.reply
```

The request/reply context must enable buffering before send and serialize the
entire exchange. Serializing receives alone cannot associate concurrent requests
with their replies. Thread locks must not be held across an `await`.

Run tests with `python -m unittest discover -s tests -v`.

### Documentation, licensing and translations

The complete [API migration table](docs/api-migration.md) lists historical names,
canonical replacements and compatibility limitations. Public contracts document
thread ownership, blocking, timeouts and cancellation alongside type hints.

Source headers identify the GPL-2.0-only or separately agreed commercial license.
`LICENSE` retains the GPL version 2 text. `LICENSES/LicenseRef-Gurux-Commercial`
contains Gurux's existing commercial-license reference, without granting a license
or defining new commercial terms. Both files are included in distributions.

Errors and deprecation warnings use package-local gettext catalogs. English is
the fallback; a Finnish catalog is included. Language selection follows gettext's
`LANGUAGE`, `LC_ALL`, `LC_MESSAGES` and `LANG` environment variables at the first
message lookup. The library does not install a global `_` or change process locale.
Set the environment before first use, for example `LANGUAGE=fi` in a Unix shell
or `$env:LANGUAGE = 'fi'` in PowerShell.

Run `python tools/update_translations.py` after changing messages to update the
POT template and compile PO catalogs to MO. Use `--check` to verify freshness.
The dependency-free tool validates named placeholders and excludes fuzzy entries;
it supports singular messages without contexts and rejects unsupported directives.
Templates, source translations and compiled catalogs ship in wheels and sdists.


### Shared transport implementation

GXMediaBase provides listener dispatch, byte counters, XML and JSON settings,
transaction ownership and reply framing for GXNet and GXSerial. Use
get_validation_errors() for a list of GXValidationError records or validate()
to raise the first error. A server listener can reject a connection by setting
the ConnectionEventArgs.accept field to False.

Both transports support open_async(), send_async(), receive_async() and
close_async(). Use as_async() for the IGXAsyncMedia interface shown above.
A local close wakes waiters. Peer EOF permits complete buffered replies to drain.
Reopening always creates a fresh session.

GXCommon.get_parameters(args, optstring) returns GXCmdParameter records.
GXCommon.to_hex(data, add_space=True, index=0, count=None) formats a byte range
without a trailing separator. Omitting all optional arguments preserves the
historical log format. hex_to_bytes accepts hyphens and Python whitespace.

Run tools/update_translations.py with --package and the path to the gurux_net
or gurux_serial source directory to update each transport catalog independently.
