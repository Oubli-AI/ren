use livekit_api::services::room::CreateRoomOptions;

let room = api.room().create_room("myroom", CreateRoomOptions {
    empty_timeout: 10 * 60, // 10 minutes
    max_participants: 20,
    ..Default::default()
}).await?;

