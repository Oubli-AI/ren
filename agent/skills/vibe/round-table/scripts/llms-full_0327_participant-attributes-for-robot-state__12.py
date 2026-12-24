@room.on("participant_attributes_changed")
def on_attributes_changed(
    changed_attributes: dict[str, str],
    participant: rtc.Participant,
):
    if participant.identity != "robot-1":
        return
    state = changed_attributes.get("operation_state")
    if state is not None:
        print(f"Robot state changed to {state}")

