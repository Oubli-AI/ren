import { useParticipants, ParticipantLoop, ParticipantName } from `@livekit/react`;

const participants = useParticipants();

<ParticipantLoop participants={participants}>
  // ParticipantName is a LiveKit component that uses the ParticipantContext
  // to render the name of a participant.
  <ParticipantName />
</ParticipantLoop>

