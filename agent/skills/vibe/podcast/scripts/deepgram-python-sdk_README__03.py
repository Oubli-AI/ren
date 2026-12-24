from deepgram.listen.v2.types import ListenV2Connected

def on_message(message):
    if isinstance(message, ListenV2Connected) and message.model_info:
        model = message.model_info[0]
        print(f"Served by {model['name']} ({model['uuid']})")
