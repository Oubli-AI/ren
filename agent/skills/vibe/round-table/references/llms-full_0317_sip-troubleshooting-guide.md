
## SIP troubleshooting guide

The following sections cover some of the common issues and solutions for LiveKit SIP integrations.

> 💡 **Provider documentation**
> 
> Consult your SIP trunking provider's documentation. Your provider might include additional documentation for specific errors and have their own recommended troubleshooting steps.

## Where to look first

When a call doesn't work, the LiveKit Cloud [Telephony dashboard](https://cloud.livekit.io/projects/p_/telephony) is the first place to look. Open the call in the **Calls** view and answer three questions before downloading a PCAP:

1. Was the inbound `INVITE` recorded for the call? If no INVITE arrived, the problem is upstream of LiveKit. Check your SIP trunking provider's logs and your trunk configuration. For outbound calls, confirm `CreateSIPParticipant` succeeded and the trunk address is correct.
2. What SIP response was returned? The status code identifies the failure class. Use the sections that follow to map common codes (`403`, `404`, `486`, `503`) to causes.
3. Did media flow after the handshake? A successful `200 OK` and `ACK` don't guarantee audio. If the call connected but you hear silence or one-way audio, see [Media issues](#media-issues).

For deeper analysis, download the call's [PCAP](#pcaps) and inspect the SIP and RTP packets in Wireshark.

## General issues

The following issues can apply to both incoming and outgoing calls.

### 403 Forbidden

