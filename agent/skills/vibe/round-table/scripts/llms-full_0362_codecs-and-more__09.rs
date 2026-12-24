let mut options = RoomOptions::default();
options.dynacast = true;

let (room, room_events) = Room::connect(url, token, options).await?;

