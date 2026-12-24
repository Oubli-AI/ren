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

