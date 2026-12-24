val agent = room.remoteParticipants.values.firstOrNull {
    it.kind == Participant.Kind.AGENT &&
        it.agentAttributes.lkPublishOnBehalf == null
}
val avatarWorker = room.remoteParticipants.values.firstOrNull {
    it.kind == Participant.Kind.AGENT &&
        it.agentAttributes.lkPublishOnBehalf == agent?.identity?.value
}

