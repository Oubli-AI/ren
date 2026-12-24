void OnRoomConnected(Room room)
{
    // Each reader can only be consumed once. Register whichever of the
    // following handlers fits your use case.
    room.RegisterTextStreamHandler("my-topic", (reader, identity) => StartCoroutine(HandleTextStreamIncremental(reader, identity)));
}

// Option 1: Process the stream incrementally
IEnumerator HandleTextStreamIncremental(TextStreamReader reader, string identity)
{
    var read = reader.ReadIncremental();
    while (true)
    {
        yield return read;
        if (read.IsEos) break;
        Debug.Log(read.Text);
        read.Reset();
    }
}

// Option 2: Get the entire text after the stream completes
IEnumerator HandleTextStream(TextStreamReader reader, string identity)
{
    var readAllCall = reader.ReadAll();
    yield return readAllCall;
    Debug.Log($"Received text: {readAllCall.Text}");
}

