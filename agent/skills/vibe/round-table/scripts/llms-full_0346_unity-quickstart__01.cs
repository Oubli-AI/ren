IEnumerator ConnectToRoom()
{
    var serverUrl = "<your LiveKit server URL>";
    var token = "<generate a token>";

    var room = new Room();
    var connect = room.Connect(serverUrl, token, new RoomOptions());

    yield return connect;
}

