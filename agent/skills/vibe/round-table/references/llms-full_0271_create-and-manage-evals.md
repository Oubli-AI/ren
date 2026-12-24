
## Create and manage evals

## Overview

An eval turns a rule for your agent into a check that runs on every matching session. To create one, you write its criteria, choose which sessions it runs on, and set the score a session needs to pass. This topic covers creating and editing evals. To learn how criteria get their answers and combine into a score, see [Criteria and scoring](https://docs.livekit.io/testing/evals/criteria.md).

You can manage evals in the following ways:

- **LiveKit Cloud dashboard:** Navigate to **Evals** → [**Library**](https://cloud.livekit.io/projects/p_/evals/library) to build and edit evals. The instructions in this topic use the dashboard.
- **LiveKit CLI:** Create and update evals from your terminal. To learn more, see the [LiveKit CLI reference](https://docs.livekit.io/reference/developer-tools/livekit-cli.md).
- **LiveKit Cloud MCP server:** Ask your coding agent to set up evals for you, for example, "Add an eval that checks my agent verifies the user before changing their account." To learn more, see [LiveKit Cloud MCP server](https://docs.livekit.io/reference/api.md#mcp).

## Create an eval

The following steps use the LiveKit Cloud dashboard.

1. Sign in to the **LiveKit Cloud** [dashboard](https://cloud.livekit.io/).
2. Select **Evals** → [**Library**](https://cloud.livekit.io/projects/p_/evals/library).
3. Select **Create eval**.
4. Name the eval after the behavior it checks, for example, "Verifies identity before account changes." Names appear in your results, so make each one unique. Add a short description.
5. Select **Add criterion**. Select **Session data** for a data check, or **Yes / no**, **Choices**, or **Scale** for a judge question. Repeat for each criterion. To learn more, see [Best practices for writing criteria](https://docs.livekit.io/testing/evals/criteria.md#best-practices).
6. Set **Pass at**, the lowest score that passes. To learn more, see [Scores and pass rates](https://docs.livekit.io/testing/evals/criteria.md#scoring).
7. Optional: To give some criteria a bigger share of the score, turn on **Adjust weights** under **Pass at**. The switch appears once the eval has two or more criteria.
8. Under **When to score**, choose which sessions the eval runs on. To target by intent or outcome, [define your labels](https://docs.livekit.io/testing/evals/labels.md#define-labels) first. To learn more, see [Choose which sessions an eval runs on](#targeting).
9. Select **Save draft**.
10. Select **Promote to production**, then select **Promote as v1** to confirm. The eval goes live and scores new sessions from then on.

## Choose which sessions an eval runs on

By default, an eval runs on every session for every agent. Narrow it to the sessions it applies to so it scores the sessions it was written for. For example, a booking eval that runs on billing calls fails those calls and lowers the pass rate.

To narrow an eval, go to **When to score**. Select the agents in **From**, then select **Add filter** for each condition. You can filter sessions by the following:

- **Tags** and **Excluded tags**
- **Duration**
- **Caller turns**, the fewest turns the user takes.
- **Intent** and **Outcome** [labels](https://docs.livekit.io/testing/evals/labels.md). Sessions with no label are skipped unless you select **Also run on unlabeled sessions**.

For example, run a booking eval only on sessions for your scheduling agent where the intent is "Book an appointment." Add a minimum duration to skip sessions where the user hung up right away.

To score only sessions where a tool ran, add a data check for the tool call and put the other criteria in its [follow-ups](https://docs.livekit.io/testing/evals/criteria.md#weights-auto-fail-follow-ups).

## Edit an eval

Expect to revise an eval after it first runs, and again as your agent changes. To decide what to change, see [Diagnose and fix eval failures](https://docs.livekit.io/testing/evals/improve.md).

The following steps use the LiveKit Cloud dashboard.

1. Sign in to the **LiveKit Cloud** [dashboard](https://cloud.livekit.io/).
2. Select **Evals** → [**Library**](https://cloud.livekit.io/projects/p_/evals/library).
3. Open the actions menu in the row for the eval and select **Edit**. You can also select the eval, then select the **Definition** tab.
4. Make your changes and select **Save draft**.
5. Select **Promote to production**, then confirm to publish the new version.

To stop an eval without losing its results, open its actions menu and select **Deactivate eval**. A deactivated eval doesn't score sessions. To turn it back on, select **Reactivate eval**.

> ℹ️ **Evals are versioned**
> 
> A new version only scores sessions that end after you promote it. Past results aren't re-scored, and drafts can't be run on past sessions. The **Definition** tab for the eval lists every version. Each chart for the eval marks where a version starts, so you can see whether an edit changed the pass rate.

## Limits

Evals have limits per project, per agent, and per judge question.

Each project can have up to 500 evals. Deactivated evals don't count.

Each agent can have up to 100 criteria, follow-ups included, across the promoted versions of all evals that run on it. Evals that run on all agents count toward the limit for every agent. Promoting, restoring, or reactivating an eval fails if it puts an agent over the limit.

A judge question can be up to 150 characters.

## Additional resources

These topics cover writing criteria and reading the results of your evals.

- **[Criteria and scoring](https://docs.livekit.io/testing/evals/criteria.md)**: Learn how each criterion gets its answer, from session data or judges, and how criteria combine into a score.

- **[Intent and outcome labels](https://docs.livekit.io/testing/evals/labels.md)**: Label each session by what the user wanted and how it ended.

- **[Review results](https://docs.livekit.io/testing/evals/review.md)**: Find failure patterns, compare results by intent, and investigate pass rate drops.
