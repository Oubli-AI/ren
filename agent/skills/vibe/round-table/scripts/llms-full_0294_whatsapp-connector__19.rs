use livekit_protocol as proto;
      
api.connector()
    .disconnect_whatsapp_call(
        "call-id-from-meta",
        "your-meta-access-token",
        proto::disconnect_whats_app_call_request::DisconnectReason::BusinessInitiated,
    )
    .await?;

