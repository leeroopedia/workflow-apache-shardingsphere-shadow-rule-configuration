#!/usr/bin/env python3
"""
Example: Programmatic Shadow Rule Configuration.

Demonstrates building a shadow rule configuration entirely in Python code,
without loading from a YAML file. This is equivalent to using ShardingSphere's
Java API to construct a ShadowRuleConfiguration programmatically.
"""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import (
    AlgorithmConfiguration,
    ShadowDataSourceConfiguration,
    ShadowRuleConfiguration,
    ShadowTableConfiguration,
)
from src.checker import ShadowRuleConfigurationChecker
from src.rule import ShadowRuleBuilder

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s")


def main() -> None:
    # Step 1: Build configuration programmatically
    config = ShadowRuleConfiguration(
        datasources=[
            ShadowDataSourceConfiguration(
                name="shadow-ds-0",
                production_datasource_name="ds_prod_0",
                shadow_datasource_name="ds_shadow_0",
            ),
            ShadowDataSourceConfiguration(
                name="shadow-ds-1",
                production_datasource_name="ds_prod_1",
                shadow_datasource_name="ds_shadow_1",
            ),
        ],
        tables={
            "t_order": ShadowTableConfiguration(
                datasource_names=["shadow-ds-0"],
                shadow_algorithm_names=["hint-algo", "column-insert-algo"],
            ),
            "t_user": ShadowTableConfiguration(
                datasource_names=["shadow-ds-1"],
                shadow_algorithm_names=["hint-algo"],
            ),
        },
        shadow_algorithms={
            "hint-algo": AlgorithmConfiguration(type="SQL_HINT"),
            "column-insert-algo": AlgorithmConfiguration(
                type="VALUE_MATCH",
                props={"operation": "insert", "column": "user_id", "value": "0"},
            ),
        },
        default_shadow_algorithm_name="hint-algo",
    )

    # Step 2: Validate
    checker = ShadowRuleConfigurationChecker()
    checker.check(
        database_name="my_database",
        config=config,
        available_datasources={"ds_prod_0", "ds_shadow_0", "ds_prod_1", "ds_shadow_1"},
    )
    print("Configuration validated successfully.")

    # Step 3: Build rule
    builder = ShadowRuleBuilder()
    rule = builder.build(config)

    # Step 4: Query the rule
    print(f"\nShadow rule: {rule}")
    print(f"Shadow tables: {rule.get_all_shadow_table_names()}")
    print(f"All mappings: {rule.get_all_shadow_datasource_mappings()}")

    # Check hint algorithms for t_order
    hint_algos = rule.get_hint_shadow_algorithms("t_order")
    print(f"Hint algorithms for t_order: {list(hint_algos.keys())}")

    # Test hint algorithm evaluation
    for name, algo in hint_algos.items():
        result = algo.is_shadow(use_shadow=True)
        print(f"  {name}.is_shadow(use_shadow=True) = {result}")


if __name__ == "__main__":
    main()
