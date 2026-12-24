from livekit.agents.beta.workflows import GetDOBTask

# ... within your agent ...
dob_result = await GetDOBTask(chat_ctx=self.chat_ctx)
print(f"Date of birth: {dob_result.date_of_birth}")