This error indicates an authentication or permission error, but can also be returned when regional requirements are not met (see [403 - Domestic Anchored Terms Not Met](#403-region-error)).

#### Solution

Verify the username and password you're using are correct. Check the credentials you configured with your SIP trunking provider and confirm they match the credentials you set on the SIP trunk.

### 403 - Domestic Anchored Terms Not Met

This error commonly occurs in regions where regulations require calls to remain within national borders. If a call is routed to another country, SIP providers return this error to indicate that the call violates domestic compliance requirements.

#### Solution

Use region pinning to restrict calls to a specific region. For inbound calls, use [region-based endpoints](https://docs.livekit.io/telephony/features/region-pinning.md). For outbound calls, specify the `destination_country` parameter when you create an [outbound trunk](https://docs.livekit.io/telephony/features/region-pinning.md#outbound-calls).

To learn more, see [SIP cloud and region pinning](https://docs.livekit.io/telephony/features/region-pinning.md).

### 404 - Not Found

This error can be returned for multiple reasons. This section covers some of the possible 404 errors that can occur.

| Error message | Cause |
| --- | --- |
| `twirp error unknown: object cannot be found` | Trunk ID references a trunk that doesn't exist or is inaccessible. |
| `The destination doesn't exist, or can't be found.` | Destination number might be invalid or not in service. |

#### Solution

Depending on the error, check one or all of the following list:

- Confirm the LiveKit SIP trunk exists and the trunk ID is correct.
- Verify the destination number is a valid phone number.

### 486 Busy Here

The inbound call reached LiveKit but was rejected before connecting. A `486 Busy Here` response indicates the destination (typically the agent or room) declined the call.

#### Solution

Verify the following:

- Your agent worker is running and dispatched correctly. To learn more, see [Call rings, but agent doesn't answer](#agent-never-answers).
- Your dispatch rule matches as expected and points to the correct `agent_name`.
- The agent isn't ending the session in its entrypoint. Check the agent worker logs for early disconnect events or errors.

If your SIP provider returns `486` to LiveKit on an outbound call, the destination side is busy.

### Calls fail or reach the wrong room after a configuration change

Trunks and dispatch rules are long-lived configuration. When you create, update, or delete one, LiveKit Cloud propagates the change to all regions. This usually takes a few seconds. During that time, calls might still use the previous configuration.

If a call starts shortly after a configuration change, the following might happen:

- **New inbound trunk:** The new trunk hasn't propagated yet, so LiveKit might reject the call or match it to another trunk, such as a wildcard trunk.
- **New dispatch rule:** If the call matches another rule, for example, a wildcard rule, LiveKit might use it instead. The call then goes to a different room than intended.
- **Updated or deleted trunk or dispatch rule:** LiveKit might still use the previous configuration for a short time.

#### Solution

Create trunks and dispatch rules ahead of time, then reuse them across calls. Don't create a trunk or dispatch rule for every call.

Use these patterns to handle per-call differences without creating configuration for every call:

- **Different outbound settings for each call:** Pass the trunk configuration [inline](https://docs.livekit.io/telephony/making-calls/outbound-calls.md#inline-trunk) in the `CreateSIPParticipant` request. You don't need a stored outbound trunk.
- **Different room or agent behavior for each caller:** Use a single dispatch rule and configure its room-naming behavior. An [individual dispatch rule](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule.md#individual-dispatch-rule) creates a separate room for each caller. A [callee dispatch rule](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule.md#route-to-specific-room) can route each call to a room with a unique ID. To pass per-call data to your agent, map SIP headers to [participant attributes](https://docs.livekit.io/reference/telephony/sip-participant.md#custom-attributes).
- **New phone numbers:** Create the trunk and dispatch rule when you set up the phone number, not immediately before the first call.
- **Automated setup and tests:** Wait a few seconds after creating or changing a trunk or dispatch rule before starting a call.

To replace a dispatch rule or trunk, use the update API instead of deleting and creating a new one. For example, [update](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule.md#update-dispatch-rule) an existing rule with `UpdateSIPDispatchRule`. Calls that arrive after you delete the old rule and before you create the new one might find no matching rule. The same applies to inbound trunks. [Update](https://docs.livekit.io/telephony/accepting-calls/inbound-trunk.md#update) an existing trunk with `UpdateSIPInboundTrunk`, otherwise LiveKit might reject calls that arrive after you delete the old trunk and before the new trunk propagates.

## Media issues

When a call connects (you see `200 OK` and `ACK` in the dashboard) but audio is missing or degraded, the problem is in the media layer rather than SIP signaling. Start by inspecting the Session Description Protocol (SDP) offer in the `INVITE` and the SDP answer in the `200 OK`. To learn more, see [Codecs negotiation](https://docs.livekit.io/reference/telephony/codecs-negotiation.md).

### No audio

If the call shows as connected but neither side hears audio, RTP isn't flowing. Check, in this order:

- Inspect the `c=` line in both the SDP offer and answer. If either side has `c=IN IP4 0.0.0.0`, that side is signaling "no media." This is typical for a held call or a misconfigured endpoint that failed to advertise a routable address.
- Inspect the `m=audio` line. A port of `0` (for example, `m=audio 0 RTP/AVP 0`) means the media stream was rejected during negotiation.
- Confirm the offer and answer share at least one common codec. If the answer rejects all offered codecs, the call fails with `488 Not Acceptable Here`. To learn more, see [Supported audio codecs](https://docs.livekit.io/reference/telephony/codecs-negotiation.md#supported-audio-codecs).
- For self-hosted deployments, verify firewall rules. RTP uses UDP on a dynamic port range (default `10000-20000` for LiveKit SIP server). To learn more, see [Firewall configuration](https://docs.livekit.io/transport/self-hosting/ports-firewall.md).

### One-way audio

One-way audio (where one party hears the other but not vice versa) is most often a Network Address Translation (NAT) problem. The SDP contains the IP address where RTP should be sent. If that address is a private IP (`10.x.x.x`, `172.16-31.x.x`, or `192.168.x.x`), the other side can't reach it from the public internet.

#### Solution

LiveKit Cloud handles NAT for you. Both signaling and media use public-facing infrastructure. If you're experiencing one-way audio on LiveKit Cloud, check that your SIP provider is forwarding traffic correctly and that the SDP it sends to LiveKit contains a routable address.

If you're self-hosting LiveKit SIP, the most common cause is the SIP server failing to advertise its public IP in SDP. In your `config.yaml`, set:

- `use_external_ip: true` so the SIP server discovers and advertises its public IP.

To learn more, see [SIP server configuration](https://docs.livekit.io/transport/self-hosting/sip-server.md).

### Bad audio quality

If audio flows in both directions but sounds choppy, robotic, or distorted, the problem is usually network quality. RTP runs over UDP and doesn't retransmit lost packets, so packet loss and timing variation directly affect what you hear. Use Wireshark's **Telephony** > **RTP** > **RTP Streams** > **Analyze** view to inspect the stream.

Reference thresholds for a healthy call:

| Metric | Healthy | Degraded |
| --- | --- | --- |
| Packet loss | Under 1% | Over 3% causes audible breakup |
| Jitter (mean) | Under 5ms | Over 20ms causes choppy audio |
| One-way latency | Under 150ms | Over 300ms causes both parties to talk over each other |

If the metrics look healthy but audio still sounds wrong, check the RTP payload type against the codec negotiated in the SDP answer. A mismatch (for example, packets marked `PT=8` when the SDP agreed on `PT=0` for PCMU) produces loud static or garbled audio.

If network metrics are healthy and the codec matches, look at the audio source. Background noise, echo, and double-talk from the caller's environment can degrade quality independently of the network. Enable voice isolation for your agent and rely on client-side echo cancellation on the caller's device. To learn more, see [Noise cancellation](https://docs.livekit.io/transport/media/noise-cancellation.md).

### Media timeout

A `media timeout` error means LiveKit stopped receiving RTP for longer than the allowed timeout and ended the call. By default, LiveKit ends a call if it receives no RTP within 30 seconds of establishing the media connection, or within 15 seconds of the last packet once media is flowing.

Some SIP trunking providers don't transmit RTP during silence. When a caller is quiet, the provider sends no packets and the timeout eventually fires. Use a [PCAP](#pcaps) to confirm RTP stopped arriving, and check your provider for an option to send RTP or add comfort noise during silence.

#### Solution

If your provider doesn't support sending RTP during silence, you can increase the timeout by setting the `media_timeout` field in the [`media`](https://docs.livekit.io/reference/telephony/sip-api.md#sipmediaconfig) configuration. You can set it on an inbound trunk, outbound trunk, [dispatch rule](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule.md), or an individual [`CreateSIPParticipant`](https://docs.livekit.io/reference/telephony/sip-api.md#createsipparticipant) request. The value is a [duration](https://protobuf.dev/reference/protobuf/google.protobuf/#duration) string such as `"60s"`, up to a maximum of 10 minutes.

The following example sets a 60-second media timeout on an inbound trunk:

```json
{
  "trunk": {
    "name": "My trunk",
    "numbers": ["+15105550100"],
    "media": {
      "media_timeout": "60s"
    }
  }
}

```

A per-trunk or per-dispatch-rule timeout applies to every call the trunk or rule handles. Set `media_timeout` on the `CreateSIPParticipant` request instead to override the timeout for a single outbound call. To learn more, see [SIPMediaConfig](https://docs.livekit.io/reference/telephony/sip-api.md#sipmediaconfig).

## Call transfer issues

These errors can occur while trying to transfer a call using the `TransferSIPParticipant` API.

### 408 - Request Timeout

A `canceled` error (HTTP 408) with no `sip_transfer_reason` means LiveKit stopped waiting for the transfer. This usually happens because `ringing_timeout` expired before the destination answered or your provider reported a result.

#### Solution

To troubleshoot, try the following steps:

1. Verify the SIP URI for the transfer destination. Check that the URI is properly formatted and reachable.
2. Verify the trunk you configured with your SIP trunking provider. Check that it has the appropriate permissions to transfer calls to the target destination.

   > ℹ️ **Telnyx SIP REFER**
   > 
   > If you're using Telnyx as your SIP provider, SIP REFER must be enabled for your account. If they've enabled it, but you're still unable to transfer calls, verify you can transfer calls outside of LiveKit using their [API](https://developers.telnyx.com/api-reference/call-commands/sip-refer-a-call).
3. Check whether your provider reports transfer results. If it doesn't report a result for a transfer that isn't answered, the request fails when `ringing_timeout` expires, or sooner if the call's media timeout ends the call first. To learn more, see [Handle transfer failures](https://docs.livekit.io/telephony/features/transfers/cold.md#handle-transfer-failures).

### 409 - Call ended before transfer completed

An `aborted` error (HTTP 409) with `sip_transfer_reason` set to `STR_CALL_ENDED` means the original call ended before the transfer completed. With the default media timeout, an error about 16 seconds after the transfer starts most likely means the media timeout ended the call. Some providers stop sending audio to LiveKit as soon as they accept the transfer, so the destination can still be ringing, or even answer, after LiveKit reports the failure.

#### Solution

Set `media_timeout` higher than the transfer's `ringing_timeout` in the [`media`](https://docs.livekit.io/reference/telephony/sip-api.md#sipmediaconfig) configuration for the call. To learn more, see [Media timeout](#media-timeout) and [Control transfer timeout](https://docs.livekit.io/telephony/features/transfers/cold.md#ringing_timeout).

### Transfer rejected after the caller hangs up

A transfer that fails with `sip_transfer_reason` set to `STR_REJECTED` right before the original call ends usually means the caller hung up while the destination was ringing. The `sip_status_code` depends on the provider, for example 403 or 487. When the caller hangs up, some providers report a failed transfer before they end the call, which LiveKit reports as `STR_REJECTED`. Providers that end the call without reporting a result produce `STR_CALL_ENDED` instead.

#### Solution

If the caller hung up, the SIP status doesn't indicate a problem with your configuration. The transfer failed because the caller left the call. If the caller was still on the line when the transfer failed, check the SIP status for the reason. For a 403, check that your provider allows transfers to the destination. To learn more, see [403 Forbidden](#403-error).

### q.850-800: BLIND_TRANSFER

After a transfer, the call details in LiveKit Cloud can show the error `q.850-800: BLIND_TRANSFER`. A _blind transfer_ is another name for a [cold transfer](https://docs.livekit.io/telephony/features/transfers/cold.md): the call is sent to the destination without anyone staying on the line to introduce the caller. This error is the reason your provider gave when it ended the original call because of the transfer. It doesn't mean the call failed, and it doesn't tell you whether the transfer succeeded. Cause 800 isn't a standard Q.850 cause. Some providers use it to mark a call that ended because of a blind transfer.

#### Solution

No action is needed. To find out whether the transfer succeeded, check the result of the `TransferSIPParticipant` request. To learn more, see [Handle transfer failures](https://docs.livekit.io/telephony/features/transfers/cold.md#handle-transfer-failures).

## Inbound calls

The following issues are specific to inbound calls.

### Call rings, but agent doesn't answer

This usually happens when the agent name is missing or incorrect in the dispatch rule. To ensure an agent answers incoming calls, you must explicitly set the agent name for the agent, and in the dispatch rule.

#### Solution

Make sure the agent name matches in both of the following places:

- When creating your agent: set `agent_name` for `AgentServer`. To learn more, see [Explicit agent dispatch](https://docs.livekit.io/agents/server/agent-dispatch.md).
- When creating your dispatch rule: set `agent_name` in `RoomAgentDispatch`. For an example, see [Caller dispatch rule (individual)](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule.md#individual-dispatch-rule).

To learn more, see [Agent dispatch](https://docs.livekit.io/agents/server/agent-dispatch.md).

## Outbound calls

The following issues are specific to outbound calls.

### 503 - Service Unavailable

This error from your SIP trunking provider might be the result of a configuration issue with the `address` field for your outbound trunk.

For example, the SIP endpoint for Telnyx is `sip.telnyx.com`. If you include a subdomain in the `address` field (for example, `myproject.sip.telnyx.com`), this error occurs.

#### Solution

Check with your SIP trunking provider and verify you're using the correct SIP endpoint in the `address` field for your outbound trunk. To learn more, see [Create an outbound trunk](https://docs.livekit.io/telephony/making-calls/outbound-trunk.md#create).

### 408 Request Timeout from destination

On outbound calls, LiveKit may receive a `408 Request Timeout` from the destination side. This indicates the destination (your SIP provider, the PSTN, or the callee's endpoint) didn't respond to the `INVITE` within the expected window. LiveKit surfaces this as a `request-timeout` client error on the participant.

#### Solution

Investigate the destination path:

- Confirm the dialed number is valid and reachable. A bad number, or one routed through a provider with limited coverage, can produce `408`.
- Check your SIP provider's call detail records for the corresponding call. The provider typically reports the upstream failure with more detail.
- For repeated `408`s on the same destination, contact your SIP provider to investigate routing.

## Cross referencing calls with Call IDs

Understanding how different IDs relate to a call helps with debugging and support requests:

- **SIP Call ID**: Generated by the SIP protocol, unique for every SIP session.
- **Call ID (`SCL_xyz`)**: LiveKit's identifier for the call.
- **Provider ID**: Unique ID generated by the remote provider (like Twilio, for example, `CAxyz`). This ID is passed to LiveKit using SIP X headers.

## Working with PCAPs

Packet capture (PCAP) files contain network traffic data that can help diagnose SIP and RTP issues. The PCAP of a call contains its SIP messages and the headers of its audio (RTP) packets. It doesn't contain the audio. You can use [Wireshark](https://www.wireshark.org/) to analyze PCAPs.

### Download a PCAP

LiveKit uploads the PCAP of a call a few minutes after the call ends, and deletes it 60 days after the call. To download a PCAP with the LiveKit CLI or the LiveKit Cloud API, you need the Admin role on the project and the [call ID](#call-ids) (`SCL_...`).

**LiveKit Cloud**:

1. Navigate to the **Telephony** → [**Calls**](https://cloud.livekit.io/projects/p_/telephony) page.
2. Select a call from the list.
3. In the **Call overview** section, select **Download** in the **PCAP** section.

---

**LiveKit CLI**:

Sign in with `lk cloud auth`, then download the PCAP to the working directory:

```shell
lk sip call pcap <sip-call-id> -o .

```

This command requires LiveKit CLI `v3.0.1` or later. To learn more, see [`lk sip call pcap`](https://docs.livekit.io/reference/developer-tools/livekit-cli/telephony.md#sip-call-pcap).

---

**LiveKit Cloud API**:

Request a download URL for the PCAP:

```shell
curl "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/calls/${SIP_CALL_ID}/pcap-url" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

The `url` field in the response downloads the file. The URL is valid for 15 minutes and needs no credentials. Don't log it or share it. To learn more, see [SIP calls](https://docs.livekit.io/reference/api/projects/sip-calls.md).

The following sections describe how to identify the INVITE flow, codec negotiation, and visualize RTP flow in a PCAP file. To learn more about the data in a PCAP file, see [SIP primer](https://docs.livekit.io/reference/telephony/sip-primer.md).

### Identify the INVITE flow

1. Open the PCAP file in Wireshark.
2. Use the display filter for SIP traffic: Type in `sip` in the display filter text field.
3. Look for the initial `INVITE` from the caller to the callee.

> 💡 **Tip**
> 
> For a text-based printout of the SIP call, use Wireshark's **Follow SIP Call** feature:
> 
> - Open the context menu for an INVITE packet (right-click).
> - Select **Follow → SIP Call**.

Follow the SIP transaction:

`INVITE` → `100 Trying` → `180 Ringing` / `183 Session Progress` → `200 OK` → `ACK`

To learn more, see [SIP handshake](https://docs.livekit.io/reference/telephony/sip-handshake.md).

### Identifying the codec negotiation

1. Look inside the SDP portion of the `INVITE` and `200 OK`:
   - Examine the SIP / SDP sections of the packet.
   - Find the `m=audio` line listing payload types.
   - Look for `a=rtpmap` to see which payload type corresponds to which codec (for example, `0 PCMU/8000`).
2. Determine the chosen codec:
   - The caller's `INVITE` lists all supported codecs.
   - The callee's `200 OK` lists acceptable codecs, with the first listed codec being the codec that is used.

To learn more, see [Audio codecs negotiation](https://docs.livekit.io/reference/telephony/codecs-negotiation.md).

### Visualize RTP in and out

1. Open the PCAP file in Wireshark.
2. Select **Statistics** → **I/O Graphs**.
3. Select the plus (**+**) icon to add a new graph to visualize incoming RTP traffic:
   - For **Graph Name**, enter "In"
   - For **Display Filter**, enter `rtp && ip.dst_host matches "^10."`
   - For **Y Axis**, select **Packets**.
4. Add a new graph to visualize outgoing RTP traffic:
   - For **Graph Name**, enter "Out"
   - For **Display Filter**, enter `rtp && !(ip.dst_host matches "^10.")`
   - For **Y Axis**, select **Packets**.

## Additional resources

For SIP errors not covered in this topic, see [List of SIP response codes](https://en.wikipedia.org/wiki/List_of_SIP_response_codes).

---

## Robotics

### Get Started

---

## Introduction to robotics

## Overview

LiveKit SDKs connect robots, vehicles, and other hardware devices for realtime multi-participant streaming of video, audio, and data from cameras and sensors, enabling remote operation, monitoring, and inference. Build voice interactions on top with the LiveKit Agents framework.

## Use cases

LiveKit supports a range of realtime robotics apps, including [teleoperation](https://docs.livekit.io/robotics/start/use-cases/teleoperation.md), [realtime observability](https://docs.livekit.io/robotics/start/use-cases/observability.md), [remote inference](https://docs.livekit.io/robotics/start/use-cases/remote-inference.md), and [voice interactions](https://docs.livekit.io/robotics/start/use-cases/voice.md).

## Supported platforms

LiveKit runs on a range of hardware platforms for robotics, from embedded Linux systems and Nvidia Jetson boards to low-cost [ESP32 microcontrollers](https://docs.livekit.io/frontends/build/hardware/esp32.md). It also integrates with common robotics frameworks like ROS and LeRobot through [LiveKit Portal](https://docs.livekit.io/robotics/integrations/portal.md).

### Hardware platforms

LiveKit SDKs run on the compute platforms most commonly used in robotics:

- **Embedded Linux systems**: Single-board computers and custom Linux hardware.
- **Nvidia Jetson**: GPU-accelerated modules with [hardware-accelerated video encoding](https://docs.livekit.io/robotics/media/video/encoders.md) for onboard inference and streaming.
- **ESP32 microcontrollers**: Low-cost, low-power devices for lightweight audio and data streaming.

### Robotics frameworks

Connect an existing robotics stack to the cloud with LiveKit Portal:

- **ROS**: Bridge a ROS graph to stream telemetry, run diagnostics, and control robots remotely. See [LiveKit Portal for ROS](https://docs.livekit.io/robotics/integrations/ros-portal.md).
- **LeRobot**: Run end-to-end policies in the cloud on realtime streams from the robot. See [LiveKit Portal](https://docs.livekit.io/robotics/integrations/portal.md).

## In this section

Learn how to build realtime robotics apps with LiveKit.

- **[Realtime media & data](https://docs.livekit.io/robotics/media/video.md)**: Publish video from cameras and data from sensors with hardware-accelerated encoding.

- **[Teleoperation](https://docs.livekit.io/robotics/teleop.md)**: Stream cameras to operators and send control data to machines in realtime.

- **[Integrations](https://docs.livekit.io/robotics/integrations.md)**: Connect LiveKit to ROS and other robotics tooling with the LiveKit Portal for ROS.

## Next steps

Explore runnable examples and starter apps for common robotics patterns:

- **[Examples & starter apps](https://docs.livekit.io/reference/recipes.md?tag=robotics)**: Runnable examples and starter apps for teleoperation, remote inference, and more.

---

#### Use cases

---

## Robotics use cases

## Overview

LiveKit supports a range of realtime robotics apps, from teleoperating machines to monitoring fleets and running control policies in the cloud. Each use case builds on the same foundation: low-latency streaming of video, audio, and data between robots and the cloud.

These capabilities can be combined in a single app. For example, an app can teleoperate a robot, stream its cameras to a monitoring dashboard, and accept voice commands at the same time.

## Use cases

Each use case pairs LiveKit's realtime transport with a different part of your robotics stack:

| Use case | Description | Common scenarios |
| --- | --- | --- |
| [Teleoperation](https://docs.livekit.io/robotics/start/use-cases/teleoperation.md) | Stream video and control commands between robots and operators with ultra-low latency. | Driving a rover, piloting a drone, or supervising a robot in the field. |
| [Observability](https://docs.livekit.io/robotics/start/use-cases/observability.md) | Monitor cameras and telemetry from robots in the field in realtime. | Fleet dashboards, anomaly detection, and incident review. |
| [Remote inference](https://docs.livekit.io/robotics/start/use-cases/remote-inference.md) | Control your robot with models running in the cloud. | Running end-to-end policies too large to run onboard. |
| [Voice interactions](https://docs.livekit.io/robotics/start/use-cases/voice.md) | Add natural voice control to a robot with the LiveKit Agents framework. | Spoken commands, status readouts, and conversational control. |
