try {
  // Resolves only once the robot's handler returns, meaning the
  // robot has finished moving to the ball or failed trying.
  await room.localParticipant?.performRpc({
    destinationIdentity: 'robot',
    method: 'move_to',
    payload: 'red bouncy ball',
  });
  console.log('Policy executed successfully');
} catch (error) {
  console.error('Failed to execute policy:', error);
}

