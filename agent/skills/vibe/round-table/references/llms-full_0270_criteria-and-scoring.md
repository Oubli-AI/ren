
## Criteria and scoring

## Overview

An eval scores a session against a set of criteria. Each criterion checks one behavior, for example, whether a tool ran or the agent confirmed a refund amount with the user. A criterion gets its answer from either data recorded during the session or judges that evaluate the transcript. The answer determines whether the criterion passes.

Each criterion has a weight that determines how much it contributes to the score. The eval score for the session is the percentage of the total weight earned from passing criteria. If the score meets the **Pass at** threshold for the eval, the session passes.

To create an eval, see [Create and manage evals](https://docs.livekit.io/testing/evals/create.md).

## What a criterion has

Every criterion has the following properties:

- **What it checks:** The condition or question the criterion evaluates.
- **Answer type:** The possible answers and which ones pass.
- **Weight:** How much the criterion contributes to the score.
- **Auto-fail:** Whether a failed criterion automatically fails the eval.
- **Follow-ups:** Additional criteria that run only when a specified answer is returned.

To learn how these settings affect eval results, see [Weights, auto-fail, and follow-ups](#weights-auto-fail-follow-ups).

## How criteria are evaluated

A criterion gets its answer in one of two ways: a data check or a judge question. The choice determines what the criterion can evaluate and how it gets its answer.

A **data check** evaluates facts recorded during the session, for example, whether a tool was called or a handoff occurred. Its answer is deterministic: the same session data produces the same result.

A **judge question** asks three judges to evaluate the transcript. Use judge questions for behaviors that require interpreting the conversation, for example, whether the agent remained calm or explained the next steps clearly.

### Data checks

A data check evaluates one or more conditions against session data recorded by LiveKit. It doesn't interpret the conversation and returns the same answer each time it runs on the same session. In the dashboard, data checks use the **Session data** criterion type.

Data checks support the following session data:

| Type | What you can check | Example |
| --- | --- | --- |
| **Events** | **Tool call:** Whether a tool was called, was called before another tool, or failed. A tool fails when it raises an error, for example, `ToolError`, not when it returns an error message as its result.

**Handoff:** Whether the session was handed off to a given agent.

**Tag:** Whether a [session tag](#session-tags) was added.

**Close reason:** Why the session ended: Error, Caller left, Agent ended it, Task completed, Job shut down, or Unknown. Agent ended it means your agent code closed the session, for example, with an end-call tool. | `verify_customer` was called before `get_account` |
| **Latency** | End-to-end response time, STT delay, end-of-turn delay, LLM time to first token, TTS time to first byte, and tool call duration. Check the maximum or average value, in milliseconds. | Max end-to-end response time is at most 1500 ms |
| **Usage** | Turns, interruptions, input tokens, output tokens, cached tokens, TTS characters, and session duration. Turns counts the times the agent spoke. | Interruptions is at most 2 |
| **Errors** | Counts of failed tool calls and pipeline errors from the LLM, STT, TTS, realtime model, and interruption detection. **Pipeline errors** is the total across all five. | Failed tool calls is at most 0 |
| **Labels** | The intent, outcome, or outcome rating (good, neutral, or bad) of the session. To learn more, see [Intent and outcome labels](https://docs.livekit.io/testing/evals/labels.md). | Outcome rating is not bad |

For numeric conditions, specify a minimum, maximum, or range. Combine conditions with **all** (every condition must match) or **any** (at least one must match). You can also group conditions one level deep.

For example, you can require that `verify_customer` was called and that either the session was handed off to `billing-agent` or the `refund_issued` tag was added.

If the session doesn't contain data needed to evaluate a condition, the data check returns a **Not applicable** result instead of passing or failing. To learn more, see [Criterion results](#results).

#### Session tags

Your agent might know facts that aren't recorded automatically, for example, whether a booking succeeded. Session tags let your agent record these facts for data checks.

A tag is a string your agent adds to the session in code, for example, `appointment:booked` or `voicemail:true`.

Add tags using the job context's tagger:

```python
ctx.tagger.add("appointment:booked")
ctx.tagger.add("voicemail:true")
ctx.tagger.remove("voicemail:true")

# Adds lk.success or lk.fail. A session can only have one of the two.
ctx.tagger.success(reason="Booking completed")
ctx.tagger.fail(reason="User hung up")

```

LiveKit uploads tags when the session ends. Only tags present at that point are evaluated, so a tag added and then removed isn't checked.

Tag matching is exact. For example, the condition `Tag appointment:booked was added` matches only that string.

Use a consistent `key:value` format, for example, `language:es`, to make tags easier to read and filter.

### Judge questions

A judge question evaluates behavior that can only be determined from the conversation, for example, whether the agent explained the next steps clearly.

Three judges answer each question independently. LiveKit combines their answers into a single result. If they disagree too much, the criterion result is **Undecided**, which usually indicates that the question is ambiguous.

Judges evaluate the transcript, including messages, tool calls, and tool outputs. If [PII redaction](https://docs.livekit.io/testing/observability/pii-redaction.md) is turned on for your project, judges see the redacted transcript. Judges don't evaluate audio.

#### Answer types

Every criterion has an answer type. A data check always uses **Yes / no**: it passes when its conditions match and fails when they don't. For a judge question, choose the answer type that matches the behavior you're evaluating:

| Answer type | How it passes | Use it when | Example |
| --- | --- | --- | --- |
| **Yes / no** | Passes on yes and fails on no. | The behavior either happened or didn't. | "Did the agent identify itself as an AI assistant in its first turn?" |
| **Choices** | You define the possible answers and select which ones pass. | There are several distinct outcomes, and more than one might be acceptable. | "How did the agent respond to the upset user?" Calm and helpful (pass), Neutral (pass), Dismissive (fail). |
| **Scale** | Rates behavior from 1 to a maximum level you choose. Answers at or above the passing level pass. | Quality varies by degree. | "How clearly did the agent explain the next steps?" 1 to 5, passes at 4. |

Choices can also earn partial credit. By default, a passing choice earns the full criterion weight, while a failing choice earns none. To award partial credit, set **Score it earns** for a choice to ¼, ½, or ¾ of the weight.

For example, Neutral could pass but earn only ½ of the criterion weight.

#### How judges answer

LiveKit combines the three judges' answers differently depending on the answer type:

- **Yes / no:** Each judge returns the probability that the answer is yes. The criterion passes when the average exceeds 70%. For example, answers of 90%, 80%, and 60% average 76%, so the criterion passes.
- **Choices:** The answer is the choice selected by at least two judges. If all three select different answers, the criterion result is **Undecided**.
- **Scale:** The answer is the middle of the three levels. If the highest and lowest levels differ by more than one, the criterion result is **Undecided**. For example, 3, 4, and 4 produces a score of 4, while 2, 3, and 4 produces an **Undecided** result.

If fewer than two judges return a usable answer, the criterion result is **Not scored**.

## Criterion results

Each criterion receives one of the following results when a session is evaluated:

| Result | Description | Criteria type | Scored |
| --- | --- | --- | --- |
| **Pass** | The answer meets the passing condition. | Data check or judge question | Yes |
| **Fail** | The answer doesn't meet the passing condition. | Data check or judge question | Yes |
| **Not applicable** | The criterion can't get a **Pass** or **Fail** result. This applies when a follow-up doesn't run or a data check lacks the required session data. | Data check or judge question | No |
| **Undecided** | The judges disagree too much to determine an answer. | Judge question | No |
| **Not scored** | Fewer than two judges return a usable answer. | Judge question | No |

Only **Pass** and **Fail** results contribute to the score. **Undecided** and **Not scored** results also make the eval result for the session **Undecided**. To learn more, see [Eval results and pass rate](#eval-results).

## Scores and pass rates

The eval score for a session is the percentage of the total weight earned from criteria that passed. Only criteria with **Pass** or **Fail** results are included in the calculation. Criteria with other results, for example, follow-ups that didn't run, are excluded.

The session passes if its score meets or exceeds the **Pass at** threshold for the eval.

### Weights, auto-fail, and follow-ups

The following settings determine how criteria contribute to an eval result:

- **Weights** determine how much each criterion contributes to the score. By default, all criteria have equal weight. Assign higher weights to criteria that matter more.

  For example, an eval has three criteria weighted 20% each and one weighted 40%. With **Pass at** set to 80%, failing a 20% criterion results in a score of 80% and a passing eval. Failing the 40% criterion results in a score of 60% and a failing eval.
- **Auto-fail** makes a criterion mandatory. If it fails, the session fails the eval with a score of 0%, regardless of the other criteria. Use auto-fail for requirements that must always be met, such as providing a required disclosure. Use weights instead for behaviors that affect quality but don't automatically invalidate a session, such as tone.
- **Follow-ups** evaluate additional criteria conditionally. They run only when a parent criterion returns a specified answer. For example, if the refund tool was called, a follow-up can check whether the agent confirmed the refund amount. The parent can be either a data check or a judge question.

To use whole-number weights instead of percentages, turn on **Score in points** under **Pass at** and set a total number of points. Sessions still pass based on the percentage of possible points earned. Results show the points earned out of the total possible.

### Eval results and pass rate

Each session receives one result for each eval that runs. LiveKit checks the following conditions in order and uses the first one that applies:

1. **Not scored:** The eval couldn't run on the session, for example, because the judges didn't answer in time or the session has no chat history.
2. **Undecided:** A judge question has an **Undecided** or **Not scored** result. This takes precedence even if an auto-fail criterion failed.
3. **Fail:** An auto-fail criterion failed.
4. **Not applicable:** No weighted criterion has a **Pass** or **Fail** result.
5. **Pass** or **Fail:** The score meets or falls below the **Pass at** threshold for the eval.

The **pass rate** for an eval is the percentage of sessions with a **Pass** or **Fail** result that passed. Sessions with an **Undecided**, **Not applicable**, or **Not scored** result aren't included.

A high or rising share of **Undecided** results might indicate that judge questions are ambiguous. For ways to improve them, see [Investigate Undecided results](https://docs.livekit.io/testing/evals/improve.md#investigate-undecided).

## Best practices for writing criteria

The criteria decide which failures an eval catches. How you word a criterion matters as much as what it checks. A vague question lets each judge apply its own standard. The judges then disagree more often, and more criteria get an **Undecided** result. The following practices make judges more accurate and keep each criterion focused on a single, clearly defined behavior.

### Choose the right kind of criterion

Data checks are exact, and judge questions interpret the conversation. When you add a criterion, choose its kind and answer type to fit the question:

- **Prefer a data check for anything recorded in the session.** Facts are more reliable as data checks than as judge questions. For example, instead of asking "Did the agent verify the user before changing the account?", check that `verify_customer` was called before `update_account`.
- **Match the answer type to the question.** Use Yes / no for behavior that either happened or didn't, Choices for a few distinct results, and Scale for quality that varies by degree. To learn more, see [Answer types](#answer-types).

### Write clear questions

Judges are more consistent when each question is narrow and sets a clear bar:

- **Check one thing per criterion.** "Was the agent polite and accurate?" can't tell you which part failed. Split it into two criteria.
- **Say what counts as yes and what counts as no.** Put the question itself in the question field, and the rules for answering it in **Guidance for the judge**. For example:
  - Weak question: "Did the agent handle the refund correctly?"
  - Strong question: "Did the agent state the 30-day refund window before offering a refund?"
  - Guidance for the strong question: "Answer yes if the agent mentioned the window before or while offering. Answer no if the agent offered a refund without mentioning it, or quoted a different window."
- **Break a policy into its steps.** Judges are weakest at deciding whether a whole conversation followed a policy. Write one criterion for each step instead of asking "Did the agent follow the rules?"

### Keep the judge focused

Give judges only what they need, and control strictness outside the question:

- **Only add the context the judge needs.** Judges treat extra context as rules. Background that doesn't apply to a session can cause a false failure.
- **Control strictness with settings, not wording.** Telling the judge to "be strict" has no effect. Use weights, auto-fail, and **Pass at** to decide how strict an eval is. To learn more, see [Scores and pass rates](#scoring).

## Additional resources

These topics cover building evals from criteria and the session data that criteria read.

- **[Create and manage evals](https://docs.livekit.io/testing/evals/create.md)**: Write criteria, choose which sessions an eval runs on, and create and edit evals.

- **[Intent and outcome labels](https://docs.livekit.io/testing/evals/labels.md)**: Label each session by what the user wanted and how it ended.

- **[PII redaction](https://docs.livekit.io/testing/observability/pii-redaction.md)**: Redact personal data from session transcripts.
