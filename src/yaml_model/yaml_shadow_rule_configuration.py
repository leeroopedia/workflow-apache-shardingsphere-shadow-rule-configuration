"""
Top-level YAML shadow rule configuration model.

Mirrors ShardingSphere's YamlShadowRuleConfiguration, the YAML-layer container
for all shadow data source, table, algorithm, and default algorithm definitions.
Uses maps (keyed by name) rather than collections to match YAML structure.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from src.yaml_model.yaml_shadow_datasource_configuration import YamlShadowDataSourceConfiguration
from src.yaml_model.yaml_shadow_table_configuration import YamlShadowTableConfiguration


@dataclass
class YamlShadowRuleConfiguration:
    """YAML-layer shadow rule configuration.

    In the YAML representation, data sources are a map keyed by logical name,
    algorithms are a map keyed by algorithm name, and tables are a map keyed
    by table name. This differs from the native configuration model where
    data sources are a flat collection.

    Args:
        datasources: Map of logical name to YAML data source config.
        tables: Map of table name to YAML table config.
        shadow_algorithms: Map of algorithm name to algorithm config dict
            (``{"type": ..., "props": ...}``).
        default_shadow_algorithm_name: Optional default algorithm name.
    """

    datasources: Dict[str, YamlShadowDataSourceConfiguration] = field(default_factory=dict)
    tables: Dict[str, YamlShadowTableConfiguration] = field(default_factory=dict)
    shadow_algorithms: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    default_shadow_algorithm_name: Optional[str] = None
