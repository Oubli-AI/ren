
## LiveKit Phone Numbers

## Overview

LiveKit Phone Numbers lets you purchase and manage US phone numbers for voice applications. It provides the telephony infrastructure and phone number inventory, without requiring separate SIP trunk configuration. Buy local or toll-free numbers directly through LiveKit and assign them to voice agents using dispatch rules.

[Video: LiveKit Phone Numbers](https://www.youtube.com/watch?v=KJ1CgZ0iZbY)

> ℹ️ **Outbound calling**
> 
> Outbound calling with LiveKit Phone Numbers is in early access for enterprise customers. To turn it on for your project, [contact sales](https://livekit.com/contact-sales). To place outbound calls today, or to use numbers outside the US, bring your own [SIP trunk](https://docs.livekit.io/telephony/start/sip-trunk-setup.md) from any provider.

- **Buy numbers directly**: Select local or toll-free US numbers with your preferred area code.
- **Streamlined setup**: Purchase phone numbers and configure voice agents without SIP trunk complexity.
- **High-definition (HD) voice**: Ensure clear, professional audio quality on all calls, from agent dialogue to hold music.
- **Unified management**: Use LiveKit Cloud to procure and manage numbers, configure dispatch rules, and review call metrics and logs.

You can manage your phone numbers using the [LiveKit Cloud dashboard](https://cloud.livekit.io/projects/p_/telephony/phone-numbers), [LiveKit CLI](#cli-reference), or the [Phone Numbers APIs](https://docs.livekit.io/reference/telephony/phone-numbers-api.md).

## Setting up a LiveKit phone number

To set up a LiveKit phone number, you need to purchase a phone number and assign it to a dispatch rule. The following steps guide you through the process.

### Step 1: Search for an available number

Search for available phone numbers by country and area code.

**LiveKit Cloud**:

Search for available numbers by area code:

1. Sign in to the **LiveKit Cloud** [dashboard](https://cloud.livekit.io/).
2. Select **Telephony** → [**Phone Numbers**](https://cloud.livekit.io/projects/p_/telephony/phone-numbers).
3. Select **Rent a number**.
4. Select the search icon and enter an area code. For toll-free numbers, enter a toll-free area code, for example, 800, 833, or 888.

---

**LiveKit CLI**:

Search for phone numbers in the United States with area code 415:

```shell
lk number search --country-code US --area-code 415

```

Search for toll-free numbers in the United States with area code 833:

```shell
lk number search --country-code US --area-code 833

```

> ℹ️ **Search for toll-free numbers**
> 
> Search filters by area code and doesn't have a number type filter. To find toll-free numbers, search by a toll-free area code, for example, 800, 833, or 888.

### Step 2: Rent a number

Select an available phone number and rent it.

> ℹ️ **Free number included**
> 
> All LiveKit Cloud plans include 1 free US local phone number. The Build plan also includes 50 free inbound minutes. For details on pricing, see [LiveKit Telephony pricing](https://livekit.com/pricing#telephony).

**LiveKit Cloud**:

After you [search for available numbers](#search-number), rent the number by clicking **Rent** in the row with the number you want:

1. Select **Rent** for the number you want.
2. Select **Confirm rental**.

---

**LiveKit CLI**:

To buy the number `+14155550100`, run the following command:

```shell
lk number purchase --numbers +14155550100

```

### Step 3: Assign the number to a dispatch rule

Assign the number to a dispatch rule. LiveKit recommends using [explicit dispatch](https://docs.livekit.io/agents/server/agent-dispatch.md) for agents that receive inbound calls. Define the agent you want to respond to calls to a number in the dispatch rule. To learn more, see [Dispatch from inbound SIP calls](https://docs.livekit.io/agents/server/agent-dispatch.md#dispatch-from-inbound-sip-calls).

**LiveKit Cloud**:

After you successfully purchase a phone number, you can select **Options** to assign or create a dispatch rule for the number. Otherwise, use the following steps to assign a dispatch rule:

1. Navigate to the [Phone Numbers page](https://cloud.livekit.io/projects/p_/telephony/phone-numbers) and find the number you want to assign a dispatch rule to.
2. Select the more menu (**⋮**) and select **Assign dispatch rule**.
3. Select the dispatch rule you want to assign to the number.
4. Select **Save**.

---

**LiveKit CLI**:

For example, to assign a phone number to a dispatch rule, replace the `<PHONE_NUMBER_ID>` and `<DISPATCH_RULE_ID>` placeholders, and run the following command:

```shell
lk number update --id <PHONE_NUMBER_ID> --sip-dispatch-rule-id <DISPATCH_RULE_ID>

```

> ℹ️ **Find your phone number ID**
> 
> You can find your phone number ID by listing all phone numbers using the [`lk number list`](https://docs.livekit.io/reference/developer-tools/livekit-cli/telephony.md#number-list) command.

### Create an agent that responds to inbound calls

Follow the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md) to create an agent. Start your agent and call your phone number.

## Considerations

The following limitations and considerations apply to LiveKit Phone Numbers:

- Available only in the US. Support for additional countries is coming in a future release.
- Outbound calling is in early access for enterprise customers. To turn it on, [contact sales](https://livekit.com/contact-sales). For outbound calls without early access, bring your own [SIP trunk](https://docs.livekit.io/telephony/start/sip-trunk-setup.md).
- Forwarding calls using the `TransferSIPParticipant` API is not yet supported.
- Each project can rent a limited number of local phone numbers at one time. To learn more, see [phone number limits](https://docs.livekit.io/deploy/admin/quotas-and-limits.md#telephony) on the Quotas and limits page.
- If you release a phone number before the end of the month, you are still billed for the entirety of the month. For details on pricing, see [LiveKit Telephony pricing](https://livekit.com/pricing#telephony).

## CLI reference

Manage phone numbers from your terminal with the `lk number` commands in the [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli). For example, to list the numbers in your project:

```shell
lk number list

```

For every command and option, see the [CLI telephony reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/telephony.md#number).

## Additional resources

The following topics provide more information on managing LiveKit Phone Numbers and LiveKit SIP.

- **[Dispatch rules](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule.md)**: Create dispatch rules to determine how callers to your LiveKit Phone Number are dispatched to rooms.

- **[Phone Number APIs](https://docs.livekit.io/reference/telephony/phone-numbers-api.md)**: Reference for the phone number management commands in the LiveKit CLI.

- **[Testing your telephony setup](https://docs.livekit.io/telephony/testing.md)**: Validate the setup with a test call and verify the resulting room, SIP participant, and logs.
