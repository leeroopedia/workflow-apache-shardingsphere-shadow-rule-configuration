"""
Shadow algorithm SPI registry.

Mirrors ShardingSphere's TypedSPILoader, which dynamically loads algorithm
implementations by type identifier. This simplified registry provides the
same load-by-type semantics used during ShadowRule construction.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional, Type

from src.algorithms.shadow_algorithm import ShadowAlgorithm
from src.algorithms.hint_shadow_algorithm import HintShadowAlgorithm
from src.algorithms.column_shadow_algorithm import ColumnShadowAlgorithm

logger = logging.getLogger(__name__)

# Built-in algorithm type registry
_ALGORITHM_TYPES: Dict[str, Type[ShadowAlgorithm]] = {
    "SQL_HINT": HintShadowAlgorithm,
    "VALUE_MATCH": ColumnShadowAlgorithm,
}


class ShadowAlgorithmRegistry:
    """Registry for shadow algorithm types, analogous to ShardingSphere's TypedSPILoader.

    Provides methods to load algorithm instances by type string and validate
    that types are supported.

    Example:
        >>> algo = ShadowAlgorithmRegistry.get_service("SQL_HINT", {})
        >>> algo.get_type()
        'SQL_HINT'
    """

    @staticmethod
    def get_service(
        algo_type: str,
        props: Optional[Dict[str, Any]] = None,
    ) -> ShadowAlgorithm:
        """Load a shadow algorithm instance by type identifier.

        Args:
            algo_type: The algorithm type (e.g., ``"SQL_HINT"``, ``"VALUE_MATCH"``).
            props: Properties to pass to the algorithm constructor.

        Returns:
            An initialized ShadowAlgorithm instance.

        Raises:
            ValueError: If the algorithm type is not registered.
        """
        algo_type_upper = algo_type.upper()
        cls = _ALGORITHM_TYPES.get(algo_type_upper)
        if cls is None:
            raise ValueError(
                f"Unsupported shadow algorithm type: '{algo_type}'. "
                f"Available types: {list(_ALGORITHM_TYPES.keys())}"
            )
        instance = cls(props=props or {})
        logger.debug("Loaded shadow algorithm: type=%s, props=%s", algo_type, props)
        return instance

    @staticmethod
    def check_service(algo_type: str, props: Optional[Dict[str, Any]] = None) -> None:
        """Validate that an algorithm type is loadable without returning an instance.

        Args:
            algo_type: The algorithm type to check.
            props: Properties to validate against.

        Raises:
            ValueError: If the algorithm type is not registered.
        """
        ShadowAlgorithmRegistry.get_service(algo_type, props)

    @staticmethod
    def register(algo_type: str, cls: Type[ShadowAlgorithm]) -> None:
        """Register a custom shadow algorithm type.

        Args:
            algo_type: The type identifier string.
            cls: The algorithm class to register.
        """
        _ALGORITHM_TYPES[algo_type.upper()] = cls
        logger.info("Registered shadow algorithm type: %s -> %s", algo_type, cls.__name__)

    @staticmethod
    def available_types() -> list[str]:
        """Return a list of all registered algorithm type identifiers."""
        return list(_ALGORITHM_TYPES.keys())
