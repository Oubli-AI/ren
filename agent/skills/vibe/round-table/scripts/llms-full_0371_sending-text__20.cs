IEnumerator StreamText(Room room)
{
    var streamTextCall = room.LocalParticipant.StreamText("my-topic");
    yield return streamTextCall;

    if (streamTextCall.IsError)
    {
        Debug.LogError("Failed to open text stream");
        yield break;
    }

    var writer = streamTextCall.Writer;
    string[] textChunks = {"Lorem ", "ipsum ", "dolor ", "sit ", "amet..."};
    foreach (var textChunk in textChunks)
    {
        Debug.Log($"Sending {textChunk}");
        yield return writer.Write(textChunk);
    }
    yield return writer.Close();
}

