let track = try await room.localParticipant.publishDataTrack(name: "my_sensor_data")

// Push data using the returned LocalDataTrack. Keep a reference for as long as the
// track should stay published: releasing the last one unpublishes it.
let payload = Data(repeating: 0xFA, count: 256)
try track.tryPush(frame: DataTrackFrame(payload: payload))

