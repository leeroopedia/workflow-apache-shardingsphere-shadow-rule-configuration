# Apache ShardingSphere Shadow Rule Configuration

> A Python reference implementation of Apache ShardingSphere's shadow database rule configuration pipeline -- from YAML definition through validation to runtime rule construction.

## Overview

### What is this?

This project implements the configuration pipeline that powers Apache ShardingSphere's **shadow database** feature. Shadow databases allow you to route SQL traffic to a separate test database based on hints or column values, enabling full-link stress testing in production environments without affecting real data.

### Why use this?

Shadow database testing is critical for validating system behavior under load without risking production data. ShardingSphere's shadow rule configuration pipeline handles YAML parsing, object conversion, multi-stage validation, and runtime rule initialization. This reference implementation makes that internal pipeline accessible, inspectable, and testable outside the Java ecosystem.

### When to use this?

- Learning how ShardingSphere processes shadow rule configurations internally.
- Validating YAML shadow configurations before deploying to ShardingSphere.
- Prototyping shadow routing logic in Python.
- Understanding the six-stage configuration pipeline architecture.

**Example use cases:**
- Pre-validate shadow rule YAML files in CI/CD before deploying to ShardingSphere.
- Build tooling that generates or transforms shadow configurations.
- Study the design patterns (SPI registry, swapper pattern, multi-stage validation) used in ShardingSphere.

---

## Quick Start

### Prerequisites

- Python 3.10+
- PyYAML

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-apache-shardingsphere-shadow-rule-configuration.git
cd workflow-apache-shardingsphere-shadow-rule-configuration
pip install -r requirements.txt
```

### Basic Usage

```bash
# Run the full pipeline on the example configuration
python scripts/run_pipeline.py --config config/shadow_rule.yaml

# Validate a configuration without building the rule
python scripts/validate_config.py --config config/shadow_rule.yaml

# Run with verbose logging to see all six stages
python scripts/run_pipeline.py --config config/shadow_rule.yaml --verbose
```

---

## Project Structure

```
workflow-apache-shardingsphere-shadow-rule-configuration/
├── README.md
├── requirements.txt
├── .gitignore
├── config/                          # YAML configuration files
│   ├── shadow_rule.yaml             # Full example configuration
│   └── shadow_rule_minimal.yaml     # Minimal config with auto-defaults
├── src/                             # Source code
│   ├── __init__.py
│   ├── pipeline.py                  # End-to-end pipeline orchestrator
│   ├── config/                      # Configuration model (API layer)
│   │   ├── algorithm_configuration.py
│   │   ├── shadow_datasource_configuration.py
│   │   ├── shadow_table_configuration.py
│   │   └── shadow_rule_configuration.py
│   ├── yaml_model/                  # YAML representation models
│   │   ├── yaml_shadow_datasource_configuration.py
│   │   ├── yaml_shadow_table_configuration.py
│   │   └── yaml_shadow_rule_configuration.py
│   ├── swapper/                     # YAML <-> native conversion
│   │   └── yaml_shadow_rule_configuration_swapper.py
│   ├── checker/                     # Five-stage configuration validation
│   │   └── shadow_rule_configuration_checker.py
│   ├── algorithms/                  # Shadow algorithm SPI registry
│   │   ├── shadow_algorithm.py      # Base interface + ShadowOperationType
│   │   ├── hint_shadow_algorithm.py # SQL_HINT algorithm
│   │   ├── column_shadow_algorithm.py # VALUE_MATCH algorithm
│   │   └── registry.py             # SPI-style type loader
│   └── rule/                        # Runtime rule objects
│       ├── shadow_rule.py           # Central ShadowRule
│       ├── shadow_table_rule.py     # Per-table rule with algo classification
│       ├── shadow_datasource_rule.py # Production-shadow DS pair
│       ├── shadow_algorithm_name_rule.py # Column-algorithm association
│       └── shadow_rule_builder.py   # SPI builder factory
├── scripts/                         # Entry points
│   ├── run_pipeline.py              # Run full pipeline
│   └── validate_config.py           # Validate config only
├── examples/                        # Usage examples
│   └── programmatic_usage.py        # Build config in code
└── tests/                           # Test suite
    └── test_pipeline.py
