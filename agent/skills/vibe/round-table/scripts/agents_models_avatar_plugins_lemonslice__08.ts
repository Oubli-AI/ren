const avatar = new lemonslice.AvatarSession({
  agentImageUrl: 'publicly-accessible-image-url',
});

// Start the avatar and wait for it to join
await avatar.start(session, ctx.room);

// Send the avatar into the meeting
await avatar.joinMeeting('https://zoom.us/j/123456789?pwd=abcdef', {
  botName: 'Support Agent',
  listenToMeetingChat: true,
});

// Start the agent session using meeting audio as input
await session.start({
  agent,
  room: ctx.room,
  ...avatar.roomOptions(),
});

