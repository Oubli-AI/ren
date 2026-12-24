def on_action(action):
    action.values["gripper"]    # True, a bool
    action.values["mode"]       # 3, an int
    action.values["joint1"]     # 0.5, a float
    action.raw_values           # Dict[str, float], every field as f64

