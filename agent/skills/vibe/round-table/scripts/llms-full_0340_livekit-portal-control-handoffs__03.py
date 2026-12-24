# teleop.py
import asyncio
import os

from livekit.portal import Operator, OperatorConfig

from portal_token import ROOM, create_token
from robot import FPS, SCHEMA

async def main() -> None:
    cfg = OperatorConfig(ROOM)
    cfg.add_video("cam1")
    cfg.add_state_typed(SCHEMA)
    cfg.add_action_typed(SCHEMA)
    cfg.set_observation_sync(False)

    op = Operator(cfg)
    await op.connect(os.environ["LIVEKIT_URL"], create_token("human"))
    try:
        await asyncio.to_thread(input, "Press Enter to take control for 10 seconds. ")
        await op.set_active_operator("human")
        print("[human] in control")
        try:
            for _ in range(FPS * 10):
                state = op.get_state()
                if state is not None:
                    op.send_action(
                        {"j1": 0.0, "j2": 0.0, "j3": 0.0, "gripper": False, "mode": 0},
                        in_reply_to_ts_us=state.timestamp_us,
                    )
                await asyncio.sleep(1 / FPS)
        finally:
            await op.set_active_operator("policy-v1")
            print("[human] returned control to policy-v1")
    finally:
        await op.disconnect()
        op.close()

if __name__ == "__main__":
    asyncio.run(main())

