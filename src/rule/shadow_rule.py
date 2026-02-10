"""
Central shadow rule runtime object.

Mirrors ShardingSphere's ShadowRule, the fully initialized rule object that
manages shadow algorithms, data source mappings, and table rules. This is
the final output of the configuration pipeline.
"""

from __future__ import annotations

import logging
from typing import Collection, Dict, List, Optional

from src.algorithms.hint_shadow_algorithm import HintShadowAlgorithm
from src.algorithms.registry import ShadowAlgorithmRegistry
from src.algorithms.shadow_algorithm import ShadowAlgorithm, ShadowOperationType
from src.config.shadow_rule_configuration import ShadowRuleConfiguration
from src.rule.shadow_algorithm_name_rule import ShadowAlgorithmNameRule
from src.rule.shadow_datasource_rule import ShadowDataSourceRule
from src.rule.shadow_table_rule import ShadowTableRule

logger = logging.getLogger(__name__)


class ShadowRule:
    """Central runtime rule object for shadow database routing.

    Constructed from a validated ``ShadowRuleConfiguration``, this object
    initializes four components:

    1. ``shadow_algorithms`` - Map of algorithm instances loaded via SPI.
    2. ``default_shadow_algorithm`` - Resolved default (nullable).
    3. ``datasource_rules`` - Case-insensitive map of data source mappings.
    4. ``table_rules`` - Case-insensitive map of per-table rules with
       classified hint/column algorithms.

    Args:
        config: A validated ShadowRuleConfiguration.
    """

    def __init__(self, config: ShadowRuleConfiguration) -> None:
        self._config = config

        # Step 1: Load algorithm instances via SPI
        self._shadow_algorithms: Dict[str, ShadowAlgorithm] = {}
        for algo_name, algo_config in config.shadow_algorithms.items():
            self._shadow_algorithms[algo_name] = ShadowAlgorithmRegistry.get_service(
                algo_config.type, algo_config.props
            )
        logger.info("Loaded %d shadow algorithms.", len(self._shadow_algorithms))

        # Step 2: Resolve default algorithm
        self._default_shadow_algorithm: Optional[ShadowAlgorithm] = None
        if config.default_shadow_algorithm_name:
            self._default_shadow_algorithm = self._shadow_algorithms.get(
                config.default_shadow_algorithm_name
            )

        # Step 3: Build data source rules (case-insensitive)
        self._datasource_rules: Dict[str, ShadowDataSourceRule] = {}
        for ds_config in config.datasources:
            self._datasource_rules[ds_config.name.lower()] = ShadowDataSourceRule(
                production_datasource=ds_config.production_datasource_name,
                shadow_datasource=ds_config.shadow_datasource_name,
            )
        logger.info("Initialized %d data source rules.", len(self._datasource_rules))

        # Step 4: Build table rules (case-insensitive) with algorithm classification
        self._table_rules: Dict[str, ShadowTableRule] = {}
        for table_name, table_config in config.tables.items():
            self._table_rules[table_name.lower()] = ShadowTableRule.create(
                table_name=table_name,
                datasource_names=table_config.datasource_names,
                algorithm_names=table_config.shadow_algorithm_names,
                algorithms=self._shadow_algorithms,
            )
        logger.info("Initialized %d table rules.", len(self._table_rules))

    @property
    def configuration(self) -> ShadowRuleConfiguration:
        """The original configuration used to build this rule."""
        return self._config

    @property
    def shadow_algorithms(self) -> Dict[str, ShadowAlgorithm]:
        """Map of algorithm name to loaded algorithm instance."""
        return dict(self._shadow_algorithms)

    @property
    def default_shadow_algorithm(self) -> Optional[ShadowAlgorithm]:
        """The default shadow algorithm, or None if not configured."""
        return self._default_shadow_algorithm

    @property
    def datasource_rules(self) -> Dict[str, ShadowDataSourceRule]:
        """Map of logical name to data source rule (case-insensitive keys)."""
        return dict(self._datasource_rules)

    @property
    def table_rules(self) -> Dict[str, ShadowTableRule]:
        """Map of table name to table rule (case-insensitive keys)."""
        return dict(self._table_rules)

    def filter_shadow_tables(self, table_names: Collection[str]) -> List[str]:
        """Filter a list of table names to only those with shadow rules.

        Args:
            table_names: Table names to filter.

        Returns:
            List of table names that have shadow rules configured.
        """
        return [t for t in table_names if t.lower() in self._table_rules]

    def get_all_shadow_table_names(self) -> List[str]:
        """Return all configured shadow table names."""
        return [rule.name for rule in self._table_rules.values()]

    def get_all_hint_shadow_algorithms(self) -> Dict[str, ShadowAlgorithm]:
        """Return all hint-based shadow algorithms."""
        return {
            name: algo
            for name, algo in self._shadow_algorithms.items()
            if isinstance(algo, HintShadowAlgorithm)
        }

    def get_hint_shadow_algorithms(self, table_name: str) -> Dict[str, ShadowAlgorithm]:
        """Return hint algorithms for a specific table.

        Args:
            table_name: The table name to look up.

        Returns:
            Map of algorithm name to instance for hint algorithms on this table.
        """
        table_rule = self._table_rules.get(table_name.lower())
        if table_rule is None:
            return {}
        return {
            name: self._shadow_algorithms[name]
            for name in table_rule.hint_shadow_algorithm_names
            if name in self._shadow_algorithms
        }

    def get_column_shadow_algorithms(
        self,
        operation_type: ShadowOperationType,
        table_name: str,
        column_name: str,
    ) -> Dict[str, ShadowAlgorithm]:
        """Return column algorithms for a specific table, operation, and column.

        Args:
            operation_type: The SQL operation type.
            table_name: The table name.
            column_name: The shadow column name.

        Returns:
            Map of algorithm name to instance for matching column algorithms.
        """
        table_rule = self._table_rules.get(table_name.lower())
        if table_rule is None:
            return {}
        algo_name_rules: List[ShadowAlgorithmNameRule] = table_rule.column_shadow_algorithm_names.get(
            operation_type, []
        )
        return {
            rule.shadow_algorithm_name: self._shadow_algorithms[rule.shadow_algorithm_name]
            for rule in algo_name_rules
            if rule.shadow_column_name == column_name
            and rule.shadow_algorithm_name in self._shadow_algorithms
        }

    def get_shadow_datasource_mappings(self, table_name: str) -> Dict[str, str]:
        """Return production-to-shadow data source mappings for a specific table.

        Args:
            table_name: The table name.

        Returns:
            Map of production data source name to shadow data source name.
        """
        table_rule = self._table_rules.get(table_name.lower())
        if table_rule is None:
            return {}
        result: Dict[str, str] = {}
        for ds_name in table_rule.datasource_names:
            ds_rule = self._datasource_rules.get(ds_name.lower())
            if ds_rule is not None:
                result[ds_rule.production_datasource] = ds_rule.shadow_datasource
        return result

    def get_all_shadow_datasource_mappings(self) -> Dict[str, str]:
        """Return all production-to-shadow data source mappings."""
        return {
            rule.production_datasource: rule.shadow_datasource
            for rule in self._datasource_rules.values()
        }

    def find_production_datasource_name(self, logic_datasource_name: str) -> Optional[str]:
        """Look up the production data source name for a logical data source.

        Args:
            logic_datasource_name: The logical data source name to look up.

        Returns:
            The production data source name, or None if not found.
        """
        ds_rule = self._datasource_rules.get(logic_datasource_name.lower())
        return ds_rule.production_datasource if ds_rule else None

    def __repr__(self) -> str:
        return (
            f"ShadowRule(algorithms={len(self._shadow_algorithms)}, "
            f"datasources={len(self._datasource_rules)}, "
            f"tables={len(self._table_rules)})"
        )
