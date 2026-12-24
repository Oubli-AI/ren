// Updating attribute when state changes.
let mut new_attributes = room
    .local_participant()
    .attributes();
new_attributes.insert("operation_state".into(), "charging".into());

room.local_participant()
    .set_attributes(new_attributes)
    .await?;

