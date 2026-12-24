
## Run simulations in CI

## Overview

A committed `scenarios.yaml` file lets you automate simulations. The same scenarios behave consistently on every execution, and a regression in multi-turn behavior fails the job the way a broken unit test does.

This topic covers when to run simulations and how to integrate them into your continuous integration (CI) pipeline. To learn how to write the scenarios themselves, see [Write a scenario](https://docs.livekit.io/testing/simulations/write-a-scenario.md). To learn which scenarios your scenario group needs, see [Build a scenario group](https://docs.livekit.io/testing/simulations/scenario-group.md).

## Requirements

Before you begin, make sure you have a LiveKit Cloud project and an authenticated CLI. For versions and setup, see [Requirements](https://docs.livekit.io/testing/simulations.md#requirements).

## When to run simulations

A simulation runs a whole conversation and grades it with a judge, so it costs more than a unit test and takes longer. Use these guidelines to decide when to run each mode.

**Keep simulations out of your development loop.** While you're building a behavior, the feedback has to be immediate. Use the [Agent Console](https://docs.livekit.io/testing/agent-console.md) to talk to your agent directly, and [unit tests](https://docs.livekit.io/testing/unit-tests.md) for turn-level assertions that finish in seconds. Move to a simulation once the behavior works and you want to verify it across a full conversation.

**Run text simulations on every commit.** Text mode drops the STT and TTS pipeline, so a run exercises your LLM, tools, and conversation logic at a cost that fits a per-commit job. At this cadence, a regression surfaces in the same change that introduced it.

**Reserve audio simulations for a schedule.** Audio runs execute in real time and call your STT and TTS providers on every turn. Run them nightly, before a release, or when a change affects speech, turn-taking, or interruption handling.

Each mode suits a different point in your pipeline:

| When to run | Mode | What it catches |
| --- | --- | --- |
| Every commit or pull request | Text | Regressions in conversation flow, tool selection and arguments, and final state. |
| Nightly or before a release | Audio | Everything a text run catches, plus turn-taking, interruption handling, transcription accuracy, and the latency a caller hears. |

> ℹ️ **Text runs yield to production traffic**
> 
> LiveKit schedules LLM requests from text-mode simulations at [low priority](https://docs.livekit.io/agents/models/inference.md#low-priority-requests) and sends them only as spare capacity becomes available in the inference quota for your project, so an automated run can't take capacity from live voice sessions. This applies to every model available through [LiveKit Inference](https://docs.livekit.io/agents/models.md). Audio simulations run at normal priority because they exercise the realtime pipeline.

## GitHub Actions

The CLI needs no CI-specific configuration. It drops its interactive display when stdout isn't a terminal or when the `CI` environment variable is present, so the job log reads line by line, and it exits non-zero when any scenario fails, so a regression fails the job without extra scripting.

Authenticate the CLI with `LIVEKIT_URL`, `LIVEKIT_API_KEY`, and `LIVEKIT_API_SECRET` from repository secrets, and set `LIVEKIT_LEGACY_AUTH=1` so that the CLI [uses the API key](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#api-key-auth). Because the CLI starts your real agent as a local worker, the workflow also has to install the dependencies for your agent and provide any API keys it reads:

**Python**:

```yaml
name: Agent Simulations

on:
  pull_request:

jobs:
  simulate:
    runs-on: ubuntu-latest
    env:
      LIVEKIT_LEGACY_AUTH: '1'
      LIVEKIT_URL: ${{ secrets.LIVEKIT_URL }}
      LIVEKIT_API_KEY: ${{ secrets.LIVEKIT_API_KEY }}
      LIVEKIT_API_SECRET: ${{ secrets.LIVEKIT_API_SECRET }}
      # Any keys your agent plugins read.
      OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv sync

      - name: Install the LiveKit CLI
        run: curl -sSL https://get.livekit.io/cli | bash

      - name: Run simulations
        run: lk agent simulate text --scenarios scenarios.yaml --concurrency 5

```

---

**Node.js**:

```yaml
name: Agent Simulations

on:
  pull_request:

jobs:
  simulate:
    runs-on: ubuntu-latest
    env:
      LIVEKIT_LEGACY_AUTH: '1'
      LIVEKIT_URL: ${{ secrets.LIVEKIT_URL }}
      LIVEKIT_API_KEY: ${{ secrets.LIVEKIT_API_KEY }}
      LIVEKIT_API_SECRET: ${{ secrets.LIVEKIT_API_SECRET }}
      # Any keys your agent plugins read.
      OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - run: npm ci

      - name: Install the LiveKit CLI
        run: curl -sSL https://get.livekit.io/cli | bash

      - name: Run simulations
        run: lk agent simulate text --scenarios scenarios.yaml agent.ts

```

The `--scenarios` flag runs your committed file. Without it, the CLI generates new scenarios from your agent source, so each run tests a different set. To grade a deployed agent instead of one spawned from the checkout, add `--agent-name` with the registered agent name, or `""` to target the [default project agent](https://docs.livekit.io/agents/server/agent-dispatch.md).

Commit scenario IDs along with the file. The CLI requires an ID on every scenario, and a CI run can't prompt to add missing ones. To learn more, see [Keep scenario IDs stable](https://docs.livekit.io/testing/simulations/scenario-group.md#scenario-ids).

> ⚠️ **Keep credentials in secrets**
> 
> Pass keys through `${{ secrets.* }}`. An inline `LIVEKIT_URL` is safe, but an API key or secret in a committed workflow is a leaked credential.

### Generate a workflow in the dashboard

LiveKit Cloud can generate a GitHub Actions workflow for you. The generated workflow tests an agent that's already deployed. Use it to check your agent against the committed scenarios on every pull request, for example to confirm that new or edited scenarios pass against the agent in production. To test agent changes before you deploy them, use the examples in [GitHub Actions](#github-actions) instead.

> ℹ️ **Open a run**
> 
> To open a run, select its run ID in the **Run history** table on the **Simulations** page, or select one from the list in the **Run history** section on the scenario group page.

To generate the workflow, open a run on the [**Simulations**](https://cloud.livekit.io/projects/p_/simulations/runs) page and select **Add to CI**. Copy the workflow, or select **Download** to save it as `agent-simulations.yml`.

Generate the workflow from a run that tested a deployed agent, one started with `--agent-name`. A run that started your agent as a local worker records a temporary agent name, which no longer exists after the run. To use a workflow generated from one, replace the `--agent-name` value with your agent's registered name, or `""` to target the default agent.

Use the following steps to set it up:

1. Commit the workflow to `.github/workflows/` in your repository.
2. Commit your `scenarios.yaml` file to the root of the repository.
3. Add `LIVEKIT_URL`, `LIVEKIT_API_KEY`, and `LIVEKIT_API_SECRET` as repository secrets.

The generated workflow differs from the examples in [GitHub Actions](#github-actions) in the following ways:

- **Grades the deployed agent.** It passes `--agent-name` with the agent the run tested.
- **Runs in text mode.** To add an audio pass, see [Schedule the audio pass](#schedule-audio).
- **Runs in non-interactive mode.** It passes the `--yes` flag and the CLI adds any missing scenario IDs to the copy of `scenarios.yaml` in the CI checkout. Those IDs aren't saved to your repository, so commit IDs with the file to keep them the same between runs. To learn more, see [Keep scenario IDs stable](https://docs.livekit.io/testing/simulations/scenario-group.md#scenario-ids).

### Schedule the audio pass

Run audio as a separate workflow rather than adding it to the text job. The steps are identical apart from the subcommand, so only the triggers change. The following example runs an audio pass every day at 06:00 UTC, and lets you start one on demand:

```yaml
on:
  # Adds a Run workflow button on the Actions tab, for an audio pass on demand.
  workflow_dispatch:
  # Runs automatically at 06:00 UTC every day.
  schedule:
    - cron: '0 6 * * *'

# ... same steps, with:
#   run: lk agent simulate audio --scenarios scenarios.yaml --concurrency 5

```

GitHub reads the `cron` value in UTC rather than your local timezone, so convert the hour you want before you set it.

To learn more about what an audio run measures, see [Audio simulations](https://docs.livekit.io/testing/simulations.md#audio-simulations).

## Triage a failed run

A failed job prints a link to the run in the dashboard, where the transcript for each scenario shows what the simulated user said and how your agent answered. A run started from GitHub Actions also links back to the workflow run. To learn how to read a run in the dashboard, see [Review simulation runs in LiveKit Cloud](https://docs.livekit.io/testing/simulations/dashboard.md).

From the terminal, list recent runs and reopen any of them:

```bash
lk agent simulate list
lk agent simulate view <run-id>

```

To analyze a run outside the CLI, export it as JSON. The export includes the run, its summary, and the exact per-job chat contexts, which is useful for archiving results as a build artifact:

```bash
lk agent simulate export <run-id> > run.json

```

The transcript tells you which side is at fault: your agent, or the scenario describing it. For guidance on failed runs, see [Keep your scenarios passing](#keep-scenarios-passing).

## Keep your scenarios passing

By default, any failing scenario fails the whole job. A scenario your agent has never passed can therefore block builds until someone fixes or removes it.

When you add a scenario that fails, take one of these actions:

- **Fix the agent.** The correct outcome when the scenario describes real, required behavior.
- **Sharpen the expectation.** Vague `agent_expectations` values produce judgments that vary between runs. To learn more, see [State expectations as outcomes](https://docs.livekit.io/testing/simulations/write-a-scenario.md#state-expectations-as-outcomes).
- **Leave it out of the committed file.** Keep aspirational scenarios in a separate file and run them on demand until you implement the behavior.

Rewriting the scenario is often the fix. A failing scenario whose instructions wander or whose expectation describes the conversation instead of the result grades unreliably however the agent behaves. To learn more, see [Write a scenario](https://docs.livekit.io/testing/simulations/write-a-scenario.md).

Pin time-sensitive scenarios to absolute dates as well. Otherwise a scenario that passes today starts failing months later for reasons unrelated to your agent.

### Handle scenarios that pass inconsistently

Because the simulated user and the judge are both LLMs, some scenarios pass on most runs and fail on a few. In a job that runs each scenario once, one failed scenario fails the job. To let a scenario pass when it succeeds most of the time rather than every time, run each scenario more than once with the `--samples` flag:

```yaml
      - name: Run simulations
        run: lk agent simulate text --scenarios scenarios.yaml --samples 3 --concurrency 5

```

In a sampled run, a failed sample doesn't fail the job by itself. The job fails only when a scenario falls below the [pass rate](https://docs.livekit.io/testing/simulations.md#pass-rate), which defaults to 2 of 3 samples passing. If a scenario fails all three samples, the failure is consistent. Follow one of the actions in [Keep your scenarios passing](#keep-scenarios-passing).

When a scenario passes some samples and fails others, open its result in the dashboard, where each sample has its own [tab](https://docs.livekit.io/testing/simulations/dashboard.md#repeated-scenarios). Compare a failed sample with a passing one to find the cause:

- **The simulated user behaved differently.** The instructions leave the simulated user room to wander. To learn how to keep it on script, see [Script the simulated user](https://docs.livekit.io/testing/simulations/write-a-scenario.md#script-the-simulated-user).
- **The conversations match but the verdicts differ.** The expectation is too vague to grade consistently. To learn more, see [State expectations as outcomes](https://docs.livekit.io/testing/simulations/write-a-scenario.md#state-expectations-as-outcomes).
- **Your agent answered the same request differently.** The inconsistency is in your agent. Fix the agent so it handles the request the same way every time.

## Additional resources

The following resources contain additional information about simulations and testing.

- **[Write a scenario](https://docs.livekit.io/testing/simulations/write-a-scenario.md)**: Write instructions and expectations that surface real failures.

- **[Build a scenario group](https://docs.livekit.io/testing/simulations/scenario-group.md)**: Decide which scenarios your scenario group needs.

- **[Derive a scenario from a session](https://docs.livekit.io/testing/simulations/derive-a-scenario.md)**: Derive a scenario from a recorded session and keep it.

- **[Unit tests](https://docs.livekit.io/testing/unit-tests.md)**: Turn-level assertions cheap enough to run on every commit.
