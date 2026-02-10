"""
Hint-based shadow algorithm.

Mirrors ShardingSphere's HintShadowAlgorithm (type ``SQL_HINT``), which routes
traffic to the shadow database when a SQL hint is present in the query context.
"""

from __future__ import annotations

from typing import Any, Dict

from src.algorithms.shadow_algorithm import ShadowAlgorithm


class HintShadowAlgorithm(ShadowAlgorithm):
    """Routes based on SQL hints rather than column values.

    This is the only algorithm type allowed as the ``defaultShadowAlgorithmName``.

    Example:
        >>> algo = HintShadowAlgorithm()
        >>> algo.is_shadow(use_shadow=True)
        True
    """

    def __init__(self, props: Dict[str, Any] | None = None) -> None:
        super().__init__(props)

    def get_type(self) -> str:
        return "SQL_HINT"

    def is_shadow(self, **kwargs: Any) -> bool:
        """Check if the hint flag indicates shadow routing.

        Args:
            use_shadow: Boolean flag from hint context.

        Returns:
            True if the shadow hint is active.
        """
        return bool(kwargs.get("use_shadow", False))
