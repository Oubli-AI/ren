use livekit_protocol::SessionDescription;

let res = api
    .connector()
    .connect_whatsapp_call(
        call_id, // from the Meta webhook
        SessionDescription {
            r#type: "answer".into(),
            sdp: sdp_from_webhook,
            ..Default::default()
        },
    )
    .await?;

