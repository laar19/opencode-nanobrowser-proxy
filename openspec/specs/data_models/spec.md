# Data Models Specification

## Purpose
Living specification of domain models, database schemas, field validations, and relational invariants.

## Requirements

### Requirement: Entity Validation and Invariants
All domain entities SHALL validate mandatory fields and type invariants before persistence.

#### Scenario: Validation on persistence
- **GIVEN** an entity creation payload
- **WHEN** mandatory fields are missing or invalid
- **THEN** validation fails immediately before database execution
