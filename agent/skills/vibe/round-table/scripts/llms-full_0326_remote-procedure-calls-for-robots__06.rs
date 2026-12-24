let data = PerformRpcData::new("robot", "move_to")
    .with_payload("red bouncy ball");

// Resolves only once the robot's handler returns, meaning the robot has
// finished moving to the ball or failed trying.
match room.local_participant().perform_rpc(data).await {
    Ok(_) => println!("Policy executed successfully"),
    Err(err) => println!("Failed to execute policy: {}", err)
}

