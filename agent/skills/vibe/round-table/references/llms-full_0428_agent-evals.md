
## Agent Evals

## Overview

[Agent Evals](https://docs.livekit.io/testing/evals.md) score the finished sessions of your deployed agents against criteria that you define. Use the `lk agent eval` commands to manage evals, judge defaults, and [intent and outcome labels](https://docs.livekit.io/testing/evals/labels.md) from the terminal. Use the `lk analytics` eval commands to read the results. A [coding agent](https://docs.livekit.io/intro/coding-agents.md) can run these commands to set up evals and find the sessions that fail them. You can also type `lk agent evals`.

These commands require LiveKit CLI `v3.0.0` or later. They run only when you're [signed in](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth), not with an API key. The commands use the project from the `--project` option or your [default project](https://docs.livekit.io/reference/developer-tools/livekit-cli/projects.md#set-default). To install the CLI, see [Install the CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli).

To read evals, labels, and eval results, you need the Read role on the project. To change them, you need the Write role. To read the sessions behind the results, you need the Admin role, because an answer from a judge can quote the session.

## IDs

The `EVAL_ID` argument is an eval ID, which starts with `EVAL_`. The [`list` command](#list) prints it. The `LABEL_ID` argument is a label ID, which starts with `LBL_`. The [`label list` command](#label-list) prints it.

## Definitions, drafts, and revisions

The definition of an eval is a JSON object that holds its criteria, the sessions it runs on, and its pass score. To learn what a definition can hold, see [Criteria and scoring](https://docs.livekit.io/testing/evals/criteria.md).

You change a definition in a draft. A draft scores no sessions. When you publish the draft, it becomes the next revision of the eval, called the live revision, and LiveKit scores sessions with it. LiveKit scores sessions with the live revision only. Past sessions keep the scores they have.

To change an eval, save its draft, edit it, check it, save it, and publish it:

```shell
lk agent eval get EVAL_ID --draft --json > draft.json
jq .draft.definition draft.json > eval.json
# Edit eval.json
lk agent eval validate --file eval.json
lk agent eval save EVAL_ID --file eval.json --etag "$(jq -r .draft.draftEtag draft.json)"
lk agent eval publish EVAL_ID --message "Check that the agent confirms the date"

```

The `--etag` value makes sure that you don't replace a change that someone else saved after you read the draft. If the eval has no draft, read the definition from `revision.definition` in the output of `lk agent eval get EVAL_ID --json`, and leave out `--etag`.

## Confirmation prompts

Some commands ask you to confirm before they run:

- Commands that make LiveKit start to judge or label sessions: `publish`, `rollback`, `undelete`, `label create`, and `label undelete`.
- The `discard` command, because you can't get a discarded draft back.

When the CLI can't ask, such as in CI, these commands fail unless you pass the global `--yes` option. With `--yes`, `publish` and `discard` also need `--etag`, so that a script acts only on the draft that it read.

## Evals

These commands read and change the evals of a project.

### List evals

List the evals of a project, sorted by name. Each row shows the live revision, whether the eval has a draft, the agents that the live revision runs on, and whether it uses judges.

```shell
lk agent eval list [--agent-name NAME] [--show-deleted]

```

Options for `eval list`:

- `--json` (alias `-j`): Output as JSON.
- `--agent-name NAME`: List only the evals that run on the agent NAME, including the evals that run on every agent.
- `--show-deleted`: Also list the deleted evals.

### Get an eval

Print an eval and one version of its definition. By default, the command prints the live revision, or the draft if the eval has no published revision. You can also get a deleted eval.

```shell
lk agent eval get EVAL_ID [--revision N | --draft]

```

Options for `eval get`:

- `--json` (alias `-j`): Output as JSON.
- `--revision N`: Print revision N instead of the live one.
- `--draft`: Print the draft instead of the live revision.

With `--json`, a revision includes its resolved definition: the definition with the [judge defaults](#defaults) that the project had when you published it.

### Get the history of an eval

Print the changes to an eval, newest first: each publish, rollback, delete, and restore, and each change to its name or description. The **Changes Scores** column shows whether a new revision scores sessions differently from the revision before it.

```shell
lk agent eval history EVAL_ID [--kind KIND ...] [--limit N]

```

Options for `eval history`:

- `--json` (alias `-j`): Output as JSON.
- `--kind KIND`: Print only the changes of KIND: published, rolled-back, deleted, undeleted or details-changed; repeatable, matches any (default every kind).
- `--limit VALUE`: Maximum number of entries to read, reading every page up to it (default one page of the server's default size).

### Compare versions

Print the fields that changed between two versions of the definition of an eval, sorted by path. A `+` marks an added field, a `-` marks a removed field, and a `~` marks a changed field. The command compares the definitions as you wrote them, without the judge defaults.

```shell
lk agent eval diff EVAL_ID --from VERSION --to VERSION

```

Options for `eval diff`:

- `--json` (alias `-j`): Output as JSON.
- `--from VERSION`: The older VERSION: a revision number or draft. Required.
- `--to VERSION`: The newer VERSION: a revision number or draft. Required.

### Validate a definition

Check an eval definition without saving it. The command prints each field that's wrong or missing, and fails if it finds one. You can publish a definition only when it has no problems. The command saves nothing, so it needs only the Read role.

```shell
lk agent eval validate --file FILE

```

Options for `eval validate`:

- `--json` (alias `-j`): Output as JSON.
- `--file FILE` (alias `-f`): FILE that holds the eval definition, a JSON object, or - to read it from stdin. Required.

### Create an eval

Create an eval, with the definition as its first draft. The eval scores no sessions until you [publish](#publish) the draft.

```shell
lk agent eval create --name NAME [--description TEXT] --file FILE

```

Options for `eval create`:

- `--json` (alias `-j`): Output as JSON.
- `--name NAME`: NAME of the eval, unique in the project. Required.
- `--description TEXT`: TEXT that describes the eval.
- `--file FILE` (alias `-f`): FILE that holds the eval definition, a JSON object, or - to read it from stdin. Required.

### Update an eval

Change the name or description of an eval. The change applies immediately, without a publish.

```shell
lk agent eval update EVAL_ID [--name NAME] [--description TEXT]

```

Options for `eval update`:

- `--json` (alias `-j`): Output as JSON.
- `--name NAME`: New NAME.
- `--description TEXT`: New description TEXT; an empty one clears it.

### Save a draft

Save a definition as the eval draft. The new draft replaces the draft that the eval has. To get the definition, see [Definitions, drafts, and revisions](#definitions).

```shell
lk agent eval save EVAL_ID --file FILE [--etag ETAG]

```

Options for `eval save`:

- `--json` (alias `-j`): Output as JSON.
- `--file FILE` (alias `-f`): FILE that holds the eval definition, a JSON object, or - to read it from stdin. Required.
- `--etag ETAG`: The draftEtag ETAG of the draft you read, as `get `--draft` `--json`` prints it; leave it out only when the eval has no draft.

### Discard a draft

Discard the draft of an eval. The live revision doesn't change.

```shell
lk agent eval discard EVAL_ID [--yes --etag ETAG]

```

Options for `eval discard`:

- `--json` (alias `-j`): Output as JSON.
- `--etag ETAG`: Act only if the draft is still the one with draftEtag ETAG, as `get `--draft` `--json`` or `save` prints it; required with `--yes` (default the draft the question shows).

### Publish a draft

Publish the draft of an eval as its next revision, and make it live. The eval then scores each matching session of the project that ends after the publish, other than simulated sessions. For each of those sessions, LiveKit runs the judges of each criterion that uses them.

```shell
lk agent eval publish EVAL_ID [--message TEXT] [--yes --etag ETAG] [--allow-stale-base]

```

Options for `eval publish`:

- `--json` (alias `-j`): Output as JSON.
- `--message TEXT` (alias `-m`): TEXT for the eval's history, such as what changed.
- `--etag ETAG`: Act only if the draft is still the one with draftEtag ETAG, as `get `--draft` `--json`` or `save` prints it; required with `--yes` (default the draft the question shows).
- `--allow-stale-base`: Publish also when the live revision changed after the draft was made; the draft replaces those changes.

If the live revision changed after you made the draft, the command fails. To see the changes, run the [`diff` command](#diff) on the live revision and the draft. To publish the draft and replace those changes, pass `--allow-stale-base`.

### Roll back an eval

Copy an earlier revision of an eval to make a new live revision. The earlier revision and the history don't change.

```shell
lk agent eval rollback EVAL_ID --revision N [--message TEXT]

```

Options for `eval rollback`:

- `--json` (alias `-j`): Output as JSON.
- `--revision N`: Revision N to copy; it must not be the live one. Required.
- `--message TEXT` (alias `-m`): TEXT for the eval's history, such as why.

### Delete an eval

Delete an eval. LiveKit stops scoring sessions with it, and its past results stay. To get it back, use the [`undelete` command](#undelete).

```shell
lk agent eval delete EVAL_ID

```

Options for `eval delete`:

- `--json` (alias `-j`): Output as JSON.

### Restore an eval

Restore a deleted eval. If the eval has a live revision, LiveKit starts to score sessions with it again.

```shell
lk agent eval undelete EVAL_ID

```

Options for `eval undelete`:

- `--json` (alias `-j`): Output as JSON.

## Judge defaults

The judge defaults set the judge settings that an eval definition doesn't set. Each revision keeps the defaults that the project had when you published it.

### Get the judge defaults

Print the judge defaults of the project and the judge models that a definition can use.

```shell
lk agent eval defaults <command> [options]

```

Subcommands:

- `set`: Replace the project's judge defaults.

Options for `eval defaults`:

- `--json` (alias `-j`): Output as JSON.

### Set the judge defaults

Replace the judge defaults of the project. An eval uses the new defaults from its next publish.

```shell
lk agent eval defaults set --file FILE

```

Options for `eval defaults set`:

- `--json` (alias `-j`): Output as JSON.
- `--file FILE` (alias `-f`): FILE that holds the judge defaults, a JSON object, or - to read it from stdin. Required.

To change the defaults, save them, edit them, and set them:

```shell
lk agent eval defaults --json | jq .defaults.definition > defaults.json
# Edit defaults.json
lk agent eval defaults set --file defaults.json

```

## Session labels

LiveKit uses an LLM to give each finished session an intent and an outcome from the labels that you define. An eval can run only on the sessions with a specific label. To learn more, see [Intent and outcome labels](https://docs.livekit.io/testing/evals/labels.md).

### List labels

List the session labels of a project, sorted by name. Each row shows the kind, the rating of an outcome, the agents that the label applies to, and the description that the LLM reads.

```shell
lk agent eval label list [--kind intent|outcome] [--show-deleted]

```

Options for `eval label list`:

- `--json` (alias `-j`): Output as JSON.
- `--kind KIND`: List only the labels of KIND: intent or outcome (default both).
- `--show-deleted`: Also list the deleted labels.

### Create a label

Create a session label. LiveKit applies the label to the sessions that end after you create it. An LLM reads the label description to find the sessions that match. The first label of a project turns on labeling.

```shell
lk agent eval label create --kind intent|outcome --name NAME --description TEXT [--agent NAME ...] [--rating good|neutral|bad]

```

Options for `eval label create`:

- `--json` (alias `-j`): Output as JSON.
- `--kind KIND`: KIND of label: intent (what the user wanted) or outcome (how the session ended). Required.
- `--name NAME`: NAME of the label, 1 to 64 characters, unique among the active labels of its kind. Required.
- `--description TEXT`: TEXT that says which sessions get the label, 1 to 500 characters. Required.
- `--agent NAME`: Apply the label only to the agent NAME; repeatable (default every agent).
- `--rating RATING`: For an outcome: whether it is a RATING good, neutral or bad way to end (default neutral).

For how to write names and descriptions, see [Choose your labels](https://docs.livekit.io/testing/evals/labels.md#choose-labels).

#### Examples

Create an intent for one agent:

```shell
lk agent eval label create --kind intent \
  --name "Reschedule an appointment" \
  --description "The user wants to move an existing appointment to a new time. Not for new bookings or cancellations." \
  --agent scheduler

```

### Update a label

Change a session label. Options that you leave out keep their values, and you can't change the kind of a label. The change applies to the sessions that end after it. Evals refer to a label by its ID, so a new name doesn't change them.

```shell
lk agent eval label update LABEL_ID [--name NAME] [--description TEXT] [--agent NAME ... | --all-agents] [--rating RATING]

```

Options for `eval label update`:

- `--json` (alias `-j`): Output as JSON.
- `--name NAME`: New NAME.
- `--description TEXT`: New description TEXT.
- `--agent NAME`: Apply the label only to the agent NAME, replacing the agents it has; repeatable.
- `--all-agents`: Apply the label to every agent.
- `--rating RATING`: For an outcome: new RATING good, neutral or bad.

### Delete a label

Delete a session label. LiveKit stops applying it, and past sessions keep it. The command lists the evals that run only on sessions with the label. Update those evals. To get the label back with the same ID, use the [`label undelete` command](#label-undelete).

```shell
lk agent eval label delete LABEL_ID

```

Options for `eval label delete`:

- `--json` (alias `-j`): Output as JSON.

### Restore a label

Restore a deleted session label. It keeps its ID, so the evals that refer to it match it again. If it's the only label of its kind, labeling turns on again.

```shell
lk agent eval label undelete LABEL_ID

```

Options for `eval label undelete`:

- `--json` (alias `-j`): Output as JSON.

### Get the labeling settings

Print the settings that decide which sessions LiveKit labels. To learn more, see [Labeling settings](https://docs.livekit.io/testing/evals/labels.md#labeling-settings).

```shell
lk agent eval label settings <command> [options]

```

Subcommands:

- `set`: Change the settings that decide which sessions LiveKit labels.

Options for `eval label settings`:

- `--json` (alias `-j`): Output as JSON.

### Change the labeling settings

Change the labeling settings. Settings that you leave out keep their values.

```shell
lk agent eval label settings set [--confidence-threshold N] [--min-duration DURATION] [--min-user-turns N] [--skip-tag TAG ... | --no-skip-tags]

```

Options for `eval label settings set`:

- `--json` (alias `-j`): Output as JSON.
- `--confidence-threshold N`: Lowest confidence N, above 0 and at most 1, at which the LLM keeps a label (default 0.7).
- `--min-duration DURATION`: Label only sessions of at least DURATION, a whole number with s, m or h, such as 30s; none removes the limit.
- `--min-user-turns N`: Label only sessions with at least N user turns (default 1).
- `--skip-tag TAG`: Don't label sessions with the tag TAG; repeatable, replaces the tags there.
- `--no-skip-tags`: Label sessions whatever their tags.

## Eval results

These `lk analytics` commands read the eval results of a project. To learn how to read results, see [Review results](https://docs.livekit.io/testing/evals/review.md).

The `evals`, `eval-sessions`, and `labels` commands select sessions by their end time. By default, they read the 7 days before `--end`, which defaults to now. The server rounds the range out to whole 5-minute periods. Simulated sessions aren't included.

The `--intent-id` and `--outcome-id` options take a label ID, `other` for the sessions that no label matched, or `unlabeled` for the sessions that LiveKit didn't label.

### Get eval results

Print how many sessions passed and failed each eval: the totals, then one row for each eval, eval version, agent, and error code. An eval version is a hash of the fields that change how the eval scores sessions. With one `--eval-id`, the command also prints the criteria of the eval, with the most failed first. The pass rate is pass / (pass + fail). The range can be at most 60 days, which is how long LiveKit keeps eval results.

```shell
lk analytics evals [--since DURATION | --start TIME [--end TIME]] [--eval-id EVAL_ID ...] [--agent-name NAME ...] [--intent-id ID ...] [--outcome-id ID ...]

```

Options for `evals`:

- `--json` (alias `-j`): Output as JSON.
- `--since DURATION`: Read the last DURATION, such as 15m, 6h, 2d or 1w (default 7d); can't be used with `--start` or `--end`.
- `--start TIME`: Read from TIME: a UTC date (YYYY-MM-DD) or an RFC 3339 time, such as 2026-01-02T15:04:05Z.
- `--end TIME`: Read up to TIME, a date or time as for `--start` (default now).
- `--eval-id EVAL_ID`: Print only the results of the eval EVAL_ID; repeatable, matches any (default every eval).
- `--agent-name NAME`: Print only the sessions of the agent NAME; repeatable, matches any (default every agent).
- `--intent-id ID`: Print only the sessions with the intent ID, other or unlabeled; repeatable, matches any.
- `--outcome-id ID`: Print only the sessions with the outcome ID, other or unlabeled; repeatable, matches any.

### List scored sessions

List the sessions behind the eval results, newest first. Each row shows one eval result for an agent job: when the session ended, the session, the agent, its intent and outcome, and the verdict and score of the eval. This command needs the Admin role. The range can be at most 30 days.

```shell
lk analytics eval-sessions [--since DURATION | --start TIME [--end TIME]] [--eval-id EVAL_ID [--criterion-id ID]] [--verdict VERDICT] [--agent-name NAME ...] [--intent-id ID ...] [--outcome-id ID ...] [--sort-order asc|desc] [--limit N]

```

Options for `eval-sessions`:

- `--json` (alias `-j`): Output as JSON.
- `--since DURATION`: Read the last DURATION, such as 15m, 6h, 2d or 1w (default 7d); can't be used with `--start` or `--end`.
- `--start TIME`: Read from TIME: a UTC date (YYYY-MM-DD) or an RFC 3339 time, such as 2026-01-02T15:04:05Z.
- `--end TIME`: Read up to TIME, a date or time as for `--start` (default now).
- `--eval-id EVAL_ID`: Print only the sessions that the eval EVAL_ID scored.
- `--verdict VERDICT`: Print only the results with VERDICT: pass, fail, undecided, not-applicable or error.
- `--criterion-id ID`: Print only the sessions in which the eval in `--eval-id` failed the criterion ID; can't be used with `--verdict`.
- `--agent-name NAME`: Print only the sessions of the agent NAME; repeatable, matches any (default every agent).
- `--intent-id ID`: Print only the sessions with the intent ID, other or unlabeled; repeatable, matches any.
- `--outcome-id ID`: Print only the sessions with the outcome ID, other or unlabeled; repeatable, matches any.
- `--sort-order ORDER`: Order by session end time: ORDER asc or desc, default desc.
- `--limit VALUE`: Maximum number of sessions to read, reading every page up to it (default one page of the server's default size).

With `--eval-id` or `--verdict`, the **Detail** column lists the criteria that failed. With `--criterion-id`, the command lists the sessions in which the eval failed that criterion, and **Detail** shows the answer of the criterion and the answer of each judge.

#### Examples

List the sessions from the last day that failed an eval:

```shell
lk analytics eval-sessions --since 1d --eval-id EVAL_ID --verdict fail

```

### Get label results

Print how many sessions have each intent and outcome, and the eval results of those sessions. The output has a table of intents, a table of outcomes, a table of intent and outcome pairs, and the share of the sessions with each label in which an eval failed. The `--eval-id` option filters only the last table. The range can be at most 60 days.

```shell
lk analytics labels [--since DURATION | --start TIME [--end TIME]] [--eval-id EVAL_ID ...] [--agent-name NAME ...] [--intent-id ID ...] [--outcome-id ID ...]

```

Options for `labels`:

- `--json` (alias `-j`): Output as JSON.
- `--since DURATION`: Read the last DURATION, such as 15m, 6h, 2d or 1w (default 7d); can't be used with `--start` or `--end`.
- `--start TIME`: Read from TIME: a UTC date (YYYY-MM-DD) or an RFC 3339 time, such as 2026-01-02T15:04:05Z.
- `--end TIME`: Read up to TIME, a date or time as for `--start` (default now).
- `--eval-id EVAL_ID`: Print only the results of the eval EVAL_ID; repeatable, matches any (default every eval).
- `--agent-name NAME`: Print only the sessions of the agent NAME; repeatable, matches any (default every agent).
- `--intent-id ID`: Print only the sessions with the intent ID, other or unlabeled; repeatable, matches any.
- `--outcome-id ID`: Print only the sessions with the outcome ID, other or unlabeled; repeatable, matches any.

### Get the eval results of a session

Print the eval results, intent, and outcome of one session. For each agent job in the session, the command prints the newest result of each eval, with its verdict, score, and criteria. For each failed criterion, it also prints why the criterion failed. This command needs the Admin role.

```shell
lk analytics session evals SESSION_ID

```

Options for `session evals`:

- `--json` (alias `-j`): Output as JSON.

LiveKit scores a session after its agent uploads the session recording, and the judges can take several minutes after the session ends. Until then, the command prints no results and no error.
