@room.on("participant_connected")
def on_participant_connected(participant):
    print(f"Twilio participant connected: {participant.identity}")

@room.on("participant_disconnected")
def on_participant_disconnected(participant):
    print(f"Twilio participant disconnected: {participant.identity}")

