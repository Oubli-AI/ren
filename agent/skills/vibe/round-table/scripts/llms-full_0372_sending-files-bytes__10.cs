IEnumerator SendFile(Room room)
{
    var filePath = "path/to/file.jpg";
    Debug.Log($"Sending file {filePath}");
    var sendFileCall = room.LocalParticipant.SendFile(filePath, "my-topic");
    yield return sendFileCall;

    if (sendFileCall.IsError)
    {
        Debug.LogError($"Error sending file: {sendFileCall.Error}");
    }
}

