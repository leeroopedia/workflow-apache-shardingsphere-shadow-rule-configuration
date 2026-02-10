"""
Five-stage shadow rule configuration validator.

Mirrors ShardingSphere's ShadowRuleConfigurationChecker, which performs comprehensive
validation of a ShadowRuleConfiguration before it is used to build a ShadowRule.

Validation stages:
1. Algorithm SPI validation - all algorithm types must be loadable.
2. Default algorithm validation - if set, must be SQL_HINT type.
3. Data source existence - production and shadow data sources must exist.
4. Table-to-data-source reference validation.
5. Table-to-algorithm reference validation.
"""

from __future__ import annotations

import logging
from typing import Dict, Optional, Set

from src.algorithms.hint_shadow_algorithm import HintShadowAlgorithm
from src.algorithms.registry import ShadowAlgorithmRegistry
from src.config.shadow_rule_configuration import ShadowRuleConfiguration

logger = logging.getLogger(__name__)


class ShadowRuleConfigurationError(Exception):
    """Base exception for shadow rule configuration validation errors."""


class MissingRequiredAlgorithmError(ShadowRuleConfigurationError):
    """Raised when a required algorithm is not found."""


class MissingRequiredDataSourceError(ShadowRuleConfigurationError):
    """Raised when a required data source is not found."""


class InvalidDefaultAlgorithmError(ShadowRuleConfigurationError):
    """Raised when the default algorithm is not of type SQL_HINT."""


class DataSourceMappingNotFoundError(ShadowRuleConfigurationError):
    """Raised when a table references a non-existent data source mapping."""


class ShadowRuleConfigurationChecker:
    """Validates a ShadowRuleConfiguration through a five-stage pipeline.

    This checker mirrors ShardingSphere's ShadowRuleConfigurationChecker and
    ensures configuration completeness and correctness before rule construction.

    Example:
        >>> checker = ShadowRuleConfigurationChecker()
        >>> checker.check("my_db", config, available_datasources={"ds_prod", "ds_shadow"})
    """

    def check(
        self,
        database_name: str,
        config: ShadowRuleConfiguration,
        available_datasources: Optional[Set[str]] = None,
    ) -> None:
        """Execute the full five-stage validation pipeline.

        Args:
            database_name: Name of the database (used in error messages).
            config: The shadow rule configuration to validate.
            available_datasources: Set of available data source names in the database.
                If ``None``, data source existence checks are skipped.

        Raises:
            ShadowRuleConfigurationError: If any validation stage fails.
        """
        logger.info("Validating shadow rule configuration for database '%s'...", database_name)

        self._check_shadow_algorithms(database_name, config)
        self._check_default_shadow_algorithm(database_name, config)
        if available_datasources is not None:
            self._check_datasources(database_name, config, available_datasources)
        self._check_shadow_table_datasource_refs(database_name, config)
        self._check_shadow_table_algorithm_refs(database_name, config)

        logger.info("Shadow rule configuration validation passed for database '%s'.", database_name)

    def is_empty(self, config: ShadowRuleConfiguration) -> bool:
        """Check if the configuration is effectively empty.

        Mirrors ShadowRuleConfigurationEmptyChecker.isEmpty().

        Args:
            config: The configuration to check.

        Returns:
            True if data sources or tables are empty.
        """
        return not config.datasources or not config.tables

    def _check_shadow_algorithms(
        self, database_name: str, config: ShadowRuleConfiguration
    ) -> None:
        """Stage 1: Verify all algorithm types are loadable via the SPI registry."""
        for algo_name, algo_config in config.shadow_algorithms.items():
            try:
                ShadowAlgorithmRegistry.check_service(algo_config.type, algo_config.props)
            except ValueError as exc:
                raise MissingRequiredAlgorithmError(
                    f"[{database_name}] Shadow algorithm '{algo_name}' has unsupported "
                    f"type '{algo_config.type}': {exc}"
                ) from exc
        logger.debug("Stage 1 passed: all %d algorithms are valid.", len(config.shadow_algorithms))

    def _check_default_shadow_algorithm(
        self, database_name: str, config: ShadowRuleConfiguration
    ) -> None:
        """Stage 2: If default algorithm is set, verify it exists and is SQL_HINT type."""
        if config.default_shadow_algorithm_name is None:
            return

        algo_config = config.shadow_algorithms.get(config.default_shadow_algorithm_name)
        if algo_config is None:
            raise MissingRequiredAlgorithmError(
                f"[{database_name}] Default shadow algorithm "
                f"'{config.default_shadow_algorithm_name}' not found in declared algorithms."
            )

        algo_instance = ShadowAlgorithmRegistry.get_service(algo_config.type, algo_config.props)
        if not isinstance(algo_instance, HintShadowAlgorithm):
            raise InvalidDefaultAlgorithmError(
                f"[{database_name}] Default shadow algorithm "
                f"'{config.default_shadow_algorithm_name}' must be of type SQL_HINT, "
                f"but found type '{algo_config.type}'."
            )
        logger.debug("Stage 2 passed: default algorithm is valid SQL_HINT type.")

    def _check_datasources(
        self,
        database_name: str,
        config: ShadowRuleConfiguration,
        available_datasources: Set[str],
    ) -> None:
        """Stage 3: Verify production and shadow data source names exist."""
        for ds in config.datasources:
            if ds.production_datasource_name not in available_datasources:
                raise MissingRequiredDataSourceError(
                    f"[{database_name}] Production data source "
                    f"'{ds.production_datasource_name}' not found. "
                    f"Available: {sorted(available_datasources)}"
                )
            if ds.shadow_datasource_name not in available_datasources:
                raise MissingRequiredDataSourceError(
                    f"[{database_name}] Shadow data source "
                    f"'{ds.shadow_datasource_name}' not found. "
                    f"Available: {sorted(available_datasources)}"
                )
        logger.debug("Stage 3 passed: all data sources exist.")

    def _check_shadow_table_datasource_refs(
        self, database_name: str, config: ShadowRuleConfiguration
    ) -> None:
        """Stage 4: Verify table data source references exist in declared data sources."""
        declared_ds_names: Dict[str, bool] = {ds.name: True for ds in config.datasources}
        for table_name, table_config in config.tables.items():
            for ds_name in table_config.datasource_names:
                if ds_name not in declared_ds_names:
                    raise DataSourceMappingNotFoundError(
                        f"[{database_name}] Table '{table_name}' references data source "
                        f"mapping '{ds_name}' which is not declared. "
                        f"Declared: {sorted(declared_ds_names.keys())}"
                    )
        logger.debug("Stage 4 passed: all table data source references are valid.")

    def _check_shadow_table_algorithm_refs(
        self, database_name: str, config: ShadowRuleConfiguration
    ) -> None:
        """Stage 5: Verify table algorithm references exist in declared algorithms."""
        for table_name, table_config in config.tables.items():
            if not table_config.shadow_algorithm_names:
                raise MissingRequiredAlgorithmError(
                    f"[{database_name}] Table '{table_name}' has no shadow algorithms assigned."
                )
            for algo_name in table_config.shadow_algorithm_names:
                if algo_name not in config.shadow_algorithms:
                    raise MissingRequiredAlgorithmError(
                        f"[{database_name}] Table '{table_name}' references algorithm "
                        f"'{algo_name}' which is not declared. "
                        f"Declared: {sorted(config.shadow_algorithms.keys())}"
                    )
        logger.debug("Stage 5 passed: all table algorithm references are valid.")
