avatar = lemonslice.AvatarSession(
    agent_image_url="...",
)

# Start the avatar and wait for it to join
await avatar.start(session, room=ctx.room)

# Send the avatar into the meeting
await avatar.join_meeting(
    "https://zoom.us/j/123456789?pwd=abcdef",
    bot_name="Support Agent",
    listen_to_meeting_chat=True,
)

# Start the agent session using meeting audio as input
await session.start(
    agent=agent,
    room=ctx.room,
    room_options=avatar.room_options(),
)

