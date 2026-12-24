async fn move_to(data: RpcInvocationData) -> Result<String, RpcError> {
    let description = data.payload;
    println!(
        "'{}' invoked move_to with '{}'",
        data.caller_identity,
        description
    );
    my_model.move_to(description).await.map_err(|err| RpcError {
        code: RpcErrorCode::ApplicationError as u32,
        message: err.to_string(),
        data: None,
    })?;
    Ok(String::new())
}

room.local_participant()
    .register_rpc_method("move_to".to_string(), |data|
        Box::pin(move_to(data))
    );

