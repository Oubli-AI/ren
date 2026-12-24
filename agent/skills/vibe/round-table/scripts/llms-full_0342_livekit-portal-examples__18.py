present = await op.send_keypoint(
    "recording", {"task_description": "pick the blue cube"},
    timestamp_us=frame.timestamp_us,   # default: now_us()
)
if not present:
    print("no observer recorded that")

obs.on_keypoint(lambda kp: ...)   # kp.type, kp.payload, kp.timestamp_us, kp.sender

