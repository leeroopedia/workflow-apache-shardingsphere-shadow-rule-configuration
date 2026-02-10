"""Tests for the shadow rule configuration pipeline."""

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.algorithms.registry import ShadowAlgorithmRegistry
from src.checker.shadow_rule_configuration_checker import (
    MissingRequiredAlgorithmError,
    MissingRequiredDataSourceError,
    InvalidDefaultAlgorithmError,
    DataSourceMappingNotFoundError,
    ShadowRuleConfigurationChecker,
)
from src.config import (
    AlgorithmConfiguration,
    ShadowDataSourceConfiguration,
    ShadowRuleConfiguration,
    ShadowTableConfiguration,
)
from src.pipeline import ShadowRuleConfigurationPipeline
from src.rule.shadow_rule import ShadowRule
from src.rule.shadow_rule_builder import ShadowRuleBuilder
from src.swapper.yaml_shadow_rule_configuration_swapper import YamlShadowRuleConfigurationSwapper
from src.yaml_model.yaml_shadow_datasource_configuration import YamlShadowDataSourceConfiguration
from src.yaml_model.yaml_shadow_rule_configuration import YamlShadowRuleConfiguration
from src.yaml_model.yaml_shadow_table_configuration import YamlShadowTableConfiguration


class TestAlgorithmRegistry:
    """Tests for the SPI-style algorithm registry."""

    def test_load_sql_hint_algorithm(self) -> None:
        algo = ShadowAlgorithmRegistry.get_service("SQL_HINT")
        assert algo.get_type() == "SQL_HINT"

    def test_load_value_match_algorithm(self) -> None:
        algo = ShadowAlgorithmRegistry.get_service(
            "VALUE_MATCH", {"operation": "insert", "column": "id", "value": "1"}
        )
        assert algo.get_type() == "VALUE_MATCH"

    def test_unsupported_type_raises(self) -> None:
        with pytest.raises(ValueError, match="Unsupported"):
            ShadowAlgorithmRegistry.get_service("NONEXISTENT")

    def test_hint_algorithm_is_shadow(self) -> None:
        algo = ShadowAlgorithmRegistry.get_service("SQL_HINT")
        assert algo.is_shadow(use_shadow=True) is True
        assert algo.is_shadow(use_shadow=False) is False

    def test_column_algorithm_is_shadow(self) -> None:
        algo = ShadowAlgorithmRegistry.get_service(
            "VALUE_MATCH", {"operation": "insert", "column": "user_id", "value": "0"}
        )
        assert algo.is_shadow(column_value="0") is True
        assert algo.is_shadow(column_value="99") is False


class TestSwapper:
    """Tests for the YAML-to-native configuration swapper."""

    def test_swap_to_object(self) -> None:
        yaml_config = YamlShadowRuleConfiguration(
            datasources={
                "shadow-ds": YamlShadowDataSourceConfiguration(
                    production_datasource_name="ds_prod",
                    shadow_datasource_name="ds_shadow",
                )
            },
            tables={
                "t_order": YamlShadowTableConfiguration(
                    datasource_names=["shadow-ds"],
                    shadow_algorithm_names=["hint-algo"],
                )
            },
            shadow_algorithms={"hint-algo": {"type": "SQL_HINT"}},
            default_shadow_algorithm_name="hint-algo",
        )

        swapper = YamlShadowRuleConfigurationSwapper()
        config = swapper.swap_to_object(yaml_config)

        assert len(config.datasources) == 1
        assert config.datasources[0].name == "shadow-ds"
        assert "t_order" in config.tables
        assert "hint-algo" in config.shadow_algorithms
        assert config.default_shadow_algorithm_name == "hint-algo"

    def test_auto_assign_single_datasource(self) -> None:
        yaml_config = YamlShadowRuleConfiguration(
            datasources={
                "only-ds": YamlShadowDataSourceConfiguration(
                    production_datasource_name="prod",
                    shadow_datasource_name="shadow",
                )
            },
            tables={"t_user": YamlShadowTableConfiguration()},
            shadow_algorithms={"algo": {"type": "SQL_HINT"}},
            default_shadow_algorithm_name="algo",
        )

        swapper = YamlShadowRuleConfigurationSwapper()
        config = swapper.swap_to_object(yaml_config)

        assert "only-ds" in config.tables["t_user"].datasource_names

    def test_auto_assign_default_algorithm(self) -> None:
        yaml_config = YamlShadowRuleConfiguration(
            datasources={
                "ds": YamlShadowDataSourceConfiguration(
                    production_datasource_name="prod",
                    shadow_datasource_name="shadow",
                )
            },
            tables={"t_user": YamlShadowTableConfiguration(datasource_names=["ds"])},
            shadow_algorithms={"default-algo": {"type": "SQL_HINT"}},
            default_shadow_algorithm_name="default-algo",
        )

        swapper = YamlShadowRuleConfigurationSwapper()
        config = swapper.swap_to_object(yaml_config)

        assert "default-algo" in config.tables["t_user"].shadow_algorithm_names

    def test_round_trip(self) -> None:
        original = ShadowRuleConfiguration(
            datasources=[
                ShadowDataSourceConfiguration("ds1", "prod1", "shadow1"),
            ],
            tables={"t1": ShadowTableConfiguration(["ds1"], ["algo1"])},
            shadow_algorithms={"algo1": AlgorithmConfiguration("SQL_HINT")},
            default_shadow_algorithm_name="algo1",
        )

        swapper = YamlShadowRuleConfigurationSwapper()
        yaml_config = swapper.swap_to_yaml(original)
        restored = swapper.swap_to_object(yaml_config)

        assert len(restored.datasources) == 1
        assert restored.datasources[0].name == "ds1"


