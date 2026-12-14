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

"""Package-local gettext lookup with lazy loading and English fallback.

Language selection follows LANGUAGE, LC_ALL, LC_MESSAGES and LANG, as defined
by gettext. The first lookup caches the selected catalog for this process.
No process-global gettext installation or locale change is performed.
"""

from functools import lru_cache
import gettext as _gettext
from pathlib import Path

LOCALE_DIRECTORY = str(Path(__file__).with_name("locale"))
"""Directory containing this distribution's gettext catalogs."""


@lru_cache(maxsize=1)
def _translation() -> _gettext.NullTranslations:
    """Load and cache the environment-selected catalog or English fallback.

    Returns:
        A gettext translation object; missing catalogs use their message IDs.
    """
    return _gettext.translation("gurux_common", LOCALE_DIRECTORY, fallback=True)


def gettext(message: str) -> str:
    """Translate a complete message using the package catalog.

    Args:
        message: English message ID, before named-placeholder substitution.

    Returns:
        The translated template, or message unchanged when unavailable.
    """
    return _translation().gettext(message)
