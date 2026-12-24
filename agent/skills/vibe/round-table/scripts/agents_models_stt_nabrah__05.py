import json
import pathlib

boosting = json.loads(
    pathlib.Path(__file__).with_name("boosting.json").read_text(encoding="utf-8")
)

stt = nabrah.STT(
    priority_words=boosting["words"],
    priority_words_strength=boosting["boost_threshold"],
)

