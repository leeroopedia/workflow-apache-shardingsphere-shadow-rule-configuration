"""
Base shadow algorithm interface and operation type enum.

Mirrors ShardingSphere's ShadowAlgorithm SPI interface and ShadowOperationType enum.
Shadow algorithms determine whether a SQL operation should be routed to the shadow
(test) database or remain on the production database.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict


class ShadowOperationType(Enum):
    """Types of SQL operations that shadow algorithms can evaluate."""

    INSERT = "insert"
    UPDATE = "update"
    DELETE = "delete"
    SELECT = "select"


class ShadowAlgorithm(ABC):
    """Base interface for all shadow algorithms.

    In ShardingSphere, shadow algorithms are loaded via SPI (Service Provider
    Interface). Each algorithm has a type identifier and properties.

    Args:
        props: Configuration properties specific to this algorithm.
    """

    def __init__(self, props: Dict[str, Any] | None = None) -> None:
        self.props: Dict[str, Any] = props or {}

    @abstractmethod
    def get_type(self) -> str:
        """Return the algorithm type identifier."""

    @abstractmethod
    def is_shadow(self, **kwargs: Any) -> bool:
        """Determine whether traffic should be routed to the shadow database.

        Args:
            **kwargs: Context-specific parameters (hint values, column values, etc.).

        Returns:
            True if the query should go to the shadow database.
        """
