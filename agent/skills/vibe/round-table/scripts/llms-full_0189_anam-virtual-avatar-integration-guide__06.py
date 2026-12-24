from livekit.plugins import anam

avatar = anam.AvatarSession(
   persona_config=anam.PersonaConfig(
      name="...",
      avatarId="...",
   ),
   session_options=anam.SessionOptions(
      show_ai_avatar_disclosure=True,
   ),
)

