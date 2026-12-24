let stream = try await track.subscribe()

for await frame in stream {
    print("Received frame: \(frame.payload)")
}

