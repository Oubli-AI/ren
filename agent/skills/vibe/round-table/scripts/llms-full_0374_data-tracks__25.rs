while let Some(frame) = stream.next().await {
    if let Some(latency) = frame.duration_since_timestamp() {
        println!("Latency: {:?}", latency);
    }
}

