"""
Shadow rule builder (SPI factory).

Mirrors ShardingSphere's ShadowRuleBuilder, which implements the DatabaseRuleBuilder
SPI and delegates construction to the ShadowRule constructor.
"""

from __future__ import annotations

import logging

from src.config.shadow_rule_configuration import ShadowRuleConfiguration
from src.rule.shadow_rule import ShadowRule

logger = logging.getLogger(__name__)


class ShadowRuleBuilder:
    """Builds a ShadowRule from a validated ShadowRuleConfiguration.

    In ShardingSphere, this class is loaded via SPI (DatabaseRuleBuilder) with
    order 55 (ShadowOrder.ORDER). It receives additional context parameters
    (database name, protocol type, etc.) but delegates entirely to the
    ShadowRule constructor.

    Example:
        >>> builder = ShadowRuleBuilder()
        >>> rule = builder.build(validated_config)
    """

    ORDER = 55  # ShadowOrder.ORDER

    def build(self, config: ShadowRuleConfiguration) -> ShadowRule:
        """Build a ShadowRule from a validated configuration.

        Args:
            config: A validated ShadowRuleConfiguration.

        Returns:
            A fully initialized ShadowRule.
        """
        logger.info("Building ShadowRule from configuration...")
        rule = ShadowRule(config)
        logger.info("ShadowRule built successfully: %s", rule)
        return rule
