
## LiveKit Portal recording and datasets

## Overview

In this tutorial, you record the quickstart robot and operator, inspect their video and actions in Rerun, then turn a 10-second episode into a LeRobot dataset. An observer records the session without taking control of the robot.

You don't need physical hardware. The resulting dataset contains synthetic observations and actions so you can verify the recording workflow before collecting real demonstrations.

## Before you start

Complete the [quickstart](https://docs.livekit.io/robotics/integrations/portal/quickstart.md). Keep `portal_token.py`, `robot.py`, and `operator_app.py` in the same directory and use the same LiveKit credentials in each terminal.

Give yourself time to inspect the session: in your local `robot.py`, change `range(FPS * 60)` to `range(FPS * 300)`. In `operator_app.py`, change `await asyncio.sleep(60)` to `await asyncio.sleep(300)`.

Install the recording and conversion extras in your Python 3.12 environment:

```bash
pip install 'livekit-portal[rerun,lerobot]'

```

## Write the recorder

Save this as `record_episode.py` beside the quickstart files. It connects, waits until its clock is synchronized with the robot, and then records to a Rerun archive. You press Enter to mark the start of a 10-second episode.

```python
# record_episode.py
import asyncio
import os

from livekit.portal import Observer, ObserverConfig
from livekit.portal.recording import RrdSink

from portal_token import ROOM, create_token
from robot import SCHEMA

async def main() -> None:
    cfg = ObserverConfig(ROOM)
    cfg.add_video("cam1")
    cfg.add_state_typed(SCHEMA)
    cfg.add_action_typed(SCHEMA)

    obs = Observer(cfg)
    # Returns after syncing to the robot's clock.
    await obs.connect(os.environ["LIVEKIT_URL"], create_token("episode-recorder"))
    try:
        sink = RrdSink("data/tutorial-session")
        obs.record_to(sink)
        print(f"[recorder] archive: {sink.path}")

        await asyncio.to_thread(input, "With the robot and operator running, press Enter to record an episode. ")
        await obs.send_keypoint("recording", {"task_description": "Mirror synthetic robot state"})
        print("[recorder] episode started")
        await asyncio.sleep(10)
        await obs.send_keypoint("idle")
        print("[recorder] episode finished")
        # Allow the final messages to arrive before closing the archive.
        await asyncio.sleep(1)
    finally:
        await obs.disconnect()
        obs.close()
    print(f"[recorder] open with: rerun {sink.path}")

if __name__ == "__main__":
    asyncio.run(main())

```

The observer uses the same schema as the robot. By default, it records raw frames and state without matching them into observations, and subscribes to the active operator's actions. Keeping the raw streams lets you choose how to align them when building a dataset.

The `disconnect()` call finishes queued writes and closes the archive before the script exits. If `connect()` raises `PortalError.TimeSyncTimeout`, check that `robot.py` is running in the same room.

## Record an episode

Start the robot in one terminal:

```bash
python robot.py

```

Start the operator in a second terminal:

```bash
python operator_app.py

```

Wait until the robot prints actions from `policy-v1`, then run the recorder in a third terminal:

```bash
python record_episode.py

```

Wait a few seconds after the recorder prints its archive path so video has time to arrive, then press Enter. After 10 seconds, the script marks the end of the episode and closes the archive. Copy the archive path from its output. Use this specific file for the remaining steps.

## Inspect the recording

Open the file, replacing `<archive.rrd>` with the path the recorder printed:

```bash
rerun <archive.rrd>

```

Select the `robot_time` timeline and look for these entities:

- `observation/cam1` shows the moving test pattern.
- `observation/j1` shows the synthetic joint state.
- `action/policy-v1/j1` shows the operator's response to that state.
- `keypoints/recording` and `keypoints/idle` mark the episode boundaries.

In the timeline panel, drag the time selector line between the `keypoints/recording` and `keypoints/idle` markers. The operator mirrors the robot state, so the joint state and corresponding action should match. If actions are missing, confirm that the operator claimed control. If frames are missing, repeat the recording after the video stream is ready.

## Understand the episode markers

A **keypoint** is an annotation on the robot's timeline. In the recorder, `recording` marks the start of an episode and supplies its task description. The `idle` keypoint marks the end, and `discard` closes an episode and drops it, such as a failed take. The `livekit-portal convert` command uses these names by default to find episode boundaries. To use other names, pass `--episode-start`, `--episode-end`, and `--episode-discard`.

The archive starts before the episode and can contain data outside its boundaries. Keypoints select which part becomes training data. They don't start or stop the archive writer. A start marker also closes any open episode and starts a new one. An episode that's still open at the end of the archive is excluded during conversion. An archive with no start markers converts to a single episode that covers the whole archive.

You can also send these markers from an operator, such as when a person starts and finishes a demonstration.

## Convert the episode

First, preview conversion for the archive you just inspected:

```bash
livekit-portal convert <archive.rrd> --output lerobotv3 --dry-run

```

Check that the summary finds one completed episode, camera `cam1`, and sender `policy-v1`. Then write the dataset:

```bash
livekit-portal convert <archive.rrd> --output lerobotv3 --repo-id local/portal-tutorial

```

The dataset is written to `data/local/portal-tutorial`. This command writes locally. It doesn't upload to Hugging Face. If that output directory isn't empty, pass `--overwrite` or choose a new `--repo-id` for the next run.

The converter selects active actions and pairs each one with state and camera frames at or before the observation timestamp it answers. Rows without sufficiently recent observations are skipped, so the row count can be lower than the number of recorded actions.

## Check the dataset

Open `data/local/portal-tutorial/meta/info.json` and check that it reports one episode and a nonzero number of frames. Its features should include the camera and the declared state and action fields.

You now have both the source archive and a dataset derived from it. Keep the archive so you can change episode selection or alignment without recording again. For conversion options, see the [dataset conversion reference](https://docs.livekit.io/reference/robotics/portal-api.md#conversion).

## Record a human correction

To extend this workflow, run the [control handoff tutorial](https://docs.livekit.io/robotics/integrations/portal/control-handoffs.md) alongside the recorder. Press Enter in the recorder to start the episode, then press Enter in `teleop.py` to begin the human intervention. Increase the episode duration in the recorder if you want to capture the full handoff back to the policy.

The default subscription records policy actions while the policy has control, then the human's actions while the human has control. To also keep policy predictions during the intervention, add this line before `obs = Observer(cfg)`:

```python
cfg.set_action_subscription("all")

```

Inactive actions are recorded with `active=False`. The converter still selects active actions by default. Pass `--sender human` to select only the human's actions when building a dataset.

## Next steps

For archive timelines, custom storage formats, and writer queue behavior, see the [recording API reference](https://docs.livekit.io/reference/robotics/portal-api.md#recording). The [Portal recording documentation](https://github.com/livekit/portal/blob/main/docs/03-data-recording.md) covers additional episode selection and conversion options.
