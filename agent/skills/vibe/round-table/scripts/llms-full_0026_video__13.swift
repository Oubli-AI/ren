let agent = room.remoteParticipants.values.first {
    $0.kind == .agent && $0.attributes["lk.publish_on_behalf"] == nil
}
let avatarWorker = room.remoteParticipants.values.first {
    $0.kind == .agent && $0.attributes["lk.publish_on_behalf"] == agent?.identity?.stringValue
}

