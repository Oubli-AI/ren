void OnRoomConnected(Room room)
{
    // Each reader can only be consumed once. Register whichever of the
    // following handlers fits your use case.
    room.RegisterByteStreamHandler("my-topic", (reader, identity) => StartCoroutine(HandleByteStreamIncremental(reader, identity)));
}

// Option 1: Process the stream incrementally
IEnumerator HandleByteStreamIncremental(ByteStreamReader reader, string participantIdentity)
{
    var read = reader.ReadIncremental();
    while (true)
    {
        yield return read;
        if (read.IsEos) break;
        foreach (var dataByte in read.Bytes)
            Debug.Log($"Received {dataByte}");
        read.Reset();
    }
}

// Option 2: Get the entire payload after the stream completes
IEnumerator HandleByteStream(ByteStreamReader reader, string participantIdentity)
{
    var readAllCall = reader.ReadAll();
    yield return readAllCall;
    foreach (var dataByte in readAllCall.Bytes)
        Debug.Log($"Received {dataByte}");

    var info = reader.Info;
    Debug.Log($@"
    Byte stream received from {participantIdentity}
    Topic: {info.Topic}
    Timestamp: {info.Timestamp}
    ID: {info.Id}
    Size: {info.TotalLength} (set automatically by `SendFile`, otherwise only if the sender provided it)
    ");
}

// Option 3: Write the stream to a local file on disk
IEnumerator HandleByteStreamToFile(ByteStreamReader reader, string participantIdentity)
{
    var writeToFileCall = reader.WriteToFile();
    yield return writeToFileCall;
    Debug.Log($"Wrote to file: {writeToFileCall.FilePath}");
}

