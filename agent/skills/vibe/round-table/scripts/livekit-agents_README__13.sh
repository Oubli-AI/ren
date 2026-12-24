uv sync --all-extras --group docs
uv run --active pdoc --skip-errors --html --output-dir=docs livekit
