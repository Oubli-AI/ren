let token_server_id = "<your development token server id>".to_string();

let options = TokenSourceFetchOptions::new()
    .with_agent_name("my-agent");

let development_token_server =
    livekit_token_source::development_token_server(token_server_id.clone());
let response = match development_token_server.fetch(&options).await {
    Ok(response) => response,
    Err(error) => {
        eprintln!("development token server fetch failed: {error}");
        return;
    }
};

let room_options = RoomOptions::default();
let (room, mut room_events) =
    match Room::connect(&response.server_url, &response.participant_token, room_options).await
    {
        Ok(connection) => connection,
        Err(error) => {
            eprintln!("failed to connect to room: {error}");
            return;
        }
    };
println!("connected to room: {}", room.name());

