stt = reson8.STT(model="rumble-2")
event = await stt.recognize(audio_buffer)
print(event.alternatives[0].text)

