use livekit_protocol as proto;

api.connector()
    .disconnect_whatsapp_call(
        &dial_res.whatsapp_call_id,
        env::var("WHATSAPP_API_KEY")?,
        proto::disconnect_whats_app_call_request::DisconnectReason::BusinessInitiated,
    )
    .await?;

