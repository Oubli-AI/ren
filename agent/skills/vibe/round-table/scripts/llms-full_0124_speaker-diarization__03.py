@session.on("user_input_transcribed")
def on_user_input_transcribed(event):
    if event.is_final:
        print(f"[{event.speaker_id}] {event.transcript}")

