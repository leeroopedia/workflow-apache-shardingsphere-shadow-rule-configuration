"""
Algorithm configuration model.

Mirrors ShardingSphere's AlgorithmConfiguration, which holds the type identifier
and properties for a shadow algorithm (e.g., SQL_HINT, VALUE_MATCH).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict


@dataclass(frozen=True)
class AlgorithmConfiguration:
    """Immutable configuration for a single shadow algorithm.

    Args:
        type: Algorithm type identifier (e.g., ``"SQL_HINT"``, ``"VALUE_MATCH"``).
        props: Key-value properties specific to the algorithm type.
    """

    type: str
    props: Dict[str, str] = field(default_factory=dict)
