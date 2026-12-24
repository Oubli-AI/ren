
## Create and configure a Vobiz SIP trunk

## Prerequisites

The following are required to complete the steps in this guide:

- A [Vobiz](https://console.vobiz.ai/) account with an active balance.
- A [purchased phone number](https://console.vobiz.ai/app/numbers/buy) (DID) from Vobiz.
- A [LiveKit Cloud project](https://cloud.livekit.io/).

## Create and configure an inbound SIP trunk

Complete the following steps to create and configure your SIP trunk:

1. Sign in to the [Vobiz Console](https://console.vobiz.ai/).
2. Select **SIP Trunk** → **Inbound Trunks** → **Origination URIs** → **+ Add**.
3. Complete the following fields:
   - **Name**: A descriptive name for the URI.
   - **URI**: Your LiveKit SIP endpoint with port `5060`. This is your LiveKit SIP URI without the `sip:` prefix, for example: `vjnxecm0tjk.sip.livekit.cloud:5060`.
   - **Transport**: `UDP`.

   > ℹ️ **Secure trunking**
   > 
   > If you're setting up [secure trunking](https://docs.livekit.io/telephony/features/secure-trunking.md), use port `5061` and transport `TLS` instead. You also need to configure the [`media.encryption`](https://docs.livekit.io/reference/telephony/sip-api.md#sipmediaconfig) setting on your LiveKit SIP trunk.
4. Select **Create URI**.
5. Select **Inbound Trunks** → **Trunks** → **Create Trunk**.
6. Complete the following fields:
   - **Trunk Name**: A descriptive name for the trunk.
   - **Primary URI**: The origination URI you created in the previous steps.
   - **Secure Trunking (SRTP)**: Turn on to use [secure trunking](https://docs.livekit.io/telephony/features/secure-trunking.md).
7. Select **Create Trunk**.

> ℹ️ **Phone numbers in India**
> 
> Calls to and from Indian phone numbers must stay in India to comply with local telephony regulations. To keep these calls in India, set up [region pinning for telephony](https://docs.livekit.io/telephony/features/region-pinning.md).

### Assign a number to the inbound SIP trunk

Assign a phone number to the trunk by completing the following steps:

1. From the [Vobiz Console](https://console.vobiz.ai/), select **SIP Trunk** → **Inbound Trunks** → **Trunks**, and select the trunk you created in the previous step.
2. Under **Linked Numbers**, select **Link Numbers**.
3. Select your phone number and confirm with **Link selected number**. If the number is attached to a voice app, detach it first.

## Create and configure an outbound SIP trunk

Create a Vobiz outbound trunk for outgoing calls, using the following steps:

1. Sign in to the [Vobiz Console](https://console.vobiz.ai/).
2. Select **SIP Trunk** → **Outbound Trunks** → **Trunks** → **Create Trunk**.
3. In the **Trunk Name** field, enter a name for your trunk.
4. Under **Authentication & Linking**, select **Create New Credential** and complete the following fields:
   - **Username**: Use only letters, numbers, underscores, and hyphens.
   - **Password**: Create a password that complies with the restrictions shown.

   You need these values to configure the credentials for your outbound LiveKit SIP trunk. Vobiz doesn't display the password again after you create the credentials.
5. Under **Credentials List**, select the credential you created in the previous step. Leave **IP Access Control List** empty.
6. Select **Create Trunk**.
7. Copy the **SIP Domain** of the trunk, for example: `39a32383.sip.vobiz.ai`, and use this as the `address` of your outbound LiveKit SIP trunk. Each Vobiz outbound trunk has its own SIP Domain, so use the full address, not `sip.vobiz.ai`.

> ℹ️ **Secure trunking**
> 
> If you're setting up [secure trunking](https://docs.livekit.io/telephony/features/secure-trunking.md), you don't need to change anything in the Vobiz Console. On your LiveKit outbound trunk, set the `transport` field to `SIP_TRANSPORT_TLS` and configure [`media.encryption`](https://docs.livekit.io/reference/telephony/sip-api.md#sipmediaconfig).

> ℹ️ **Phone numbers in India**
> 
> Calls to and from Indian phone numbers must stay in India to comply with local telephony regulations. To keep these calls in India, set up [region pinning for telephony](https://docs.livekit.io/telephony/features/region-pinning.md).

## LiveKit setup

Finish connecting your inbound and outbound SIP trunks to LiveKit using the main setup documentation.

- **[SIP trunk setup](https://docs.livekit.io/telephony/start/sip-trunk-setup.md#livekit-setup)**: Configure your Vobiz trunks in LiveKit.

## Troubleshooting

If calls fail to connect, check the following common issues.

- Vobiz supports the G.711 codecs, PCMA and PCMU.
- The **URI** of your Vobiz origination URI should be a hostname and port only, without a `sip:` prefix.
- The address specified in your outbound LiveKit SIP trunk should be a hostname only, without a `sip:` prefix, port, or `;transport=` parameter.

| Issue | Cause |
| --- | --- |
| 404 response to an inbound call | No inbound trunk or dispatch rule matched the call. Check that the phone number is listed on the LiveKit inbound trunk in [E.164](https://www.itu.int/rec/t-rec-e.164) format, and that the dispatch rule matches the trunk. |
| Inbound call doesn't reach LiveKit | The phone number isn't linked to the Vobiz inbound trunk, or the origination URI isn't your LiveKit SIP endpoint. Check the **Linked Numbers** on the trunk and the **URI** and **Transport** on the origination URI. The Vobiz call log shows the hangup cause for each call. |
| Inbound call fails after about 10 seconds | You set up [secure trunking](https://docs.livekit.io/telephony/features/secure-trunking.md), but the origination URI uses transport `TLS` with port `5060`. Use port `5061` in the **URI**. |
| Inbound call rejected when your LiveKit trunk requires media encryption | Vobiz sent the call without media encryption, so a LiveKit inbound trunk with `SIP_MEDIA_ENCRYPT_REQUIRE` rejects it. Check that the origination URI uses transport `TLS`, and that **Secure Trunking (SRTP)** is on for the Vobiz inbound trunk. Over UDP or TCP, Vobiz sends inbound media without encryption. |
| 404 response to an outbound call | The `address` on your LiveKit outbound trunk isn't the SIP Domain of your Vobiz outbound trunk. |
| 407 followed by 401 response to an outbound call | Vobiz didn't accept the credentials. Check that the username and password on the LiveKit outbound trunk match the Vobiz credential. A single 407 response is the normal authentication challenge. |
| 403 response to an outbound call | The caller ID isn't a phone number on your Vobiz account, or the destination is in another country and international dialing isn't enabled on your Vobiz account. |
| 484 response to an outbound call | Wrong number format. Make sure you dial the full international number ([E.164](https://www.itu.int/rec/t-rec-e.164) format): for example, `+19085550100` (US), `+447700900123` (UK). Strip prefixes like `0`, `00`, or `011` before the dialed number. |
| Outbound call rejected after authentication | Your Vobiz account balance is too low, or the trunk is turned off. Check the trunk **Status** and your balance in the Vobiz Console. |

For additional troubleshooting help, see the [SIP troubleshooting topic](https://docs.livekit.io/reference/telephony/troubleshooting.md).

## Next steps

The following guides provide next steps for building your telephony app.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: A quickstart guide to build a voice AI agent to answer incoming calls.

- **[Agents telephony integration](https://docs.livekit.io/agents/start/telephony.md)**: Learn how to receive and make calls with a voice AI agent

- **[Call forwarding using SIP REFER](https://docs.livekit.io/telephony/features/transfers/cold.md)**: How to forward calls to another number or SIP endpoint with SIP REFER.

- **[Agent-assisted warm transfer](https://docs.livekit.io/telephony/features/transfers/warm.md)**: A comprehensive guide to transferring calls using an AI agent to provide context.

- **[Secure trunking for SIP calls](https://docs.livekit.io/telephony/features/secure-trunking.md)**: How to enable secure trunking for LiveKit SIP.

- **[Region pinning for SIP](https://docs.livekit.io/telephony/features/region-pinning.md)**: Use region pinning to restrict calls to a specific region.

---

### Connectors

---

## Connectors

## Overview

Connectors bridge LiveKit rooms with external voice communication platforms, enabling seamless integration between LiveKit and services like WhatsApp Business and Twilio. Each connector handles bidirectional audio streaming, media processing, mixing, and codec translations required for the specific platform.

All connector operations use LiveKit Server SDKs, providing a consistent API for managing calls across different platforms.

Connectors are available in LiveKit Cloud only. Self-hosted LiveKit servers are not supported, but your agents can run anywhere, including self-hosted infrastructure.

## Available connectors

LiveKit currently supports the following connectors:

| Connector | Description | Use cases |
| --- | --- | --- |
| **WhatsApp** | Connect WhatsApp voice calls to LiveKit rooms. | Customer support with AI voice agents, outbound marketing campaigns, and multi-channel communication using voice and text. |
| **Twilio** | Connect Twilio phone calls to LiveKit rooms using websocket connections instead of traditional SIP. | Alternative to SIP for handling phone calls. |

## In this section

- **[WhatsApp connector](https://docs.livekit.io/telephony/connectors/whatsapp.md)**: Connect WhatsApp voice calls to LiveKit rooms.

- **[Twilio connector](https://docs.livekit.io/telephony/connectors/twilio.md)**: Connect Twilio phone calls to LiveKit rooms.
