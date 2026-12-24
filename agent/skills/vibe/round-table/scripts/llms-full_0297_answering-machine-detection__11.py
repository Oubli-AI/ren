from livekit.agents import AMD, AMDPredictionEvent

detector = AMD(session, participant_identity=participant_identity)

@detector.on("amd_prediction")
def on_prediction(event: AMDPredictionEvent) -> None:
    logger.info("amd prediction", extra={"category": event.category, "stage": event.stage})

async with detector:
    ...