class TestChecker:
    """Tests for the five-stage configuration validator."""

    def _make_valid_config(self) -> ShadowRuleConfiguration:
        return ShadowRuleConfiguration(
            datasources=[
                ShadowDataSourceConfiguration("shadow-ds", "ds_prod", "ds_shadow"),
            ],
            tables={
                "t_order": ShadowTableConfiguration(
                    datasource_names=["shadow-ds"],
                    shadow_algorithm_names=["hint-algo"],
                ),
            },
            shadow_algorithms={
                "hint-algo": AlgorithmConfiguration("SQL_HINT"),
            },
            default_shadow_algorithm_name="hint-algo",
        )

    def test_valid_config_passes(self) -> None:
        checker = ShadowRuleConfigurationChecker()
        config = self._make_valid_config()
        checker.check("test_db", config)

    def test_invalid_algorithm_type_fails(self) -> None:
        checker = ShadowRuleConfigurationChecker()
        config = self._make_valid_config()
        config.shadow_algorithms["bad"] = AlgorithmConfiguration("UNKNOWN_TYPE")
        config.tables["t_order"].shadow_algorithm_names.append("bad")

        with pytest.raises(MissingRequiredAlgorithmError, match="UNKNOWN_TYPE"):
            checker.check("test_db", config)

    def test_missing_default_algorithm_fails(self) -> None:
        checker = ShadowRuleConfigurationChecker()
        config = self._make_valid_config()
        config.default_shadow_algorithm_name = "nonexistent"

        with pytest.raises(MissingRequiredAlgorithmError, match="nonexistent"):
            checker.check("test_db", config)

    def test_non_hint_default_algorithm_fails(self) -> None:
        checker = ShadowRuleConfigurationChecker()
        config = self._make_valid_config()
        config.shadow_algorithms["column-algo"] = AlgorithmConfiguration(
            "VALUE_MATCH", {"operation": "insert", "column": "id", "value": "1"}
        )
        config.default_shadow_algorithm_name = "column-algo"

        with pytest.raises(InvalidDefaultAlgorithmError, match="SQL_HINT"):
            checker.check("test_db", config)

    def test_missing_datasource_fails(self) -> None:
        checker = ShadowRuleConfigurationChecker()
        config = self._make_valid_config()

        with pytest.raises(MissingRequiredDataSourceError, match="ds_prod"):
            checker.check("test_db", config, available_datasources={"ds_shadow"})

    def test_invalid_table_datasource_ref_fails(self) -> None:
        checker = ShadowRuleConfigurationChecker()
        config = self._make_valid_config()
        config.tables["t_order"].datasource_names = ["nonexistent-ds"]

        with pytest.raises(DataSourceMappingNotFoundError, match="nonexistent-ds"):
            checker.check("test_db", config)

    def test_missing_table_algorithm_ref_fails(self) -> None:
        checker = ShadowRuleConfigurationChecker()
        config = self._make_valid_config()
        config.tables["t_order"].shadow_algorithm_names = ["nonexistent-algo"]

        with pytest.raises(MissingRequiredAlgorithmError, match="nonexistent-algo"):
            checker.check("test_db", config)

    def test_empty_table_algorithms_fails(self) -> None:
        checker = ShadowRuleConfigurationChecker()
        config = self._make_valid_config()
        config.tables["t_order"].shadow_algorithm_names = []

        with pytest.raises(MissingRequiredAlgorithmError, match="no shadow algorithms"):
            checker.check("test_db", config)

    def test_is_empty_true(self) -> None:
        checker = ShadowRuleConfigurationChecker()
        assert checker.is_empty(ShadowRuleConfiguration()) is True

    def test_is_empty_false(self) -> None:
        checker = ShadowRuleConfigurationChecker()
        config = self._make_valid_config()
        assert checker.is_empty(config) is False


