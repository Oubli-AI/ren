// v1
room.localParticipant.publishData(data: data, reliability: .reliable, destinations: ["participant-sid"])

// v2
let options = DataPublishOptions(reliable: true, destinationIdentities: [exampleIdentity])
try await room.localParticipant.publish(data: data, options: options)

