
## Intent and outcome labels

## Overview

Evals measure whether your agent follows defined criteria. Labels provide context about what users want and how their sessions end.

LiveKit assigns each session one intent and one outcome from labels you define:

- **Intent** describes the user's main reason for the conversation, for example, "Book an appointment."
- **Outcome** describes how the conversation ended, for example, "User hung up."

You assign each outcome a rating of good, neutral, or bad. The distribution of outcome ratings provides a measure of session success that's independent of eval results.

Unlike evals, labels don't pass or fail sessions. They help you analyze results by session type and identify patterns that an overall pass rate can hide. For example, a scheduling agent might pass 90% of sessions overall but only 60% of rescheduling sessions. Those sessions might also frequently end with users hanging up, even when all evals pass.

## How labeling works

When a session ends, an LLM analyzes its transcript and selects the intent and outcome that best describe the conversation. It chooses from the labels available to the agent used in the session, comparing the conversation against each label's name and description.

Outcome ratings record your assessment of an outcome. The model doesn't use these ratings when assigning labels.

Labeling runs before evals. This lets evals target sessions by label or check assigned labels in a data check.

Not every session receives a label you've defined:

- **Other** means the model couldn't find a suitable label or wasn't confident enough to select one. For example, if you've only defined booking intents and a session is about a billing question, its intent is Other. LiveKit provides Other for both intents and outcomes, so you don't define it. You can use it like any other label: filter results by it, [target an eval](https://docs.livekit.io/testing/evals/create.md#targeting) to it, or check for it in a [data check](https://docs.livekit.io/testing/evals/criteria.md#data-checks). A growing share of Other sessions can indicate that users have intents you haven't defined labels for.
- **Unlabeled** means LiveKit didn't assign labels to the session. This happens when no labels apply to the session's agent, your [labeling settings](#labeling-settings) exclude the session, or labeling fails.

## View label results

The **Intents and outcomes** section of the eval overview shows how sessions split across your labels and how each group performed. To open it, select **Evals** → [**Overview**](https://cloud.livekit.io/projects/p_/evals/overview) in the dashboard.

The section starts with the number of sessions with good, bad, and neutral outcomes, and the number that are Unlabeled. A chart below it connects sessions in one of the following views:

- **Intent → Outcome:** How sessions with each intent ended.
- **Intent → Eval result:** Which intents pass or fail evals most often.
- **Outcome → Eval result:** Whether sessions with bad outcomes still pass your evals.

Select **Table** to see the same data as rows, with the eval pass rate and the evals that fail most for each label. Select a count or a band in the chart to open its sessions.

To learn how to use these results to find problems, see [Use intent and outcome labels](https://docs.livekit.io/testing/evals/review.md#use-labels).

## Define labels

Define intents and outcomes in the dashboard. You can also limit each label to specific agents. Plan your labels before creating them to avoid overlapping definitions and gaps in coverage.

### Choose your labels

Start with the main reasons users contact your agent and the typical ways those sessions end. You don't need a label for every possible session. Sessions that don't match any defined label receive the **Other** label. Review these sessions yourself, or have your coding agent look through them, to identify intents or outcomes that might need additional labels.

Rate each outcome based on whether it represents a desirable result. For example, "Resolved" is good, while "User hung up" is bad. "Transferred" might be good for an agent that routes calls, but bad for an agent that's expected to resolve them.

The model compares each session against the name and description of every available label. Write descriptions that clearly define which sessions match a label and which don't. For example, the description for "Reschedule an appointment" could be: "The user wants to move an existing appointment to a new time. Not for new bookings or cancellations."

Keep labels of the same kind distinct. If two intents could describe the same session, the model must choose between them. Merge overlapping labels or clarify the distinction in their descriptions.

### Create a label

The following steps use the LiveKit Cloud dashboard.

1. Sign in to the **LiveKit Cloud** [dashboard](https://cloud.livekit.io/).
2. Select **Evals** → [**Library**](https://cloud.livekit.io/projects/p_/evals/library).
3. Select **Create label**.
4. Select **Intent** or **Outcome** for **Kind**.
5. Enter a **Name** and a **Description**. For an outcome, also select a **Rating**.
6. To limit the label to specific agents, select them under **Agents**. By default, a label applies to all agents.
7. Select **Add intent** or **Add outcome**.

> ℹ️ **Labels apply to new sessions**
> 
> A new or updated label applies only to sessions that end afterward. Existing sessions retain their assigned labels. Renaming a label or changing its description doesn't affect evals that target it. Deleting a label does affect those evals, so update their targeting before deleting it.

## Labeling settings

Not every session provides useful data for intent and outcome analysis. Test calls and sessions that end after only a few seconds can skew the results. Labeling settings determine which sessions receive labels and the confidence required for the model to assign a defined label.

Sessions excluded by these settings are **Unlabeled**. Evals that target sessions by intent or outcome also skip Unlabeled sessions, unless you select **Also run on unlabeled sessions** in the eval configuration.

Find these settings under **Evals** → [**Configurations**](https://cloud.livekit.io/projects/p_/evals/configurations), in the **Labeling** section.

You can configure the following settings:

- **Confidence threshold:** Sets the minimum confidence required for the model to assign one of your labels, from 0 to 1. If confidence falls below the threshold, LiveKit assigns the **Other** label. A higher threshold reduces incorrect label assignments but increases the number of sessions labeled Other. The default is 0.7.
- **Minimum session duration:** Excludes sessions shorter than the specified duration, for example, `30s`. Leave this field empty to apply no duration limit.
- **Minimum user turns:** Excludes sessions where the user speaks fewer times than the specified number. The default is 1.
- **Skip sessions with these tags:** Excludes sessions with any of the specified [session tags](https://docs.livekit.io/testing/evals/criteria.md#session-tags), such as `internal` or `test`. Separate tags with commas.

Changes apply only to new sessions. Existing sessions retain their assigned labels.

## Limits

Labels have limits at both the agent and project levels.

Each agent can have up to 50 active intents and 50 active outcomes. Labels that apply to all agents count toward the limit for every agent.

Each project can have up to 500 active intents and 500 active outcomes.

## Additional resources

These topics cover targeting evals by label and comparing results by label.

- **[Create and manage evals](https://docs.livekit.io/testing/evals/create.md)**: Write criteria, choose which sessions an eval runs on, and create and edit evals.

- **[Review results](https://docs.livekit.io/testing/evals/review.md)**: Find failure patterns, compare results by intent, and investigate pass rate drops.

- **[Criteria and scoring](https://docs.livekit.io/testing/evals/criteria.md)**: Learn how each criterion gets its answer, from session data or judges, and how criteria combine into a score.
