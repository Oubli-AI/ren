@room.local_participant.register_rpc_method("move_to")
async def move_to(data: RpcInvocationData):
    description = data.payload
    print(
        f"'{data.caller_identity}' invoked move_to "
        f"with '{description}'"
    )
    # An exception raised here reaches the caller as an
    # app error.
    await my_model.move_to(description)

    # No response payload is needed. Returning signals completion.
    return ""

