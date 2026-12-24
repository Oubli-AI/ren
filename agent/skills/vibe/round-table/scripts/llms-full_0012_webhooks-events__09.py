@room.on("connection_quality_changed")
def on_connection_quality_changed(participant: rtc.Participant, quality: rtc.ConnectionQuality):
    if quality == rtc.ConnectionQuality.QUALITY_LOST:
        logging.info("connection lost for %s", participant.identity)

# Read the current value at any time
quality = participant.connection_quality

