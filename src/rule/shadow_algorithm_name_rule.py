"""
Shadow algorithm name rule (runtime).

Mirrors ShardingSphere's ShadowAlgorithmNameRule, which associates a shadow
column name with the algorithm name responsible for evaluating that column.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ShadowAlgorithmNameRule:
    """Associates a shadow column name with an algorithm name.

    Used within ShadowTableRule to map column-based algorithms to their
    target columns for a specific operation type.

    Args:
        shadow_column_name: The column inspected by the algorithm.
        shadow_algorithm_name: The algorithm name from the configuration.
    """

    shadow_column_name: str
    shadow_algorithm_name: str
