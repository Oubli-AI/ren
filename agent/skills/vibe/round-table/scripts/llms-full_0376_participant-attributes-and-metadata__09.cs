Room _room;

IEnumerator ConnectToRoom()
{
    // ...
    _room = new Room();

    _room.ParticipantAttributesChanged += OnParticipantAttributesChanged;
    _room.ParticipantMetadataChanged += OnParticipantMetadataChanged;

    var connect = _room.Connect(serverUrl, token, new RoomOptions());
    // ...
}

void OnParticipantAttributesChanged(Participant participant)
{
    if (participant == _room.LocalParticipant) return;
    foreach (var attribute in participant.Attributes)
    {
        Debug.Log($"{participant.Identity} {attribute.Key}: {attribute.Value}");
    }
}

void OnParticipantMetadataChanged(Participant participant)
{
    if (participant == _room.LocalParticipant) return;
    Debug.Log($"{participant.Identity} {participant.Metadata}");
}

// Updates on local participant
IEnumerator UpdateLocalParticipantAttributes(Room room)
{
    var instruction = room.LocalParticipant.SetAttributes(new Dictionary<string, string>{{"myKey", "myValue"}});
    yield return instruction;
}

IEnumerator UpdateLocalParticipantMetadata(Room room)
{
    var instruction = room.LocalParticipant.SetMetadata("myMetadata");
    yield return instruction;
}

