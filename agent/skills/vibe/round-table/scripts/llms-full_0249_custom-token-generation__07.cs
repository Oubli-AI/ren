async Task<ConnectionDetails> CustomTokenFunction()
{
    // Exchange this for any custom function to generate a token
    return new ConnectionDetails { ServerUrl = "<your server url>", ParticipantToken = "<your token>" };
}

IEnumerator ConnectToRoom(Room room)
{
    var tokenSource = new TokenSourceCustom(CustomTokenFunction);
    var fetch = tokenSource.FetchConnectionDetails();
    yield return fetch;

    var details = fetch.Result;
    yield return room.Connect(details.ServerUrl, details.ParticipantToken, new RoomOptions());
}

