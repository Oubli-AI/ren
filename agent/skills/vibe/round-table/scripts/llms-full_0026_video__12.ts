const participants = Array.from(room.remoteParticipants.values());
const agent = participants.find(
  p => p.kind === ParticipantKind.AGENT && !p.attributes['lk.publish_on_behalf']
);
const avatarWorker = participants.find(
  p => p.kind === ParticipantKind.AGENT && p.attributes['lk.publish_on_behalf'] === agent?.identity
);

