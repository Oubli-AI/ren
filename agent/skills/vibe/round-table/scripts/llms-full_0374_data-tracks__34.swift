func room(_ room: Room, participant: RemoteParticipant, didPublishDataTrack track: RemoteDataTrack) {
    print("\(track.publisherIdentity) published \"\(track.info.name)\"")
}

func room(_ room: Room, participant: RemoteParticipant, didUnpublishDataTrack sid: DataTrack.Sid) {
    print("Data track \(sid) was unpublished")
}

