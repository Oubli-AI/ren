from livekit.plugins import anam

avatar = anam.AvatarSession(
   persona_config=anam.PersonaConfig(
      name="...",
      avatarId="...",
      avatarModel="cara-4",
      directorNotes=anam.DirectorNotes(
         presetStyle="warm",
         expressivity=0.7,
      ),
   ),
)

