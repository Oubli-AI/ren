# Every role
portal.active_operator()                        # Optional[str]
await portal.set_active_operator("policy-v1")   # None clears it
portal.operators()                              # connected operator identities
portal.observers()                              # connected observer identities
portal.local_identity()                         # own identity, after connect

# Operator and observer
op.robot_identity()                             # the robot, once discovered

