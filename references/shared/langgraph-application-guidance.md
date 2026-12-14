# LangGraph Application Guidance

Use the project's approved architecture and locally installed version.
Verify current official APIs when implementing code. Adopt a pattern only for the concrete project need.

## Workflow And Responsibility

Use an explicit workflow for a known process; use an agent loop for intentional
dynamic tool/step choice. Business calculations and decision authority follow the
project contract and AGENTS. Graph nodes receive declared state/payload schemas;
writers receive only the projections their task needs. Deterministic consumers
check the output against the canonical facts.

## State, Persistence And Effects

Use checkpointers for per-thread state and resume, stores for authorized durable
cross-thread information. Keep checkpoint identity stable and traceable.
Protected access follows [AGENTS shared protections](../../instructions/shared.md#shared-protections).

Represent external effects as explicit nodes/tools with their approved target,
data/cost scope and required consent. Before a checkpoint or interrupt, make
repeated effects idempotent or durably reconcilable. Resume from the recorded
effect state and apply the recovery owner rather than replaying an unknown write.

## Concurrency And Feedback

Fan out independent scoped inputs and combine through deterministic reducers.
Shared-state writes use the agreed owner and serialization. Provider concurrency,
quotas and loop limits come from the project contract or actual host/provider
limits. Use explicit acceptance and exit conditions; investigate a failed premise
when a feedback loop stops making progress.

## Validation And Delivery

Use the smallest relevant fixture/stub check for changed routing, projections,
effect blocking, resume or QA. Reuse unchanged evidence. Streaming presents progress;
canonical state is written through the deterministic owner.
For runtime behavior, inspect the actual service, package, configuration and
entrypoint. Live calls and deployment use covering authorization.
Update affected project interfaces, behavior and operating guidance at their owner.
