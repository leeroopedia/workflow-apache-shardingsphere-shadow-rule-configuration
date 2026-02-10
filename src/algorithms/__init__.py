"""Shadow algorithm implementations (SPI-style plugin system)."""

from src.algorithms.shadow_algorithm import ShadowAlgorithm, ShadowOperationType
from src.algorithms.hint_shadow_algorithm import HintShadowAlgorithm
from src.algorithms.column_shadow_algorithm import ColumnShadowAlgorithm
from src.algorithms.registry import ShadowAlgorithmRegistry

__all__ = [
    "ShadowAlgorithm",
    "ShadowOperationType",
    "HintShadowAlgorithm",
    "ColumnShadowAlgorithm",
    "ShadowAlgorithmRegistry",
]
