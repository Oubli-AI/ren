const robot = room.remoteParticipants.get('robot-1');
if (!robot) {
  throw new Error('Robot has not joined the room');
}

const state = robot.attributes['operation_state'];
if (!state) {
  throw new Error('Robot has not published its state');
}

console.log(`Initial robot state: ${state}`);

