// Publish lossy data to the entire room
let packet = DataPacket {
    payload: b"my payload".to_vec(),
    reliable: false,
    ..Default::default()
};
room.local_participant()
    .publish_data(packet)
    .await?;

// Publish reliable data to a set of participants
let packet = DataPacket {
    payload: b"my payload".to_vec(),
    reliable: true,
    destination_identities: vec!["identity1".into(), "identity2".into()],
    topic: "topic1".to_string().into(),
    ..Default::default()
};
room.local_participant()
    .publish_data(packet)
    .await?;

// Receive data from other participants
while let Some(event) = room_events.recv().await {
    let RoomEvent::DataReceived { payload, .. } = event else { continue };
    // Handle received data...
}

