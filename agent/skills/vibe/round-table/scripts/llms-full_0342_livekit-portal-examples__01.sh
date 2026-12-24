cd examples/python/basic
cp .env.example .env            # fill in LIVEKIT_URL / API_KEY / API_SECRET / ROOM
uv sync
uv run robot.py                 # terminal 1
uv run teleoperator.py          # terminal 2

