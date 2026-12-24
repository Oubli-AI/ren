
## LiveKit Portal for ROS diagnostics

## Overview

The LiveKit Portal for ROS publishes standard ROS diagnostics on topic `/diagnostics`. Use them to confirm that a node initialized, is connected to its LiveKit room, and can forward topics, services, video, and remote ROS CLI calls. Diagnostics publish periodically and they help you identify connection instability or growing failure counts, as well as other issues, while a robot is in the field. See the [diagnostics ROS wiki](https://wiki.ros.org/diagnostics) for more information.

Inspect the latest diagnostic array with:

```shell
ros2 topic echo /diagnostics --once

```

Each status is named `ros_portal: <task>` and uses the standard ROS diagnostic levels: `OK`, `WARN`, and `ERROR`.

## Troubleshooting fields

Start with these statuses and fields when troubleshooting:

| Status | Check | Indicates |
| --- | --- | --- |
| `ros_portal_status` | `initialized`, `components_inactive`, `graph_discovery_active` | Whether LiveKit Portal for ROS completed local initialization, all expected components are active, and the ROS graph discovery worker runs. `connection_health` reports the room connection separately. |
| `ros_portal_status` | `config_path`, `local_identity` | Which configuration the node loaded and its LiveKit participant identity. |
| `connection_health` | `state`, `room_name`, `num_peers` | Whether the node is connected to the expected room and can see remote participants. |
| `connection_health` | `reconnect_count`, `connection_loss_count` | Whether an otherwise connected node has experienced unstable connectivity. |
| `connection_health` | `rtc.transport.current_round_trip_time_ms`, `rtc.traffic.packets_lost`, `rtc.traffic.max_jitter_ms` | Network quality signals that can help explain delayed or unreliable realtime traffic. |
| `topic_forwarder` | `outbound.failures`, `inbound.failures` | Whether topic forwarding failed in either direction. The node logs each failure with its cause, for example a schema mismatch or a JPEG frame that does not decode. |
| `topic_forwarder` | `outbound.video_tracks`, `inbound.video_tracks`, `inbound.video_tracks_paused` | How many image topics the node sends as video, and how many remote video tracks it republishes. A paused inbound track has no ROS subscribers. |
| `topic_forwarder` | `inbound.video_stamp_fallbacks` | How many inbound video frames had no sender metadata, so `header.stamp` comes from the receiver's clock. |
| `latched_topic_forwarder` | `rpc_registered`, `peers.behind`, `peers.given_up` | Whether latched topics, such as `/tf_static`, reach every remote peer. |
| `service_forwarder` | `routes_configured`, `services_created`, `request_failures`, `response_failures` | Whether every configured service route exists and forwarded calls succeed. `last_failure_reason` names the most recent failure category. |
| `cli_manager` | `topic_pub_cache_full_rejections`, `service_call_cache_full_rejections` | Whether remote publish or service-call requests are being rejected because a cache is full. |
| `cli_manager` | `rpc_failures` | How many remote ROS CLI requests failed. The node logs each failure with its RPC method and cause. |
| `video_source/<track_name>/<index>` | `state`, `error` | The state of a [video source](https://docs.livekit.io/robotics/integrations/ros-portal/configuration.md#video-sources): `starting`, `running`, `stopped`, `end_of_stream`, or `error`. A source that ends or fails keeps that state until the room session ends. When the node reconnects to the room, it starts every source again. |
| `video_source/<track_name>/<index>` | `source_type`, `frames_captured` | The source type and how many frames it captured. The count stays `0` until the source stops or reaches end-of-stream. |

The `build_info` status reports the LiveKit Portal for ROS, LiveKit SDK, and ROS distribution versions. Include it when collecting diagnostic output for support or when comparing environments.

## Aggregate diagnostics

The LiveKit Portal for ROS publishes raw diagnostics. To group them under a single LiveKit Portal for ROS tree on `/diagnostics_agg`, run the standard [`diagnostic_aggregator`](https://github.com/ros/diagnostics) node alongside it.

For example, save this configuration as `ros_portal_diagnostics_aggregator.yaml`:

```yaml
/**:
  ros__parameters:
    path: ROS Portal
    connection_health:
      type: diagnostic_aggregator/GenericAnalyzer
      path: Connection Health
      contains: ['connection_health']
    ros_portal_status:
      type: diagnostic_aggregator/GenericAnalyzer
      path: Node Status
      contains: ['ros_portal_status']
    video_sources:
      type: diagnostic_aggregator/GenericAnalyzer
      path: Video Sources
      contains: ['video_source/']

```

Then start the aggregator and inspect its output:

```shell
ros2 run diagnostic_aggregator aggregator_node \
  --ros-args --params-file ros_portal_diagnostics_aggregator.yaml

ros2 topic echo /diagnostics_agg --once

```

Add analyzers for `topic_forwarder`, `latched_topic_forwarder`, `service_forwarder`, `cli_manager`, or `build_info` when those statuses are relevant to your deployment. The node publishes `latched_topic_forwarder` only when you configure a latched topic, and one `video_source/<track_name>/<index>` status for each entry in `video_sources`.

## Additional resources

The following resources provide more information about diagnostics.

- **[LiveKit Portal for ROS diagnostics reference](https://github.com/livekit/ros-portal/blob/main/docs/diagnostics.md)**: The complete diagnostic task and field reference, including status-level behavior and aggregation configuration.

- **[ROS Diagnostics](https://wiki.ros.org/diagnostics)**: The ROS Diagnostics wiki page.

---

#### LiveKit Portal

---

## LiveKit Portal overview

## Overview

[LiveKit Portal](https://github.com/livekit/portal) is a thin layer over LiveKit that transports camera streams, robot state, and control actions between a robot and one or more operators. It provides a consistent interface for local and remote robots, so the same control code works in either environment.

To try it without physical hardware, follow the [quickstart](https://docs.livekit.io/robotics/integrations/portal/quickstart.md).

Portal works with any robotics stack. It does not depend on a specific perception, control, or learning framework, and includes an optional [LeRobot](https://github.com/huggingface/lerobot) integration for apps that already use it.

## When to use LiveKit Portal

Use Portal when robot observations and control actions need to cross a network, such as for [teleoperation](https://docs.livekit.io/robotics/teleop.md) or [remote inference](https://docs.livekit.io/robotics/start/use-cases/remote-inference.md).

Consider a robot with two operators: a policy running in the cloud and a human ready to take over. The policy misses a grasp. The human takes control, demonstrates a correction, then hands control back. You want to record the whole session to improve the policy.

To support this workflow, you need to solve three problems: coordinating control, keeping observations aligned, and recording the whole session.

### Coordinate control

WebRTC, WebSockets, and Media over QUIC (MoQ) provide transport primitives. You still need to track participants, choose the active operator, and reject commands from everyone else. You also need to keep that shared state consistent during handoffs, concurrent requests, and reconnects.

![A policy and a human send actions over WebRTC, WebSockets, or MoQ. Your app must manage session state and accept actions only from the active operator.](/images/robotics/portal/why-arbitration-dark.svg)

### Keep observations aligned

Camera frames and joint readings can arrive at different times, even when the robot captures them together. You need clock synchronization and buffering to match them without letting a slow stream hold up the control loop.

![A frame and a joint reading captured together arrive after 12 ms and 85 ms. Timestamping them on arrival puts them 73 ms apart.](/images/robotics/portal/why-timing-dark.svg)

### Record the whole session

A recorder that captures only the human's inputs misses the attempt the policy makes. Timestamping data on arrival mixes network delays into the recording. Keeping separate logs on each machine leaves you to reconstruct the handoff across different clocks.

![A recorder that captures only human inputs misses the attempt the policy makes. Separate machine clocks disagree on when control changed.](/images/robotics/portal/why-recording-dark.svg)

### How Portal solves these problems

Portal puts the robot, policy, human, and an independent recorder in one LiveKit room. The robot accepts actions from the active operator, and a single call transfers control. LiveKit shares the active-operator state through participant attributes, eliminating the need for a separate handoff database.

Participants synchronize to the robot's clock. Frames, state, actions, and episode annotations share a timeline. With the `all` [action subscription](https://docs.livekit.io/reference/robotics/portal-api.md#action-subscription), the recorder can capture both operators' actions, including what the policy proposes while the human is in control. Each action identifies its sender and whether that sender had control.

![A robot, policy, human, and recorder share one LiveKit room, with video and data tracks, active-operator state, and the robot's clock.](/images/robotics/portal/portal-room-dark.svg)

You get the policy attempt, human correction, and context to compare them in one recording. Save it to a Rerun archive or your own recording sink, then choose which samples to use for training. Follow [Control handoffs](https://docs.livekit.io/robotics/integrations/portal/control-handoffs.md) to add a human takeover, then [Recording and datasets](https://docs.livekit.io/robotics/integrations/portal/recording.md) to save and use the demonstrations.

LiveKit handles connections across NAT and changing networks without a VPN or manual port forwarding. Portal adds observation matching, clock synchronization, control arbitration, and recording. The same code runs on [LiveKit Cloud](https://cloud.livekit.io) or a [self-hosted](https://docs.livekit.io/transport/self-hosting.md) server. Start with one robot and one operator, then add participants as you need them.

If you need lower-level control over media and data transport, build directly on the LiveKit SDKs. See [Teleoperation](https://docs.livekit.io/robotics/teleop.md) for the underlying video and data track patterns.

## Benchmarks

To test Portal, LiveKit measured how long it takes to send an observation from a robot to an operator and receive an action back. The test used the [benchmark example](https://github.com/livekit/portal/tree/main/examples/python/benchmark#run) to stream synthetic video and robot state. The operator replies immediately to each observation, so these measurements exclude policy inference and physical robot movement.

LiveKit tested three setups using H264 video at 640×480 and 30 fps, with lossy delivery for state and actions. The benchmark measured the full capture-to-action round trip (RTT), from capture on the robot until the operator's reply reached it. The table shows the median latency (p50) for each setup.

| Setup | Capture-to-action RTT (p50) |
| --- | --- |
| Robot, operator, and local LiveKit server on one machine | 6.84 ms |
| Two machines within San Francisco, through LiveKit Cloud | 26.0 ms |
| Robot in San Francisco and operator in Hanoi, through LiveKit Cloud | 264.5 ms |

**Local server**:

![Local benchmark: video 5.9 ms, state 1.2 ms, observation 6.2 ms, action 0.5 ms, and full loop 6.8 ms RTT at p50.](/images/robotics/portal/example-benchmark-dark.svg)

---

**San Francisco**:

![San Francisco benchmark: full loop 26.0 ms RTT at p50. Portal adds under 2 ms over plain LiveKit. One-way values are estimated from round trips.](/images/robotics/portal/example-benchmark-sf-dark.svg)

---

**San Francisco to Hanoi**:

![San Francisco to Hanoi benchmark: full loop 264.5 ms RTT at p50. Portal stays within 3 ms of plain LiveKit. One-way values are estimated from round trips.](/images/robotics/portal/example-benchmark-cloud-dark.svg)

Portal added little latency compared with plain LiveKit: under 2 ms within San Francisco and within 3 ms between San Francisco and Hanoi. Results depend on your network. To learn more, see the [full benchmark results](https://github.com/livekit/portal/tree/main/examples/python/benchmark#sample-results), or run the example to test your own setup.

## Get started

If you're new to Portal, start with the [LiveKit Portal quickstart](https://docs.livekit.io/robotics/integrations/portal/quickstart.md), which walks through connecting a robot and an operator without requiring physical hardware. The remaining topics cover the architecture, APIs, and example apps.

- **[Concepts](https://docs.livekit.io/robotics/integrations/portal/concepts.md)**: Roles, the observation model, control handoff, and frame format.

- **[Control handoffs](https://docs.livekit.io/robotics/integrations/portal/control-handoffs.md)**: Transfer control between a policy and a human, or coordinate operators with a supervisor.

- **[Recording and datasets](https://docs.livekit.io/robotics/integrations/portal/recording.md)**: Record sessions, mark episodes, and build training datasets.

- **[Examples](https://docs.livekit.io/robotics/integrations/portal/examples.md)**: Runnable examples, from synthetic video to SO-101 arms and a latency benchmark.

- **[LiveKit Portal API reference](https://docs.livekit.io/reference/robotics/portal-api.md)**: Configuration, the `Robot`, `Operator`, and `Observer` classes, callbacks, send methods, and the control plane.
