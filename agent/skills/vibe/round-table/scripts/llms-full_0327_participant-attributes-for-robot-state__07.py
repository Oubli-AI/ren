robot = room.remote_participants.get("robot-1")
if robot is None:
    raise RuntimeError("Robot has not joined the room")

state = robot.attributes.get("operation_state")
if state is None:
    raise RuntimeError("Robot has not published its state")

print(f"Initial robot state: {state}")

