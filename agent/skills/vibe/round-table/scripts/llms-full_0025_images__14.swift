try await room.registerByteStreamHandler(for: "agent-images") { reader, participantIdentity in
    let data = try await reader.readAll()

    // Display the image in your UI
    DispatchQueue.main.async {
        let image = UIImage(data: data)
        let imageView = UIImageView(image: image)
        self.view.addSubview(imageView)
    }
}

