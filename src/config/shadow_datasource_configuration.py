"""
Shadow data source configuration model.

Mirrors ShardingSphere's ShadowDataSourceConfiguration, which defines a 1:1
mapping between a production data source and its shadow counterpart.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ShadowDataSourceConfiguration:
    """Immutable production-to-shadow data source mapping.

    Args:
        name: Logical identifier for this data source mapping.
        production_datasource_name: Name of the production data source.
        shadow_datasource_name: Name of the shadow (test) data source.
    """

    name: str
    production_datasource_name: str
    shadow_datasource_name: str
