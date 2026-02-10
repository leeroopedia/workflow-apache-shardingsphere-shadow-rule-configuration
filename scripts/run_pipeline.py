#!/usr/bin/env python3
"""
Run the Shadow Rule Configuration Pipeline.

Loads a YAML configuration file, processes it through the six-stage pipeline,
and displays the resulting ShadowRule structure.

Usage:
    python scripts/run_pipeline.py --config config/shadow_rule.yaml
    python scripts/run_pipeline.py --config config/shadow_rule.yaml --database my_db
    python scripts/run_pipeline.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pipeline import ShadowRuleConfigurationPipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=str,
        required=True,
        help="Path to the shadow rule YAML configuration file.",
    )
    parser.add_argument(
        "--database",
        type=str,
        default="default",
        help="Database name for validation context (default: 'default').",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    pipeline = ShadowRuleConfigurationPipeline()

    try:
        rule = pipeline.execute(
            yaml_path=args.config,
            database_name=args.database,
        )
    except Exception as exc:
        logger.error("Pipeline failed: %s", exc)
        sys.exit(1)

    print("\n" + "=" * 60)
    print("Shadow Rule Configuration - Pipeline Result")
    print("=" * 60)
    print(f"\nRule Summary: {rule}")
    print(f"\nAlgorithms ({len(rule.shadow_algorithms)}):")
    for name, algo in rule.shadow_algorithms.items():
        print(f"  - {name}: type={algo.get_type()}, props={algo.props}")

    print(f"\nData Source Mappings ({len(rule.datasource_rules)}):")
    for name, ds_rule in rule.datasource_rules.items():
        print(f"  - {name}: {ds_rule.production_datasource} -> {ds_rule.shadow_datasource}")

    print(f"\nTable Rules ({len(rule.table_rules)}):")
    for name, table_rule in rule.table_rules.items():
        print(f"  - {table_rule.name}:")
        print(f"      Data Sources: {table_rule.datasource_names}")
        print(f"      Hint Algorithms: {table_rule.hint_shadow_algorithm_names}")
        if table_rule.column_shadow_algorithm_names:
            print("      Column Algorithms:")
            for op_type, algo_rules in table_rule.column_shadow_algorithm_names.items():
                for algo_rule in algo_rules:
                    print(
                        f"        [{op_type.value}] column={algo_rule.shadow_column_name}, "
                        f"algo={algo_rule.shadow_algorithm_name}"
                    )

    all_mappings = rule.get_all_shadow_datasource_mappings()
    print(f"\nProduction -> Shadow Mappings:")
    for prod, shadow in all_mappings.items():
        print(f"  {prod} -> {shadow}")

    print("\nPipeline completed successfully.")


if __name__ == "__main__":
    main()
