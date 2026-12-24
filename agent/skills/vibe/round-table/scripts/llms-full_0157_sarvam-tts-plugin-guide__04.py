from livekit.agents import AgentSession
from livekit.plugins import sarvam

session = AgentSession(
   tts=sarvam.TTS(
      target_language_code="hi-IN",
      model="bulbul:v3",
      speaker="shubh",
      speech_sample_rate=22050,
      pace=1.0,
      output_audio_bitrate="128k",
      output_audio_codec="mp3",
      min_buffer_size=50,
      max_chunk_length=150,
      send_completion_event=True,
   ),
   # ... llm, stt, etc.
)

