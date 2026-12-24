
## Diagnose and fix eval failures

## Overview

A failed session means either your agent broke a rule or your eval scored the session incorrectly. Changing a correct agent to satisfy a flawed criterion can make the agent worse, and loosening a correct eval can hide a real failure.

Fixing eval failures is a loop. Find the cause of a failure, then fix the agent or the eval. Check that the fix worked on new sessions. As your agent changes, audit your evals so they keep measuring what you want.

To find the failures worth investigating first, see [Review results](https://docs.livekit.io/testing/evals/review.md).

## Find the cause of failing sessions

A failure pattern groups failures that share an underlying reason, even across different evals. Reading a few sessions from one pattern explains many failures at once. Start from patterns rather than from individual sessions.

1. **Start from a failure pattern.** Open the largest pattern and read the failures in it before you read any transcripts. If the pattern shows a cause, the cause tells you whether most of its failures come from the agent or the eval. To learn more, see [Find patterns across failures](https://docs.livekit.io/testing/evals/review.md#failure-patterns).
2. **Read two or three sessions per pattern.** The failure reason says what went wrong. The transcript, tool calls, and tool results show where it happened.
3. **Check how the session ended.** A session can end because the user left, the agent ended it, or an error occurred. If the user left before the agent could finish, the failure might not be the agent's fault.
4. **Decide what kind of problem it is:**
   - **The agent is wrong.** Fix the agent. To learn more, see [Fix failures with Simulations](#fix-failures-with-simulations).
   - **The eval is wrong.** Rewrite the criterion or narrow the targeting. To learn more, see [Check that an eval agrees with you](#check-agreement).

## Fix failures with Simulations

When the agent is wrong, reproduce the failure before you change anything. [Agent Simulations](https://docs.livekit.io/testing/simulations.md) turns a failed production session into a scenario that you can run before you ship. Use the following steps to fix a failure with Simulations:

1. **Reproduce the failure.** Open a failing session and [derive a scenario from it](https://docs.livekit.io/testing/simulations/derive-a-scenario.md). Run the scenario and confirm it fails the same way.
2. **Fix and test.** Change your agent and rerun the scenario until it passes.
3. **Ship and watch.** Deploy the fix, then check that the pass rate for the eval recovers on new sessions. To learn more, see [Check that a fix worked](#check-a-fix).

## Check that an eval agrees with you

An eval is useful only when its results match your own judgment. Expect to revise a new eval after it first runs. Check that it agrees with you before you rely on its pass rate.

1. **Read a sample of results.** After an eval has run for a day or two, open 10 to 20 sessions that passed and 10 to 20 that failed. Decide for yourself whether each one should have passed.
2. **Sort each disagreement.** When you and the eval disagree, find the reason:
   - **The criterion is unclear.** Two people could read it differently. Rewrite it to say what counts as yes and what counts as no.
   - **The eval runs on the wrong sessions.** Narrow its targeting.
   - **The question is too broad.** Split the criterion into smaller questions, or turn it into a data check.
   - **The eval is right and the agent is wrong.** That's a real failure. Fix the agent. To learn more, see [Fix failures with Simulations](#fix-failures-with-simulations).
3. **Change one thing at a time.** Then compare results on new sessions.

To learn how to word criteria, see [Best practices for writing criteria](https://docs.livekit.io/testing/evals/criteria.md#best-practices).

## Investigate Undecided results

A criterion result is **Undecided** when the three judges disagree too much to give one answer. Sessions with an **Undecided** result don't count toward the pass rate. A high share of **Undecided** results leaves an eval measuring fewer sessions than it runs on. To learn how judges reach an answer, see [How judges answer](https://docs.livekit.io/testing/evals/criteria.md#how-judges-answer).

Open the session and read each judge's answer to see where they split. The cause is usually ambiguity in the question:

- **Two choices overlap.** If a session could fit both "Offered once" and "Offered politely," judges pick different ones. Make each choice cover a separate behavior.
- **A timing word is ambiguous.** "Before the order was placed" is unclear if the order tool runs mid-call and the agent keeps talking. Name the step instead, for example, "before calling `submit_order`."
- **The question doesn't set a bar.** Words like "appropriately," "correctly," or "quickly" let each judge apply their own standard. "Did the agent suggest add-ons appropriately?" splits judges, while "Did the agent suggest no more than one add-on?" doesn't. Say what counts as yes and what counts as no.

Rewrite the question, then check how many new sessions get an **Undecided** result.

## Check that a fix worked

A pass rate can change for reasons other than your fix, for example, an edit to the eval or a shift in the kinds of sessions your agent handles. After you deploy a fix, compare the pass rate for the eval before and after. Use the following checks to confirm that the change came from your fix:

- **Use the same eval version for both periods.** If you also change the eval, you can't tell which change moved the pass rate.
- **Wait for enough new sessions.** A pass rate based on a few sessions can change a lot from one session to the next.
- **Compare pass rate by intent.** A shift in the mix of intents can move the overall pass rate on its own.
- **Read the sessions that still fail.** If several still fail for the same reason, the fix addressed only one cause.
- **Watch the failure pattern.** Patterns keep their identity over time. After a fix, check that the pattern you fixed shrinks or stops getting new failures.

## Automate the loop with a coding agent

The `improving-livekit-agents` agent skill uses a coding agent to run a scheduled improvement loop for an agent in production. Each run selects a failure pattern observed in production, reproduces it in a simulation, and updates the agent code to address it. Before opening a pull request, the skill runs simulations to verify that the fix resolves the failure without introducing regressions.

The skill doesn't merge pull requests or deploy changes. Your team reviews and ships each fix. Subsequent runs use production results to determine whether the fix resolved the failure.

Before you can schedule the loop, you need evals with results, a [scenario file](https://docs.livekit.io/testing/simulations/write-a-scenario.md) that passes on your current code, and the [LiveKit Cloud MCP server](https://docs.livekit.io/reference/api.md#mcp) connected to your coding agent. To install the skills, see [Agent Skills](https://docs.livekit.io/reference/developer-tools/agent-skills.md).

## Audit your evals

Periodically, check that each eval still catches the failures you wrote it to catch. Revisit your evals whenever your agent changes. A new feature, prompt, or model can make an eval stale. When you find a new problem in your sessions, add an eval for it.

Fix or retire an eval when it shows any of the following signs:

- It always passes, unless it guards something that must never break.
- It has a high share of **Undecided** results.
- It overlaps with another eval.
- It runs on every session but only applies to some.
- It checks a tool, agent, or label that no longer exists.
- It has a failure pattern that describes correct behavior. That usually means the criterion is wrong, not the agent.

To retire an eval, deactivate it. It stops scoring and keeps its results. To learn more, see [Edit an eval](https://docs.livekit.io/testing/evals/create.md#edit).

## Additional resources

These topics cover reproducing failures, rewriting criteria, and reading results after a fix.

- **[Derive a scenario from a session](https://docs.livekit.io/testing/simulations/derive-a-scenario.md)**: Turn a recorded session into a scenario.

- **[Criteria and scoring](https://docs.livekit.io/testing/evals/criteria.md)**: Learn how each criterion gets its answer, from session data or judges, and how criteria combine into a score.

- **[Create and manage evals](https://docs.livekit.io/testing/evals/create.md)**: Write criteria, choose which sessions an eval runs on, and create and edit evals.

- **[Review results](https://docs.livekit.io/testing/evals/review.md)**: Find failure patterns, compare results by intent, and investigate pass rate drops.

---

### Observability

---

## Observability overview

## Overview

Monitor and analyze agent behavior with comprehensive observability tools. Use built-in LiveKit Cloud insights to view transcripts, traces, logs, and audio recordings, or collect custom data with data hooks for integration with external systems. Coding agents can read the same session data from the [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli/analytics.md) and the [LiveKit Cloud API](https://docs.livekit.io/reference/api/projects/sessions/observability.md) to find and fix problems in your agent.

**Agent observability** is the project-level capability that collects session data. **Agent insights** is the tab on a session where you read that data, and the project and agent dashboards chart the same data in aggregate.

> ℹ️ **Requires LiveKit Cloud**
> 
> Agent observability is only available for LiveKit Cloud projects. It works for agents deployed to LiveKit Cloud and for self-hosted agents that connect to LiveKit Cloud media servers. It doesn't work with self-hosted media servers or entirely self-hosted deployments.

Where this data is stored depends on whether LiveKit Cloud collects it or your own code does. To learn more, see [Data residency](https://docs.livekit.io/testing/observability/data-residency.md).

## Observability components

Monitor agent sessions, collect metrics, and analyze behavior with these observability tools.

| Component | Description | Use cases |
| --- | --- | --- |
| **Agent insights** | Read transcripts, traces, logs, metrics, and audio recordings on one timeline for each agent session, plus per-project and per-agent dashboards. Read the same data from the LiveKit CLI and API. | Viewing session transcripts, analyzing agent behavior, debugging issues, and giving a coding agent the data to fix problems. |
| **PII redaction** | Remove personally identifiable information from session transcripts, audio, and telemetry before it's stored in LiveKit Cloud. | Reducing exposure of sensitive data in stored session recordings. |
| **Data hooks** | Collect session transcripts, reports, and metrics within the LiveKit Agents SDK for custom logging and integration with external systems. | Building custom logging, integrating with external observability tools, and exporting data to your own systems. |
| **OpenTelemetry traces** | Export the OpenTelemetry traces from each session to any compatible backend, such as [Langfuse](https://langfuse.com/), using the LiveKit Agents SDK. | Tracing agent behavior in third-party LLM observability tools. |
| **SDK integrations** | Trace sessions with a third-party integration for the LiveKit Agents SDK, such as [Braintrust](https://docs.braintrust.dev/integrations/agent-frameworks/livekit-agents). | Reviewing conversation turns and tool calls, listening to recorded calls, and evaluating call audio and transcripts. |
| **Record audio and video** | Capture session audio and video with LiveKit Egress and write the files to your own storage provider. | Recording video, or keeping media outside LiveKit Cloud. |
| **Data residency** | Where LiveKit Cloud stores the data it records, and where the data you collect yourself is stored. | Meeting regional storage requirements. |

Every component in this table provides information about a conversation: what the agent said, whether a tool call succeeded, or how the session performed.

Runtime logs provide information about the service running the conversation instead: whether a process crashed, what a build produced, or whether log lines reach your monitoring provider. This data belongs to the deployment rather than the session. To learn more, see the [Agent deployment overview](https://docs.livekit.io/deploy/agents.md).

## In this section

- **[Agent insights](https://docs.livekit.io/testing/observability/insights.md)**: View transcripts, traces, logs, metrics, and audio recordings in LiveKit Cloud.

- **[Build your own observability](https://docs.livekit.io/testing/observability/build.md)**: Collect session data with the Agents SDK or LiveKit Egress and send it to systems you run.

- **[Data hooks](https://docs.livekit.io/testing/observability/data.md)**: Collect metrics, session reports, and recordings within the Agents SDK.

- **[OpenTelemetry traces](https://docs.livekit.io/testing/observability/tracing.md)**: Export session traces to any OpenTelemetry-compatible backend.

- **[Record audio and video](https://docs.livekit.io/testing/observability/recording.md)**: Capture session audio and video to your own storage with LiveKit Egress.

- **[Data residency](https://docs.livekit.io/testing/observability/data-residency.md)**: Where agent observability data is stored, and what you control.

- **[PII redaction](https://docs.livekit.io/testing/observability/pii-redaction.md)**: Redact personally identifiable information from stored agent observability data.

- **[Troubleshooting](https://docs.livekit.io/testing/observability/troubleshooting.md)**: Diagnose an empty Agent insights tab or missing session data.
