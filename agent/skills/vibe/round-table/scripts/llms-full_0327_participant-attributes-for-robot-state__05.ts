// Updating attribute when state changes.
await room.localParticipant?.setAttributes({
  ...room.localParticipant?.attributes,
  operation_state: 'charging',
});

