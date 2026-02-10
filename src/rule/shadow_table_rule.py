"""
Shadow table rule (runtime).

Mirrors ShardingSphere's ShadowTableRule, which classifies algorithms for a
specific table into hint-based and column-based categories. Column-based
algorithms are further organized by ShadowOperationType.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Collection, Dict, List

from src.algorithms.column_shadow_algorithm import ColumnShadowAlgorithm
from src.algorithms.hint_shadow_algorithm import HintShadowAlgorithm
from src.algorithms.shadow_algorithm import ShadowAlgorithm, ShadowOperationType
from src.rule.shadow_algorithm_name_rule import ShadowAlgorithmNameRule

logger = logging.getLogger(__name__)


@dataclass
class ShadowTableRule:
    """Per-table runtime rule that classifies algorithms into hint and column categories.

    During construction, each algorithm is inspected:
    - ``HintShadowAlgorithm`` instances are added to ``hint_shadow_algorithm_names``.
    - ``ColumnShadowAlgorithm`` instances are organized into
      ``column_shadow_algorithm_names`` keyed by their operation type.

    Args:
        name: The table name.
        datasource_names: Logical data source mapping names for this table.
        hint_shadow_algorithm_names: Algorithm names for hint-based routing.
        column_shadow_algorithm_names: Map of operation type to column/algorithm pairs.
    """

    name: str
    datasource_names: List[str] = field(default_factory=list)
    hint_shadow_algorithm_names: List[str] = field(default_factory=list)
    column_shadow_algorithm_names: Dict[ShadowOperationType, List[ShadowAlgorithmNameRule]] = field(
        default_factory=lambda: defaultdict(list)
    )

    @classmethod
    def create(
        cls,
        table_name: str,
        datasource_names: Collection[str],
        algorithm_names: Collection[str],
        algorithms: Dict[str, ShadowAlgorithm],
    ) -> ShadowTableRule:
        """Create a ShadowTableRule by classifying algorithms.

        Args:
            table_name: The table name.
            datasource_names: Data source mapping names for this table.
            algorithm_names: Algorithm names assigned to this table.
            algorithms: Map of all loaded algorithm instances.

        Returns:
            A fully initialized ShadowTableRule.
        """
        hint_names: List[str] = []
        column_names: Dict[ShadowOperationType, List[ShadowAlgorithmNameRule]] = defaultdict(list)

        for algo_name in algorithm_names:
            algo = algorithms.get(algo_name)
            if algo is None:
                logger.warning("Algorithm '%s' not found in loaded algorithms.", algo_name)
                continue

            if isinstance(algo, HintShadowAlgorithm):
                hint_names.append(algo_name)
            elif isinstance(algo, ColumnShadowAlgorithm):
                if algo.operation is not None:
                    column_names[algo.operation].append(
                        ShadowAlgorithmNameRule(
                            shadow_column_name=algo.column,
                            shadow_algorithm_name=algo_name,
                        )
                    )
                else:
                    logger.warning(
                        "Column algorithm '%s' has no operation type configured.", algo_name
                    )

        rule = cls(
            name=table_name,
            datasource_names=list(datasource_names),
            hint_shadow_algorithm_names=hint_names,
            column_shadow_algorithm_names=column_names,
        )
        logger.debug(
            "Created ShadowTableRule for '%s': %d hint algos, %d column algo groups",
            table_name,
            len(hint_names),
            len(column_names),
        )
        return rule
