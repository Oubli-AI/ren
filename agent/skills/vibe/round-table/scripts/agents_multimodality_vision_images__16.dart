room.registerByteStreamHandler('agent-images',
    (ByteStreamReader reader, String participantIdentity) async {
  final chunks = await reader.readAll();
  final bytes = chunks.expand((chunk) => chunk).toList();

  // Display the image in your UI
  setState(() {
    imageBytes = Uint8List.fromList(bytes);
  });
});

