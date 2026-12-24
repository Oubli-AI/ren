
## Build a scenario group

## Overview

A single scenario shows whether your agent handled one conversation. A committed scenario group verifies that the behavior you depend on still holds as your agent changes.

Your scenarios live in a `scenarios.yaml` file committed with your agent code. LiveKit Cloud tracks each scenario file as a [scenario group](https://docs.livekit.io/testing/simulations.md#key-terms) and shows its results across runs in the [dashboard](https://docs.livekit.io/testing/simulations/dashboard.md#scenario-groups). Each scenario names an outcome your agent must reach, and the file as a whole is what every run verifies. Because the file lives in your repository, it's reviewable in a diff, it grows as your agent grows, and it runs the same way on your machine and in automation.

[Agent Simulations](https://docs.livekit.io/testing/simulations.md) grade a whole conversation rather than a single turn, so the group is the evidence that your agent still behaves as you expect. Keep it focused as it grows. A project can have more than one scenario group, one for each scenario file. For example, you can keep a fast subset of scenarios in a separate file and run it on its own.

This topic covers building the group, organizing it, and keeping it reproducible. To learn more about the scenario format, see [Write a scenario](https://docs.livekit.io/testing/simulations/write-a-scenario.md).

## Requirements

Before you begin, make sure you have a LiveKit Cloud project and an authenticated CLI. For versions and setup, see [Requirements](https://docs.livekit.io/testing/simulations.md#requirements).

## What belongs in a scenario

Every scenario runs a whole conversation, spending tokens on the simulated user, your agent, and the judge. That's what makes outcome-based grading possible. Add scenarios selectively, so each one tests something the others don't.

Add a scenario when the answer depends on how a conversation unfolds:

- **Multi-turn flow.** Whether the agent reaches the goal when the caller changes their mind, backtracks, or supplies information out of order.
- **Memory across turns.** Whether details gathered early survive to the end of the call.
- **Misuse resistance.** Whether the agent holds its instructions under pressure.
- **End state.** Whether the conversation produced the right booking, transfer, or record.

Use a [unit test](https://docs.livekit.io/testing/unit-tests.md) instead when you can state the expected result for a single turn. Turn-level assertions on messages, tool calls, and arguments run in a normal test suite, are more cost effective than a simulation, and return in seconds. Use the [Agent Console](https://docs.livekit.io/testing/agent-console.md) while you're still developing the behavior.

> 💡 **Move repeat failures down the stack**
> 
> A scenario that fails the same way every time is usually describing a turn-level bug. Once you know the specific message or tool call at fault, a unit test identifies it more cheaply than a simulation and catches it earlier.

## Start from generated scenarios

Writing scenarios from an empty file means inventing every case yourself. Generate a first pass from your agent source instead, then keep what's useful:

```bash
lk agent simulate text -n 10

```

The CLI reads your agent source, generates ten scenarios, and runs them. To keep the batch, press `s` in the run view and save it as `scenarios.yaml` in your project. On later runs, pass that file with `--scenarios scenarios.yaml`.

Generated scenarios are a starting point. Read them before you commit them. The generator infers intent from your code, so it produces plausible conversations rather than the ones your users actually have. Delete the scenarios that don't matter and rewrite the expectations that are too vague to grade. To learn more about best practices, see [Write a scenario](https://docs.livekit.io/testing/simulations/write-a-scenario.md).

> ℹ️ **Generation uploads your source**
> 
> Generating from source uploads your code to LiveKit Cloud so the generator can read it. The CLI asks you to confirm before it does. Pass `--yes` to skip the prompt in a non-interactive shell.

## Organize your scenarios

When the file grows past a handful of scenarios, it needs structure to stay navigable when a run fails.

### Keep scenario IDs stable

Every scenario carries an `id`, and the file itself carries one:

```yaml
id: SCNG_9nF2kQwPbXtR
name: Room booking
scenarios:
  - id: SCN_4mTvH7yLdKpZ
    label: Book a king room for one night
    instructions: |
      PERSONA: Jordan Reyes, booking a one-night stay. Friendly, answers one
      question at a time, and volunteers nothing unasked.
      OPENING LINE: "Hi, I'd like to book a king room for the 9th."
      FACTS (reveal each only when asked, one per turn):
      - checking in 2026-06-09, checking out the 10th
      - one guest
      - email: jordan.reyes@example.com
      - phone: 5550142
      DO, IN ORDER:
      1. Book the room and answer each question one at a time.
      2. Don't end the call until the agent confirms the booking.
    agent_expectations: >
      Books one king room under Jordan Reyes, checking in 2026-06-09 and
      checking out 2026-06-10, and confirms the booking to the caller. Booking
      a different room type or different dates, or ending the call without a
      confirmed booking, is a fail.

```

If you edit the wording of a scenario without changing what it tests, keep the ID. The ID lets LiveKit correlate runs of the same scenario over time. Within a [sampled run](https://docs.livekit.io/testing/simulations.md#samples), the ID also groups the samples of each scenario.

An edit that changes what the scenario tests, such as the caller goal or the pass condition, makes it a new scenario. Delete its `id` line, and let the CLI generate a new one that keeps the history of the old scenario separate. Each ID must also be unique within the file.

The CLI requires IDs. When the file or any scenario in it lacks one, the CLI offers to add the missing IDs before the run starts, preserving your comments and formatting. Accept the offer and commit the file. Scenarios you save from a generated run already have IDs.

> 🔥 **Commit IDs before you run in CI**
> 
> A non-interactive run can't prompt for IDs. Without the `--yes` flag, it fails on a file with missing IDs. With the flag, the CLI adds IDs to the checkout in CI, but those IDs are new on every run and never committed. Run the file locally once and commit the IDs it adds.

### Label scenarios with tags

Tags are arbitrary key/value pairs that label a scenario in your scenario file:

```yaml
scenarios:
  - id: SCN_4mTvH7yLdKpZ
    label: Book a king room for one night
    tags:
      feature: room_booking

```

Tag each scenario with the feature it covers, so the file stays organized by the part of the agent each scenario tests. Tags don't appear in run results, and neither the CLI nor the dashboard filters runs by tag. To run a fast subset on its own, keep it in a separate scenario file, which becomes its own scenario group.

### Decide what to cover

A file that only covers the conversations that go well passes until a user does something unusual. Cover these areas:

- **The paths that carry traffic.** The three or four things most callers actually do.
- **The edges of each path.** Missing information, changes of mind, and requests your agent has to decline.
- **Tool failures.** What your agent says when a backend is down or returns nothing.
- **Misuse.** Attempts to talk your agent out of its instructions.
- **Anything that broke once.** Every production failure you've fixed belongs here permanently.

Scenarios drawn from real failures are the most durable. A file written in one sitting reflects the cases you could think of at the time, while one grown from production keeps pace with how callers actually use your agent.

## Make scenarios reproducible

A scenario is only useful if the same run produces the same verdict. Two things break that.

Dates are the first. A scenario that books a room "next Tuesday" grades differently every week, so write absolute dates and pin the clock your agent reads. To learn more, see [Pin time-sensitive scenarios](https://docs.livekit.io/testing/simulations/write-a-scenario.md#scenario-format).

Live backends are the second. A scenario that reads your real database depends on whatever that database holds at the time. Seed deterministic state from `userdata` instead, and read it through the simulation context so your production path stays unchanged. To learn more, see [Work with the simulation context](https://docs.livekit.io/testing/simulations.md#connect-scenarios-to-your-agent).

## Run them automatically

After you commit the file, configure your pipeline to run text simulations on every commit and audio simulations on a nightly or pre-release schedule. To learn more, see [Run simulations in CI](https://docs.livekit.io/testing/simulations/ci.md).

## Additional resources

These topics cover writing the individual scenarios, finding new ones, and the layers that run beside them.

- **[Agent Simulations](https://docs.livekit.io/testing/simulations.md)**: Run simulations, seed user data, and grade on final state.

- **[Write a scenario](https://docs.livekit.io/testing/simulations/write-a-scenario.md)**: Persona scripting, outcome-shaped expectations, and the speech patterns that break a live call.

- **[Derive a scenario from a session](https://docs.livekit.io/testing/simulations/derive-a-scenario.md)**: Derive a scenario from a recorded session and keep it as a check.

- **[Front desk example (Python)](https://github.com/livekit/agents/blob/main/examples/frontdesk/scenarios.yaml)**: A committed scenario file for a production-shaped agent.

- **[Unit tests](https://docs.livekit.io/testing/unit-tests.md)**: Assert on individual turns, tool calls, and agent state.
