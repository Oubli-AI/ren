/// v1
await room.localParticipant.publishData(
        utf8.encode('This is a sample data packet'),
        reliability = Reliability.reliable,
        destinationSids = [participantSid],
      );

/// v2
await room.localParticipant.publishData(
        utf8.encode('This is a sample data packet'),
        reliable = true,
        destinationIdentities = [participant.identity],
      );

