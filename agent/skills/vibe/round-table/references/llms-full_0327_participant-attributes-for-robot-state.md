
## Participant attributes for robot state

## Overview

Participant attributes are key-value state attached to a participant and synchronized to everyone in the room. A participant sets its own attributes, LiveKit propagates each change to the other participants, and late joiners receive the current state when they connect. Other participants read the values directly or react to a room event when they change.

Delivery is reliable, so every participant converges on the same state. Keys and values are strings. You can set them in the participant's token and update them at runtime within the [participant attribute size limits](https://docs.livekit.io/transport/data/state/participant-attributes.md#size-limits). Update attributes no more than once every few seconds.

Use participant attributes for participant roles, coarse robot state such as idle, navigating, or charging, and permissions. For continuous, high-frequency data, use [data tracks](https://docs.livekit.io/robotics/media/data/data-tracks.md). For request-response interactions, use [remote procedure calls](https://docs.livekit.io/robotics/media/data/rpc.md).

## Examples

The following examples show two common uses of participant attributes in a teleoperation app: publishing the robot's coarse state to the room, and gating which participants can take control.

### Robot state

A teleoperation frontend needs the robot's high-level state (for example, idle, navigating, charging) to reflect it in the UI for operators and viewers.

The robot participant can update a custom `operation_state` attribute to reflect its current state:

**Rust**:

```rust
// Updating attribute when state changes.
let mut new_attributes = room
    .local_participant()
    .attributes();
new_attributes.insert("operation_state".into(), "charging".into());

room.local_participant()
    .set_attributes(new_attributes)
    .await?;

```

---

**Python**:

```python
# Updating attribute when state changes.
new_attributes = dict(room.local_participant.attributes)
new_attributes["operation_state"] = "charging"

await room.local_participant.set_attributes(new_attributes)

```

---

**C++**:

```cpp
// Updating attribute when state changes.
if (auto lp = room->localParticipant().lock()) {
  lp->setAttributes({{"operation_state", "charging"}});
} else {
  std::cerr << "Failed to get local participant\n";
  return;
}

```

---

**JavaScript**:

```typescript
// Updating attribute when state changes.
await room.localParticipant.setAttributes({
  ...room.localParticipant.attributes,
  operation_state: 'charging',
});

```

---

**Node.js**:

```typescript
// Updating attribute when state changes.
await room.localParticipant?.setAttributes({
  ...room.localParticipant?.attributes,
  operation_state: 'charging',
});

```

> ❗ **Permission to update own metadata**
> 
> The robot participant must have the `canUpdateOwnMetadata` permission in its access token or else the call to update its attributes fails. To learn more about token generation and available fields, see [access tokens & grants](https://docs.livekit.io/frontends/reference/tokens-grants.md).

From the frontend, access the attribute on the remote participant object for the robot:

**Rust**:

```rust
let robot_identity = ParticipantIdentity("robot-1".to_string());

let robot = room
    .remote_participants()
    .get(&robot_identity)
    .context("Robot has not joined the room")?;

let attributes = robot.attributes();
let state = attributes
    .get("operation_state")
    .context("Robot has not published its state")?;

println!("Initial robot state: {state}");

```

---

**Python**:

```python
robot = room.remote_participants.get("robot-1")
if robot is None:
    raise RuntimeError("Robot has not joined the room")

state = robot.attributes.get("operation_state")
if state is None:
    raise RuntimeError("Robot has not published its state")

print(f"Initial robot state: {state}")

```

---

**C++**:

```cpp
auto robot = room->remoteParticipant("robot-1").lock();
if (!robot) {
  std::cerr << "Robot has not joined the room\n";
  return;
}

const auto& attributes = robot->attributes();
auto state = attributes.find("operation_state");
if (state == attributes.end()) {
  std::cerr << "Robot has not published its state\n";
  return;
}

std::cout << "Initial robot state: " << state->second << "\n";

```

---

**JavaScript**:

```typescript
const robot = room.remoteParticipants.get('robot-1');
if (!robot) {
  throw new Error('Robot has not joined the room');
}

const state = robot.attributes['operation_state'];
if (!state) {
  throw new Error('Robot has not published its state');
}

console.log(`Initial robot state: ${state}`);

```

---

**Node.js**:

```typescript
const robot = room.remoteParticipants.get('robot-1');
if (!robot) {
  throw new Error('Robot has not joined the room');
}

const state = robot.attributes['operation_state'];
if (!state) {
  throw new Error('Robot has not published its state');
}

console.log(`Initial robot state: ${state}`);

```

Detect subsequent changes via the participant attributes changed room event:

**Rust**:

```rust
let robot_identity = ParticipantIdentity("robot-1".to_string());

while let Some(event) = room_events.recv().await {
    let RoomEvent::ParticipantAttributesChanged {
        participant,
        changed_attributes,
    } = event else { continue };

    if let Participant::Remote(participant) = participant
        && participant.identity() == robot_identity
        && let Some(state) = changed_attributes.get("operation_state")
    {
        println!("Robot state changed to {state}");
    }
}

```

---

**Python**:

```python
@room.on("participant_attributes_changed")
def on_attributes_changed(
    changed_attributes: dict[str, str],
    participant: rtc.Participant,
):
    if participant.identity != "robot-1":
        return
    state = changed_attributes.get("operation_state")
    if state is not None:
        print(f"Robot state changed to {state}")

```

---

**C++**:

```cpp
class MyRoomDelegate : public livekit::RoomDelegate {
  void onParticipantAttributesChanged(
      livekit::Room&,
      const livekit::ParticipantAttributesChangedEvent& event) override {
    if (!event.participant || event.participant->identity() != "robot-1") {
      return;
    }
    for (const auto& entry : event.changed_attributes) {
      if (entry.key == "operation_state") {
        std::cout << "Robot state changed to " << entry.value << "\n";
      }
    }
  }
};

// The delegate must remain valid for the lifetime of the room.
MyRoomDelegate delegate;
room->setDelegate(&delegate);

```

---

**JavaScript**:

```typescript
room.on(
  RoomEvent.ParticipantAttributesChanged,
  (changed: Record<string, string>, participant: Participant) => {
    if (participant.identity !== 'robot-1') {
      return;
    }
    const state = changed['operation_state'];
    if (state) {
      console.log(`Robot state changed to ${state}`);
    }
  }
);

```

---

**Node.js**:

```typescript
room.on(
  RoomEvent.ParticipantAttributesChanged,
  (changed: Record<string, string>, participant: Participant) => {
    if (participant.identity !== 'robot-1') {
      return;
    }
    const state = changed['operation_state'];
    if (state) {
      console.log(`Robot state changed to ${state}`);
    }
  }
);

```

### Teleop permission

In a teleoperation app, you might want some participants to join as viewers that can see robot status and video streams, but can't take control.

Generate the participant's token with a custom `can_teleop` attribute indicating whether that participant is allowed to teleoperate the robot:

```json
{
  "exp": 1621657263,
  "iss": "APIMmxiL8rquKztZEoZJV9Fb",
  "sub": "someviewer@example.com",
  "nbf": 1619065263,
  "video": {
    "room": "robot-1",
    "roomJoin": true
  },
  "attributes": {
    "can_teleop": "false"
  }
}

```

Since your backend is responsible for [token generation](https://docs.livekit.io/frontends/reference/tokens-grants.md), your own authentication mechanism can set this flag based on the user's identity and role.

> 🔥 **Use proper grants**
> 
> When using participant attributes to define permissions, the participant must not have `canUpdateOwnMetadata` or `roomAdmin` in its video grant otherwise it could update its own attributes to claim arbitrary permissions.

The robot participant can decide whether or not to allow a particular participant to acquire control based on the value of the `can_teleop` attribute when they request to do so (for example, via an [RPC](https://docs.livekit.io/robotics/media/data/rpc.md) call to the robot):

**Rust**:

```rust
fn is_teleop_allowed(participant: &RemoteParticipant) -> Result<bool> {
    let attributes = participant.attributes();
    let can_teleop = attributes.get("can_teleop")
        .context("Missing permission attribute")?;

    match can_teleop.as_str() {
        "true" => Ok(true),
        "false" => Ok(false),
        other => Err(anyhow!("Unsupported attribute value '{other}'")),
    }
}

```

---

**Python**:

```python
def is_teleop_allowed(participant: rtc.RemoteParticipant) -> bool:
    can_teleop = participant.attributes.get("can_teleop")

    if can_teleop is None:
        raise RuntimeError("Missing permission attribute")
    if can_teleop == "true":
        return True
    if can_teleop == "false":
        return False
    raise RuntimeError(
        f"Unsupported attribute value '{can_teleop}'"
    )

```

---

**C++**:

```cpp
bool isTeleopAllowed(const livekit::RemoteParticipant& participant) {
  const auto& attributes = participant.attributes();
  auto can_teleop = attributes.find("can_teleop");

  if (can_teleop == attributes.end()) {
    throw std::runtime_error("Missing permission attribute");
  }
  if (can_teleop->second == "true") {
    return true;
  }
  if (can_teleop->second == "false") {
    return false;
  }
  throw std::runtime_error(
      "Unsupported attribute value '" + can_teleop->second + "'");
}

```

---

**JavaScript**:

```typescript
function isTeleopAllowed(participant: RemoteParticipant): boolean {
  const canTeleop = participant.attributes['can_teleop'];

  switch (canTeleop) {
    case 'true':
      return true;
    case 'false':
      return false;
    case undefined:
      throw new Error('Missing permission attribute');
    default:
      throw new Error(
        `Unsupported attribute value '${canTeleop}'`
      );
  }
}

```

---

**Node.js**:

```typescript
function isTeleopAllowed(participant: RemoteParticipant): boolean {
  const canTeleop = participant.attributes['can_teleop'];

  switch (canTeleop) {
    case 'true':
      return true;
    case 'false':
      return false;
    case undefined:
      throw new Error('Missing permission attribute');
    default:
      throw new Error(
        `Unsupported attribute value '${canTeleop}'`
      );
  }
}

```

## Additional resources

- **[State synchronization](https://docs.livekit.io/transport/data/state.md)**: Full state synchronization API, other state synchronization options, and examples.

---

#### Performance

---

## Latency and performance for robotics

## Overview

LiveKit is optimized for the lowest possible latency, which is critical for robotics apps like teleoperation. Tune latency with low latency mode, and read transport stats to monitor connection health and verify your settings.

- **[Low latency](https://docs.livekit.io/robotics/media/performance/low-latency.md)**: Reduce latency with playout delay hints and zero jitter buffer mode.

- **[Transport stats](https://docs.livekit.io/robotics/media/performance/stats.md)**: Read WebRTC transport stats to monitor connection health and diagnose performance issues.

---

##### Low latency

---

## Low-latency video and data

## Overview

Every subscriber buffers incoming video in a jitter buffer before playing it. The buffer absorbs network jitter and packet loss to keep playback smooth, but adds latency because each frame is held briefly before it's shown. For most media, this trade-off is worthwhile. For teleoperation and remote inference, it often isn't: an operator needs to see what the robot sees now, and a model needs to run inference on current frames.

LiveKit provides two ways to reduce video buffering:

- **Playout delay hints** set the minimum and maximum playout delay, in milliseconds, for every subscriber in a room. Use them to reduce latency while retaining some buffering for smoother playback. They are supported through the server SDKs and the LiveKit CLI.
- **Zero jitter buffer mode** disables the subscriber's jitter buffer entirely on the client, providing the lowest possible latency. Frames are shown as soon as they decode, at the cost of less smooth playback on poor networks. Enable it globally in a supported client SDK.

Both approaches apply to video only; audio buffering is unaffected. See the following guides for details on how each works and how to configure it.

- **[Playout delay hints](https://docs.livekit.io/robotics/media/performance/low-latency/playout-delay.md)**: Set a room-level hint for how long subscribers buffer media before playback.

- **[Zero jitter buffer mode](https://docs.livekit.io/robotics/media/performance/low-latency/zero-jitter.md)**: Disable the subscriber jitter buffer to minimize playback latency.
