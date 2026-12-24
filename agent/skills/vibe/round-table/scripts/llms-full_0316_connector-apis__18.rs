use livekit_api::services::connector::DialWhatsAppCallOptions;
use livekit_protocol::RoomAgentDispatch;

let dial_res = api
    .connector()
    .dial_whatsapp_call(
        env::var("WHATSAPP_PHONE_NUMBER_ID")?,
        env::var("WHATSAPP_TO_PHONE_NUMBER")?,
        env::var("WHATSAPP_API_KEY")?,
        "27.0",
        DialWhatsAppCallOptions {
            destination_country: Some("US".into()),
            room_name: Some("whatsapp-connector-test".into()),
            participant_identity: Some("test-identity".into()),
            participant_name: Some("test-user".into()),
            agents: Some(vec![RoomAgentDispatch {
                agent_name: "my-agent".into(),
                ..Default::default()
            }]),
            ..Default::default()
        },
    )
    .await?;

