try:
    # Resolves only once the robot's handler returns, meaning the
    # robot has finished moving to the ball or failed trying.
    await room.local_participant.perform_rpc(
        destination_identity="robot",
        method="move_to",
        payload="red bouncy ball",
    )
    print("Policy executed successfully")
except Exception as e:
    print(f"Failed to execute policy: {e}")

