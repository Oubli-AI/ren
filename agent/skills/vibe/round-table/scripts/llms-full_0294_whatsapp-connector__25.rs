use livekit_protocol as proto;
      
api.connector()
    .disconnect_whatsapp_call(
        "call-id-from-meta",
        "", // no API key needed
        proto::disconnect_whats_app_call_request::DisconnectReason::UserInitiated,
    )
    .await?;

