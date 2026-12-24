# On the robot: register the command.
robot.register_rpc_method("home", lambda data: "homed")

# On the operator: send the request and wait for the response.
reply = await op.perform_rpc("home")
print(reply)  # homed

