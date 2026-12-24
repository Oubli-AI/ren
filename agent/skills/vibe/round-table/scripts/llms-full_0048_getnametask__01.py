from livekit.agents.beta.workflows import GetNameTask

# ... within your agent ...
name_result = await GetNameTask(
    first_name=True,
    last_name=True,
    chat_ctx=self.chat_ctx,
)
print(f"Collected name: {name_result.first_name} {name_result.last_name}")

