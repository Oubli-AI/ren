
## LiveKit Portal concepts

## Overview

LiveKit Portal is a toolkit for building robotics apps that run in LiveKit rooms. It provides classes and APIs for building robots and operators, along with tools for managing rooms and the data exchanged between them. The control loop builds on the following concepts:

1. Robots, operators, and observers have distinct roles.
2. Camera frames and robot state are synchronized into observations.
3. Participants share the robot's clock.
4. One operator controls the robot at a time.

## Roles

LiveKit Portal defines the following roles, selected by the class you construct:

| Class | Publishes | Subscribes to |
| --- | --- | --- |
| `Robot` | Video frames, state, [keypoints](https://docs.livekit.io/robotics/integrations/portal/recording.md#keypoints) | Actions |
| `Operator` | Actions, keypoints | Video frames and state, synchronized into observations |
| `Observer` | Keypoints | Video frames, state, and actions, unsynchronized by default |

Each session contains one robot and can include multiple operators and observers. A human teleoperator and an inference policy participate as operators, while a recorder or a supervisory controller participates as an observer in the same LiveKit room. An observer can transfer control but can't send actions.

## The observation model

Most robotics apps process a single observation for each control step: camera frames and robot state captured at the same point in time.

Video and state are transported independently and typically arrive with different latencies. Video passes through encoding, transport, and decoding, while state travels over a data channel. As a result, the two streams arrive out of sync even when they were captured simultaneously.

LiveKit Portal synchronizes these streams using timestamps attached by the sender. On the operator, frames and state with matching timestamps are combined into a single observation:

```python
Observation(
    frames={"cam1": VideoFrameData, "wrist": VideoFrameData},
    state={"j1": 0.1, "j2": -0.3, "gripper": True},
    timestamp_us=1717171717000000,
)

```

An observation is delivered only after every declared camera has produced a matching frame. State that cannot be matched is reported through `on_drop`.

The `obs.state` dictionary contains native Python values based on the declared schema. For example, `BOOL` fields become `bool`, and integer fields become `int`. The `obs.raw_state` dictionary exposes the same values as floating-point numbers for apps that write directly into NumPy arrays.

Each `VideoFrameData` has the following attributes:

- `data`: The packed RGB24 image bytes.
- `width` and `height`: The frame dimensions in pixels.
- `timestamp_us`: The sender's capture timestamp.
- `source`: A `FrameSource` that indicates whether the frame is live, a reused earlier frame, or a placeholder.

Convert the frame with the provided helper:

```python
from livekit.portal import frame_bytes_to_numpy_rgb

rgb = frame_bytes_to_numpy_rgb(bytes(frame.data), frame.width, frame.height)
# rgb is uint8, shape (H, W, 3), RGB order.

```

> ℹ️ **Copy before mutating frame bytes**
> 
> The helper returns a zero-copy view over the frame bytes. Call `.copy()` before modifying the array.

### How matching works

For a state with timestamp `S`, a frame with timestamp `F` is considered a candidate when `|S - F|` falls within the synchronization window. Portal selects the closest matching frame from each camera, then takes one of the following actions:

- **Match**: Every camera has a matching frame, so an observation is delivered.
- **Wait**: One or more cameras don't yet have a matching frame, but future frames could still satisfy the window. It continues buffering the state.
- **Drop**: At least one camera has advanced beyond the synchronization window, making a match impossible. It discards the state and invokes `on_drop`.

The synchronization window is determined by the `fps` and `tolerance` settings and defaults to 50 ms. See [Tuning](https://github.com/livekit/portal/blob/main/docs/06-tuning.md) for configuration guidance and [Synchronization](https://github.com/livekit/portal/blob/main/docs/reference/synchronization.md) for the complete matching algorithm.

### Handling drops

The `on_drop` callback receives a list of state dictionaries. Each dictionary has the same structure as `obs.state` but does not include a timestamp.

```python
def on_drop(dropped):
    # dropped is List[Dict[str, bool | int | float]]
    print(f"lost {len(dropped)} states")

op.on_drop(on_drop)

```

A small number of dropped states during startup is expected while video streams begin producing frames. If drops continue during normal operation, increase the synchronization window or investigate delayed camera streams.

### Turn off matching

Only a participant that consumes matched observations live, typically a policy, needs synchronization. A teleoperator acts on the newest frame, and a recorder stores raw streams and aligns them later. Turn it off on those participants:

```python
cfg.set_observation_sync(False)   # default: True for operators, False for observers

```

With synchronization off, the sync buffer never runs: `on_observation` and `get_observation` raise `PortalError.ObservationSyncDisabled`, and `on_drop` never fires. Use `on_state` and `on_video_frame` instead. Observation sync is a local preference, so participants with and without it can share a room.

## Shared robot time

Every participant synchronizes to the robot's clock in the background. Call `now_us()` to read the current time on the robot's clock. It's also the default timestamp for every state, frame, action, and keypoint you send, so data from different machines lands on one timeline.

```python
portal.now_us()                      # current time on the robot's clock
portal.on_time_synced(lambda: ...)   # fires on the first sync, and after each resync

m = portal.metrics().time_sync
m.synced, m.offset_us, m.uncertainty_us

```

By default, `connect()` on operators and observers returns only after the first sync. Without a robot in the room, it raises `PortalError.TimeSyncTimeout` after 10 seconds. After the first sync, `now_us()` never goes backwards.

Labs whose hosts are already synchronized with Precision Time Protocol (PTP) or GPS-disciplined clocks can use the system clock instead with `cfg.set_time_sync_source(TimeSyncSource.SYSTEM)`. In `SYSTEM` mode, `connect()` returns without waiting for a robot, and `on_time_synced` never fires. Portal still measures the offset to the robot's clock but doesn't apply it, and reports it as `metrics().time_sync.measured_offset_us`. While PTP keeps the hosts in step, this value stays near zero. A large or growing value means PTP has drifted.

## Set the active operator

The robot accepts actions from only one operator at a time. The **active operator** is a piece of robot state that identifies which operator can control the robot.

The following diagram shows how actions are delivered based on the active operator. In this example, `policy-v1` is the active operator.

```mermaid
flowchart TD
P["operator<br/><b>policy-v1</b>"]
H["operator<br/><b>human-id</b>"]

G{"gate:<br/>sender active?"}

P -- actions --> G
H -- actions --> G

G -- "yes" --> OK["on_action fires"]
G -- "no" --> DROP["dropped silently"]

OK --> M["motors"]

subgraph R["robot &nbsp; active_operator = policy-v1"]
G
OK
DROP
M
end

style DROP stroke-dasharray: 4 4
```

LiveKit Portal stores the active operator as an attribute on the robot's participant, and LiveKit mirrors it to every participant in the room. Any participant can read this value and any operator or observer can change it, but the robot's copy is the source of truth: it is what the control gate uses to decide whose actions to accept. Transferring control requires a single API call:

```python
# A human preempts the policy.
await human.set_active_operator(human.local_identity())

# ... teleoperate for a while ...

# Hand control back.
await human.set_active_operator("policy-v1")

```

Changing the active operator does not interrupt the action stream. The robot continues receiving actions without reconnecting or renegotiating the session.

### Behavior and state

Keep the following behaviors in mind:

- **The active operator is initially unset.** A newly connected robot drops all incoming actions until an operator claims control with `set_active_operator()`.
- **Inactive operators receive no indication that their actions were ignored.** A call to `send_action()` succeeds even when the robot drops the action because another operator has control. Use `active_operator()` to determine whether your actions are currently accepted.
- **The active operator persists across disconnects.** If the active operator disconnects, the robot continues to reference that identity. Reconnecting with the same identity resumes control. To transfer control elsewhere, another participant must call `set_active_operator()`.

For the complete control-plane API and callback reference, see the [LiveKit Portal API reference](https://docs.livekit.io/reference/robotics/portal-api.md#active-operator). For a human-in-the-loop walkthrough, see [Control handoffs](https://docs.livekit.io/robotics/integrations/portal/control-handoffs.md).

## Multi-operator patterns

Operators are ordinary room participants, so you can build the following patterns without additional APIs:

| Pattern | Participants | Mechanism |
| --- | --- | --- |
| **Single operator** | Robot and one operator | The operator claims control at startup. |
| **Human in the loop** | Robot, policy, and human | Either operator calls `set_active_operator()`. Executed actions remain continuous across the handoff. |
| **Data recording** | Robot, policy, human, and recorder | The recorder is an observer, which enables action subscription by default and records received actions from the active operator, labeled by `action.sender`. |
| **Shadow evaluation** | Robot, active policy, and candidate policy | The candidate streams actions that the gate drops. Both streams are recorded for offline comparison. |
| **Supervisor** | Robot, multiple operators, and a supervisor | The supervisor never claims control. It calls `set_active_operator()` only to route control between operators. |

Recorders, shadow policies, and monitoring interfaces can subscribe to other operators' actions. By default, an operator sends actions but doesn't receive them. Enable action subscription to receive actions from the active operator:

```python
cfg = OperatorConfig("session-1")
cfg.add_action_typed([("joint1", DType.F32)])   # required to deserialize actions
cfg.set_action_subscription("active")           # "none" | "active" | "all"

op = Operator(cfg)
op.on_action(lambda action: log.append(action))

```

With action subscription set to `"active"`, the operator applies the same control gate as the robot: `on_action` fires only for the active operator's actions. Set it to `"all"` to also receive the actions the gate dropped, tagged `action.active=False`. Observers subscribe to `"active"` by default. An operator also receives its own actions, because LiveKit does not deliver a publisher's own data packets back to it and Portal delivers them locally instead. Label recorded actions with `action.sender`, which is set when the action passes the gate, rather than with `active_operator()`, which can change between sending an action and receiving it.

Action subscription reflects the receiving participant's control gate. It doesn't confirm hardware execution. Publish measured robot state when you need to verify motion. To preserve and convert these streams, see [Recording and datasets](https://docs.livekit.io/robotics/integrations/portal/recording.md#convert).

## Putting it together

```mermaid
flowchart LR
subgraph Robot["Robot host"]
H[Hardware<br/>cameras + motors]
RP[Robot<br/>publish frames/state<br/>subscribe actions]
H --> RP
end

subgraph Cloud["LiveKit room"]
V[(Video tracks)]
S[(State stream)]
A[(Action stream)]
end

subgraph Operator["Operator host"]
OP[Operator<br/>subscribe + match<br/>publish actions]
M[Policy /<br/>teleop / recorder]
OP --> M
M --> OP
end

RP -- stamped frames --> V
RP -- stamped state --> S
A --> RP

V --> OP
S --> OP
OP -- actions --> A
```

The following sequence shows one control cycle from sensor capture through action execution:

```mermaid
sequenceDiagram
participant R as Robot
participant L as LiveKit room
participant O as Operator
participant M as Policy

loop every tick
R->>R: read hardware
R->>L: send_video_frame(cam1, frame) ts=T
R->>L: send_state(joints) ts=T
end

L-->>O: video frames (variable latency)
L-->>O: state packet

Note over O: match frames to state<br/>within the search window

O-->>M: on_observation({frames, state, ts})
M-->>O: action
O->>L: send_action(action)
L-->>R: on_action(action) if sender is active
R->>R: drive the motors
```

## Commands and responses

Observations and actions flow continuously while an operator controls the robot. Some operations, such as homing or calibration, happen only when requested and need a response. Use a remote procedure call (RPC) for these commands.

The robot registers a handler, and the operator calls it by name. For example, the `home` handler from the [quickstart](https://docs.livekit.io/robotics/integrations/portal/quickstart.md) returns a confirmation string:

```python
# On the robot: register the command.
robot.register_rpc_method("home", lambda data: "homed")

# On the operator: send the request and wait for the response.
reply = await op.perform_rpc("home")
print(reply)  # homed

```

This example only returns a message. It doesn't move hardware. In your app, the handler performs the requested operation and returns its result. A robot, operator, or observer can register and call RPC methods.

Custom RPC commands don't automatically use the active-operator gate. If a command should only be available to the operator in control, check the caller's identity in the handler. For payloads, routing, and error handling, see the [RPC reference](https://docs.livekit.io/reference/robotics/portal-api.md#rpc).

## Schema and data validation

Participants must agree on camera names and the names, order, and data types of state and action fields. This shared schema lets each participant interpret the data it receives. For mismatch handling and type conversion rules, see [Schema validation](https://docs.livekit.io/reference/robotics/portal-api.md#validation).

## Video frame format

Portal accepts RGB frames, represented in Python as NumPy `uint8` arrays with shape `(H, W, 3)`. WebRTC video requires even frame dimensions. For buffer layout and conversion costs, see [Video frame format](https://docs.livekit.io/reference/robotics/portal-api.md#frame-format).

### Frame timestamps

Portal timestamps the frames it publishes so operators can match them with robot state. Frames from other publishers need compatible timestamps too. For the metadata requirements, see [Frame timestamps](https://docs.livekit.io/reference/robotics/portal-api.md#frame-timestamps).

## Callbacks

Callbacks deliver observations, actions, and session events to your app. Keep them lightweight so processing one event doesn't delay the next. For execution and error-handling behavior, see [Callbacks and threading](https://docs.livekit.io/reference/robotics/portal-api.md#callbacks).

## Next steps

The following resources build on these concepts:

- **[Control handoffs](https://docs.livekit.io/robotics/integrations/portal/control-handoffs.md)**: Transfer control between a policy and a human, or coordinate operators with a supervisor.

- **[Recording and datasets](https://docs.livekit.io/robotics/integrations/portal/recording.md)**: Record sessions, mark episodes, and build training datasets.

- **[Examples](https://docs.livekit.io/robotics/integrations/portal/examples.md)**: Runnable examples using synthetic and physical robots.

- **[Full LiveKit Portal documentation](https://github.com/livekit/portal/tree/main/docs)**: Tuning, metrics, troubleshooting, and the wire protocol.

- **[LiveKit Portal API reference](https://docs.livekit.io/reference/robotics/portal-api.md)**: Configuration, classes, callbacks, and control-plane APIs.
