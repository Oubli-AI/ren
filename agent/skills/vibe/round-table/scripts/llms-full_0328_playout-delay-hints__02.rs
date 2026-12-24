use livekit_api::services::room::CreateRoomOptions;

let room = api.room().create_room_with_playout_delay(
    "my-robot",
    CreateRoomOptions::default(),
    0,   // min
    10, // max
).await?;

