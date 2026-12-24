final agent = room.remoteParticipants.values.firstWhereOrNull(
  (p) => p.kind == ParticipantKind.AGENT &&
      (p.attributes['lk.publish_on_behalf'] == null ||
       p.attributes['lk.publish_on_behalf']!.isEmpty),
);
final avatarWorker = room.remoteParticipants.values.firstWhereOrNull(
  (p) => p.kind == ParticipantKind.AGENT &&
      p.attributes['lk.publish_on_behalf'] == agent?.identity,
);

