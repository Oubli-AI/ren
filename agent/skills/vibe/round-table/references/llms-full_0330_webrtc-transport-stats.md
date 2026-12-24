
## WebRTC transport stats

## Overview

Access statistics from the underlying WebRTC transport to observe connection health and understand performance issues. Read statistics at the room level for an overall view of the connection, or per media track to inspect a single stream.

### Room level statistics

Call the room's stats method to read transport statistics for the whole connection:

**Rust**:

```rust
let stats = room.get_stats().await?;

```

---

**Python**:

```python
stats = await room.get_rtc_stats()

```

---

**C++**:

```cpp
auto stats = room.getStats().get();

```

---

**JavaScript**:

Room level stats aren't currently supported for JavaScript, access per-track stats instead.

### Per media track statistics

Call a track's stats method to read statistics for a single published or subscribed stream:

**Rust**:

```rust
let stats = track.get_stats().await?;

```

---

**Python**:

```python
stats = await track.get_stats()

```

---

**C++**:

```cpp
auto stats = track->getStats().get();

```

---

**JavaScript**:

```typescript
const report = await track.getRTCStatsReport();

```

## Examples

The following examples read stats from a subscribed video track to monitor common performance signals.

### Log packet loss

Log inbound RTP packet loss for a subscribed video track:

**Rust**:

```rust
let stats = track.get_stats().await?;
for stat in &stats {
    let RtcStats::InboundRtp(inbound) = stat else { continue };
    println!("Packets lost: {}", inbound.received.packets_lost);
}

```

---

**Python**:

```python
stats = await track.get_stats()
for stat in stats:
    if stat.WhichOneof("stats") != "inbound_rtp":
        continue
    print("Packets lost: ", stat.inbound_rtp.received.packets_lost)

```

---

**C++**:

```cpp
std::vector<RtcStats> stats = track->getStats().get();
for (const RtcStats& stat : stats) {
  const auto* inbound = std::get_if<RtcInboundRtpStats>(&stat.stats);
  if (!inbound) continue;
  std::cout << "Packets lost: " << inbound->received.packets_lost << "\n";
}

```

---

**JavaScript**:

```typescript
const stats = await track.getReceiverStats();
console.log('Packets lost: ', stats?.packetsLost);

```

The count includes all packets lost since the subscription started. To measure one interval, compare two readings. If the count increases, the network drops data between the server and this subscriber.

### Measure buffering delay

