"""
Top-level shadow rule configuration model.

Mirrors ShardingSphere's ShadowRuleConfiguration, the container holding all
shadow data source mappings, table configurations, algorithm definitions, and
the optional default algorithm name.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from src.config.algorithm_configuration import AlgorithmConfiguration
from src.config.shadow_datasource_configuration import ShadowDataSourceConfiguration
from src.config.shadow_table_configuration import ShadowTableConfiguration


@dataclass
class ShadowRuleConfiguration:
    """Top-level shadow rule configuration container.

    Args:
        datasources: Collection of shadow data source mappings.
        tables: Map of table name to per-table shadow configuration.
        shadow_algorithms: Map of algorithm name to algorithm configuration.
        default_shadow_algorithm_name: Optional fallback algorithm name (must be SQL_HINT type).
    """

    datasources: List[ShadowDataSourceConfiguration] = field(default_factory=list)
    tables: Dict[str, ShadowTableConfiguration] = field(default_factory=dict)
    shadow_algorithms: Dict[str, AlgorithmConfiguration] = field(default_factory=dict)
    default_shadow_algorithm_name: Optional[str] = None
