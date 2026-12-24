# operator_app.py
import asyncio
import os

from livekit.portal import DType, Operator, OperatorConfig, frame_bytes_to_numpy_rgb

from portal_token import ROOM, create_token

FPS = 30

# Identical to the robot's schema. Same fields, same order, same dtypes.
SCHEMA = [
    ("j1", DType.F32),
    ("j2", DType.F32),
    ("j3", DType.F32),
    ("gripper", DType.BOOL),
    ("mode", DType.I8),
]

async def main() -> None:
    cfg = OperatorConfig(ROOM)
    cfg.add_video("cam1")
    cfg.add_state_typed(SCHEMA)
    cfg.add_action_typed(SCHEMA)
    cfg.set_fps(FPS)

    op = Operator(cfg)
    seen = 0

    def on_observation(obs) -> None:
        nonlocal seen
        seen += 1

        # obs.frames["cam1"] is a VideoFrameData holding packed RGB24 bytes.
        frame = obs.frames["cam1"]
        rgb = frame_bytes_to_numpy_rgb(bytes(frame.data), frame.width, frame.height)

        if seen % FPS == 0:
            print(f"[operator] obs #{seen} frame={rgb.shape} state={obs.state}")

        # Your policy goes here. This example returns the state unchanged.
        action = dict(obs.state)

        # in_reply_to_ts_us identifies the observation this action answers,
        # which makes metrics.policy.e2e_us_* a true latency measurement
        # rather than a network round trip.
        op.send_action(action, in_reply_to_ts_us=obs.timestamp_us)

    op.on_observation(on_observation)

    await op.connect(os.environ["LIVEKIT_URL"], create_token("policy-v1"))
    print("[operator] connected")

    # The robot starts with no active operator and drops every action.
    # Claim control so this operator's actions are accepted.
    await op.set_active_operator(op.local_identity())

    print("[operator] home ->", await op.perform_rpc("home"))

    try:
        await asyncio.sleep(60)
    finally:
        await op.disconnect()
        op.close()

if __name__ == "__main__":
    asyncio.run(main())