Measure the average time each video frame waits in the receive buffer before display. This is the delay that [playout delay hints](https://docs.livekit.io/robotics/media/performance/low-latency/playout-delay.md) and [zero jitter buffer mode](https://docs.livekit.io/robotics/media/performance/low-latency/zero-jitter.md) control, so use it to verify your settings take effect:

**Rust**:

```rust
let stats = track.get_stats().await?;
for stat in &stats {
    let RtcStats::InboundRtp(inbound) = stat else { continue };
    if inbound.inbound.jitter_buffer_emitted_count == 0 { continue };

    let avg_delay_ms = 1000.0 * inbound.inbound.jitter_buffer_delay
        / inbound.inbound.jitter_buffer_emitted_count as f64;
    println!("Average buffering delay: {avg_delay_ms:.1} ms");
}

```

---

**Python**:

```python
stats = await track.get_stats()
for stat in stats:
    if stat.WhichOneof("stats") != "inbound_rtp":
        continue
    inbound = stat.inbound_rtp.inbound
    if inbound.jitter_buffer_emitted_count == 0:
        continue

    avg_delay_ms = 1000 * inbound.jitter_buffer_delay / inbound.jitter_buffer_emitted_count
    print(f"Average buffering delay: {avg_delay_ms:.1f} ms")

```

---

**C++**:

```cpp
std::vector<RtcStats> stats = track->getStats().get();
for (const RtcStats& stat : stats) {
  const auto* inbound = std::get_if<RtcInboundRtpStats>(&stat.stats);
  if (!inbound || inbound->inbound.jitter_buffer_emitted_count == 0) continue;

  double avg_delay_ms = 1000.0 * inbound->inbound.jitter_buffer_delay /
                        inbound->inbound.jitter_buffer_emitted_count;
  std::cout << "Average buffering delay: " << avg_delay_ms << " ms\n";
}

```

---

**JavaScript**:

```typescript
const report = await track.getRTCStatsReport();
report?.forEach((stat) => {
  if (stat.type !== 'inbound-rtp' || !stat.jitterBufferEmittedCount) {
    return;
  }
  const avgDelayMs = (1000 * stat.jitterBufferDelay) / stat.jitterBufferEmittedCount;
  console.log(`Average buffering delay: ${avgDelayMs.toFixed(1)} ms`);
});

```

The delay counter is the total time all frames spent in the buffer, in seconds. Divide it by the emitted frame count to get the average delay per frame since the subscription started. On a good network, expect a value near your minimum playout delay. Both values are cumulative. To measure one interval, subtract the previous reading from each counter before you divide.

### Log video freezes

Log how often video rendering stalls. A freeze is a gap in rendering long enough for a viewer to notice, so this stat measures the smoothness cost of a low playout delay:

**Rust**:

```rust
let stats = track.get_stats().await?;
for stat in &stats {
    let RtcStats::InboundRtp(inbound) = stat else { continue };
    println!(
        "Freezes: {} ({:.1} s total)",
        inbound.inbound.freeze_count,
        inbound.inbound.total_freeze_duration,
    );
}

```

---

**Python**:

```python
stats = await track.get_stats()
for stat in stats:
    if stat.WhichOneof("stats") != "inbound_rtp":
        continue
    inbound = stat.inbound_rtp.inbound
    print(f"Freezes: {inbound.freeze_count} ({inbound.total_freeze_duration:.1f} s total)")

```

---

**C++**:

```cpp
std::vector<RtcStats> stats = track->getStats().get();
for (const RtcStats& stat : stats) {
  const auto* inbound = std::get_if<RtcInboundRtpStats>(&stat.stats);
  if (!inbound) continue;
  std::cout << "Freezes: " << inbound->inbound.freeze_count << " ("
            << inbound->inbound.total_freeze_duration << " s total)\n";
}

```

---

**JavaScript**:

```typescript
const report = await track.getRTCStatsReport();
report?.forEach((stat) => {
  if (stat.type !== 'inbound-rtp') {
    return;
  }
  console.log(`Freezes: ${stat.freezeCount} (${stat.totalFreezesDuration} s total)`);
});

```

Both values are cumulative since the subscription started. In a low-latency room, a rising freeze count usually means the network needs more buffer than your maximum playout delay allows. If freezes are frequent, consider increasing the maximum playout delay to favor smoother playback over lower latency.

## Available stats

The previous examples demonstrate a small subset of the available stats. For a full list, see the [W3C WebRTC statistics specification](https://www.w3.org/TR/webrtc-stats/), documented on [MDN](https://developer.mozilla.org/en-US/docs/Web/API/RTCStatsReport). Not all stats are available in all SDKs, and field names follow the conventions of each language: `jitterBufferDelay` in JavaScript is `jitter_buffer_delay` in the native SDKs.

---

### Teleoperation

---

## Build a teleoperation app

## Overview

Teleoperation lets an operator see and control a robot from another location. Use [LiveKit server and client SDKs](https://docs.livekit.io/reference.md) to build low-latency teleoperation apps using [video tracks](https://docs.livekit.io/robotics/media/video.md) and [data tracks](https://docs.livekit.io/robotics/media/data/data-tracks.md).

A typical teleoperation app built with LiveKit has two [participants](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md):

- **Robot**: Captures video from its cameras, publishes video, receives commands, and applies them to the local control system.
- **Operator**: Renders the robot's video, reads input from a gamepad or control interface, and publishes commands.

```mermaid
graph LR
robot["Robot"]
livekit[LiveKit Server]
operator["Operator"]

robot -.Video .-> livekit
livekit -.Controls.-> robot

livekit -.Video .-> operator
operator -.Controls.-> livekit
```

LiveKit transports video and data between the participants. Your app remains responsible for camera capture, the command format, actuator integration, and [safety behavior](https://docs.livekit.io/robotics/teleop/robot.md#apply-commands-safely).

## Build your teleoperation app

The following guides walk you through building example teleoperation apps for robot and operator participants with LiveKit.

- **[Build the operator participant](https://docs.livekit.io/robotics/teleop/operator.md)**: Define a control schema, render the robot's tracks, capture operator input, and publish commands.

- **[Build the robot participant](https://docs.livekit.io/robotics/teleop/robot.md)**: Publish camera and sensor tracks, receive control data, and connect LiveKit to the local control system.

## Next steps

Use the end-to-end teleoperation demos to explore the complete media and control path. For smaller, reusable components, see the [C++ example collection](https://github.com/livekit-examples/cpp-example-collection) for native apps.

- **[Rover teleop](https://github.com/livekit-examples/rover-teleop)**: Run an end-to-end Raspberry Pi rover with a published camera feed and a Flutter gamepad controller.

- **[Pan-tilt teleop](https://github.com/livekit-examples/teleop)**: Drive a camera-equipped pan-tilt rover from a browser. The robot publishes video and state to a LiveKit room, and a single operator acquires control with RPC.

- **[C++ video example](https://github.com/livekit-examples/cpp-example-collection/tree/main/simple_room)**: See how a native app captures, publishes, subscribes to, and renders video tracks.

- **[C++ data track example](https://github.com/livekit-examples/cpp-example-collection/tree/main/ping_pong)**: See two native participants publish and subscribe to named data tracks.
