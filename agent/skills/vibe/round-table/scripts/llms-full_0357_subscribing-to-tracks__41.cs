IEnumerator ConnectAndSubscribe()
{
    var room = new Room();

    // Subscribe to newly published tracks
    room.TrackPublished += (publication, participant) => publication.SetSubscribed(true);

    var connect = room.Connect(serverUrl, token, new RoomOptions { AutoSubscribe = false });
    yield return connect;

    // Also subscribe to tracks published before the participant joined
    foreach (var remoteParticipant in room.RemoteParticipants.Values)
        foreach (var trackPublication in remoteParticipant.Tracks.Values)
            trackPublication.SetSubscribed(true);
}

