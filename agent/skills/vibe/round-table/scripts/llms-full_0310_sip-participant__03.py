@ctx.room.on("participant_attributes_changed")
def on_participant_attributes_changed(changed_attrs: dict[str, str], participant: rtc.Participant):
    logger.info(f"Participant attributes changed: {changed_attrs}")

