
## LiveKit Portal examples

## Overview

LiveKit Portal ships several examples in the Portal repository under [`examples/python/`](https://github.com/livekit/portal/tree/main/examples/python). Each uses the API described in the [LiveKit Portal API reference](https://docs.livekit.io/reference/robotics/portal-api.md).

The SO-101 example requires robot hardware. The others run locally against [LiveKit Cloud](https://cloud.livekit.io) or a local `livekit-server --dev`.

## Repository examples

| Example | Hardware | Description |
| --- | --- | --- |
| [`basic/`](https://github.com/livekit/portal/tree/main/examples/python/basic) | None | Demonstrates the complete API end to end with synthetic video, including recording with an observer. The recommended starting point. |
| [`so101/`](https://github.com/livekit/portal/tree/main/examples/python/so101) | 2x SO-101 | A physical SO-101 follower arm driven by a remote SO-101 leader arm, visualized in [rerun](https://rerun.io). |
| [`benchmark/`](https://github.com/livekit/portal/tree/main/examples/python/benchmark) | None | Measures latency, jitter, and the full capture-to-action loop on your network. |

Each example directory includes its own `README.md` with the exact setup steps. The general workflow is the same:

```bash
cd examples/python/basic
cp .env.example .env            # fill in LIVEKIT_URL / API_KEY / API_SECRET / ROOM
uv sync
uv run robot.py                 # terminal 1
uv run teleoperator.py          # terminal 2

```

### The basic example

The `basic/` example is the one to run first. It publishes a synthetic test pattern instead of a camera, so no hardware is required. It runs an entire Portal session from end to end, declaring the schema, receiving synchronized observations, sending actions back through the control gate, making an RPC call, and printing live metrics. An optional observer records the session to a Rerun archive and marks takes with keypoints. Every role loads its schema from a shared `portal.yaml` file instead of declaring it in code, which is the recommended way to keep both sides consistent in a production deployment.

### Physical hardware with SO-101

The `so101/` example is the only one in the repository that requires hardware: two SO-101 arms with Feetech STS3215 motors and one camera on the robot side. The `robot.py` script runs next to the follower arm, and `teleoperator.py` runs on the operator's computer with the leader arm attached. Synchronized joint state and the camera feed stream back for visualization in [rerun](https://rerun.io), so you can observe how observations and commands align. It is built on the LeRobot plugins, which makes it the reference for integrating Portal into a physical control loop.

### Latency benchmark

The `benchmark/` example measures latency, jitter, and gaps between arrivals for video, state, observations, and actions. The robot streams synthetic data and the operator replies to each observation immediately. Both sides use the robot's clock, so one-way latency is measurable across machines. Each side prints a live p50 and p95 line every second and a results table at the end.

For sample results from a local server and two LiveKit Cloud routes, see the [overview benchmarks](https://docs.livekit.io/robotics/integrations/portal.md#benchmarks). Follow the [benchmark instructions](https://github.com/livekit/portal/tree/main/examples/python/benchmark#run) to measure your own setup.

- **[LiveKit Portal repository](https://github.com/livekit/portal)**: Source, all Python examples, and the full documentation set.

- **[Control handoffs](https://docs.livekit.io/robotics/integrations/portal/control-handoffs.md)**: Transfer control between a policy and a human, or coordinate operators with a supervisor.

- **[Recording and datasets](https://docs.livekit.io/robotics/integrations/portal/recording.md)**: Record sessions, mark episodes, and build training datasets.

## Other robotics examples

For a complete list of robotics examples, see the [Recipes](https://docs.livekit.io/reference/recipes.md?tag=robotics) page.

## Next steps

The following resources build on these examples:

- **[LiveKit Portal quickstart](https://docs.livekit.io/robotics/integrations/portal/quickstart.md)**: Build the two-file version yourself.

- **[Concepts](https://docs.livekit.io/robotics/integrations/portal/concepts.md)**: The model the examples are built on.

- **[Full LiveKit Portal documentation](https://github.com/livekit/portal/tree/main/docs)**: Tuning, metrics, troubleshooting, and the wire protocol.

---

### Reference

---

## LiveKit Portal API reference

## Overview

LiveKit Portal provides a small API surface that works with any robotics stack. It includes optional LeRobot integrations, but doesn't depend on a specific perception, control, or learning framework.

To learn more about Portal and this API, see [Concepts](https://docs.livekit.io/robotics/integrations/portal/concepts.md).

The typical workflow is:

1. Create a configuration.
2. Construct a `Robot`, `Operator`, or `Observer`.
3. Register callbacks.
4. Connect to a LiveKit room.
5. Send and receive observations and actions.

```bash
pip install livekit-portal      # or: uv add livekit-portal

```

Portal also provides a native Rust crate:

```ini
# Cargo.toml
[dependencies]
livekit-portal = { path = "path/to/portal/livekit-portal" }

```

The Python bindings ship as the `livekit-portal-ffi` crate plus a pure-Python package. For platform coverage and source builds, see the [LiveKit Portal quickstart](https://docs.livekit.io/robotics/integrations/portal/quickstart.md#install).

## Declare the schema

The robot, operators, and observers must declare the same observation and action schema before connecting. The schema includes the name, order, and data type of each field.

The following example declares two cameras and a four-field state and action schema, then sets the capture rate:

```python
from livekit.portal import DType, RobotConfig

cfg = RobotConfig("session-1")

cfg.add_video("camera1")
cfg.add_video("wrist")

cfg.add_state_typed([
    ("joint1", DType.F32),
    ("joint2", DType.F32),
    ("gripper", DType.BOOL),
    ("mode", DType.I8),
])
cfg.add_action_typed([
    ("joint1", DType.F32),
    ("joint2", DType.F32),
    ("gripper", DType.BOOL),
    ("mode", DType.I8),
])

cfg.set_fps(30)

```

The string passed to `RobotConfig` is the session name. It is used as a local label in logs and recording file names, and is independent of the LiveKit room name specified by the access token.

### Choosing dtypes

Each field declares a data type that determines its representation on the wire.

| dtype | Bytes | Typical use |
| --- | --- | --- |
| `F64` | 8 | Default choice when maximum precision is required. |
| `F32` | 4 | Joint angles and other floating-point values where single precision is sufficient. |
| `I32`, `I16`, `I8` | 4, 2, 1 | Signed indices, modes, and counters. |
| `U32`, `U16`, `U8` | 4, 2, 1 | Unsigned indices and counters. |
| `BOOL` | 1 | Boolean values such as gripper state or emergency stop. |

Values passed to `send_state()` and `send_action()` use normal Python types. LiveKit Portal performs the required conversion when serializing data for transport.

> 🔥 **Field order is part of the schema**
> 
> Field order is part of the schema. Reordering fields on one side changes the schema fingerprint and prevents communication. A [shared YAML file](https://github.com/livekit/portal/blob/main/docs/reference/config-file.md) is the recommended way to keep robot and operator configurations synchronized.

### Schema validation

All roles declare the same observation and action schema using `add_video`, `add_state_typed`, and `add_action_typed`. Camera names, field names, field order, and data types must match. If the schemas differ, Portal rejects the data. If observations or actions don't arrive, check first for schema mismatches.

LiveKit Portal validates data against the declared schema and handles mismatches predictably:

- **Schema mismatches are dropped, not raised.** Each packet carries a fingerprint of the ordered field names and data types. A peer whose schema does not match has its packets dropped, with a single warning per mismatched fingerprint. The other side continues running.
- **Unknown fields are ignored.** Values sent for fields that are not in the declared schema are dropped, with a single warning per field name.
- **Out-of-range values are limited to the type's range.** A value outside the range of its data type is replaced with the nearest value the type can represent, with a single warning per field. For example, `9999` sent into an `I8` field becomes `127`.
- **Type mismatches raise immediately.** Sending a value whose Python type does not match its declared data type raises `PortalError.DtypeMismatch` before any packet is sent. An `int` is accepted for a float field, but a `bool` is rejected everywhere except a `BOOL` field. A `float`, including `NaN`, is rejected in an integer or `BOOL` field.

Because most of these behaviors are silent, check the schema and field names first when observations or actions don't arrive.

### Full config surface

The `RobotConfig`, `OperatorConfig`, and `ObserverConfig` classes share most configuration options. An observer starts with observation sync off and the `"active"` action subscription.

The following table lists all options and notes which options are limited to specific roles.

| Method | Default | Description |
| --- | --- | --- |
| `add_video(name, codec=..., quality=..., max_bitrate_kbps=..., simulcast=..., screencast=..., stall_behavior=..., max_lag_ms=..., width=..., height=...)` | H264 | Declare a camera track. |
| `add_state_typed([(name, dtype), ...])` |  | Declare the state schema. |
| `add_action_typed([(name, dtype), ...])` |  | Declare the action schema. |
| `set_fps(int)` | 30 | Capture rate. Drives the match window. |
| `set_slack(int)` | 5 | Ticks of buffer headroom. |
| `set_tolerance(float)` | 1.5 | Match window, in ticks. |
| `set_state_reliable(bool)` | `False` | Reliable delivery for state. |
| `set_action_reliable(bool)` | `False` | Reliable delivery for actions. |
| `set_action_max_age_ms(int | None)` | `None` | Drop lossy actions older than this on arrival. |
| `set_stall_behavior(StallBehavior)` | `DROP` | What to do when a silent track can't cover a moment: `DROP`, `FREEZE`, or `OMIT`. |
| `set_max_lag_ms(int)` | `slack / fps` | How long to wait for a silent track first, in sender-clock milliseconds. |
| `set_track_stall_behavior(str, StallBehavior)` |  | Per-track override of `set_stall_behavior`. The `stall_behavior` argument of `add_video` is the shorter equivalent. |
| `set_track_max_lag_ms(str, int)` |  | Per-track override of `set_max_lag_ms`. |
| `set_reuse_stale_frames(bool)` | `False` | Deprecated. Alias for `set_stall_behavior(FREEZE)` with `set_max_lag_ms(0)`. |
| `set_observation_sync(bool)` | `True` (`False` for an observer) | Operator and observer only. Match state and frames into observations. |
| `set_time_sync_source(TimeSyncSource)` | `PORTAL` | Source of `now_us()`: `PORTAL` syncs to the robot, `SYSTEM` uses the host clock. |
| `set_action_subscription(str)` | `"none"` (`"active"` for an observer) | Operator and observer only. Which received actions reach `on_action`: `"none"`, `"active"`, or `"all"`. |
| `set_e2ee_key(bytes)` |  | Shared-key encryption. |

You can also build the whole config from a file with `RobotConfig.from_yaml_file("portal.yaml", "session-1")`, which keeps one shareable wire contract for both sides.

## Robot

The robot declares its schema, applies incoming actions to the hardware, and publishes video and state on each tick:

```python
import asyncio

from livekit.portal import DType, Robot, RobotConfig

SCHEMA = [("joint1", DType.F32), ("joint2", DType.F32), ("gripper", DType.BOOL)]


async def main(url: str, token: str, hardware) -> None:
    cfg = RobotConfig("session-1")
    cfg.add_video("camera1")
    cfg.add_state_typed(SCHEMA)
    cfg.add_action_typed(SCHEMA)
    cfg.set_fps(30)

    robot = Robot(cfg)

    def on_action(action) -> None:
        # action.values is the typed dict.
        # action.timestamp_us is on the robot's clock (the sender's estimate of it).
        # action.sender is the operator identity, stamped at the gate.
        # Only the active operator's actions reach this callback.
        hardware.apply(action.values)

    robot.on_action(on_action)
    await robot.connect(url, token)

    try:
        while hardware.running:
            reading = hardware.read()
            ts = robot.now_us()
            robot.send_video_frame("camera1", reading.rgb, timestamp_us=ts)
            robot.send_state(reading.joints, timestamp_us=ts)
            await asyncio.sleep(1 / 30)
    finally:
        await robot.disconnect()
        robot.close()

```

Stamp the frame and the state with the **same** `ts`. The shared timestamp is what allows the operator to pair them.

If you omit `timestamp_us`, LiveKit Portal applies the current time at the moment of the call. This is correct when the two calls are adjacent, but incorrect if you capture, perform processing, and then send.

The `send_video_frame` method infers the width and height from the NumPy array. Specify them explicitly only when passing raw bytes.

## Operator

The operator declares the same schema as the robot, runs its policy on each observation, and publishes the resulting actions:

```python
import asyncio

from livekit.portal import DType, Operator, OperatorConfig, frame_bytes_to_numpy_rgb

SCHEMA = [("joint1", DType.F32), ("joint2", DType.F32), ("gripper", DType.BOOL)]


async def main(url: str, token: str, policy) -> None:
    cfg = OperatorConfig("session-1")
    cfg.add_video("camera1")
    cfg.add_state_typed(SCHEMA)
    cfg.add_action_typed(SCHEMA)
    cfg.set_fps(30)

    op = Operator(cfg)

    def on_observation(obs) -> None:
        frame = obs.frames["camera1"]
        rgb = frame_bytes_to_numpy_rgb(bytes(frame.data), frame.width, frame.height)
        action = policy(rgb, obs.state)
        op.send_action(action, in_reply_to_ts_us=obs.timestamp_us)

    op.on_observation(on_observation)
    await op.connect(url, token)

    # Without this the robot drops every action you send.
    await op.set_active_operator(op.local_identity())

    try:
        await asyncio.Event().wait()
    finally:
        await op.disconnect()
        op.close()

```

Passing `in_reply_to_ts_us` is optional. It allows `metrics.policy.e2e_us_p50` to report true observation-to-action latency rather than a network round trip.

## Observer

The observer receives the streams in the room and can change the active operator, but never sends actions. Use it to record a session or to orchestrate control:

```python
from livekit.portal import DType, Observer, ObserverConfig
from livekit.portal.recording import RrdSink

SCHEMA = [("joint1", DType.F32), ("joint2", DType.F32), ("gripper", DType.BOOL)]


async def main(url: str, token: str) -> None:
    cfg = ObserverConfig("session-1")
    cfg.add_video("camera1")
    cfg.add_state_typed(SCHEMA)
    cfg.add_action_typed(SCHEMA)   # required to read the actions it records

    obs = Observer(cfg)
    await obs.connect(url, token)   # returns after syncing to the robot's clock

    obs.record_to(RrdSink("data/sessions"))

```

For a walkthrough, see [Recording and datasets](https://docs.livekit.io/robotics/integrations/portal/recording.md).

## Lifecycle

A portal joins a room, leaves it, and releases its native handle:

```python
await portal.connect(url, token)   # join the room
await portal.disconnect()          # leave it
portal.close()                     # drop the native handle eagerly

```

The `close()` method drops the reference to the native handle. It is optional: the handle is also released when the object is garbage-collected. Call it explicitly in a long-running service that creates portals repeatedly, so that a handle is not held until the next collection. `Observer.close()` also stops any recording, like `stop_recording()`.

The `connect` method raises `PortalError.AlreadyConnected` if it is called twice.

## Send data

Robot only:

```python
robot.send_video_frame(track, frame, width=None, height=None, timestamp_us=None)
robot.send_state(values, timestamp_us=None)

```

Operator only:

```python
op.send_action(values, timestamp_us=None, in_reply_to_ts_us=None)

```

The `timestamp_us` parameter defaults to `now_us()`, which is on the robot's clock. To learn more, see [Time sync](#time-sync).

## Receive data

Every callback has a matching pull accessor. Use callbacks for push-driven loops, and use the accessors when your own loop controls the timing. Accessors return the latest value, so a slow reader sees the most recent value rather than a backlog.

Operator and observer:

| Callback | Pull | Value |
| --- | --- | --- |
| `op.on_observation(cb)` | `op.get_observation()` | `Observation` |
| `op.on_state(cb)` | `op.get_state()` | `State`, every packet, unmatched |
| `op.on_video_frame(track, cb)` | `op.get_video_frame(track)` | `VideoFrameData`, unmatched |
| `op.on_drop(cb)` | none | `List[Dict[str, ...]]` |
| `op.on_action(cb)` | `op.get_action()` | `Action`, requires an action subscription |

Robot:

| Callback | Pull | Value |
| --- | --- | --- |
| `robot.on_action(cb)` | `robot.get_action()` | `Action` |

The `on_state` and `on_video_frame` callbacks are raw, unmatched streams. They fire on arrival with no matching, which suits a preview pane or a debug log. Use `on_observation` when frames and state must correspond.

Only a participant that consumes matched observations live, typically a policy, needs observation sync. With `set_observation_sync(False)`, `on_observation` and `get_observation` raise `PortalError.ObservationSyncDisabled` and `on_drop` never fires.

### Typed values on receive

The `Action`, `State`, and `Observation` objects carry typed values by default. The `values` attribute holds Python-native types according to your declared schema, and the `raw_values` attribute holds the lossless all-`f64` representation. On an `Observation`, these attributes are named `state` and `raw_state`.

```python
def on_action(action):
    action.values["gripper"]    # True, a bool
    action.values["mode"]       # 3, an int
    action.values["joint1"]     # 0.5, a float
    action.raw_values           # Dict[str, float], every field as f64

```

The Rust core mirrors this: `Action` and `State` carry `values: HashMap<String, TypedValue>` alongside `raw_values: HashMap<String, f64>`, and `Observation` carries the same pair as `state` and `raw_state`.

### Callbacks and threading

Callbacks registered with `on_observation()`, `on_action()`, and related APIs execute on the asyncio event loop that called `connect()`. They don't execute on LiveKit Portal's internal Tokio worker threads.

Long-running callbacks block your app's event loop and can cause frame drops if processing falls behind. Keep callbacks lightweight and move computationally intensive work to separate tasks or threads.

If a callback raises an exception, Portal prints the traceback to stderr and continues running. Exceptions don't end the session. To detect callback failures, monitor stderr.

## The active operator

The robot accepts actions from one operator at a time, named by its `active_operator` pointer. For how the control gate behaves, see [Set the active operator](https://docs.livekit.io/robotics/integrations/portal/concepts.md#set-active-operator).

```python
# Every role
portal.active_operator()                        # Optional[str]
await portal.set_active_operator("policy-v1")   # None clears it
portal.operators()                              # connected operator identities
portal.observers()                              # connected observer identities
portal.local_identity()                         # own identity, after connect

# Operator and observer
op.robot_identity()                             # the robot, once discovered

```

The `set_active_operator` method is symmetric. The robot writes its own attribute directly. An operator or observer sends a `portal.set_active_operator` RPC, and the robot's handler performs the write. In both cases, the change propagates to all participants. The robot refuses the request from any other participant with RPC error `2003`.

React to changes with three callbacks:

```python
portal.on_operator_joined(lambda identity: ...)
portal.on_operator_left(lambda identity: ...)
portal.on_active_operator_changed(lambda identity: ...)   # identity can be None

```

Every role needs `can_update_own_metadata=True` in its token, because `Robot`, `Operator`, and `Observer` self-set `lk.portal.role` and `lk.portal.version` attributes on connect. Set the active operator when you generate the token for the robot so it accepts that operator's actions from the moment it connects:

```python
api.AccessToken(key, secret).with_attributes(
    {"lk.portal.active_operator": "policy-v1"}
)

```

## Action subscription

The `set_action_subscription` method selects which received actions reach `on_action` on an operator or observer:

```python
cfg = OperatorConfig("session-1")
cfg.add_action_typed([("joint1", DType.F32)])   # required to deserialize
cfg.set_action_subscription("active")           # "none" | "active" | "all"

op = Operator(cfg)
op.on_action(lambda action: log.append(action))

```

| Value | What reaches `on_action` |
| --- | --- |
| `"none"` | Nothing. The default for operators. |
| `"active"` | Only the active operator's actions, using the same gate the robot runs. The default for observers. |
| `"all"` | Every operator's actions, including those the gate dropped, tagged `active=False`. |

Action subscription is a local filter. Actions are broadcast to the entire room regardless of the subscription setting, so using `"all"` doesn't increase network traffic. Passing a `bool` raises a `TypeError`.

Each receiving participant evaluates `active` against its local view of the active operator. These fields don't confirm that the robot received or physically executed an action.

An operator also receives its own actions when the subscription would deliver them, because LiveKit doesn't deliver a publisher's own data packets back to it. Label recorded rows with `action.sender`, not `active_operator()`, which can change between sending an action and receiving it.

## Time sync

Every participant synchronizes to the robot's clock in the background. It's always on.

```python
portal.now_us()                      # current time on the robot's clock
portal.on_time_synced(lambda: ...)   # fires on the first sync, and after each resync

m = portal.metrics().time_sync
m.synced, m.offset_us, m.uncertainty_us

```

On operators and observers, `connect()` returns only after the first sync. Start the robot first. Without a robot in the room, `connect()` raises `PortalError.TimeSyncTimeout` after 10 seconds. The `on_time_synced` callback fires during `connect()` and after each resync. To receive the first call, register it before connecting. It never fires on the robot, whose clock is the reference, or with `TimeSyncSource.SYSTEM`, where `connect()` doesn't wait. In both cases `metrics().time_sync.synced` is `True` from the start. After the first sync, `now_us()` never repeats or goes backwards.

A lab whose hosts are already synchronized with Precision Time Protocol (PTP) or GPS-disciplined clocks can use the system clock instead:

```python
cfg.set_time_sync_source(TimeSyncSource.SYSTEM)   # default: TimeSyncSource.PORTAL

```

In `SYSTEM` mode, Portal still measures the offset to the robot's clock but doesn't apply it, and reports it as `metrics().time_sync.measured_offset_us`. While PTP keeps the hosts in step, this value stays near zero. A large or growing value means PTP has drifted. Each participant sets its own time sync source, so `PORTAL` and `SYSTEM` participants can share a room.

## Keypoints

A keypoint is a `{type, payload}` annotation: `type` is any string and `payload` any JSON object. Portal delivers and records keypoints without changing live control or recording state. The offline converter uses configurable keypoint types as episode boundaries.

```python
present = await op.send_keypoint(
    "recording", {"task_description": "pick the blue cube"},
    timestamp_us=frame.timestamp_us,   # default: now_us()
)
if not present:
    print("no observer recorded that")

obs.on_keypoint(lambda kp: ...)   # kp.type, kp.payload, kp.timestamp_us, kp.sender

```

Keypoints follow these rules:

- Any role can send, and every role receives, including the sender.
- The `send_keypoint` method returns the observers that were present. An empty list means no one recorded it.
- The `type` argument must be a `str` and `payload` a `dict`. Anything else raises `TypeError` before sending.
- A keypoint must fit in one data packet, about 64 KB of JSON on a default LiveKit server. A larger keypoint raises `PortalError.Room`.

## Recording

An observer writes what it receives to a **sink**:

```python
obs.record_to(sink, max_queued_frames=64, metrics_interval_s=1.0)
obs.stop_recording()   # or disconnect(): writes what's queued, then closes the sink

obs.metrics().observer   # recording, frames_written, frames_dropped, queued

```

The built-in `RrdSink` writes one [Rerun](https://rerun.io) `.rrd` archive per recording. Install it with `pip install 'livekit-portal[rerun]'`:

```python
from livekit.portal.recording import RrdSink

obs.record_to(RrdSink("data/sessions", jpeg_quality=95))   # 0 stores frames uncompressed
# writes data/sessions/<session>-<UTC start>.rrd

```

A custom sink implements `open`, `write_state`, `write_frame`, `write_action`, `write_keypoint`, `write_metrics`, `close`, and optionally `write_frame_dropped`. Portal calls it from its own writer thread behind a queue, and drops only video frames when the sink falls behind. For the archive layout and the sink contract, see [Custom recording sinks](#custom-sink).

### What's in the archive

The archive has two timelines, both on the robot's clock:

| Entity | `robot_time` | `action_time` |
| --- | --- | --- |
| `observation/<field>` | State timestamp. | — |
| `observation/<track>` | Frame timestamp. | — |
| `action/<sender>/<field>`, `action/<sender>/active` | `in_reply_to_ts_us`, or the timestamp of the action. | Action timestamp. |
| `keypoints/<type>` | Keypoint timestamp, with `payload` as JSON and `sender`. | — |
| `recorder/frames_dropped/<track>` | Timestamp of a frame the recorder dropped. | — |
| `metrics/*` | The observer's `now_us()`. | — |
| `portal/schema` | Static: field order and dtypes, tracks, and time sync source. | — |

The timelines and entities behave as follows:

- **The `robot_time` timeline places an action at its observation anchor.** State and frames with that timestamp share the same position on the timeline. Missing samples remain missing. Recording doesn't fill gaps.
- **The `action_time` timeline keeps every action.** Rerun keeps one value per entity per timestamp, so two actions answering the same frame would overwrite each other on `robot_time` alone.
- **The `action/<sender>/active` entity** is `1` when the sender was active at the observer's gate and `0` otherwise. It records control status, not confirmation that the hardware executed the action.
- **The `portal/schema` entity records field order.** Rerun stores entities independently, without their order. Anything reading the file needs `portal/schema` to recover joint order.

### Custom recording sinks

A sink is any object that implements the following methods. You don't need to subclass the `Sink` class because it's a `typing.Protocol` class:

```python
from livekit.portal.recording import SessionInfo, Sink

class MySink:
    def open(self, session: SessionInfo) -> None: ...
    def write_state(self, state) -> None: ...
    def write_frame(self, track, frame) -> None: ...
    def write_frame_dropped(self, track, timestamp_us) -> None: ...   # optional
    def write_action(self, action) -> None: ...
    def write_keypoint(self, keypoint) -> None: ...
    def write_metrics(self, metrics) -> None: ...
    def close(self) -> None: ...

obs.record_to(MySink(), max_queued_frames=64, metrics_interval_s=1.0)

```

The `SessionInfo` object carries the session name, the local identity, the state and action schemas, the video tracks, the time sync source, and the start time. A sink that writes columns should take the order from `state_schema` and `action_schema`, not from dictionaries such as `values`, which don't guarantee field order.

Portal calls the sink according to the following rules:

- **The `open` method runs inside `record_to`, on your thread.** If it raises, `record_to` raises and nothing is recorded. Create files and connections here.
- **Every other call runs on one writer thread**, never concurrently with itself, so the sink needs no locking. Calls arrive in the order the observer received them, with `close` last.
- **A write that raises loses that one record, not the recording.** The first failure of each kind is logged with its traceback, and later ones are counted.
- **The `close` method is called exactly once**, after the last write. The `stop_recording()` and `disconnect()` methods wait for it, so keep it to flushing and closing, and upload files afterward.
- **Sinks are Python only.** The Rust crate exposes the same streams through its callbacks.

#### Backpressure

Portal calls the sink from its own thread behind a queue, which keeps a slow disk from stalling the receive path. When the sink falls behind, only video frames are dropped. Once `max_queued_frames` frames are waiting, new frames are dropped and counted in `metrics().observer.frames_dropped`, and a sink that defines `write_frame_dropped` receives the track and timestamp of each dropped frame. State, actions, and keypoints are never dropped, because keypoints often mark episode boundaries and losing one would corrupt the recording.

The `max_queued_frames` value is a memory budget: 64 queued 1080p frames use about 400 MB. If `frames_dropped` climbs steadily, the sink is too slow for the stream. Use a cheaper encoding or a faster disk rather than a deeper queue.

### Dataset conversion

Install `livekit-portal[rerun,lerobot]` to convert completed archives to LeRobot v3 datasets:

```bash
livekit-portal convert data/sessions --output lerobotv3 --repo-id local/cubes

```

The converter reads actions from `action_time` and pairs them with state and frames at or before their observation anchors. The `--max-stale-ms` option defaults to `200`. Use `0` for exact timestamp matches. It selects active actions by default, or a specific sender with `--sender`. Episodes use `recording`, `idle`, and `discard` keypoints by default.

The Python reader exposes `read_archive`, `EpisodeRule`, and `Selection` from `livekit.portal.convert`. For episode rules, output options, and examples, see [Convert the episode](https://docs.livekit.io/robotics/integrations/portal/recording.md#convert).

## Video frame format

The `send_video_frame()` method accepts packed RGB24 image data. Pixels are stored in `R`, `G`, `B` byte order with no alpha channel. The image is tightly packed in row-major order, so `stride = width * 3` and the buffer size is exactly `width * height * 3` bytes.

This corresponds to a NumPy `uint8` array with shape `(H, W, 3)` in RGB order, which is the output of `PIL.Image.convert("RGB")` and OpenCV's `cvtColor(frame, COLOR_BGR2RGB)`.

> 🔥 **Frame dimensions must be even**
> 
> Frame width and height must both be even. I420 chroma subsampling requires even dimensions, and odd values raise `PortalError.InvalidFrameDimensions`. This applies only to WebRTC video tracks, not byte-stream codecs such as MJPEG, PNG, and RAW.

On the default WebRTC transport, LiveKit Portal converts RGB frames to I420 using libyuv before passing them to WebRTC. Typical conversion costs are:

| Resolution | Per frame | At 30 fps |
| --- | --- | --- |
| 640x480 | 0.3 to 0.9 ms | 1 to 3% of a core |
| 1280x720 | 1 to 3 ms | 3 to 10% |
| 1920x1080 | 2 to 6 ms | 6 to 20% |

Portal accepts only RGB input. A camera that outputs I420 or NV12 frames needs converting to RGB first, and Portal then converts the frames back to I420, so the conversion runs twice. For most cameras and Python image pipelines, the built-in conversion is typically the most efficient option.

For lossless image data, use PNG or RAW. MJPEG compresses each frame independently but is lossy. For configuration, see [Video codecs](#codecs).

### Frames must carry a timestamp

Every WebRTC video frame processed by LiveKit Portal must include `user_timestamp` in its LiveKit packet trailer metadata. It sets this automatically for the tracks it publishes. Frames sent with MJPEG, PNG, or RAW carry their timestamp in the frame header instead.

Portal cannot synchronize frames from publishers that don't provide timestamps. Republish those streams through it or configure the upstream publisher to include user timestamp trailers. For more information, see [Timestamps and frame metadata](https://docs.livekit.io/robotics/media/video/metadata.md) and the [wire protocol](https://github.com/livekit/portal/blob/main/docs/reference/wire-protocol.md).

## Video codecs

The `add_video(name)` method defaults to H.264 on the WebRTC media path. The `VP8`, `VP9`, `AV1`, and `H265` codecs are also available; AV1 and H265 require both peers to negotiate them. The `max_bitrate_kbps` value is a ceiling, not a target.

```python
from livekit.portal import VideoCodec

cfg.add_video("front", max_bitrate_kbps=8000)                  # H264, 8 Mbps cap
cfg.add_video("wide", codec=VideoCodec.VP9, max_bitrate_kbps=4000)

```

For lossless frames, pass a byte-stream codec. The user-facing API doesn't change: `send_video_frame`, `on_video_frame`, `get_video_frame`, and observations behave identically, and frames arrive as RGB regardless of the codec:

```python
cfg.add_video("front", codec=VideoCodec.MJPEG, quality=90)
cfg.add_video("wrist", codec=VideoCodec.PNG)
cfg.add_video("debug", codec=VideoCodec.RAW)

```

For frame requirements and conversion costs, see [Video frame format](#frame-format). Codec details, latency, and per-track fps ceilings are in [Frame video](https://github.com/livekit/portal/blob/main/docs/07-frame-video.md).

## RPC

Either side can register methods, and either side can invoke them. Use RPC for one-off requests that do not belong in the control loop.

```python
robot.register_rpc_method("home", lambda data: "ok")
robot.unregister_rpc_method("home")

reply = await op.perform_rpc("home", payload="{}")

```

To learn when to use RPC and how it differs from the action stream, see [Commands and responses](https://docs.livekit.io/robotics/integrations/portal/concepts.md#rpc).

Handlers must return a string. Full surface, error codes, and payload limits are in [RPC](https://github.com/livekit/portal/blob/main/docs/08-rpc.md).

## Metrics

A connected portal exposes runtime metrics for synchronization, round-trip time, and policy latency:

```python
m = portal.metrics()
m.sync.observations_emitted
m.sync.states_dropped
m.rtt.rtt_us_p95
m.time_sync.offset_us
m.policy.e2e_us_p95

portal.reset_metrics()

```

Every field is documented in [Metrics](https://github.com/livekit/portal/blob/main/docs/09-metrics.md).

## Errors

You can catch these `PortalError` variants:

| Variant | Cause |
| --- | --- |
| `AlreadyConnected` | `connect` called on a connected portal. |
| `NotConnected` | A `perform_rpc` or `send_keypoint` call before `connect`, or after `disconnect`. |
| `TimeSyncTimeout` | An operator or observer `connect` found no robot to sync with within 10 seconds. |
| `Room` | Connecting or a transport call failed: a bad token, a missing `can_update_own_metadata` grant, or an oversize keypoint. |
| `NoPeer` | `perform_rpc` with no peer discovered and no `destination`. |
| `AmbiguousPeer` | Several remote participants and no peer identified. Pass `destination`. |
| `UnknownVideoTrack` | Track name was never declared with `add_video`. |
| `WrongFrameSize` | Buffer length does not equal `width * height * 3`. The Python wrapper checks frames before sending and raises `ValueError` instead. |
| `InvalidFrameDimensions` | Width or height is odd. |
| `WrongRole` | The app made one of the following calls:- A `send_state`, `send_action`, or `send_video_frame` call on an observer.
- A `send_state` or `send_action` call on a `Portal` constructed for another role.
- A `send_state` or `send_action` call before `connect` or after `disconnect`. |
| `ObservationSyncDisabled` | `on_observation` or `get_observation` with observation sync off. |
| `DtypeMismatch` | A sent value's Python type disagrees with the declared dtype. |
| `Deserialization` | A received payload could not be parsed. |
| `Codec` | Frame encode or decode failed. |
| `InvalidKeypoint` | A keypoint payload is not a valid JSON object. In Python, a payload that isn't a `dict` raises `TypeError` instead. |
| `Rpc` | The remote handler raised. Carries the `RpcError`. |

The `ConfigFileError` type is separate and originates only from the YAML loader.

## Surface summary

A condensed list of every method available to each role:

**Robot**:

```text
# data
robot.send_video_frame(track, frame, width=None, height=None, timestamp_us=None)
robot.send_state(values, timestamp_us=None)
robot.on_action(cb)                          # active operator only
robot.get_action()

# control plane
robot.active_operator() / await robot.set_active_operator(identity)
robot.operators() / robot.observers() / robot.local_identity()
robot.on_operator_joined(cb) / robot.on_operator_left(cb)
robot.on_active_operator_changed(cb)

# time sync, keypoints
robot.now_us() / robot.on_time_synced(cb)
await robot.send_keypoint(type, payload=None, timestamp_us=None) / robot.on_keypoint(cb)

# rpc, metrics, lifecycle
robot.register_rpc_method(name, handler) / robot.unregister_rpc_method(name)
await robot.perform_rpc(method, payload="", destination=None, response_timeout_ms=None)
robot.metrics() / robot.reset_metrics()
await robot.connect(url, token) / await robot.disconnect() / robot.close()

```

---

**Operator**:

```text
# data
op.send_action(values, timestamp_us=None, in_reply_to_ts_us=None)
op.on_observation(cb) / op.on_state(cb) / op.on_drop(cb)
op.on_video_frame(track, cb)
op.get_observation() / op.get_state() / op.get_video_frame(track)
op.on_action(cb) / op.get_action()           # requires action subscription

# control plane
op.active_operator() / await op.set_active_operator(identity)
op.operators() / op.observers() / op.robot_identity() / op.local_identity()
op.on_operator_joined(cb) / op.on_operator_left(cb)
op.on_active_operator_changed(cb)

# time sync, keypoints
op.now_us() / op.on_time_synced(cb)
await op.send_keypoint(type, payload=None, timestamp_us=None) / op.on_keypoint(cb)

# rpc, metrics, lifecycle
op.register_rpc_method(name, handler) / op.unregister_rpc_method(name)
await op.perform_rpc(method, payload="", destination=None, response_timeout_ms=None)
op.metrics() / op.reset_metrics()
await op.connect(url, token) / await op.disconnect() / op.close()

```

---

**Observer**:

```text
# data: receive only, raw by default
obs.on_state(cb) / obs.on_video_frame(track, cb)
obs.get_state() / obs.get_video_frame(track)
obs.on_action(cb) / obs.get_action()         # default subscription: "active"
obs.on_observation(cb) / obs.get_observation() / obs.on_drop(cb)   # only with set_observation_sync(True)

# control plane
obs.active_operator() / await obs.set_active_operator(identity)   # None takes control from everyone
obs.operators() / obs.observers() / obs.robot_identity() / obs.local_identity()
obs.on_operator_joined(cb) / obs.on_operator_left(cb)
obs.on_active_operator_changed(cb)

# recording
obs.record_to(sink, max_queued_frames=64, metrics_interval_s=1.0) / obs.stop_recording()
obs.metrics().observer          # recording, frames_written, frames_dropped, queued

# time sync, keypoints
obs.now_us() / obs.on_time_synced(cb)
await obs.send_keypoint(type, payload=None, timestamp_us=None) / obs.on_keypoint(cb)

# rpc, metrics, lifecycle: as on the operator

```

## Using LiveKit Portal directly

The `Robot`, `Operator`, and `Observer` classes are role-specific wrappers over a unified `Portal` class, which is also exported:

```python
from livekit.portal import Portal, PortalConfig, Role

cfg = PortalConfig("session-1", Role.ROBOT)
portal = Portal(cfg)

```

The `Portal` class provides the same behavior as the role-specific wrappers. The gate, the role attribute, and the built-in RPC handler are all present, with no opt-in flag. The only difference is that the type system exposes every method regardless of role, so a method that raises `WrongRole` at runtime can still be called. Recording (`record_to`, `stop_recording`) is available only on `Observer`.

LiveKit recommends using `Robot`, `Operator`, or `Observer` in new code. Use `Portal` when the role is genuinely dynamic.

### Role-specific methods

A participant's role is fixed when it is constructed. The `Robot` and `Operator` facades expose only their role's methods, and an `Observer` can't send actions. The `send_action` method doesn't exist on a `Robot`, so calling it raises an `AttributeError`:

```python
robot = Robot(cfg)
robot.send_action({"j1": 1.0})
# AttributeError: 'Robot' object has no attribute 'send_action'

```

The unified `Portal`, on the other hand, exposes every method regardless of role. If you invoke the `send_action()` method on a `Portal` constructed with `Role.ROBOT`, it raises `PortalError.WrongRole` at runtime:

```python
portal = Portal(PortalConfig("session-1", Role.ROBOT))
portal.send_action({"j1": 1.0})
# PortalError.WrongRole: operation not available for role Robot

```

## Next steps

Continue with runnable examples and the full Portal documentation:

- **[Examples](https://docs.livekit.io/robotics/integrations/portal/examples.md)**: Runnable projects on real and synthetic hardware.

- **[Control handoffs](https://docs.livekit.io/robotics/integrations/portal/control-handoffs.md)**: Transfer control between a policy and a human, or coordinate operators with a supervisor.

- **[Recording and datasets](https://docs.livekit.io/robotics/integrations/portal/recording.md)**: Record sessions, mark episodes, and build training datasets.

- **[Full LiveKit Portal documentation](https://github.com/livekit/portal/tree/main/docs)**: Tuning, frame video, RPC, metrics, troubleshooting, E2EE, synchronization, and the wire protocol.
