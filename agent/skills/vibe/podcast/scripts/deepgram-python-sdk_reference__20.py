import datetime

from deepgram import DeepgramClient

client = DeepgramClient(
    api_key="YOUR_API_KEY",
)
client.manage.v1.projects.requests.list(
    project_id="123456-7890-1234-5678-901234",
    start=datetime.datetime.fromisoformat(
        "2024-01-15 09:30:00+00:00",
    ),
    end=datetime.datetime.fromisoformat(
        "2024-01-15 09:30:00+00:00",
    ),
    limit=1.1,
    page=1.1,
    accessor="12345678-1234-1234-1234-123456789012",
    request_id="12345678-1234-1234-1234-123456789012",
    deployment="hosted",
    endpoint="listen",
    method="sync",
    status="succeeded",
)

