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

"""Media property-change notification data."""

from typing import Optional


class PropertyChangedEventArgs:
    """Provides data for the PropertyChanged event.

    Attributes:
        name: Changed setting identifier, or None when unspecified.

    """

    name: Optional[str]
    # pylint: disable=too-few-public-methods

    def __init__(self, name: str = None) -> None:
        """Store the name of a changed media setting.

        Args:
            name: Property identifier, or None when no property was specified.
        """
        ###Name of changed property.
        self.name = name

    def __str__(self) -> str:
        """Return the changed property identifier.

        Returns:
            name unchanged, which must be a string when str(event) is called.
        """
        return self.name


__all__ = ["PropertyChangedEventArgs"]
