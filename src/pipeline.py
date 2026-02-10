"""
Shadow Rule Configuration Pipeline - end-to-end orchestrator.

Implements the complete six-stage pipeline from YAML file loading through
to ShadowRule construction:

1. Load YAML file
2. Deserialize to YamlShadowRuleConfiguration
3. Swap to native ShadowRuleConfiguration
4. Validate configuration
5. Build ShadowRule
6. Return initialized runtime rule
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, Optional, Set

import yaml

from src.checker.shadow_rule_configuration_checker import ShadowRuleConfigurationChecker
from src.config.shadow_rule_configuration import ShadowRuleConfiguration
from src.rule.shadow_rule import ShadowRule
from src.rule.shadow_rule_builder import ShadowRuleBuilder
from src.swapper.yaml_shadow_rule_configuration_swapper import YamlShadowRuleConfigurationSwapper
from src.yaml_model.yaml_shadow_datasource_configuration import YamlShadowDataSourceConfiguration
from src.yaml_model.yaml_shadow_rule_configuration import YamlShadowRuleConfiguration
from src.yaml_model.yaml_shadow_table_configuration import YamlShadowTableConfiguration

logger = logging.getLogger(__name__)


class ShadowRuleConfigurationPipeline:
    """Orchestrates the end-to-end shadow rule configuration pipeline.

    This is the main entry point for processing a shadow rule YAML configuration
    into a fully operational ShadowRule runtime object.

    Example:
        >>> pipeline = ShadowRuleConfigurationPipeline()
        >>> rule = pipeline.execute("config/shadow_rule.yaml")
        >>> print(rule.get_all_shadow_table_names())
    """

    def __init__(self) -> None:
        self._swapper = YamlShadowRuleConfigurationSwapper()
        self._checker = ShadowRuleConfigurationChecker()
        self._builder = ShadowRuleBuilder()

    def execute(
        self,
        yaml_path: str,
        database_name: str = "default",
        available_datasources: Optional[Set[str]] = None,
    ) -> ShadowRule:
        """Execute the full six-stage configuration pipeline.

        Args:
            yaml_path: Path to the YAML configuration file.
            database_name: Database name for validation error messages.
            available_datasources: Available data source names for existence checks.

        Returns:
            A fully initialized ShadowRule ready for query routing.

        Raises:
            FileNotFoundError: If the YAML file does not exist.
            yaml.YAMLError: If the YAML is malformed.
            ShadowRuleConfigurationError: If validation fails.
        """
        logger.info("=== Shadow Rule Configuration Pipeline ===")

        # Stage 1: Load YAML file
        logger.info("Stage 1/6: Loading YAML configuration from '%s'...", yaml_path)
        raw_yaml = self._load_yaml(yaml_path)

        # Stage 2: Deserialize to YAML model
        logger.info("Stage 2/6: Deserializing to YamlShadowRuleConfiguration...")
        yaml_config = self._deserialize(raw_yaml)

        # Stage 3: Swap to native configuration
        logger.info("Stage 3/6: Converting YAML model to native configuration...")
        native_config = self._swapper.swap_to_object(yaml_config)

        # Stage 4: Validate configuration
        logger.info("Stage 4/6: Validating configuration...")
        if self._checker.is_empty(native_config):
            raise ValueError("Shadow rule configuration is empty (no data sources or tables).")
        self._checker.check(database_name, native_config, available_datasources)

        # Stage 5: Build ShadowRule
        logger.info("Stage 5/6: Building ShadowRule...")
        rule = self._builder.build(native_config)

        # Stage 6: Report completion
        logger.info("Stage 6/6: Initialization complete.")
        logger.info(
            "Shadow rule ready: %d algorithms, %d data source mappings, %d table rules",
            len(rule.shadow_algorithms),
            len(rule.datasource_rules),
            len(rule.table_rules),
        )
        return rule

    def execute_from_dict(
        self,
        config_dict: Dict[str, Any],
        database_name: str = "default",
        available_datasources: Optional[Set[str]] = None,
    ) -> ShadowRule:
        """Execute the pipeline from a pre-parsed configuration dictionary.

        Args:
            config_dict: The shadow rule configuration as a dictionary.
            database_name: Database name for validation error messages.
            available_datasources: Available data source names.

        Returns:
            A fully initialized ShadowRule.
        """
        logger.info("=== Shadow Rule Configuration Pipeline (from dict) ===")

        # Stage 2: Deserialize
        yaml_config = self._deserialize(config_dict)

        # Stage 3: Swap
        native_config = self._swapper.swap_to_object(yaml_config)

        # Stage 4: Validate
        if self._checker.is_empty(native_config):
            raise ValueError("Shadow rule configuration is empty.")
        self._checker.check(database_name, native_config, available_datasources)

        # Stage 5: Build
        rule = self._builder.build(native_config)

        logger.info("Shadow rule built from dict: %s", rule)
        return rule

    @staticmethod
    def _load_yaml(yaml_path: str) -> Dict[str, Any]:
        """Load and parse a YAML file.

        Args:
            yaml_path: Path to the YAML file.

        Returns:
            Parsed YAML content as a dictionary.
        """
        path = Path(yaml_path)
        if not path.exists():
            raise FileNotFoundError(f"YAML configuration file not found: {yaml_path}")

        with open(path, "r", encoding="utf-8") as f:
            content = yaml.safe_load(f)

        if not isinstance(content, dict):
            raise ValueError(f"Expected YAML dictionary, got {type(content).__name__}")

        # Extract the shadow rule section from the rules list if present
        shadow_config = content
        if "rules" in content:
            for rule_entry in content["rules"]:
                if isinstance(rule_entry, dict) and "SHADOW" in rule_entry:
                    shadow_config = rule_entry["SHADOW"]
                    break
                # Also handle the flat dict format
                if isinstance(rule_entry, dict) and "dataSources" in rule_entry:
                    shadow_config = rule_entry
                    break

        return shadow_config

    @staticmethod
    def _deserialize(raw: Dict[str, Any]) -> YamlShadowRuleConfiguration:
        """Deserialize a raw dictionary into a YamlShadowRuleConfiguration.

        Args:
            raw: Raw YAML dictionary.

        Returns:
            A populated YamlShadowRuleConfiguration.
        """
        yaml_config = YamlShadowRuleConfiguration()

        # Parse data sources
        raw_datasources = raw.get("dataSources") or raw.get("datasources") or {}
        for ds_name, ds_value in raw_datasources.items():
            if isinstance(ds_value, dict):
                yaml_config.datasources[ds_name] = YamlShadowDataSourceConfiguration(
                    production_datasource_name=ds_value.get("productionDataSourceName")
                    or ds_value.get("production_datasource_name", ""),
                    shadow_datasource_name=ds_value.get("shadowDataSourceName")
                    or ds_value.get("shadow_datasource_name", ""),
                )

        # Parse tables
        raw_tables = raw.get("tables") or {}
        for table_name, table_value in raw_tables.items():
            if isinstance(table_value, dict):
                yaml_config.tables[table_name] = YamlShadowTableConfiguration(
                    datasource_names=list(
                        table_value.get("dataSourceNames")
                        or table_value.get("datasource_names")
                        or []
                    ),
                    shadow_algorithm_names=list(
                        table_value.get("shadowAlgorithmNames")
                        or table_value.get("shadow_algorithm_names")
                        or []
                    ),
                )

        # Parse algorithms
        raw_algos = raw.get("shadowAlgorithms") or raw.get("shadow_algorithms") or {}
        for algo_name, algo_value in raw_algos.items():
            if isinstance(algo_value, dict):
                yaml_config.shadow_algorithms[algo_name] = algo_value

        # Parse default algorithm name
        yaml_config.default_shadow_algorithm_name = (
            raw.get("defaultShadowAlgorithmName")
            or raw.get("default_shadow_algorithm_name")
        )

        logger.debug(
            "Deserialized YAML: %d datasources, %d tables, %d algorithms",
            len(yaml_config.datasources),
            len(yaml_config.tables),
            len(yaml_config.shadow_algorithms),
        )
        return yaml_config
