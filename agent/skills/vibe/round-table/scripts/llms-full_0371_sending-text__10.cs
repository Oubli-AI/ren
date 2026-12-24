IEnumerator SendText(Room room)
{
    var text = "Lorem ipsum dolor sit amet...";
    Debug.Log($"Sending {text}");
    var sendTextInstruction = room.LocalParticipant.SendText(text, "my-topic");
    yield return sendTextInstruction;
}

