IEnumerator ConnectToRoom(Room room)
{
    // Add auth headers for your protected endpoint.
    var headers = new[] { new StringPair { key = "Authorization", value = "Bearer <your token>" } };
    var tokenSource = new TokenSourceEndpoint("http://localhost:3000/getToken", headers);

    var fetch = tokenSource.FetchConnectionDetails(new TokenSourceFetchOptions());
    yield return fetch;

    var details = fetch.Result;
    yield return room.Connect(details.ServerUrl, details.ParticipantToken, new RoomOptions());
}

