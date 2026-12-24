match room
    .local_participant()
    .perform_rpc(
        PerformRpcData::new("recipient-identity", "greet")
            .with_payload("Hello from RPC!"),
    )
    .await
{
    Ok(response) => {
        println!("RPC response: {}", response);
    }
    Err(e) => log::error!("RPC call failed: {:?}", e),
}

