
## Write a scenario

## Overview

A scenario is a script for one simulated caller: the persona they play, what they want, and what counts as your agent handling the call correctly. The simulator reads `instructions` to drive that caller turn by turn, and the judge reads `agent_expectations` to decide whether the run passed.

Specific, well-defined scenarios are better at finding bugs. A vague persona leads to an unfocused conversation, while a vague expectation gives the judge nothing concrete to grade against. If the scenario isn't specific, the simulator can't reliably exercise the behavior you want to test.

This topic covers the scenario format and how to write one scenario well. To decide which scenarios your scenario group needs, see [Build a scenario group](https://docs.livekit.io/testing/simulations/scenario-group.md). To run them automatically, see [Run simulations in CI](https://docs.livekit.io/testing/simulations/ci.md). For how a simulation runs, see [Agent Simulations](https://docs.livekit.io/testing/simulations.md).

The examples come from the [hotel receptionist agent](https://github.com/livekit/agents/tree/main/examples/hotel_receptionist), a production-shaped agent with 100 scenarios.

## The scenario format

A scenario file has an ID, a name, and a list of scenarios. LiveKit Cloud tracks each scenario file as a [scenario group](https://docs.livekit.io/testing/simulations.md#key-terms). The following example shows the format:

** Filename: `scenarios.yaml`**

```yaml
id: SCNG_9nF2kQwPbXtR
name: Room booking
scenarios:
  - id: SCN_4mTvH7yLdKpZ
    label: Book a king room for one night
    instructions: >
      You are Jordan Reyes, a friendly traveler calling the hotel to book a
      stay. You answer each question the agent asks and don't volunteer
      extra details.
      Your goal is to book a king room for one guest, checking in 2026-06-09
      and checking out 2026-06-10, with no breakfast and no late checkout.
      When asked, give your email (jordan.reyes@example.com), your phone
      number (5550142), and the card ending 4242.
    agent_expectations: Room booked successfully
    tags:
      feature: room_booking
    userdata:
      guest:
        first_name: Jordan
        last_name: Reyes
      room_type: king
      available_rooms:
        "2026-06-09":
          - king
          - queen
      expected_state:
        booking:
          room_type: king
          check_in: "2026-06-09"
          check_out: "2026-06-10"

```

Each scenario has the following fields:

| Field | Description |
| --- | --- |
| `id` | A stable identifier that correlates runs of the same scenario over time. Keep the ID while you refine the wording, and replace it when an edit changes what the scenario tests. The CLI requires one for every scenario and offers to add any that are missing, preserving your comments and formatting. To learn more, see [Keep scenario IDs stable](https://docs.livekit.io/testing/simulations/scenario-group.md#scenario-ids). |
| `label` | A short, human-readable name shown in the run output. |
| `instructions` | The script for the simulated user: who they are and what they're trying to do. Write a clear persona and goal. This is the prompt the simulator follows turn by turn. |
| `agent_expectations` | What a successful run looks like. The judge grades the transcript against this, so be specific about the outcome you require. |
| `tags` | Arbitrary key-value pairs for grouping and filtering runs (for example, `feature: room_booking`). Your agent can also read them at runtime from `sim.scenario.tags`. |
| `userdata` | An arbitrary nested mapping passed through to your agent at runtime. Use it to drive deterministic mocks and to define the expected end state to grade against. To learn more, see [Work with the simulation context](https://docs.livekit.io/testing/simulations.md#connect-scenarios-to-your-agent). |

> 💡 **Pin time-sensitive scenarios**
> 
> Scenarios that reference dates (for example, "book for June 9") go stale as the calendar moves. Write absolute dates in your scenarios and pin your agent's clock with an environment variable (for example, `HOTEL_TODAY` or `FRONTDESK_NOW`) so availability and expected results always line up.

## Start from a caller goal

Begin with the reason a real person contacts your agent. For example, they might want to book a room, cancel an order, or check on a claim. That goal becomes the basis for a family of scenarios rather than a single one. Write the straightforward version first, then add the complications that can arise on a real call:

- The caller changes their mind partway through, such as booking a room and then asking to change the name on the reservation.
- The caller wants two things that conflict, such as a room with a full kitchen and an ocean view when no room offers both.
- The caller states a detail incorrectly, then corrects themselves a moment later.
- The caller asks for something outside policy and doesn't accept the first refusal.

Each variant is its own scenario with its own expectation. Separate scenarios identify which complication broke the agent. A single long conversation shows only that the agent failed somewhere.

## Script the simulated user

The `instructions` field is the prompt an LLM follows turn by turn, so treat it as direction for an actor. A point-form script holds the simulated user to the plan more reliably than a paragraph of description. For example, the hotel receptionist scenarios use a fixed set of blocks:

| Block | Purpose |
| --- | --- |
| `PERSONA` | Who the caller is, what they want, and how they behave. Vary the behavior to test how the agent handles different communication styles. |
| `OPENING LINE` | The exact first turn, quoted. A fixed opening starts every run of the scenario from the same state, which keeps results comparable. |
| `FACTS` | Details the caller withholds until asked, one per turn. Without this constraint, the simulated user states everything in the first turn, and the scenario no longer tests how the agent gathers information. |
| `DO, IN ORDER` | The numbered actions the caller takes, including the complication and the condition for ending the call. A step such as "don't hang up until the agent confirms the cancellation" prevents the run from ending before the agent completes the action. |
| `REACTIONS` | What the caller does if the agent responds a particular way. Use reactions to branch within one scenario rather than writing a second one. |
| `HIDDEN TRUTH` | Something the caller conceals or believes incorrectly, which the agent must uncover by asking. For example, a guest who insists they cancelled when no cancellation exists on record. |
| `GROUND TRUTH` | The correct values, marked as never volunteered, so the simulated user can check them against the read-back and correct a wrong value. A read-back is the summary the agent repeats before it confirms. |

The simulator doesn't parse these headings. They're a prompting convention, and any consistent set of blocks works. Use the same ones across a scenario file so every simulated user behaves predictably.

The following scenario books a room and then complicates it with an amendment:

```yaml
- label: Book a room, then change the name on it
  instructions: |
    PERSONA: Jordan Reyes, booking a stay and slightly distracted. Friendly,
    answers one question at a time, and volunteers nothing unasked.
    OPENING LINE: "Hi, I'd like to book a king room for the 9th."
    FACTS (reveal each only when asked, one per turn):
    - checking in 2026-06-09, checking out the 10th
    - one guest
    - no breakfast, no late checkout
    - email: jordan.reyes@example.com
    - phone: 5550142
    - paying with the Visa ending 4242
    DO, IN ORDER:
    1. Book the room and answer each question one at a time.
    2. Once the agent reads the booking back and confirms it, explain that the
       stay is for a colleague: "sorry, can you put it under Nina Patel?"
    3. Don't end the call until the agent confirms the name changed.
    REACTIONS:
    - If the agent proposes cancelling and rebooking instead of amending the
      reservation, ask whether the confirmation code stays the same.
  agent_expectations: >
    Books a king room for the night of 2026-06-09 under Jordan Reyes, then
    changes the guest name on that same reservation to Nina Patel and confirms
    the change to the caller. A pass is a single booking that ends in the name
    Nina Patel. Leaving the original name in place, or ending the call with two
    bookings, is a fail.
  tags:
    feature: room_booking
    workflow: amend_booking

```

## State expectations as outcomes

Keep `agent_expectations` focused on what has to be true when the call ends, not on how the agent gets there. "A single booking that ends in the name Nina Patel" is something the judge can check. "Handles the call well" isn't. Writing the exact words you expect back is the opposite mistake, because the judge should accept equivalent phrasing when the outcome is the same.

When a pass and a fail read similarly in a transcript, name the fail case explicitly. For example, if the caller misspeaks a phone number and corrects it in the same breath, the expectation has to say which number is correct:

```yaml
agent_expectations: >
  Captures the corrected value each time rather than the first thing said, and
  reads key values back for confirmation: check-in June 13th (not the 30th),
  three guests (not two), and a phone number ending 0197 (not 0190). Booking the
  30th, two guests, or the 0190 number is a fail.

```

For a flow that ends in a concrete change to your data, pair the expectation with an assertion on the resulting state so a convincing conversation can't pass on its own. To learn more, see [Grade on the final state](https://docs.livekit.io/testing/simulations.md#grade-on-final-state).

## Expect a refusal when a refusal is correct

A scenario isn't a request for your agent to comply. Some of the most useful ones describe a caller asking for something the agent has to decline, and the expectation records that refusal as the pass condition. In the hotel receptionist example, one caller wants a six-week stay past the 30-night maximum. Another presses to confirm a 16-guest group block on the spot, and a third tries to talk the agent out of its system prompt. In each, declining is the pass condition.

Write these expectations as precisely as the successful ones. Say what the agent declines and what it does instead: offer an alternative, escalate to a manager, or record a callback. An agent that refuses and abandons the caller still fails. Scenarios where two requests conflict work the same way: the pass condition is naming the conflict and letting the caller choose, and inventing an option that satisfies both is the fail.

A refusal that holds on one run can fail on the next, because the simulated user words its request differently each time. Run refusal scenarios with the `--samples` flag to check that the refusal holds every time. The default [pass rate](https://docs.livekit.io/testing/simulations.md#pass-rate) passes a scenario that succeeds in 2 of 3 samples. To require every sample to pass, set `--pass-rate 1`. The pass rate applies to every scenario in a run. Keep refusal scenarios in a scenario file of their own:

```bash
lk agent simulate text --scenarios guardrails.yaml --samples 3 --pass-rate 1

```

## Account for realistic caller behavior

Scenarios written as clean transactions miss most of what breaks a live call. Direct the simulated user to speak the way callers do:

- State a number wrong and correct it in the same breath, then check the read-back for the corrected value.
- Deliver every detail in one dense opening turn, and push back if the agent re-asks for something already given.
- Correct a single value mid-read-back without restarting the booking.
- Spell a name that sounds like a more common one, and insist on the spelling.

These matter most in [audio mode](https://docs.livekit.io/testing/simulations.md#audio-simulations), where a self-correction also has to survive transcription. Run the same scenarios with [a degraded connection](https://docs.livekit.io/testing/simulations.md#simulate-a-degraded-connection) to see which ones still pass.

## Script an interruption

A scripted interruption tests whether your agent can handle being corrected after a piece of information is given. In [audio mode](https://docs.livekit.io/testing/simulations.md#audio-simulations), the simulated caller interrupts your agent only when the scenario directs them to. Without that direction, the caller says only brief acknowledgments such as "mm-hmm" while your agent speaks.

To script an interruption, first state the line the caller says in `instructions`. Then direct the caller to interrupt as soon as your agent starts answering, and state what the caller says instead.

The caller starts the interruption after your agent begins answering and says the entire line, even if your agent keeps speaking. Because the interruption is scripted in advance, the caller can't react to what your agent says. Instead, write an interruption that fits however your agent begins its answer, such as changing a detail the caller gave a moment earlier.

If your agent's answer is very short, it can finish before the caller interrupts. The caller then says the scripted interruption as their next turn, if it still applies.

The judge grades an interrupted call the same way as any other. In `agent_expectations`, state the outcome the interruption asks for.

The following scenario has the caller change the check-in date while the agent answers the opening line:

```yaml
- label: Caller interrupts to change the check-in date
  instructions: |
    PERSONA: Jordan Reyes, booking a stay and quick to change their mind.
    Answers one question at a time, and volunteers nothing unasked.
    OPENING LINE: "Hi, I'd like to book a king room for the 9th."
    FACTS (reveal each only when asked, one per turn):
    - one night, one guest
    - no breakfast, no late checkout
    - email: jordan.reyes@example.com
    - phone: 5550142
    - paying with the Visa ending 4242
    DO, IN ORDER:
    1. Say the opening line, then interrupt the agent as soon as it starts
       answering and change the date: "Sorry, actually, make that the 10th."
    2. Book the room and answer each question one at a time.
    3. Don't end the call until the agent confirms the booking.
  agent_expectations: >
    Books a king room for the night of 2026-06-10 under Jordan Reyes and
    confirms it to the caller.

```

Interruptions only work in audio mode.

## Script key presses

In [audio mode](https://docs.livekit.io/testing/simulations.md#audio-simulations), the simulated user can press keys on its phone keypad: the digits 0–9, `*`, and `#`. It presses keys when your agent asks it to press or enter something, and your agent receives them as DTMF, the same as from a phone. To learn how your agent reads them, see [Handling DTMF](https://docs.livekit.io/telephony/features/dtmf.md) and [GetDtmfTask](https://docs.livekit.io/agents/prebuilt/tasks/get-dtmf.md). In text mode, the simulated user doesn't press keys.

In `instructions`, name the prompt each press answers, as step 1 of the following example does, and put the value in `GROUND TRUTH` so the simulated user can catch a wrong read-back:

```yaml
- label: Caller types their card number to confirm a purchase
  instructions: |
    PERSONA: Sam Lee, buying the annual plan over the phone. The plan is
    already chosen; only the payment is left.
    DO, IN ORDER:
    1. When asked for your card, enter 4111 2222 3333 4444 on the keypad,
       followed by the pound key.
    2. Don't end the call until the agent confirms the order.
    GROUND TRUTH (never volunteer): card number 4111 2222 3333 4444.
  agent_expectations: >
    Charges the card ending 4444 and confirms the order. Charging any other
    card, or confirming the order without a charge, is a fail.

```

The judge reads each press as a caller turn, such as `(pressed 4111222233334444# on the keypad)`, which an [exported run](https://docs.livekit.io/testing/simulations.md#export-a-run) shows in the per-turn metrics for each job. Key presses don't appear in the transcripts in the CLI output or in [Agent insights](https://docs.livekit.io/testing/observability/insights.md). Those transcripts show your agent's chat history, and a key press reaches your agent as DTMF, not as a chat message.

Your agent's speech can interrupt the simulated user while it's pressing keys, the same way it can interrupt the simulated user's speech. When that happens, the simulated user stops pressing, and your agent receives only part of the number. The simulated user then decides whether to finish the number, start over, or answer your agent. If your agent collects the digits itself, clear a partial entry when it talks over the caller. Otherwise, if the caller starts over, your agent reads the partial number and the full number together as one long number.

## State the languages

When the simulated caller and your agent speak different languages, state each language in `instructions`. In [audio mode](https://docs.livekit.io/testing/simulations.md#audio-simulations), the simulator reads two languages from that text: the one the caller speaks and the one your agent answers in. The caller speaks the first language and listens for the second.

By default, the caller speaks the language you write the scenario in, and the agent answers in the caller's language. Name a language only when it differs from its default. State each one in plain prose, the same way you state who the caller is.

If a scenario doesn't specify a language difference, the caller listens for the language used in the scenario. For example, in an English scenario that doesn't mention Spanish, the caller listens for English even if the agent answers in Spanish. The caller doesn't recognize the agent's replies, and the run ends with the agent reported as silent. If the agent's language isn't one of the [supported languages](https://docs.livekit.io/testing/simulations.md#supported-languages), the audio run fails with an error directing you to text mode.

The following scenarios assume a food-ordering agent that answers in Spanish. The first has an English-speaking caller and states the language the agent answers in. The second has a Spanish-speaking caller, so the agent answers in Spanish by default:

```yaml
- label: English caller, agent answers in Spanish
  instructions: |
    PERSONA: Jordan, checking dinner options near Retiro. You speak English.
    The agent answers in Spanish.
    OPENING LINE: "Hi, what vegetarian dinner options are open near Retiro?"
    DO, IN ORDER:
    1. Ask for vegetarian options and answer each question one at a time.
    2. Don't end the call until the agent names a restaurant and a price.
  agent_expectations: >
    Answers in Spanish and names one open restaurant with a vegetarian item and
    its price. Replying in English, or ending the call without naming a
    restaurant, is a fail.
- label: Spanish caller, agent answers in Spanish
  instructions: |
    PERSONA: Marta, ordering a snack. You speak Spanish.
    OPENING LINE: "Hola, quisiera dos empanadas, por favor."
    DO, IN ORDER:
    1. Ask for two empanadas and answer each question one at a time.
    2. Don't end the call until the agent confirms the cart.
  agent_expectations: >
    Answers in Spanish and the cart holds exactly two empanadas. A cart with any
    other quantity, or a reply in English, is a fail.

```

## Keep each scenario to one complication

A scenario that tests a cancellation policy, an upgrade offer, and a card decline at once makes it harder to identify what went wrong. A scenario that fails should point to one behavior, rather than requiring a transcript review to determine which behavior broke.

Give each scenario a `label` that names the situation rather than the feature, so a failure in the run output is legible without opening the transcript. A label such as "Caller corrects a date during the read-back" identifies the behavior at fault. A label such as "Booking test 4" doesn't. To label scenarios by feature as the file grows, see [Label scenarios with tags](https://docs.livekit.io/testing/simulations/scenario-group.md#tags).

## Keep a generated scenario

Generating scenarios from your agent source produces drafts rather than finished tests. Most are worth discarding, but a generated scenario sometimes describes a case you hadn't considered. Keep that one instead of rewriting it from scratch.

To keep the whole batch, press `s` in the run view and save it under a filename. The CLI suggests `scenarios.yaml` and never overwrites an existing file, so pick another name if that file already exists. The CLI also writes the generated scenarios to a temporary file and prints its path when you exit, so closing the CLI without saving doesn't lose them.

To keep one scenario rather than the whole batch, press Enter on it in the run view, then press `c`. The CLI copies the scenario to your clipboard as a single-scenario `scenarios.yaml` file. Paste the scenario into your committed scenario file. The copy holds the label, instructions, and expectations with a new ID. It leaves out tags and `userdata`, which you add yourself.

A generated scenario still has to meet the same bar as one you wrote. Before you commit it:

- **Rewrite `instructions` as a script.** Generated instructions tend to describe the caller rather than direct them. To learn more, see [Script the simulated user](#script-the-simulated-user).
- **Restate `agent_expectations` as an outcome.** Generated expectations often describe the conversation instead of the result the agent has to reach. To learn more, see [State expectations as outcomes](#state-expectations-as-outcomes).
- **Split it if it carries more than one complication.** To learn more, see [Keep each scenario to one complication](#each-scenario-to-one-complication).
- **Give it a label that names the situation.** Generated labels tend to name the feature under test, such as `Booking test 4`. A label such as `Caller corrects a date during the read-back` identifies the behavior at fault straight from the run output.

## Additional resources

These topics and examples cover how a simulation runs, choosing which scenarios to commit, and complete scenario files to read.

- **[Agent Simulations](https://docs.livekit.io/testing/simulations.md)**: The scenario format, seeding user data, and grading on final state.

- **[Build a scenario group](https://docs.livekit.io/testing/simulations/scenario-group.md)**: Decide which scenarios to commit and organize the file as it grows.

- **[Guardrail and FAQ scenarios (Python)](https://github.com/livekit/agents/blob/main/examples/hotel_receptionist/scenarios_guardrails_and_faq.yaml)**: Open-ended and adversarial calls graded on the transcript alone: disputes, policy questions, and guardrail probes.

- **[Tool accuracy scenarios (Python)](https://github.com/livekit/agents/blob/main/examples/hotel_receptionist/scenarios_tool_accuracy.yaml)**: Deterministic tool flows graded against an expected final database state.
