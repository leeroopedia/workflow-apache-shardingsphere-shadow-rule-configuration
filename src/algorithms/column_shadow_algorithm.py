"""
Column-based shadow algorithm.

Mirrors ShardingSphere's ColumnShadowAlgorithm (type ``VALUE_MATCH``), which routes
traffic to the shadow database when a specific column matches a configured value
for a specific operation type.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from src.algorithms.shadow_algorithm import ShadowAlgorithm, ShadowOperationType


class ColumnShadowAlgorithm(ShadowAlgorithm):
    """Routes based on column value matching for specific SQL operations.

    Properties:
        operation: The SQL operation type (insert, update, delete, select).
        column: The column name to inspect.
        value: The value that triggers shadow routing.

    Example:
        >>> algo = ColumnShadowAlgorithm({"operation": "insert", "column": "user_id", "value": "0"})
        >>> algo.is_shadow(column_value="0")
        True
    """

    def __init__(self, props: Dict[str, Any] | None = None) -> None:
        super().__init__(props)
        self._operation: Optional[ShadowOperationType] = None
        self._column: str = ""
        self._value: str = ""

        if props:
            op_str = str(props.get("operation", "")).lower()
            try:
                self._operation = ShadowOperationType(op_str)
            except ValueError:
                self._operation = None
            self._column = str(props.get("column", ""))
            self._value = str(props.get("value", ""))

    def get_type(self) -> str:
        return "VALUE_MATCH"

    @property
    def operation(self) -> Optional[ShadowOperationType]:
        """The SQL operation type this algorithm applies to."""
        return self._operation

    @property
    def column(self) -> str:
        """The column name inspected for shadow routing."""
        return self._column

    def is_shadow(self, **kwargs: Any) -> bool:
        """Check if the column value matches the configured shadow trigger value.

        Args:
            column_value: The actual column value from the SQL statement.

        Returns:
            True if the column value matches the configured trigger value.
        """
        column_value = str(kwargs.get("column_value", ""))
        return column_value == self._value
