from livekit import agents, rtc
from livekit.agents import inference
from livekit.plugins import openai

async def process_track(ctx: agents.JobContext, track: rtc.Track):
  whisper_stt = openai.STT()
  vad = inference.VAD(
    model="silero",
    min_speech_duration=0.1,
    min_silence_duration=0.5,
  )
  # StreamAdapter buffers audio until VAD emits an END_OF_SPEECH event
  stt = agents.stt.StreamAdapter(stt=whisper_stt, vad=vad)
  stt_stream = stt.stream()
  ...

