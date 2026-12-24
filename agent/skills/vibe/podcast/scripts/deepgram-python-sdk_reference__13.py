from deepgram import DeepgramClient

client = DeepgramClient(
    api_key="YOUR_API_KEY",
)
client.manage.v1.projects.keys.create(
    project_id="project_id",
    comment="A comment",
    scopes=["admin"],
)

