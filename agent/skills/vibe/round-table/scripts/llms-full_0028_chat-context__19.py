from livekit.agents import ChatContext
from livekit.agents.llm import ImageContent

initial_ctx = ChatContext()
initial_ctx.add_message(
    role="user",
    content=[
        "Here is a picture of me",
        ImageContent(image="https://example.com/image.jpg"),
    ],
)

