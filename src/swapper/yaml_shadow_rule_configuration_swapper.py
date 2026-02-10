"""
Bidirectional YAML-to-native configuration swapper.

Mirrors ShardingSphere's YamlShadowRuleConfigurationSwapper, which converts between
YamlShadowRuleConfiguration and ShadowRuleConfiguration. During YAML-to-native
conversion, it applies two defaulting rules:

1. If exactly one data source mapping exists and a table has no explicit data source
   names, the single data source name is auto-assigned.
2. If a default shadow algorithm name is set and a table has no explicit algorithm
   names, the default is auto-assigned.
"""

from __future__ import annotations

import logging
from typing import Any, Dict

from src.config.algorithm_configuration import AlgorithmConfiguration
from src.config.shadow_datasource_configuration import ShadowDataSourceConfiguration
from src.config.shadow_rule_configuration import ShadowRuleConfiguration
from src.config.shadow_table_configuration import ShadowTableConfiguration
from src.yaml_model.yaml_shadow_datasource_configuration import YamlShadowDataSourceConfiguration
from src.yaml_model.yaml_shadow_rule_configuration import YamlShadowRuleConfiguration
from src.yaml_model.yaml_shadow_table_configuration import YamlShadowTableConfiguration

logger = logging.getLogger(__name__)


class YamlShadowRuleConfigurationSwapper:
    """Converts between YAML and native shadow rule configuration models.

    This swapper orchestrates three delegate conversions (data sources, tables,
    algorithms) and applies default-injection logic during the YAML-to-native
    direction.

    Example:
        >>> swapper = YamlShadowRuleConfigurationSwapper()
        >>> native_config = swapper.swap_to_object(yaml_config)
    """

    def swap_to_object(self, yaml_config: YamlShadowRuleConfiguration) -> ShadowRuleConfiguration:
        """Convert a YAML shadow rule configuration to a native configuration.

        Args:
            yaml_config: The YAML-layer configuration to convert.

        Returns:
            A fully populated ShadowRuleConfiguration with defaults applied.
        """
        result = ShadowRuleConfiguration()

        # Convert data sources (YAML map -> collection)
        for name, yaml_ds in yaml_config.datasources.items():
            result.datasources.append(
                ShadowDataSourceConfiguration(
                    name=name,
                    production_datasource_name=yaml_ds.production_datasource_name or "",
                    shadow_datasource_name=yaml_ds.shadow_datasource_name or "",
                )
            )
            logger.debug("Converted data source mapping: %s", name)

        # Convert tables
        for table_name, yaml_table in yaml_config.tables.items():
            result.tables[table_name] = ShadowTableConfiguration(
                datasource_names=list(yaml_table.datasource_names),
                shadow_algorithm_names=list(yaml_table.shadow_algorithm_names),
            )

        # Convert algorithms
        for algo_name, algo_dict in yaml_config.shadow_algorithms.items():
            result.shadow_algorithms[algo_name] = self._swap_algorithm(algo_dict)

        # Set default algorithm name
        result.default_shadow_algorithm_name = yaml_config.default_shadow_algorithm_name

        # Apply defaults
        self._set_table_default_shadow_datasource(result)
        self._set_table_default_shadow_algorithm(result)

        logger.info(
            "Swapped YAML config to native: %d data sources, %d tables, %d algorithms",
            len(result.datasources),
            len(result.tables),
            len(result.shadow_algorithms),
        )
        return result

    def swap_to_yaml(self, config: ShadowRuleConfiguration) -> YamlShadowRuleConfiguration:
        """Convert a native shadow rule configuration to a YAML configuration.

        Args:
            config: The native configuration to convert.

        Returns:
            A YamlShadowRuleConfiguration suitable for YAML serialization.
        """
        result = YamlShadowRuleConfiguration()

        # Convert data sources (collection -> YAML map)
        for ds in config.datasources:
            result.datasources[ds.name] = YamlShadowDataSourceConfiguration(
                production_datasource_name=ds.production_datasource_name,
                shadow_datasource_name=ds.shadow_datasource_name,
            )

        # Convert tables
        for table_name, table_config in config.tables.items():
            result.tables[table_name] = YamlShadowTableConfiguration(
                datasource_names=list(table_config.datasource_names),
                shadow_algorithm_names=list(table_config.shadow_algorithm_names),
            )

        # Convert algorithms
        for algo_name, algo_config in config.shadow_algorithms.items():
            result.shadow_algorithms[algo_name] = {
                "type": algo_config.type,
                "props": dict(algo_config.props),
            }

        result.default_shadow_algorithm_name = config.default_shadow_algorithm_name
        return result

    @staticmethod
    def _swap_algorithm(algo_dict: Dict[str, Any]) -> AlgorithmConfiguration:
        """Convert a raw algorithm dictionary to an AlgorithmConfiguration."""
        algo_type = algo_dict.get("type", "")
        props = algo_dict.get("props") or {}
        # Normalize all property values to strings
        str_props = {str(k): str(v) for k, v in props.items()}
        return AlgorithmConfiguration(type=algo_type, props=str_props)

    @staticmethod
    def _set_table_default_shadow_datasource(config: ShadowRuleConfiguration) -> None:
        """Auto-assign the single data source to tables with no explicit assignment.

        If exactly one data source mapping exists, tables that have empty
        ``datasource_names`` automatically receive that data source name.
        """
        if len(config.datasources) != 1:
            return
        default_ds_name = config.datasources[0].name
        for table_name, table_config in config.tables.items():
            if not table_config.datasource_names:
                table_config.datasource_names.append(default_ds_name)
                logger.debug(
                    "Auto-assigned data source '%s' to table '%s'",
                    default_ds_name,
                    table_name,
                )

    @staticmethod
    def _set_table_default_shadow_algorithm(config: ShadowRuleConfiguration) -> None:
        """Auto-assign the default algorithm to tables with no explicit assignment.

        If ``default_shadow_algorithm_name`` is set, tables that have empty
        ``shadow_algorithm_names`` automatically receive the default.
        """
        if not config.default_shadow_algorithm_name:
            return
        for table_name, table_config in config.tables.items():
            if not table_config.shadow_algorithm_names:
                table_config.shadow_algorithm_names.append(config.default_shadow_algorithm_name)
                logger.debug(
                    "Auto-assigned default algorithm '%s' to table '%s'",
                    config.default_shadow_algorithm_name,
                    table_name,
                )
