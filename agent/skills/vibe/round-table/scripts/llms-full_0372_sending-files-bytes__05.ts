// Send a file from disk by specifying its path. Unlike `sendText`, the Node
// SDK's `sendFile` doesn't return stream info.
await room.localParticipant.sendFile("path/to/file.jpg", {
  topic: "my-topic",
});

