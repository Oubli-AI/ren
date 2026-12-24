use livekit_api::services::connector::AcceptWhatsAppCallOptions;
use livekit_protocol::{RoomAgentDispatch, SessionDescription};

let res = api
    .connector()
    .accept_whatsapp_call(
        &std::env::var("WHATSAPP_PHONE_NUMBER_ID")?,
        &std::env::var("WHATSAPP_API_KEY")?,
        "26.0",
        call_id, // from the Meta webhook
        SessionDescription {
            r#type: "offer".into(),
            sdp: sdp_from_webhook,
            ..Default::default()
        },
        AcceptWhatsAppCallOptions {
            room_name: Some("my-room".into()),
            agents: Some(vec![RoomAgentDispatch {
                agent_name: "my-agent".into(),
                ..Default::default()
            }]),
            ..Default::default()
        },
    )
    .await?;