class TestShadowRule:
    """Tests for the ShadowRule runtime object."""

    def _build_rule(self) -> ShadowRule:
        config = ShadowRuleConfiguration(
            datasources=[
                ShadowDataSourceConfiguration("shadow-ds", "ds_prod", "ds_shadow"),
            ],
            tables={
                "t_order": ShadowTableConfiguration(
                    datasource_names=["shadow-ds"],
                    shadow_algorithm_names=["hint-algo", "column-algo"],
                ),
            },
            shadow_algorithms={
                "hint-algo": AlgorithmConfiguration("SQL_HINT"),
                "column-algo": AlgorithmConfiguration(
                    "VALUE_MATCH",
                    {"operation": "insert", "column": "user_id", "value": "0"},
                ),
            },
            default_shadow_algorithm_name="hint-algo",
        )
        return ShadowRuleBuilder().build(config)

    def test_build_rule(self) -> None:
        rule = self._build_rule()
        assert len(rule.shadow_algorithms) == 2
        assert len(rule.datasource_rules) == 1
        assert len(rule.table_rules) == 1

    def test_default_algorithm(self) -> None:
        rule = self._build_rule()
        assert rule.default_shadow_algorithm is not None
        assert rule.default_shadow_algorithm.get_type() == "SQL_HINT"

    def test_filter_shadow_tables(self) -> None:
        rule = self._build_rule()
        result = rule.filter_shadow_tables(["t_order", "t_unknown"])
        assert result == ["t_order"]

    def test_get_all_shadow_table_names(self) -> None:
        rule = self._build_rule()
        assert "t_order" in rule.get_all_shadow_table_names()

    def test_get_hint_shadow_algorithms(self) -> None:
        rule = self._build_rule()
        algos = rule.get_hint_shadow_algorithms("t_order")
        assert "hint-algo" in algos

    def test_get_shadow_datasource_mappings(self) -> None:
        rule = self._build_rule()
        mappings = rule.get_shadow_datasource_mappings("t_order")
        assert mappings == {"ds_prod": "ds_shadow"}

    def test_find_production_datasource_name(self) -> None:
        rule = self._build_rule()
        assert rule.find_production_datasource_name("shadow-ds") == "ds_prod"
        assert rule.find_production_datasource_name("nonexistent") is None


class TestPipeline:
    """Tests for the full pipeline execution."""

    def test_execute_from_yaml(self) -> None:
        config_path = os.path.join(
            os.path.dirname(__file__), "..", "config", "shadow_rule.yaml"
        )
        pipeline = ShadowRuleConfigurationPipeline()
        rule = pipeline.execute(config_path)

        assert len(rule.shadow_algorithms) >= 2
        assert len(rule.datasource_rules) >= 1
        assert len(rule.table_rules) >= 1

    def test_execute_minimal_yaml(self) -> None:
        config_path = os.path.join(
            os.path.dirname(__file__), "..", "config", "shadow_rule_minimal.yaml"
        )
        pipeline = ShadowRuleConfigurationPipeline()
        rule = pipeline.execute(config_path)

        # Auto-default should have kicked in
        table_rule = rule.table_rules.get("t_user")
        assert table_rule is not None
        assert len(table_rule.datasource_names) == 1
        assert len(table_rule.hint_shadow_algorithm_names) == 1

    def test_execute_from_dict(self) -> None:
        config_dict = {
            "dataSources": {
                "ds": {
                    "productionDataSourceName": "prod",
                    "shadowDataSourceName": "shadow",
                }
            },
            "tables": {
                "t1": {
                    "dataSourceNames": ["ds"],
                    "shadowAlgorithmNames": ["algo1"],
                }
            },
            "shadowAlgorithms": {
                "algo1": {"type": "SQL_HINT"},
            },
            "defaultShadowAlgorithmName": "algo1",
        }
        pipeline = ShadowRuleConfigurationPipeline()
        rule = pipeline.execute_from_dict(config_dict)

        assert len(rule.shadow_algorithms) == 1
        assert rule.get_all_shadow_table_names() == ["t1"]

    def test_file_not_found_raises(self) -> None:
        pipeline = ShadowRuleConfigurationPipeline()
        with pytest.raises(FileNotFoundError):
            pipeline.execute("/nonexistent/path.yaml")
