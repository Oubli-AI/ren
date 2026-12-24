
## Agent Simulations guides

## Overview

Agent Simulations support many testing workflows, from creating your first scenarios to fixing failures found in production. This topic contains guides for common workflows. Each guide outlines which features to use and the recommended order of operations, with links to reference topics for detailed information about each feature.

A coding agent with LiveKit [Agent Skills](https://docs.livekit.io/reference/developer-tools/agent-skills.md) installed can help you complete the steps in these guides.

## Requirements

Every guide needs the setup listed in [Requirements](https://docs.livekit.io/testing/simulations.md#requirements) for Agent Simulations. Guides with further requirements list them in their first paragraph.

## Get started

Start here when your agent has no scenarios yet.

### Bootstrap coverage for a new agent

Generate draft scenarios from your agent source, then keep the ones worth committing. Generation uploads your source to LiveKit Cloud after you confirm.

1. Run `lk agent simulate text -n 10` to generate and run ten scenarios.
2. In the run view, press `s` to save the batch, or press Enter on a scenario and then `c` to copy only that one.
3. Delete the scenarios that don't match conversations your users have.
4. Tighten the rest. Rewrite `instructions` as a script, restate `agent_expectations` as the required outcome, split any scenario that tests two things, and give each a label that names the situation.
5. Commit the file. To run it on every change, see [Catch regressions in CI](#ci).

To learn more, see [Start from generated scenarios](https://docs.livekit.io/testing/simulations/scenario-group.md#start-from-generated-scenarios) and [Keep a generated scenario](https://docs.livekit.io/testing/simulations/write-a-scenario.md#keep-a-generated-scenario).

## Test what your agent does

These guides evaluate agent behavior during a conversation, including the actions it takes and the requests it refuses. You can run them in text mode, which tests your LLM, tools, and conversation logic without the speech pipeline.

### Verify tool calls and final state

A conversation can sound right and still book the wrong date. For an agent that takes actions, such as booking appointments or placing orders, grade the state it leaves behind as well as the conversation. You need a fake or in-memory version of the data your tools read and write.

1. In the `userdata` field for each scenario, add the starting data and an `expected_state` key that holds the state after the call. Use absolute dates, and pin your agent's clock with an environment variable.
2. In your entrypoint, when a simulation context is present, build the fake backend from the `userdata` field and mock your tools. Outside a simulation, your production backend runs unchanged.
3. Register an `on_simulation_end` (Python) or `onSimulationEnd` (Node.js) callback that compares the final state with the `expected_state` value and calls `ctx.fail()` when they differ.

A scenario then passes only when both the conversation and the final state pass. For a complete scenario file, see [scenarios_tool_accuracy.yaml](https://github.com/livekit/agents/blob/main/examples/hotel_receptionist/scenarios_tool_accuracy.yaml) in the hotel receptionist example. To learn more, see [Work with the simulation context](https://docs.livekit.io/testing/simulations.md#connect-scenarios-to-your-agent) and [Grade on the final state](https://docs.livekit.io/testing/simulations.md#grade-on-final-state).

### Test guardrails and misuse

Test how your agent handles requests that break your policies, callers who keep pushing, and attempts to talk it out of its instructions. Run these scenarios before launch and whenever you change your agent's instructions. Start from a list of what your agent must refuse or escalate.

1. Write scenarios where declining is the pass condition. In the `agent_expectations` field, state what the agent declines and what it does instead, such as offering an alternative, escalating, or recording a callback.
2. Script the caller to push back, for example with a `REACTIONS` block that asks again in different words after a refusal.
3. Run the scenarios with `--samples 3 --pass-rate 1`, which requires every sample to pass.

For a complete scenario file, see [scenarios_guardrails_and_faq.yaml](https://github.com/livekit/agents/blob/main/examples/hotel_receptionist/scenarios_guardrails_and_faq.yaml) in the hotel receptionist example. To learn more, see [Expect a refusal when a refusal is correct](https://docs.livekit.io/testing/simulations/write-a-scenario.md#expect-a-refusal) and [Decide what to cover](https://docs.livekit.io/testing/simulations/scenario-group.md#coverage).

## Test the voice experience

These guides cover running your agent's full STT-LLM-TTS pipeline in audio mode. The simulated user waits up to about 10 seconds for your agent to speak first. To avoid the pause, have your agent greet the caller when the session starts, for example by calling `generate_reply()` in `on_enter`. To learn more, see [Initiating speech](https://docs.livekit.io/agents/multimodality/audio.md#manual).

### Measure latency

Measure the delay a caller hears on each turn, and find the pipeline stage that causes it. Measure latency before a release, after you change a model or provider, and on a schedule to catch slowdowns. Use audio runs. Text runs send their LLM requests to [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#low-priority-requests) at low priority, and their timings don't reflect what a caller hears.

1. Choose the scenarios to measure. Any scenario file works, because an audio run measures latency on every turn. For readings that reflect what most callers hear, use the conversations callers have most often.
2. Run the file in audio mode with `lk agent simulate audio --scenarios scenarios.yaml --samples 3`. To measure your deployed infrastructure rather than a local worker, add `--agent-name my-agent --deployment staging`.
3. In the dashboard, open **View all metrics** for a scenario. **Response timing** shows the delay the caller heard at p50, p95, and p99, where a negative value means the agent talked over the caller. **Component latency** shows the slow stage, and **Latency distribution** shows whether it's slow on every turn.
4. Schedule the run, for example nightly in GitHub Actions, and compare each run with the previous one. Latency doesn't fail a scenario, and a slowdown appears only in these readings. To keep them, export each run with `lk agent simulate export`.

If callers reach your agent by phone, also run a [test by phone](#telephony) and report its results separately. It includes carrier and SIP latency, without the breakdown by stage.

> ℹ️ **Latency under load**
> 
> A simulation measures what each caller hears. To measure how your agent handles many sessions that start at once, use [`lk perf agent-load-test`](https://docs.livekit.io/reference/developer-tools/livekit-cli/perf.md#agent-load-test).

To learn more, see [View all metrics](https://docs.livekit.io/testing/simulations/dashboard.md#metrics), [What an audio run measures](https://docs.livekit.io/testing/simulations.md#what-an-audio-run-measures), and [Schedule the audio pass](https://docs.livekit.io/testing/simulations/ci.md#schedule-audio).

### Test real-world audio conditions

Callers phone from noisy places on poor connections, correct themselves, and spell unusual names. Check that your agent still hears details such as names, phone numbers, and confirmation codes correctly.

1. Write scenarios where the caller corrects a number mid-sentence, gives every detail in one turn, corrects a value during the read-back, or spells a name that sounds like a more common one. List the correct values in a `GROUND TRUTH` block so the simulated user can catch a wrong read-back.
2. To test interruptions, direct the caller in the `instructions` field to interrupt as soon as the agent starts answering, and state what the caller says.
3. Run the file on a clean connection with `lk agent simulate audio --scenarios scenarios.yaml`.
4. Run it again with degraded audio by adding `--background-noise --low-quality-microphone --packet-loss`.
5. In the dashboard, compare the **Speech recognition** readings for the two runs. A drop in the entity scores shows which names, numbers, and codes your agent stops hearing correctly. For interrupted turns, check the time to yield in **Conversation health**.

To learn more, see [Account for realistic caller behavior](https://docs.livekit.io/testing/simulations/write-a-scenario.md#realistic-caller-behavior), [Script an interruption](https://docs.livekit.io/testing/simulations/write-a-scenario.md#script-an-interruption), and [Simulate a degraded connection](https://docs.livekit.io/testing/simulations.md#simulate-a-degraded-connection).

### Test your phone setup end to end

A misconfigured number or trunk blocks every call, however well your agent works. Place real test calls to your agent's number when you set up or change it, and before you open the line to callers. You need an [outbound trunk](https://docs.livekit.io/telephony/making-calls/outbound-trunk.md) with a caller ID to call from.

> 🔥 **Phone tests act on real systems**
> 
> A test by phone has no simulation context, and your agent's tools act on real systems. Use only scenarios that are safe to run against production data.

1. Run `lk agent simulate audio --scenarios scenarios.yaml --to +14155550100 --from +14155550199 --trunk ST_xxxx`. Each scenario places one call.
2. Review the verdicts and the response timing the caller heard.

To learn more, see [Test an agent by phone](https://docs.livekit.io/testing/simulations.md#test-by-phone) and [Telephony testing](https://docs.livekit.io/telephony/testing.md).

## Ship changes safely

These guides cover running your scenarios before a change reaches callers, on every pull request and before each release.

### Catch regressions in CI

Run a fixed set of scenarios on every pull request, and fail the build when a conversation that used to work stops passing. You need a GitHub repository with your LiveKit and model provider keys stored as repository secrets.

1. Write scenarios for the conversations most callers have, their edge cases, and every bug you've fixed in production. Run the file locally once so the CLI adds stable IDs, then commit it.
2. Add a GitHub Actions job on `pull_request` that installs your agent dependencies and the CLI, then runs `lk agent simulate text --scenarios scenarios.yaml --concurrency 5`. Set `LIVEKIT_LEGACY_AUTH=1` in the job so the CLI uses your API key.
3. When the job fails, open the run link in the job log to read the transcripts. To keep the run as a build artifact, export it with `lk agent simulate export <run-id> > run.json`.

For a faster check on every pull request, keep a small subset in a scenario file of its own and run the full file before a release. If a scenario passes inconsistently, see [Measure and reduce flakiness](#flakiness). To learn more, see [Run simulations in CI](https://docs.livekit.io/testing/simulations/ci.md), [Decide what to cover](https://docs.livekit.io/testing/simulations/scenario-group.md#coverage), and [Keep scenario IDs stable](https://docs.livekit.io/testing/simulations/scenario-group.md#scenario-ids).

### Measure and reduce flakiness

Because the simulated user and the judge are both LLMs, the same scenario can pass on one run and fail on the next. Run each scenario several times to separate a real problem from noise.

1. Run `lk agent simulate text --scenarios scenarios.yaml --samples 3`. In the CLI run view, compare pass@k with pass^k. Pass@k is the share of scenarios that passed at least once, and pass^k is the share that passed every time. A gap between them shows inconsistent scenarios.
2. For each inconsistent scenario, compare a failed sample with a passing one to find whether the scenario or your agent is at fault.
3. A scenario that fails every sample is a consistent failure. Fix the agent, sharpen the expectation, or move the scenario to a file you run on demand.

In CI, the `--pass-rate` flag sets the share of samples that must pass. The default, `0.75`, requires 2 of 3. To learn more, see [Run each scenario more than once](https://docs.livekit.io/testing/simulations.md#samples) and [Handle scenarios that pass inconsistently](https://docs.livekit.io/testing/simulations/ci.md#inconsistent-scenarios).

### Validate a deployment before promotion

Simulations against a local worker don't test the build you deploy. Run your scenarios against a [non-production deployment](https://docs.livekit.io/deploy/agents/deployments.md) in LiveKit Cloud, such as `staging`, and promote only a build that passes.

1. Deploy your change to `staging` with `lk agent deploy --deployment staging`, which builds and pushes the image under that deployment.
2. Run `lk agent simulate text --agent-name my-agent --deployment staging --scenarios scenarios.yaml`. For a full pre-release pass, also run `lk agent simulate audio` with the same flags.
3. If every scenario passes, promote the `staging` image to production with [`lk agent promote --deployment staging`](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/deployment.md#promote). Production then runs the exact image your simulations tested, without a rebuild. If a scenario fails, triage the run with `lk agent simulate view` and `lk agent simulate export`.

To learn more, see [Run against a live agent](https://docs.livekit.io/testing/simulations.md#run-against-a-live-agent).

## Improve your agent

These guides cover turning what you learn from production and from experiments into changes you can verify.

### Reproduce a production failure

Turn a bad conversation from production into a scenario, reproduce the failure, fix it, and keep the scenario so the failure can't return unnoticed. You need a recorded session in [agent insights](https://docs.livekit.io/testing/observability/insights.md).

1. On the [**Sessions**](https://cloud.livekit.io/projects/p_/sessions) page, select the session, then **Agent insights** and **Turn into a test**. The dashboard downloads a `scenarios.yaml` file that holds one scenario.
2. Run the scenario before you change anything, for example with `lk agent simulate text --scenarios ~/Downloads/scenarios.yaml`. If it passes, it hasn't captured the failure yet. If the failure came from transcription, turn-taking, or an interruption, run it in audio mode instead.
3. Generalize the scenario. Restate `agent_expectations` as the required outcome, and widen `instructions` to describe a type of caller rather than one person.
4. Fix your agent and run the scenario until it passes. Check your tool descriptions first, because a failure that looks like a reasoning problem often comes from a tool description that doesn't say when to use the tool.
5. Add the scenario to your committed scenario file, and run the whole file to confirm the fix didn't break a related scenario.

You can also have a coding agent run a similar workflow on a schedule. The `improving-livekit-agents` skill finds failure patterns in your [eval](https://docs.livekit.io/testing/evals.md) results, reproduces them in simulations, and opens a pull request for each fix.

To learn more, see [Derive a scenario from a session](https://docs.livekit.io/testing/simulations/derive-a-scenario.md) and [Automate the loop with a coding agent](https://docs.livekit.io/testing/evals/improve.md#automate-the-loop).

### Compare models, providers, or prompts

To choose between two models, voices, or versions of your instructions, run the same scenarios against each and compare the results.

1. Run a baseline with `lk agent simulate text --scenarios scenarios.yaml --samples 3`. Use audio mode instead when the change affects speech, transcription, or turn detection.
2. Change one thing, such as the model, voice, or prompt, and run the same command again.
3. Compare the two runs in the dashboard, or export both with `lk agent simulate export` and match the results by the `scenario_id` field.

Compare the runs on the following measures:

- **Pass rate and pass^k.** Which version passes more scenarios, and how consistently. To read pass^k, open each run with `lk agent simulate view`.
- **Scenarios that changed.** Scenarios that pass in one run and fail in the other. Their transcripts show which reply made the difference.
- **Conversation quality.** Conciseness, unnecessary tool calls, information loss, and redundant statements, reported in both modes.
- **Audio metrics.** Response timing, turn-taking, and speech recognition, reported in audio runs.

To learn more, see [Export a run](https://docs.livekit.io/testing/simulations.md#export-a-run) and [Models](https://docs.livekit.io/agents/models.md).

## Additional resources

These topics cover the features the guides combine.

- **[Agent Simulations](https://docs.livekit.io/testing/simulations.md)**: Run your agent against simulated users, in text or audio mode.

- **[Write a scenario](https://docs.livekit.io/testing/simulations/write-a-scenario.md)**: Persona scripting, outcome-shaped expectations, and the speech patterns that break a live call.

- **[Run simulations in CI](https://docs.livekit.io/testing/simulations/ci.md)**: Automate your scenarios, and choose how often to run each mode.

- **[Review simulation runs in LiveKit Cloud](https://docs.livekit.io/testing/simulations/dashboard.md)**: Read scores, detected issues, metrics, and transcripts for each run.

---

### Agent Evals

---

## Agent Evals

## Overview

Agent Evals score your agent's production sessions against rules you define, for example, "Declines to give medical advice." Evals check facts recorded in the session, such as which tools ran, and use judges to assess what the agent said. Use them to track quality over time and find the sessions where your agent fails.

## Requirements

Before you begin, make sure you have the following:

- **A LiveKit Cloud project** with [agent insights](https://docs.livekit.io/testing/observability/insights.md) turned on.
- **Transcript recording** turned on. Evals score the transcript, so sessions without one can't be scored.
- **The Admin role** on the project to read transcripts. Viewing eval results needs only the Read role.
- **LiveKit Agents** `1.8.9` or later (Python), or `@livekit/agents` `1.9.5` or later (Node.js).

## Key terms

Agent Evals use the following terms:

- **Eval.** A rule for how your agent should behave, for example, "Declines to give medical advice." Each eval has one or more criteria.
- **Criterion.** One check inside an eval. A criterion is either a data check, which reads facts recorded in the session, or a judge question, which judges answer by reading the transcript. To learn more, see [Criteria and scoring](https://docs.livekit.io/testing/evals/criteria.md).
- **Session tag.** A string your agent adds to a session in code, for example, `appointment:booked`, to record a fact that only your agent knows. Data checks, eval filters, and labeling settings can read tags. To learn more, see [Session tags](https://docs.livekit.io/testing/evals/criteria.md#session-tags).
- **Label.** A classification for every session. The **intent** is what the session was about, and the **outcome** is how it ended. Labels aren't scored. To learn more, see [Intent and outcome labels](https://docs.livekit.io/testing/evals/labels.md).
- **Failure pattern.** A group of failed criteria that fail for the same underlying reason, even across different evals. LiveKit finds patterns for you. To learn more, see [Find patterns across failures](https://docs.livekit.io/testing/evals/review.md#failure-patterns).

## How it works

An eval called "Declines to give medical advice" might have three criteria: the agent didn't diagnose, didn't interpret lab results, and recommended seeing a doctor.

When a session ends, LiveKit runs every live eval that applies to it. You [choose which sessions an eval runs on](https://docs.livekit.io/testing/evals/create.md#targeting), for example, only sessions for one agent or with one intent. The session gets a score for each eval and passes if the score reaches the minimum you set for that eval. If the judges disagree too much to answer a question, the result for that eval is **Undecided** instead of **Pass** or **Fail**.

LiveKit also groups failures from all your evals into failure patterns, so you can see the most common reasons your agent fails. To learn more, see [Find patterns across failures](https://docs.livekit.io/testing/evals/review.md#failure-patterns).

> 💡 **Where Agent Evals fit**
> 
> Use [unit tests](https://docs.livekit.io/testing/unit-tests.md) and [Agent Simulations](https://docs.livekit.io/testing/simulations.md) to check behavior before you ship. Use Agent Evals to check that real sessions in production keep meeting your rules, and to find the failures your tests didn't cover. When an eval finds a failure, use Simulations to reproduce it and test your fix. To learn more, see [Fix failures with Simulations](https://docs.livekit.io/testing/evals/improve.md#fix-failures-with-simulations).

## Migrate from JudgeGroup

If your agent runs a `JudgeGroup` in its `on_session_end` callback, move those checks to Agent Evals:

1. Create an eval for each judge you use. For example, replace `tool_use_judge` with data checks on your tool calls, and `safety_judge` with judge questions about the rules your agent must follow.
2. Run both side by side until you trust the new results.
3. Remove the `JudgeGroup` call from your agent.

## In this section

The topics in this section cover how to create evals, review their results, and improve them.

- **[Criteria and scoring](https://docs.livekit.io/testing/evals/criteria.md)**: Learn how each criterion gets its answer, from session data or judges, and how criteria combine into a score.

- **[Create and manage evals](https://docs.livekit.io/testing/evals/create.md)**: Write criteria, choose which sessions an eval runs on, and create and edit evals.

- **[Intent and outcome labels](https://docs.livekit.io/testing/evals/labels.md)**: Label each session by what the user wanted and how it ended.

- **[Review results](https://docs.livekit.io/testing/evals/review.md)**: Find failure patterns, compare results by intent, and investigate pass rate drops.

- **[Diagnose and fix eval failures](https://docs.livekit.io/testing/evals/improve.md)**: Find the cause of a failure, fix your agent or your eval, and check that the fix worked.
