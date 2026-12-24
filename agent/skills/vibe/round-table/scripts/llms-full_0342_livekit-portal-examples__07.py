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

