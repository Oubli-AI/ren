use livekit_protocol::SessionDescription;
   
let res = api
    .connector()
    .connect_whatsapp_call(
        &call.id,
        SessionDescription {
            r#type: "answer".into(),
            sdp: call.session.sdp.clone(),
            ..Default::default()
        },
    )
    .await?;

