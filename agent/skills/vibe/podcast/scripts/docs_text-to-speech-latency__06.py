with requests.post("https://api.deepgram.com/v1/speak?model=aura-2-thalia-en", stream=True, headers=headers, json={"text": "Hello world!"}) as r:
    for chunk in r.iter_content(chunk_size=1024):
        if chunk:
            stream.write(chunk)
