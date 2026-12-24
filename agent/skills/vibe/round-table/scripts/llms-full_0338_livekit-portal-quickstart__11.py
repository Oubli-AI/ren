# recorder.py
import asyncio
import os

from livekit.portal import DType, Observer, ObserverConfig
from livekit.portal.recording import RrdSink

from portal_token import ROOM, create_token

# Identical to the robot's schema.
SCHEMA = [
    ("j1", DType.F32),
    ("j2", DType.F32),
    ("j3", DType.F32),
    ("gripper", DType.BOOL),
    ("mode", DType.I8),
]

async def main() -> None:
    cfg = ObserverConfig(ROOM)
    cfg.add_video("cam1")
    cfg.add_state_typed(SCHEMA)
    cfg.add_action_typed(SCHEMA)

    obs = Observer(cfg)

    # Returns after syncing to the robot's clock, so every row shares one timeline.
    await obs.connect(os.environ["LIVEKIT_URL"], create_token("recorder"))

    sink = RrdSink("data/sessions")
    obs.record_to(sink)
    print(f"[recorder] recording to {sink.path}")

    try:
        await asyncio.sleep(30)
    finally:
        await obs.disconnect()   # writes what's queued, then closes the file
    print(f"[recorder] done: rerun {sink.path}")

if __name__ == "__main__":
    asyncio.run(main())

