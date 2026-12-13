# Task specification template

Copy the headings below into a task request. Use the [agent guide](agent-setup.md) for repository conventions.

## 1. Background

What happens today? Include a reproducible example or the affected user journey.

## 2. Goal

Describe the observable result for the user or operator.

## 3. Scope

Which screens, endpoints, services or documentation need to change?

## 4. Out of scope

List related changes that should wait for a separate task.

## 5. Affected files

Identify likely entry points and dependencies. Include both the API and worker when changing shared code.

## 6. Design constraints

Link relevant ADRs. Describe any compatibility, storage, deployment or privacy constraints.

## 7. Implementation requirements

Specify inputs, outputs, state changes and expected failure behavior. Distinguish existing behavior from the proposed change.

## 8. Acceptance criteria

List observable checks for success, invalid input and partial failure.

## 9. Verification

Choose relevant commands from [the repository rules](../CLAUDE.md) and describe any additional manual checks. Use disposable data for integration tests.

## 10. Documentation and configuration

Identify updates to the README, ADRs, tests, `compose.yaml` and example environment settings.

## 11. Additional context

Record assumptions, open questions and why this approach fits the current scope.

---

## Example request for a future change

**Background and goal.** The API reports `RUNNING` for jobs waiting in Redis and jobs actively processing. Let users distinguish these two states.

**Scope.** Review the execution enum and entity, database constraints, service, Celery task, API schema and React status displays. Keep the existing one-PDF-per-execution contract. Leave retries and cancellation for another change.

**Design and requirements.** Keep `ExecutionDispatcher.dispatch(execution_id)` as the service boundary. Add a proposed `QUEUED` state on submission. Have the worker commit `RUNNING` when it starts. Preserve existing terminal states and dispatch failure reporting.

**Acceptance and verification.** In an isolated Compose project, submit a PDF while the worker is stopped. Confirm that the proposed waiting state is visible, restart the worker and check that the result is saved. Cover invalid transitions and existing records in tests.

**Documentation.** Update the README, [queue decision](../adr/002-asynchronous-processing.md), [status decision](../adr/006-realtime.md) and test report if the change ships.
