# ADR-006 — Retrieve execution status on demand

## Context

Users may leave while documents are processing and return later. The worker can finish while no browser is connected.

## Decision

Store results in PostgreSQL. The [execution list](../client/src/components/ExecutionList.tsx) and [detail page](../client/src/components/ExecutionDetail.tsx) fetch the current records through the API when opened. Reload or reopen a page to see changes.

| Status | Meaning |
| --- | --- |
| `RUNNING` | The execution was created. It may be waiting in Redis or processing on the worker. |
| `COMPLETED` | The worker saved the final output. |
| `FAILED` | The execution has a recorded error. |

## Alternatives and consequences

Manual refresh keeps the browser and API simple, but a page can show stale information. Periodic polling would reduce that delay at the cost of repeated requests. Server-sent events would push updates but require long-lived connections and reconnection handling.

Revisit automatic updates if users regularly monitor many long-running jobs. Refreshing shows the last saved state. It cannot distinguish active work from an [interrupted execution](002-asynchronous-processing.md#operational-consequences).
