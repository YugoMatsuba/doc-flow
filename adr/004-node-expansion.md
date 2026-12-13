# ADR-004 — Register node processors and input types

## Context

PDF extraction, text formatting and AI generation need different configuration and input types. Putting every operation in a growing `if/elif` chain would make each new node a change to the execution service.

## Decision

Use the Strategy pattern. Each processor implements `BaseNodeProcessor` and validates its own configuration. [ProcessorRegistry](../server/services/processors/registry.py) selects the implementation by `NodeType`. [NodeSpecRegistry](../server/domain/specs/node_spec_registry.py) describes input and output types and required settings.

[WorkflowRules](../server/domain/rules/workflow_rules.py) requires at least one node, unique order values, a PDF-compatible first node and compatible adjacent types. The worker runs nodes in ascending order and passes each output to the next processor. One Celery task covers the entire workflow.

## Adding a node

1. Extend [NodeType](../server/domain/enums/node_type.py) and the frontend type and selector.
2. Implement the processor and its configuration checks in [processors](../server/services/processors/).
3. Register both the processor and its specification. Add tests for valid inputs, invalid settings and incompatible ordering.
4. Update the [node reference](../README.md#supported-nodes) and rebuild the API and worker together.

## Consequences

This keeps the execution loop stable without introducing a plugin loader. Type compatibility is checked at runtime. Missing or inconsistent registrations can make a node selectable but unusable, so both registries need review when its contract changes.
