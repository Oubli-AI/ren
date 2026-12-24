IEnumerator ConnectToRoom(Room room)
{
    var tokenSource = TokenSource.DevelopmentTokenServer("<your development token server id>");

    var fetch = tokenSource.FetchConnectionDetails(new TokenSourceFetchOptions());
    yield return fetch;

    var details = fetch.Result;
    yield return room.Connect(details.ServerUrl, details.ParticipantToken, new RoomOptions());
}

