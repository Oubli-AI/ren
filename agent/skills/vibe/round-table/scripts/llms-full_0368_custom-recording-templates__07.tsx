  const filteredTracks = allTracks.filter(
    (tr) =>
      // Filter only for video tracks and ignore the egress recorder participant
      // Audio is handled separately by RoomAudioRenderer
      tr.publication.kind === Track.Kind.Video &&
      tr.participant.identity !== room.localParticipant.identity,
  );

