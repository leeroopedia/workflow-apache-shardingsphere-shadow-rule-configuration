"""
YAML shadow data source configuration model.

Mirrors ShardingSphere's YamlShadowDataSourceConfiguration, holding the production
and shadow data source name fields as they appear in a YAML configuration file.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class YamlShadowDataSourceConfiguration:
    """YAML representation of a shadow data source mapping.

    Args:
        production_datasource_name: Name of the production data source.
        shadow_datasource_name: Name of the shadow data source.
    """

    production_datasource_name: Optional[str] = None
    shadow_datasource_name: Optional[str] = None
