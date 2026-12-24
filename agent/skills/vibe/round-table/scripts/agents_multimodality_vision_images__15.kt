room.registerByteStreamHandler("agent-images") { reader, participantIdentity ->
    myCoroutineScope.launch {
        val chunks = reader.readAll()
        val bytes = chunks.fold(ByteArray(0)) { acc, chunk -> acc + chunk }

        // Display the image in your UI
        withContext(Dispatchers.Main) {
            val bitmap = BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
            imageView.setImageBitmap(bitmap)
        }
    }
}

