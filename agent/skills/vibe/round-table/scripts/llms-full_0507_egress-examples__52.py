from livekit import api

req = api.StartEgressRequest(
    web=api.WebSource(url="https://my-page.com/scene", await_start_signal=True),
    outputs=[
        api.Output(
            stream=api.StreamOutput(
                protocol=api.StreamProtocol.RTMP,
                urls=["rtmps://live.example.com/live/stream-key"],
            )
        )
    ],
)
async with api.LiveKitAPI() as lkapi:
    info = await lkapi.egress.start_egress(req)

