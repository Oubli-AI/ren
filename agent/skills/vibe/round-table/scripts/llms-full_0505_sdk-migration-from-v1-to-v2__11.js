// v1
localParticipant.publishData(data, DataPacketKind.Reliable, ['participant-sid']);

// v2
localParticipant.publishData(data, {
  reliable: true,
  destinationIdentities: ['participant-identity'],
});

