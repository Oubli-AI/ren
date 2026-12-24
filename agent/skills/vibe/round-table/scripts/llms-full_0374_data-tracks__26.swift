for await frame in stream {
    if let latency = frame.durationSinceTimestamp {
        print("Latency: \(Int(latency * 1000))ms")
    }
}

