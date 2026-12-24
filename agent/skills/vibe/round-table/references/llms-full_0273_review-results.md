
## Review results

## Overview

Eval results show how often your agent meets each criterion and where it fails. Start with overall performance, then use failure patterns and labels to identify problems. Open individual sessions to investigate the cause of specific failures. To learn how to fix issues, see [Diagnose and fix eval failures](https://docs.livekit.io/testing/evals/improve.md).

You can view eval results at the following levels:

- **Project:** Pass rate and failure insights across all your agents and evals.
- **Agent:** Sessions scored and overall eval pass rate for the agent.
- **Eval:** Pass rate over time, insights segmented by eval version, the criteria that fail most, and results by agent.
- **Session:** Every eval that ran on one session, its score, and why each criterion passed or failed.

## Start with your question

Use this table to find the section that answers your question:

| If you want to know… | Go to |
| --- | --- |
| Where failures occur and how often | [Read the numbers first](#read-the-numbers-first) |
| Which failures to fix first | [Find patterns across failures](#failure-patterns) |
| Which intents have the lowest pass rates | [Use intent and outcome labels](#use-labels) |
| Why your pass rate dropped | [Find what changed when a pass rate drops](#pass-rate-drops) |
| Why a session failed | [Find the cause of failing sessions](https://docs.livekit.io/testing/evals/improve.md#find-the-cause) |
| Whether a fix worked | [Check that a fix worked](https://docs.livekit.io/testing/evals/improve.md#check-a-fix) |
| Whether your evals are useful | [Audit your evals](https://docs.livekit.io/testing/evals/improve.md#audit-your-evals) |

> 💡 **Review with your coding agent**
> 
> With the [LiveKit Cloud MCP server](https://docs.livekit.io/reference/api.md#mcp) and agent skills installed, ask your coding agent questions like "Why is the booking eval failing this week?" or "Did the refund fix work in production?" To learn more, see [Coding agents](https://docs.livekit.io/intro/coding-agents.md).

## Read the numbers first

Before investigating individual sessions, check the overall pass rate and where failures occur. The **Evals** → [**Overview**](https://cloud.livekit.io/projects/p_/evals/overview) page shows insights across your project, including the agents and evals that need attention and the criteria that fail most.

Compare failure counts with the total number of sessions. For example, 20 failures out of 30 sessions indicate a bigger problem than 20 out of 3,000.

Also watch the share of **Undecided** results. Sessions with an **Undecided** result don't count toward the pass rate. If that share increases, review your judge questions. To learn more, see [Investigate Undecided results](https://docs.livekit.io/testing/evals/improve.md#investigate-undecided).

## Find patterns across failures

As your session volume and eval suite grow, individual failures become harder to analyze. Failure patterns group related issues across evals so you can identify and prioritize recurring problems.

Find failure patterns on the **Evals** → [**Overview**](https://cloud.livekit.io/projects/p_/evals/overview) page, under **Where things are failing**.

### How patterns are found

LiveKit groups failures from the last 60 days into patterns based on the meaning of their failure reasons:

- **Patterns span evals.** Failures that describe the same problem are grouped into the same pattern, even when they come from different evals or criteria. For example, "quoted a price the pricing tool didn't return" and "told the user a fee that wasn't in the tool output" can be grouped into the same pattern.
- **Patterns update daily.** Each update includes the newest failures.
- **Patterns are tracked over time.** A pattern keeps its identity across updates. You can see whether a problem is growing, shrinking, or gone after a fix.
- **Not every failure is in a pattern.** A failure that isn't similar to any others has no pattern yet. You can still find it in the results for its eval.

### Views

Failure patterns have the following views:

- **Table:** Patterns ranked by failures, with their category, cause, share of all failed criteria, change from the previous period, and most recent failure.
- **Categories:** Patterns grouped into broader categories.
- **Patterns:** A map where similar failures appear close together. Select a pattern in the list to hide it.

### Investigate a pattern

Open a pattern to see its details. A pattern can show its likely cause as **Agent** or **Eval**. An **Eval** cause means the failures come from the eval itself, for example, a question that doesn't fit the session or judges that disagree. To show only patterns with one cause, select **Agent** or **Eval** next to the search box.

Use the cause and the shape of the pattern to decide what to do next:

- **Spread across many criteria.** This suggests a broader agent issue, for example, ignoring tool results. Fix the agent. To learn more, see [Fix failures with Simulations](https://docs.livekit.io/testing/evals/improve.md#fix-failures-with-simulations).
- **Concentrated in one criterion.** Review the criterion before changing the agent.
- **Describes correct behavior.** The criterion might be incorrect. For example, "Agent correctly refused unauthorized access" describes a desirable behavior. To learn more, see [Check that an eval agrees with you](https://docs.livekit.io/testing/evals/improve.md#check-agreement).

## Use intent and outcome labels

An overall pass rate averages results across all session types and can hide differences between them. [Labels](https://docs.livekit.io/testing/evals/labels.md) let you compare results by user intent and session outcome.

Use these comparisons to identify gaps in agent behavior and eval coverage:

- **Compare pass rates by intent.** An agent might pass 95% of sessions overall, but only 60% of reschedules. Start with the weakest intent.
- **Look for bad outcomes with high pass rates.** Your evals might not cover the behaviors behind those outcomes. Add or adjust them.
- **Check the share labeled Other.** If it grows, users want something you have no label for. To learn more, see [Define labels](https://docs.livekit.io/testing/evals/labels.md#define-labels).
- **Track bad outcomes as an eval.** A data check on outcome rating, for example, "Outcome rating is not bad," turns sessions that end badly into a pass rate.

## Find what changed when a pass rate drops

A pass rate drop doesn't necessarily mean your agent got worse. Check for these causes:

- **A new eval version.** The eval charts mark each version. If you make an eval stricter, its pass rate can drop without any change to the agent.
- **An agent deploy.** If nothing else changed, a drop in pass rate after a deploy points to a regression. To learn more, see [Find the cause of failing sessions](https://docs.livekit.io/testing/evals/improve.md#find-the-cause).
- **A change in traffic.** Changes in how people use your agent can affect the overall pass rate. For example, an increase in sessions with a more difficult intent can lower the average. Compare pass rates by intent to identify these shifts.

## Additional resources

These topics cover acting on what your results show and inspecting individual sessions.

- **[Diagnose and fix eval failures](https://docs.livekit.io/testing/evals/improve.md)**: Find the cause of a failure, fix your agent or your eval, and check that the fix worked.

- **[Intent and outcome labels](https://docs.livekit.io/testing/evals/labels.md)**: Label each session by what the user wanted and how it ended.

- **[Agent insights](https://docs.livekit.io/testing/observability/insights.md)**: Transcripts, traces, logs, and audio for each session.
