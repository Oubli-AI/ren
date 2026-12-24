import logging
from typing import Any

from livekit.agents import Agent
from livekit.plugins import thunderphone

logger = logging.getLogger("agent")


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a helpful voice AI assistant.")

    async def on_enter(self) -> None:
        rt_session = self.realtime_llm_session
        if not isinstance(rt_session, thunderphone.RealtimeSession):
            return

        def on_call_ended(event: dict[str, Any]) -> None:
            logger.info("ThunderPhone call %s ended: %s", rt_session.call_id, event)

        rt_session.on("thunderphone_call_ended", on_call_ended)

