robot.register_rpc_method("home", lambda data: "ok")
robot.unregister_rpc_method("home")

reply = await op.perform_rpc("home", payload="{}")

