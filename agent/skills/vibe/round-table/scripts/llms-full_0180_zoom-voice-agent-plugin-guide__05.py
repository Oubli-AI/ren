import logging
from typing import Any

from livekit.agents import Agent
from livekit.plugins import zoom_ai

logger = logging.getLogger("agent")


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a helpful voice AI assistant.")

    async def on_enter(self) -> None:
        rt_session = self.realtime_llm_session
        if not isinstance(rt_session, zoom_ai.realtime.RealtimeSession):
            return

        def on_server_event(event: dict[str, Any]) -> None:
            logger.debug("Zoom event %s: %s", rt_session.session_id, event.get("type"))

        rt_session.on("zoom_server_event_received", on_server_event)

