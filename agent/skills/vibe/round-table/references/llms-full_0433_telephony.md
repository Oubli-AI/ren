
## Telephony

## Overview

Use the `lk sip` commands to manage inbound trunks, outbound trunks, dispatch rules, and SIP participants, and to download the PCAP of a call. Use the `lk number` commands to search, purchase, and manage [LiveKit Phone Numbers](https://docs.livekit.io/telephony/start/phone-numbers.md). For concepts and configuration options, see the [Telephony](https://docs.livekit.io/telephony.md) guides. To install the CLI, see [Install the CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli).

```shell
lk sip [command [command options]]
lk number [command [command options]]

```

Commands run against your default project. To target another project, pass the global `--project NAME` option.

## Request files

The `create` and `update` subcommands for trunks and dispatch rules, and `sip participant create`, accept a JSON request file as a positional argument. Use a file to set fields that have no option, such as `allowed_addresses` or `room_config`. Field names follow the [SIP API](https://docs.livekit.io/reference/telephony/sip-api.md), in `snake_case` or `camelCase`. Pass a path, `-` to read from stdin, or the JSON itself as a quoted string.

With `create`, options override the matching fields in the file, and passing several files creates one resource per file.

> 🔥 **Caution**
> 
> With `update`, a request file replaces the whole resource: fields you omit from the file are cleared, and options other than `--id` are ignored. To change only some fields, use options without a file.

## Media options

The trunk and dispatch rule `create` and `update` commands, and `sip participant create`, share these options:

- `--media-enc VALUE`: Media encryption: `disable`, `allow`, or `require`. See [Secure trunking](https://docs.livekit.io/telephony/features/secure-trunking.md).
- `--codecs VALUE`: Codec to offer, as `NAME` or `NAME/RATE`, in addition to the [default codecs](https://docs.livekit.io/reference/telephony/codecs-negotiation.md#configuring-codecs). Repeatable or comma-separated.
- `--no-default-codecs`: Offer only the codecs set with `--codecs`.

## Inbound trunks

Inbound trunks accept calls from your SIP trunking provider. To learn more, see [SIP inbound trunk](https://docs.livekit.io/telephony/accepting-calls/inbound-trunk.md). Aliases: `in`, `inbound-trunk`.

```shell
lk sip inbound [command [command options]]

```

### List

List all inbound trunks.

```shell
lk sip inbound list [--json]

```

- `--json, -j`: Output as JSON. Default: `false`.

### Get

Show one or more inbound trunks, in the same table as the `list` command. The output doesn't show the trunk's password. This command requires LiveKit CLI `v2.20.1` or later.

```shell
lk sip inbound get [--json] TRUNK_ID [TRUNK_ID...]

```

- `--json, -j`: Output as JSON. Default: `false`.

### Create

Create an inbound trunk and print its ID. A trunk must set `numbers`, `allowed_addresses`, or both `auth_username` and `auth_password`.

```shell
lk sip inbound create [options] [REQUEST_FILE]

```

- `REQUEST_FILE`: A [`CreateSIPInboundTrunkRequest`](https://docs.livekit.io/reference/telephony/sip-api.md#createsipinboundtrunk) as JSON.
- `--name NAME`: Trunk name.
- `--numbers NUMBER`: Phone number the trunk accepts calls for. Repeatable or comma-separated.
- `--auth-user USERNAME`: Username callers must authenticate with.
- `--auth-pass PASSWORD`: Password callers must authenticate with.
- `--media-enc`, `--codecs`, `--no-default-codecs`: See [Media options](#media-options).

#### Examples

```shell
lk sip inbound create --name "My trunk" --numbers +15105550100

```

Create a trunk from a file, with credentials passed as options:

```json
{
  "trunk": {
    "name": "My trunk",
    "numbers": ["+15105550100"],
    "allowed_addresses": ["203.0.113.0/24"]
  }
}

```

```shell
lk sip inbound create inbound-trunk.json \
  --auth-user "$SIP_AUTH_USERNAME" \
  --auth-pass "$SIP_AUTH_PASSWORD"

```

### Update

Update an inbound trunk. Options change only the fields you set. A request file [replaces the whole trunk](#request-files).

```shell
lk sip inbound update --id TRUNK_ID [options]
lk sip inbound update [--id TRUNK_ID] REQUEST_FILE

```

- `REQUEST_FILE`: A [`SIPInboundTrunkInfo`](https://docs.livekit.io/reference/telephony/sip-api.md#sipinboundtrunkinfo) as JSON, without the `trunk` wrapper.
- `--id TRUNK_ID`: Trunk to update. Required unless the file sets `sip_trunk_id`.
- `--name NAME`: New trunk name.
- `--numbers NUMBER`: New phone numbers. Replaces the existing list.
- `--auth-user USERNAME`: New authentication username.
- `--auth-pass PASSWORD`: New authentication password.
- `--media-enc`, `--codecs`, `--no-default-codecs`: See [Media options](#media-options).

#### Examples

```shell
lk sip inbound update --id <trunk-id> \
  --name "Support line" \
  --numbers +15105550100,+15105550101

```

Replace a trunk with the contents of a file:

```shell
lk sip inbound update --id <trunk-id> inbound-trunk.json

```

### Delete

Delete one or more inbound trunks.

```shell
lk sip inbound delete TRUNK_ID [TRUNK_ID...]

```

## Outbound trunks

Outbound trunks store the provider settings LiveKit uses to place calls. To learn more, see [SIP outbound trunk](https://docs.livekit.io/telephony/making-calls/outbound-trunk.md). Aliases: `out`, `outbound-trunk`.

```shell
lk sip outbound [command [command options]]

```

### List

List all outbound trunks.

```shell
lk sip outbound list [--json]

```

- `--json, -j`: Output as JSON. Default: `false`.

### Get

Show one or more outbound trunks, in the same table as the `list` command. The output doesn't show the trunk's password. This command requires LiveKit CLI `v2.20.1` or later.

```shell
lk sip outbound get [--json] TRUNK_ID [TRUNK_ID...]

```

- `--json, -j`: Output as JSON. Default: `false`.

### Create

Create an outbound trunk and print its ID. A trunk requires an address and at least one number.

```shell
lk sip outbound create [options] [REQUEST_FILE]

```

- `REQUEST_FILE`: A [`CreateSIPOutboundTrunkRequest`](https://docs.livekit.io/reference/telephony/sip-api.md#createsipoutboundtrunk) as JSON.
- `--name NAME`: Trunk name.
- `--address HOSTNAME`: Your provider's SIP endpoint, for example `sip.telnyx.com`.
- `--transport VALUE`: `auto`, `udp`, `tcp`, or `tls`. Default: `auto`.
- `--destination-country CODE`: ISO 3166-1 alpha-2 code, such as `US`, for [region pinning](https://docs.livekit.io/telephony/making-calls/outbound-trunk.md#region-pinning).
- `--numbers NUMBER`: Phone number to call from. Repeatable or comma-separated. Use `*` to allow any number.
- `--auth-user USERNAME`: Username for your provider.
- `--auth-pass PASSWORD`: Password for your provider.
- `--media-enc`, `--codecs`, `--no-default-codecs`: See [Media options](#media-options).

#### Examples

```shell
lk sip outbound create \
  --name "My outbound trunk" \
  --address sip.telnyx.com \
  --numbers +15105550100 \
  --auth-user "$SIP_AUTH_USERNAME" \
  --auth-pass "$SIP_AUTH_PASSWORD"

```

Create a trunk from a [request file](#request-files) that uses TLS:

```shell
lk sip outbound create outbound-trunk.json --transport tls

```

### Update

Update an outbound trunk. Options change only the fields you set. A request file [replaces the whole trunk](#request-files).

```shell
lk sip outbound update --id TRUNK_ID [options]
lk sip outbound update [--id TRUNK_ID] REQUEST_FILE

```

- `REQUEST_FILE`: A [`SIPOutboundTrunkInfo`](https://docs.livekit.io/reference/telephony/sip-api.md#sipoutboundtrunkinfo) as JSON, without the `trunk` wrapper.
- `--id TRUNK_ID`: Trunk to update. Required unless the file sets `sip_trunk_id`.
- `--name NAME`: New trunk name.
- `--address HOSTNAME`: New SIP endpoint.
- `--transport VALUE`: New transport: `auto`, `udp`, `tcp`, or `tls`.
- `--destination-country CODE`: New destination country.
- `--numbers NUMBER`: New phone numbers. Replaces the existing list.
- `--auth-user USERNAME`: New authentication username.
- `--auth-pass PASSWORD`: New authentication password.
- `--media-enc`, `--codecs`, `--no-default-codecs`: See [Media options](#media-options).

#### Examples

```shell
lk sip outbound update --id <trunk-id> --transport tls

```

Replace a trunk with the contents of a file:

```shell
lk sip outbound update --id <trunk-id> outbound-trunk.json

```

### Delete

Delete one or more outbound trunks.

```shell
lk sip outbound delete TRUNK_ID [TRUNK_ID...]

```

## Dispatch rules

Dispatch rules control which room an inbound call joins and which agents are dispatched to it. To learn more, see [Dispatch rule](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule.md). Alias: `dispatch-rule`.

```shell
lk sip dispatch [command [command options]]

```

### List

List all dispatch rules. A rule that applies to all trunks shows `<any>` in the **SipTrunks** column.

```shell
lk sip dispatch list [--json]

```

- `--json, -j`: Output as JSON. Default: `false`.

### Get

Show one or more dispatch rules, in the same table as the `list` command. This command requires LiveKit CLI `v2.20.1` or later.

```shell
lk sip dispatch get [--json] RULE_ID [RULE_ID...]

```

- `--json, -j`: Output as JSON. Default: `false`.

### Create

Create a dispatch rule and print its ID. Set the rule type in the file or with one of `--direct`, `--caller`, or `--callee`, which are mutually exclusive.

```shell
lk sip dispatch create [options] [REQUEST_FILE]

```

- `REQUEST_FILE`: A [`CreateSIPDispatchRuleRequest`](https://docs.livekit.io/reference/telephony/sip-api.md#createsipdispatchrule) as JSON. Use a file to set `room_config`, a `pin`, or `attributes`.
- `--name NAME`: Rule name.
- `--trunks TRUNK_ID`: Inbound trunk the rule applies to. Repeatable or comma-separated. Omit to apply to all trunks.
- `--direct ROOM`: [Direct](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule.md#direct-dispatch-rule) rule that places every caller in `ROOM`.
- `--caller PREFIX, --individual PREFIX`: [Individual](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule.md#individual-dispatch-rule) rule that places each caller in a new room named with `PREFIX`.
- `--callee PREFIX`: [Callee](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule.md#callee-dispatch-rule) rule that names the room after `PREFIX` and the called number.
- `--randomize`: With `--callee`, give each call its own room.
- `--media-enc`, `--codecs`, `--no-default-codecs`: See [Media options](#media-options).

#### Examples

```shell
lk sip dispatch create \
  --name "Individual rule" \
  --trunks <trunk-id> \
  --caller call-

```

Create a rule that dispatches an agent:

```json
{
  "dispatchRule": {
    "name": "Agent rule",
    "rule": {
      "dispatchRuleIndividual": {
        "roomPrefix": "call-"
      }
    },
    "roomConfig": {
      "agents": [{ "agentName": "inbound-agent" }]
    }
  }
}

```

```shell
lk sip dispatch create dispatch-rule.json --trunks <trunk-id>

```

### Update

Update a dispatch rule. Options change only the fields you set, and `--direct`, `--caller`, or `--callee` replaces the rule type. A request file [replaces the whole rule](#request-files).

```shell
lk sip dispatch update --id RULE_ID [options]
lk sip dispatch update [--id RULE_ID] REQUEST_FILE

```

- `REQUEST_FILE`: A [`SIPDispatchRuleInfo`](https://docs.livekit.io/reference/telephony/sip-api.md#sipdispatchruleinfo) as JSON, without the `dispatch_rule` wrapper.
- `--id RULE_ID`: Rule to update. Required unless the file sets `sip_dispatch_rule_id`.
- `--name NAME`: New rule name.
- `--trunks TRUNK_ID`: New trunk IDs. Replaces the existing list. To apply the rule to all trunks again, replace the rule with a file that omits `trunk_ids`.
- `--direct ROOM`, `--caller PREFIX`, `--callee PREFIX`, `--randomize`: New rule type. See [`sip dispatch create`](#sip-dispatch-create).
- `--media-enc`, `--codecs`, `--no-default-codecs`: See [Media options](#media-options).

#### Examples

```shell
lk sip dispatch update --id <dispatch-rule-id> \
  --trunks <trunk-id-1>,<trunk-id-2>

```

Replace a rule with the contents of a file:

```shell
lk sip dispatch update --id <dispatch-rule-id> dispatch-rule.json

```

### Delete

Delete one or more dispatch rules.

```shell
lk sip dispatch delete RULE_ID [RULE_ID...]

```

## SIP participants

A SIP participant represents a phone call in a LiveKit room. Use these commands to place outbound calls and transfer calls.

```shell
lk sip participant [command [command options]]

```

### Create

Place an outbound call and add the callee to a room. Each call needs a trunk, a number to call, and a room, set with options or a [request file](#request-files). To learn more, see [Make outbound calls](https://docs.livekit.io/telephony/making-calls/outbound-calls.md).

```shell
lk sip participant create [options] [REQUEST_FILE]

```

- `REQUEST_FILE`: A [`CreateSIPParticipantRequest`](https://docs.livekit.io/reference/telephony/sip-api.md#createsipparticipant) as JSON.
- `--trunk TRUNK_ID`: Outbound trunk to use.
- `--call NUMBER`: Phone number or SIP user to call, not a full SIP URI.
- `--number NUMBER`: Phone number to call from. Defaults to a number on the trunk.
- `--room NAME, -r NAME`: Room to add the participant to.
- `--identity ID, -i ID`: Participant identity.
- `--name NAME`: Participant display name in the room.
- `--display-name NAME`: Display name in the SIP `From` header.
- `--no-display-name`: Send no display name, so the provider can do a CNAM lookup. Overrides `--display-name`.
- `--wait`: Wait for the callee to answer before returning.
- `--timeout DURATION`: How long the call rings before it fails. Default: `1m20s`.
- `--header KEY:VALUE`: Custom SIP header for the `INVITE`. Repeatable.
- `--media-enc`, `--codecs`, `--no-default-codecs`: See [Media options](#media-options).

#### Examples

```shell
lk sip participant create \
  --trunk <trunk-id> \
  --call +14155550100 \
  --room my-sip-room \
  --identity sip-test \
  --wait

```

Place a call from a file:

```json
{
  "sip_trunk_id": "<trunk-id>",
  "sip_call_to": "+14155550100",
  "room_name": "my-sip-room",
  "participant_identity": "sip-test"
}

```

```shell
lk sip participant create sip-participant.json --header "X-Customer-Id:1234"

```

### Transfer

Transfer a SIP participant to another phone number or SIP endpoint. To learn more, see [Call forwarding](https://docs.livekit.io/telephony/features/transfers/cold.md).

```shell
lk sip participant transfer --room NAME --identity ID --to DESTINATION [options]

```

- `--room NAME, -r NAME`: Room the participant is in. Required.
- `--identity ID, -i ID`: Identity of the participant to transfer. Required.
- `--to DESTINATION`: `tel:<number>` or `sip:<user>@<host>`. Required.
- `--play-dialtone`: Play a dial tone to the participant during the transfer.

#### Examples

```shell
lk sip participant transfer \
  --room my-sip-room \
  --identity sip-caller \
  --to tel:+15105550100 \
  --play-dialtone

```

## SIP calls

A SIP call is a phone call that LiveKit connects to a room. Its ID starts with `SCL_`.

```shell
lk sip call [command [command options]]

```

### PCAP

Print a URL that downloads the [PCAP](https://docs.livekit.io/reference/telephony/troubleshooting.md#pcaps) of a SIP call. The PCAP contains the SIP messages of the call and the headers of its audio packets. It doesn't contain the audio. Add `-o` to also download the file.

This command requires LiveKit CLI `v3.0.1` or later. It needs [user authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth). Sign in with `lk cloud auth`. It doesn't run with an API key. You need the Admin role on the project.

```shell
lk sip call pcap [options] SIP_CALL_ID

```

- `SIP_CALL_ID`: The `SCL_...` ID of the call. The `lk sip participant create` command prints it as `SIPCallID`, and the `sip.callID` [attribute](https://docs.livekit.io/reference/telephony/sip-participant.md#sip-attributes) of a SIP participant contains it.
- `--output PATH, -o PATH`: Also download the PCAP. If `PATH` is a file, the command replaces it. If `PATH` is a directory, the command saves the file there as `SIP_CALL_ID.pcap`. If that file exists, the command adds a number to the name, as in `SIP_CALL_ID-1.pcap`. Use `-o .` for the working directory.
- `--json, -j`: Print the response of the [LiveKit Cloud API](https://docs.livekit.io/reference/api/projects/sip-calls.md#get-sip-call-pcap-url), with the `url` and `expiresAt` fields. You can't combine it with `--output`.

> 🔥 **PCAPs contain personally identifiable information**
> 
> The SIP headers in a PCAP can contain personally identifiable information (PII), such as the phone numbers of the people on the call. The URL that the command prints needs no credentials, so anyone who has it can download the PCAP for 15 minutes. Use this data only for the task at hand. Don't log the URL, and don't copy the PCAP into other tools or share it.

LiveKit uploads the PCAP a few minutes after the call ends, and deletes it 60 days after the call. Before the upload, the command fails and reports that the call has no PCAP. Run it again a few minutes later. Some calls never get a PCAP. To learn more, see [Get SIP call PCAP URL](https://docs.livekit.io/reference/api/projects/sip-calls.md#get-sip-call-pcap-url).

#### Examples

Download the PCAP to the working directory, as `<sip-call-id>.pcap`:

```shell
lk sip call pcap <sip-call-id> -o .

```

Print the URL and its expiry time as JSON:

```shell
lk sip call pcap <sip-call-id> --json

```

## Phone numbers

Use the `lk number` commands to manage [LiveKit Phone Numbers](https://docs.livekit.io/telephony/start/phone-numbers.md).

```shell
lk number [command [command options]]

```

### Search

Search for phone numbers available to purchase.

```shell
lk number search [options]

```

- `--country-code CODE`: Country to search, for example `US`. Required by the server.
- `--area-code CODE`: Area code to search, for example `415`.
- `--limit COUNT`: Maximum number of results. Default: `50`.
- `--json, -j`: Output as JSON. Default: `false`.

#### Examples

```shell
lk number search --country-code US --area-code 415 --limit 10

```

### Purchase

Purchase one or more phone numbers. LiveKit bills your project for each number until you release it. The CLI asks you to confirm. When it can't ask, such as in CI, the command fails unless you pass the global `--yes` option.

```shell
lk number purchase --numbers NUMBER [options]

```

- `--numbers NUMBER`: Number to purchase, in E.164 format. Repeatable or comma-separated. Required.
- `--sip-dispatch-rule-id RULE_ID`: Dispatch rule to assign to the purchased numbers.
- `--json, -j`: Output as JSON.

#### Examples

```shell
lk number purchase \
  --numbers +14155550100,+14155550101 \
  --sip-dispatch-rule-id <dispatch-rule-id>

```

### List

List the phone numbers in your project.

```shell
lk number list [options]

```

- `--limit COUNT`: Maximum results per page. Default: `50`.
- `--offset COUNT`: Results to skip, for pagination. Default: `0`.
- `--status STATUS`: Filter by `active`, `pending`, `released`, or `offline`. Repeatable. Default: `active` numbers, including `offline` ones.
- `--sip-dispatch-rule-id RULE_ID`: Filter by assigned dispatch rule.
- `--json, -j`: Output as JSON. Default: `false`.

#### Examples

```shell
lk number list --status active --status pending

```

### Get

Show details for one phone number, including its status and dispatch rules. Set exactly one of `--id` or `--number`.

```shell
lk number get --id PHONE_NUMBER_ID
lk number get --number NUMBER

```

- `--id PHONE_NUMBER_ID`: Phone number ID.
- `--number NUMBER`: Phone number in E.164 format.
- `--json, -j`: Output as JSON.

### Update

Assign a dispatch rule to a phone number. Set exactly one of `--id` or `--number`.

```shell
lk number update --id PHONE_NUMBER_ID --sip-dispatch-rule-id RULE_ID
lk number update --number NUMBER --sip-dispatch-rule-id RULE_ID

```

- `--id PHONE_NUMBER_ID`: Phone number ID.
- `--number NUMBER`: Phone number in E.164 format.
- `--sip-dispatch-rule-id RULE_ID`: Dispatch rule to assign.
- `--json, -j`: Output as JSON.

### Release

Release one or more phone numbers from your project. Calls to a released number stop reaching your project, and you might not be able to purchase the number again. The CLI asks you to confirm. When it can't ask, such as in CI, the command fails unless you pass the global `--yes` option. Set exactly one of `--ids` or `--numbers`. For billing details, see [Considerations](https://docs.livekit.io/telephony/start/phone-numbers.md#considerations).

```shell
lk number release --ids PHONE_NUMBER_ID
lk number release --numbers NUMBER

```

- `--ids PHONE_NUMBER_ID`: Phone number ID to release. Repeatable or comma-separated.
- `--numbers NUMBER`: Phone number to release, in E.164 format. Repeatable or comma-separated.

#### Examples

```shell
lk number release --numbers +14155550100

```
