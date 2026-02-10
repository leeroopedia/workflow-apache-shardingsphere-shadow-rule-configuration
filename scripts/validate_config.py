#!/usr/bin/env python3
"""
Validate a Shadow Rule YAML configuration without building the rule.

Runs stages 1-4 of the pipeline (load, deserialize, swap, validate) to check
a configuration file for errors.

Usage:
    python scripts/validate_config.py --config config/shadow_rule.yaml
    python scripts/validate_config.py --config config/shadow_rule.yaml --datasources ds_prod,ds_shadow
    python scripts/validate_config.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.checker.shadow_rule_configuration_checker import (
    ShadowRuleConfigurationChecker,
    ShadowRuleConfigurationError,
)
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
        help="Database name for validation context.",
    )
    parser.add_argument(
        "--datasources",
        type=str,
        default=None,
        help="Comma-separated list of available data source names for existence checks.",
    )
    args = parser.parse_args()

    available_ds = None
    if args.datasources:
        available_ds = set(args.datasources.split(","))
        logger.info("Checking against available data sources: %s", available_ds)

    pipeline = ShadowRuleConfigurationPipeline()

    try:
        raw_yaml = pipeline._load_yaml(args.config)
        yaml_config = pipeline._deserialize(raw_yaml)
        native_config = pipeline._swapper.swap_to_object(yaml_config)

        checker = ShadowRuleConfigurationChecker()

        if checker.is_empty(native_config):
            print("WARNING: Configuration is empty (no data sources or tables).")
            sys.exit(1)

        checker.check(args.database, native_config, available_ds)

        print("VALID: Shadow rule configuration passed all validation checks.")
        print(f"  Data sources: {len(native_config.datasources)}")
        print(f"  Tables: {len(native_config.tables)}")
        print(f"  Algorithms: {len(native_config.shadow_algorithms)}")
        if native_config.default_shadow_algorithm_name:
            print(f"  Default algorithm: {native_config.default_shadow_algorithm_name}")

    except ShadowRuleConfigurationError as exc:
        print(f"INVALID: {exc}")
        sys.exit(1)
    except Exception as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
