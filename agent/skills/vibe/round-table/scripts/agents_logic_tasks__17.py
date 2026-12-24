from livekit.agents.beta.workflows import TaskGroup, TaskCompletedEvent

class ExistingProfileFound(Exception):
    """Raised to skip remaining intake tasks when a returning user is detected."""

async def check_for_existing_profile(event: TaskCompletedEvent) -> None:
    if event.task_id == "get_email_task":
        if database.find_user_by_email(event.result.email_address):
            raise ExistingProfileFound()

task_group = TaskGroup(
    chat_ctx=self.chat_ctx,
    on_task_completed=check_for_existing_profile,
)
task_group.add(lambda: GetEmailTask(), id="get_email_task", description="Collects the user's email")
task_group.add(lambda: GetAddressTask(), id="get_address_task", description="Collects the user's address")

try:
    results = await task_group
except ExistingProfileFound:
    # Safe to run cleanup logic here — the task group is no longer iterating
    await self.session.generate_reply(instructions="Welcome the returning user.")

