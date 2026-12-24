stt = slng.STT(model="deepgram/nova:3")

@stt.on("slng_event")
def _on_slng_event(ev):
    print(f"{ev.component} {ev.name}: {ev.data}")

