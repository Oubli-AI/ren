tts = slng.TTS(model="deepgram/aura:2", voice="aura-2-thalia-en")

@tts.on("slng_event")
def _on_slng_event(ev):
    print(f"{ev.component} {ev.name}: {ev.data}")