```

**Why this structure?** The directory layout mirrors ShardingSphere's own architectural layers:
- `config/` = API layer (configuration model)
- `yaml_model/` + `swapper/` = YAML serialization layer
- `checker/` = validation layer
- `algorithms/` = SPI plugin system
- `rule/` = runtime layer

---

## Configuration

Shadow rule configuration is defined in YAML using ShardingSphere's format.

### Key Sections

| Section | Description | Required |
|---------|-------------|----------|
| `dataSources` | Maps logical names to production/shadow data source pairs | Yes |
| `tables` | Per-table routing rules with data source and algorithm references | Yes |
| `shadowAlgorithms` | Named algorithm definitions with type and properties | Yes |
| `defaultShadowAlgorithmName` | Fallback algorithm (must be `SQL_HINT` type) | No |

### Algorithm Types

| Type | Description | Properties |
|------|-------------|------------|
| `SQL_HINT` | Routes based on SQL hints in query context | None |
| `VALUE_MATCH` | Routes based on column value matching | `operation`, `column`, `value` |

### Example Configuration

```yaml
dataSources:
  shadow-data-source:
    productionDataSourceName: ds_prod
    shadowDataSourceName: ds_shadow

tables:
  t_order:
    dataSourceNames:
      - shadow-data-source
    shadowAlgorithmNames:
      - user-id-insert-match-algorithm
      - sql-hint-algorithm

shadowAlgorithms:
  user-id-insert-match-algorithm:
    type: VALUE_MATCH
    props:
      operation: insert
      column: user_id
      value: "0"
  sql-hint-algorithm:
    type: SQL_HINT

defaultShadowAlgorithmName: sql-hint-algorithm
```

### Auto-Default Behavior

When converting from YAML, the swapper applies two defaults:
1. **Single data source**: If only one data source mapping exists, tables without explicit `dataSourceNames` inherit it.
2. **Default algorithm**: Tables without explicit `shadowAlgorithmNames` inherit `defaultShadowAlgorithmName`.

---

## Detailed Usage

### The Six-Stage Pipeline

The configuration pipeline processes YAML through six stages:

| Stage | Component | Description |
|-------|-----------|-------------|
| 1 | YAML Loader | Reads and parses the YAML file |
| 2 | Deserializer | Maps raw YAML to `YamlShadowRuleConfiguration` |
| 3 | Swapper | Converts YAML model to native `ShadowRuleConfiguration` with defaults |
| 4 | Checker | Five-stage validation (algorithms, default, data sources, references) |
| 5 | Builder | Constructs `ShadowRule` via SPI-style builder |
| 6 | Initializer | Loads algorithms, builds table rules, classifies algorithms |

### Programmatic Usage

```python
from src.config import (
    AlgorithmConfiguration,
    ShadowDataSourceConfiguration,
    ShadowRuleConfiguration,
    ShadowTableConfiguration,
)
from src.checker import ShadowRuleConfigurationChecker
from src.rule import ShadowRuleBuilder

# Build configuration
config = ShadowRuleConfiguration(
    datasources=[
        ShadowDataSourceConfiguration("shadow-ds", "ds_prod", "ds_shadow"),
    ],
    tables={
        "t_order": ShadowTableConfiguration(
            datasource_names=["shadow-ds"],
            shadow_algorithm_names=["hint-algo"],
        ),
    },
    shadow_algorithms={
        "hint-algo": AlgorithmConfiguration("SQL_HINT"),
    },
    default_shadow_algorithm_name="hint-algo",
)

# Validate
checker = ShadowRuleConfigurationChecker()
checker.check("my_db", config, available_datasources={"ds_prod", "ds_shadow"})

# Build rule
rule = ShadowRuleBuilder().build(config)
print(rule.get_all_shadow_datasource_mappings())
# {"ds_prod": "ds_shadow"}
```

### Validation Checks

The checker runs five stages:

1. **Algorithm SPI check** -- All algorithm types must be loadable.
2. **Default algorithm check** -- If set, must be `SQL_HINT` type.
3. **Data source existence check** -- Production and shadow data sources must exist.
4. **Table-data source reference check** -- All table DS references must be declared.
5. **Table-algorithm reference check** -- All table algorithm references must be declared.

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Running the Examples

```bash
python examples/programmatic_usage.py
```

---

## References

- [Apache ShardingSphere Repository](https://github.com/apache/shardingsphere)
- [Shadow Rule YAML Configuration Documentation](https://shardingsphere.apache.org/document/current/en/user-manual/shardingsphere-jdbc/yaml-config/rules/shadow/)
- [ShardingSphere Shadow Feature Source](https://github.com/apache/shardingsphere/tree/master/features/shadow)

---

## License

This project is provided for educational purposes. Apache ShardingSphere is licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0).
