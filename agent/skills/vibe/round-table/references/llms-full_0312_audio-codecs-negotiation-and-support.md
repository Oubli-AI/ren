
## Audio codecs negotiation and support

## Overview

An audio codec defines how voice audio is compressed, encoded, transmitted, and decoded during a call. In SIP calls, codecs determine the audio quality, bandwidth usage, and compatibility between endpoints.

Different codecs trade off quality, latency, and network efficiency. For example, uncompressed, or lightly compressed codecs offer higher quality but use more bandwidth, while highly compressed codecs conserve bandwidth at the cost of audio fidelity.

Choosing the right codec matters because both sides must support the same codec to exchange audio. If both sides can't negotiate a common codec, the call might connect, but audio exchange fails between endpoints or requires an external service to transcode the audio.

## SDP offer and answer

As part of the [SIP handshake](https://docs.livekit.io/reference/telephony/sip-handshake.md), codecs are negotiated by exchanging Session Description Protocol (SDP) messages. [SDP](https://en.wikipedia.org/wiki/Session_Description_Protocol) is a text-based format used to describe media capabilities including codecs, ports, and other associated properties, to negotiate communication between endpoints.

### SDP offer

The SDP offer lists all audio codecs the caller supports, in order of preference. The **caller** frequently includes an SDP offer in the initial `INVITE`. This message lets the callee know the codecs the caller supports and allows the callee to select the best codec to use for the call.

> ℹ️ **Offer types**
> 
> There are multiple types of SDP offers, including early offer, [delayed offer](#delayed-offers), re-INVITE, UPDATE, and more. The steps outlined in this guide are for an early offer where the SDP offer is sent in the initial `INVITE`. For inbound calls, LiveKit also supports delayed offers, where the initial `INVITE` carries no SDP. This capability is available on request.

#### SDP offer example

The following example is a simplified SDP offer in an `INVITE`:

```text
m=audio 49170 RTP/AVP 0 8 96
a=rtpmap:0 PCMU/8000
a=rtpmap:8 PCMA/8000
a=rtpmap:96 opus/48000/2

```

What it means:

- The caller is offering **PCMU (G.711 µ-law)**, **PCMA (G.711 A-law)**, and **Opus**.
- The order indicates preference.

### SDP answer

The callee selects one or more codecs from the offer list, in order of preference, and returns an _SDP answer_ in the `200 OK` response. This message lets the caller know the codec the callee selected and allows the caller to confirm the codec selection.

The following is an example SDP answer in a `200 OK` response:

```text
m=audio 53000 RTP/AVP 0 8
a=rtpmap:0 PCMU/8000
a=rtpmap:8 PCMA/8000

```

What it means:

- The callee chose **PCMU/8000** as the codec.
- Both sides now send and receive audio using the **PCMU/8000** codec.

### When does media start?

Codec negotiation completes when the caller sends an `ACK` for the `200 OK`. RTP audio typically starts flowing immediately after the `ACK` is received. For handshake details, see [Caller acknowledges the final response](https://docs.livekit.io/reference/telephony/sip-handshake.md#step-4-caller-acknowledges-the-final-response).

> ℹ️ **Early media**
> 
> If early media is established, RTP audio starts flowing immediately after the `183 Session Progress` response is received. To learn more, see [Alerting / early media](https://docs.livekit.io/reference/telephony/sip-handshake.md#step-2-2-alerting-early-media) in the SIP handshake topic.

### Delayed offers

In a delayed offer, sometimes called a late offer, the caller sends an `INVITE` with no SDP body. This inverts the roles described in the previous sections. LiveKit generates the SDP offer and sends it in the `200 OK` response, and the caller returns the SDP answer in the `ACK` request.

LiveKit supports delayed offers on inbound calls only. Outbound calls placed by LiveKit always include an early offer in the initial `INVITE`.

> ℹ️ **Delayed offers are available on request**
> 
> [Contact LiveKit support](https://cloud.livekit.io) to enable delayed offers for your project. Until then, LiveKit responds to an inbound `INVITE` that carries no SDP offer with a `400 Bad Request`.

## Supported audio codecs

LiveKit supports the audio codecs in the following sections.

### PCMU (G.711 µ-law)

A lightly compressed, narrowband codec operating at 8 kHz. It offers high compatibility and low latency but uses more bandwidth (~64 kbps plus overhead). PCMU is widely used in North America and is a baseline codec for PSTN interoperability.

### PCMA (G.711 A-law)

Similar to PCMU in quality, frequency, and bandwidth, but uses A-law companding.

### G.722

A wideband codec that operates at 16 kHz, providing higher audio quality ([HD voice](https://docs.livekit.io/telephony/features/hd-voice.md)) while using a similar bitrate to G.711.

## Configuring codecs

By default, LiveKit SIP offers a fixed set of codecs in the SDP it sends. You can customize this set per call to enable additional codecs or restrict the call to a specific list. Codecs are configured through the `media` field ([SIPMediaConfig](https://docs.livekit.io/reference/telephony/sip-api.md#sipmediaconfig)) on inbound trunks, outbound trunks, dispatch rules, and `CreateSIPParticipant` requests.

### Default codecs

LiveKit SIP enables a set of SIP codecs by default. These are distinct from the codecs used inside a LiveKit room. The default SIP codecs are `PCMU`, `PCMA`, and `G722`.

LiveKit ranks the default codecs in the order `G722`, `PCMU`, `PCMA`. When LiveKit sends an SDP offer, it lists the codecs in this order. When LiveKit answers an SDP offer, it selects the highest-ranked codec that the offer includes, regardless of the order in the offer. As a result, LiveKit prefers G.722 ([HD voice](https://docs.livekit.io/telephony/features/hd-voice.md)) whenever the other endpoint supports it.

### Restrict to specific codecs

The `codecs` list only _adds_ codecs on top of the defaults, so there's no direct way to remove a default codec. To send only a specific set of codecs, set `only_listed_codecs` to `true`. When set, LiveKit SIP clears the default codecs for the call and uses only the codecs in the `codecs` list.

You have two options depending on your transport and requirements:

- **Add codecs to defaults** (TCP/TLS only): Leave `only_listed_codecs` unset and add extra codecs to the `codecs` list. Use this on TCP/TLS connections, which provide reliable delivery and automatically handle data segmentation.
- **Use only specific codecs** (UDP, or when avoiding defaults): Set `only_listed_codecs` to `true` and specify the complete codec list in `codecs`. The call uses only those codecs. Use this to control packet size when the call uses UDP transport or when you need to exclude a default codec that a peer doesn't support.

The following example sends only PCMU:

```json
{
  "media": {
    "only_listed_codecs": true,
    "codecs": [{ "name": "PCMU" }]
  }
}

```

### Codec sample rate

Each [SIPCodec](https://docs.livekit.io/reference/telephony/sip-api.md#sipcodec) entry also accepts a `rate` parameter that sets the sample rate. Each currently supported codec uses a single sample rate, so if `rate` is omitted, the default rate for the codec is used.

For reference, the supported codecs and their sample rates are as follows:

| Codec | Sample rate (Hz) |
| --- | --- |
| `PCMU` | 8000 |
| `PCMA` | 8000 |
| `G722` | 8000 (transmits 16 kHz audio; the 8000 value is a known quirk of the SDP specification) |

## Additional resources

The following resources provide additional details about the topics covered in this guide.

- **[SIP handshake](https://docs.livekit.io/reference/telephony/sip-handshake.md)**: Detailed steps in the SIP handshake process.

- **[SIP primer](https://docs.livekit.io/reference/telephony/sip-primer.md)**: Learn how SIP integrates with LiveKit to enable seamless call routing between telephony systems and LiveKit rooms.
