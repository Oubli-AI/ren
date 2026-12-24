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

