"""
YAML shadow table configuration model.

Mirrors ShardingSphere's YamlShadowTableConfiguration, holding collections of
data source names and shadow algorithm names as they appear in YAML.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class YamlShadowTableConfiguration:
    """YAML representation of per-table shadow configuration.

    Args:
        datasource_names: List of data source mapping names applicable to this table.
        shadow_algorithm_names: List of algorithm names for shadow determination.
    """

    datasource_names: List[str] = field(default_factory=list)
    shadow_algorithm_names: List[str] = field(default_factory=list)
