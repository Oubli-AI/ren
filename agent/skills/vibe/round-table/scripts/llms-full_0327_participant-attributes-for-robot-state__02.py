# Updating attribute when state changes.
new_attributes = dict(room.local_participant.attributes)
new_attributes["operation_state"] = "charging"

await room.local_participant.set_attributes(new_attributes)

