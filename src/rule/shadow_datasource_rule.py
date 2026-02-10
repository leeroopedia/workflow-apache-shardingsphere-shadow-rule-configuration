"""
Shadow data source rule (runtime).

Mirrors ShardingSphere's ShadowDataSourceRule, an immutable pairing of a
production data source with its shadow counterpart.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ShadowDataSourceRule:
    """Immutable production-to-shadow data source mapping at runtime.

    Args:
        production_datasource: Name of the production data source.
        shadow_datasource: Name of the shadow data source.
    """

    production_datasource: str
    shadow_datasource: str
