# ADR-007 — Create one execution per PDF

## Context

A user may select several documents at once. Each can succeed or fail independently, and users need to find the result for a particular document.

## Decision

The [upload screen](../client/src/components/CreateExecution.tsx) accepts multiple PDFs and sends one request per file. Each accepted request creates its own execution ID and [Celery task](002-asynchronous-processing.md). The client uses `Promise.allSettled` to count successful submissions even when another request fails.

For example, selecting three PDFs can produce three independent entries in the execution list. Submission requests can overlap while the default worker processes one job at a time. A successful upload only confirms submission.

## Alternatives and consequences

A batch endpoint would reduce the number of requests but would need rules for partial acceptance, failure reporting and resubmission. With separate executions, users can resubmit just the failed PDF. There is no batch status or combined output. To process several documents as one input, merge them into a single PDF before uploading.
