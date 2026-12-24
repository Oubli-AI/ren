from typing import AsyncIterable

from livekit import rtc
from livekit.agents import Agent, ModelSettings, stt


class MyAgent(Agent):
    async def stt_node(
        self, audio: AsyncIterable[rtc.AudioFrame], model_settings: ModelSettings
    ) -> AsyncIterable[stt.SpeechEvent]:
        async for event in Agent.default.stt_node(self, audio, model_settings):
            if event.type == stt.SpeechEventType.FINAL_TRANSCRIPT:
                alt = event.alternatives[0]
                # metadata is None unless the provider emits extra data
                if alt.metadata:
                    voice_profile = alt.metadata.get("voice_profile")
                    print(f"voice profile: {voice_profile}")
            yield event

