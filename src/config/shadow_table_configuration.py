"""
Shadow table configuration model.

Mirrors ShardingSphere's ShadowTableConfiguration, which specifies which data
source mappings and algorithms apply to a particular table.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class ShadowTableConfiguration:
    """Per-table configuration for shadow routing.

    Args:
        datasource_names: Logical data source mapping names that apply to this table.
        shadow_algorithm_names: Algorithm names governing shadow determination.
    """

    datasource_names: List[str] = field(default_factory=list)
    shadow_algorithm_names: List[str] = field(default_factory=list)
