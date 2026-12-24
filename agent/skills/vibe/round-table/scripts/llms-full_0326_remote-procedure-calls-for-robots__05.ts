room.localParticipant?.registerRpcMethod(
  'move_to',
  async (data: RpcInvocationData) => {
    const description = data.payload;
    console.log(
      `'${data.callerIdentity}' invoked move_to with '${description}'`
    );
    try {
      await myModel.moveTo(description);
    } catch (error) {
      throw new RpcError(1, String(error));
    }
    // No response payload is needed. Returning signals completion.
    return '';
  }
);

