cfg = OperatorConfig("session-1")
cfg.add_action_typed([("joint1", DType.F32)])   # required to deserialize actions
cfg.set_action_subscription("active")           # "none" | "active" | "all"

op = Operator(cfg)
op.on_action(lambda action: log.append(action))

