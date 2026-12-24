stt = zoom_ai.STT(
    language_detection="continuous",
    extra_kwargs={"config": {"language_detection": {"candidate_languages": ["en-US", "fr-FR"]}}},
)

